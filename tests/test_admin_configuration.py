import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException
from starlette.requests import Request

from backend.auth import (
    SESSION_COOKIE,
    create_session,
    hash_password,
    initialize_admin,
    require_admin,
    require_csrf,
    verify_password,
)
from backend.config import settings
from backend.db import Base
from backend.models import AdminCredential, AppSetting
from backend import managed_assets
from backend.managed_assets import (
    ASSET_BY_KEY,
    asset_path,
    asset_version,
    default_asset_path,
    delete_asset,
    detect_image_type,
    resolved_asset_path,
    save_asset,
    validate_image,
)
from backend.runtime_config import (
    DEFINITION_BY_KEY,
    get_value,
    initialize_runtime_settings,
    settings_payload,
    style_payload,
    update_settings,
    write_voice_config,
)


class AdminAuthenticationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_password_hash_is_salted_and_verifiable(self) -> None:
        first = hash_password("test-password-123")
        second = hash_password("test-password-123")
        self.assertNotEqual(first, second)
        self.assertTrue(verify_password("test-password-123", first))
        self.assertFalse(verify_password("wrong-password", first))

    def test_admin_is_initialized_only_once(self) -> None:
        password_file = Path(self.temp_dir.name) / "initial.txt"
        with (
            patch.object(settings, "initial_admin_password", "temporary-password-123"),
            patch.object(settings, "admin_token", ""),
            patch.object(settings, "initial_password_file", str(password_file)),
        ):
            first = initialize_admin(self.session)
            second = initialize_admin(self.session)

        credential = self.session.get(AdminCredential, 1)
        self.assertEqual("temporary-password-123", first)
        self.assertIsNone(second)
        self.assertIsNotNone(credential)
        self.assertTrue(credential.must_change_password)
        self.assertTrue(verify_password("temporary-password-123", credential.password_hash))
        self.assertEqual("temporary-password-123", password_file.read_text().strip())

    def test_initial_session_is_restricted_to_password_change(self) -> None:
        password_file = Path(self.temp_dir.name) / "initial.txt"
        with (
            patch.object(settings, "initial_admin_password", "temporary-password-123"),
            patch.object(settings, "admin_token", ""),
            patch.object(settings, "initial_password_file", str(password_file)),
        ):
            initialize_admin(self.session)
        credential = self.session.get(AdminCredential, 1)
        raw_token, admin_session = create_session(self.session, credential)
        request = Request({
            "type": "http",
            "method": "PUT",
            "path": "/admin/settings",
            "headers": [
                (b"cookie", f"{SESSION_COOKIE}={raw_token}".encode()),
                (b"x-csrf-token", admin_session.csrf_token.encode()),
            ],
            "client": ("127.0.0.1", 12345),
            "server": ("testserver", 80),
            "scheme": "http",
        })

        with self.assertRaises(HTTPException) as raised:
            require_admin(request, self.session)
        self.assertEqual(403, raised.exception.status_code)
        _, allowed_session = require_admin(request, self.session, allow_password_change=True)
        require_csrf(request, allowed_session)


class RuntimeSettingsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)()
        self.voice_file = Path(self.temp_dir.name) / "voice.json"
        self.asset_dir_patch = patch.object(managed_assets, "ASSET_DIR", Path(self.temp_dir.name) / "uploads")
        self.voice_config_patch = patch.object(settings, "voice_config_file", str(self.voice_file))
        self.asset_dir_patch.start()
        self.voice_config_patch.start()
        initialize_runtime_settings(self.session)

    def tearDown(self) -> None:
        self.voice_config_patch.stop()
        self.asset_dir_patch.stop()
        self.session.close()
        self.engine.dispose()
        self.temp_dir.cleanup()

    def test_sensitive_values_are_never_returned(self) -> None:
        update_settings(self.session, {"voice.ts3_server_password": "server-secret"})
        field = next(item for item in settings_payload(self.session)["fields"] if item["key"] == "voice.ts3_server_password")
        self.assertIsNone(field["value"])
        self.assertTrue(field["configured"])

    def test_clearing_sensitive_value_overrides_environment_seed(self) -> None:
        update_settings(self.session, {"voice.ts3_server_password": "server-secret"})
        update_settings(self.session, {"voice.ts3_server_password": None})
        definition = DEFINITION_BY_KEY["voice.ts3_server_password"]
        self.assertEqual("", get_value(self.session, definition))

    def test_unchanged_form_does_not_request_voice_restart(self) -> None:
        values = {
            field["key"]: field["value"]
            for field in settings_payload(self.session)["fields"]
            if not field["sensitive"]
        }
        effects = update_settings(self.session, values)
        self.assertEqual(set(), effects)

    def test_voice_change_writes_shared_configuration(self) -> None:
        effects = update_settings(self.session, {"voice.ts3_host": "ts.example.test"})
        written = json.loads(self.voice_file.read_text(encoding="utf-8"))
        self.assertIn("voice", effects)
        self.assertEqual("ts.example.test", written["TSBOT_TS3_HOST"])
        self.assertTrue(written["TSBOT_VOICE_CONFIG_REVISION"])

    def test_save_only_stages_voice_change_until_apply(self) -> None:
        before = self.voice_file.read_text(encoding="utf-8")

        effects = update_settings(
            self.session,
            {"voice.ts3_host": "staged.example.test"},
            apply=False,
        )

        self.assertIn("voice", effects)
        self.assertEqual(before, self.voice_file.read_text(encoding="utf-8"))
        self.assertTrue(settings_payload(self.session)["apply_pending"])

        applied_effects = update_settings(self.session, {}, apply=True)
        written = json.loads(self.voice_file.read_text(encoding="utf-8"))
        self.assertIn("voice", applied_effects)
        self.assertEqual("staged.example.test", written["TSBOT_TS3_HOST"])
        self.assertTrue(written["TSBOT_VOICE_CONFIG_REVISION"])
        self.assertFalse(settings_payload(self.session)["apply_pending"])

    def test_image_paths_are_managed_assets_instead_of_text_settings(self) -> None:
        payload = settings_payload(self.session)
        field_keys = {field["key"] for field in payload["fields"]}
        asset_keys = {asset["key"] for asset in payload["assets"]}
        self.assertNotIn("web.app_icon", field_keys)
        self.assertNotIn("voice.ts3_avatar_file", field_keys)
        self.assertNotIn("voice.ts3_avatar_dir", field_keys)
        self.assertEqual({"web-app-icon", "teamspeak-avatar"}, asset_keys)

    def test_related_voice_settings_share_navigation_groups(self) -> None:
        fields = {field["key"]: field for field in settings_payload(self.session)["fields"]}
        self.assertEqual("teamspeak", fields["voice.description_title"]["group"])
        self.assertEqual("teamspeak", fields["voice.description_intro"]["group"])
        self.assertEqual("backend", fields["voice.log_level"]["group"])
        self.assertEqual("backend", fields["voice.state_file"]["group"])

    def test_style_settings_are_public_and_custom_css_can_be_disabled(self) -> None:
        style = style_payload(self.session)
        self.assertEqual(4, style["glass_blur"])
        self.assertEqual(100, style["glass_saturation"])
        self.assertEqual(100, style["glass_opacity"])
        self.assertTrue(style["background_enabled"])
        self.assertEqual(100, style["background_speed"])
        self.assertTrue(style["custom_css_enabled"])
        self.assertEqual("", style["custom_css"])

        css = ":root { --accent: #ff0088; }"
        effects = update_settings(
            self.session,
            {"style.glass_blur": 12, "style.custom_css": css, "style.background_speed": 0},
        )
        self.assertNotIn("voice", effects)
        self.assertNotIn("backend", effects)
        style = style_payload(self.session)
        self.assertEqual(12, style["glass_blur"])
        self.assertEqual(css, style["custom_css"])
        self.assertEqual(0, style["background_speed"])

        update_settings(self.session, {"style.custom_css_enabled": False})
        self.assertEqual("", style_payload(self.session)["custom_css"])

        with self.assertRaises(HTTPException) as raised:
            update_settings(self.session, {"style.glass_blur": 999})
        self.assertEqual(422, raised.exception.status_code)
        with self.assertRaises(HTTPException) as raised:
            update_settings(self.session, {"style.custom_css": "x" * 20001})
        self.assertEqual(422, raised.exception.status_code)

    def test_extended_style_settings_cover_shader_and_glass_parameters(self) -> None:
        style = style_payload(self.session)
        self.assertEqual("#9fd4f2", style["glass_tint"])
        self.assertEqual("#1c6fb0", style["accent_light"])
        self.assertEqual("#8ee8ff", style["accent_dark"])
        self.assertEqual("#050d0f", style["shader_color_primary"])
        self.assertEqual("#2a383c", style["shader_color_glow"])
        self.assertEqual("#d9804a", style["shader_color_warm"])
        self.assertEqual("#050b13", style["shader_bg_dark"])
        self.assertEqual("#fafeff", style["shader_bg_light"])
        self.assertEqual(100, style["shader_flow"])
        self.assertEqual(100, style["shader_scale"])
        self.assertEqual(75, style["shader_detail"])
        self.assertEqual(100, style["shader_caustic"])
        self.assertEqual(100, style["shader_glow"])
        self.assertEqual(100, style["shader_grain"])
        self.assertEqual(100, style["shader_vignette"])
        self.assertEqual(0, style["shader_hue"])
        self.assertEqual(100, style["shader_saturation"])
        self.assertEqual(100, style["shader_brightness"])
        self.assertEqual(100, style["shader_contrast"])
        self.assertEqual(100, style["glass_refraction"])
        self.assertEqual(100, style["glass_highlight"])
        self.assertEqual(100, style["glass_edge"])
        self.assertEqual(100, style["glass_brightness"])
        self.assertEqual(105, style["glass_contrast"])
        self.assertEqual(100, style["glass_shadow"])
        self.assertEqual(24, style["glass_radius"])
        self.assertTrue(style["grid_enabled"])
        self.assertEqual(55, style["grid_size"])
        self.assertEqual(100, style["grid_opacity"])
        self.assertEqual(100, style["font_scale"])

        effects = update_settings(
            self.session,
            {
                "style.shader_color_primary": "#FF3366",
                "style.shader_flow": 150,
                "style.shader_hue": -45,
                "style.glass_tint": "#00AAFF",
                "style.grid_enabled": False,
                "style.accent_dark": "#FFCC00",
            },
        )
        self.assertNotIn("voice", effects)
        style = style_payload(self.session)
        self.assertEqual("#ff3366", style["shader_color_primary"])
        self.assertEqual(150, style["shader_flow"])
        self.assertEqual(-45, style["shader_hue"])
        self.assertEqual("#00aaff", style["glass_tint"])
        self.assertFalse(style["grid_enabled"])
        self.assertEqual("#ffcc00", style["accent_dark"])

        for key, bad in (
            ("style.shader_color_primary", "red"),
            ("style.shader_color_primary", "#12345"),
            ("style.glass_tint", "rgb(0,0,0)"),
            ("style.shader_hue", 181),
            ("style.shader_saturation", -1),
            ("style.shader_detail", 101),
            ("style.glass_radius", 8),
            ("style.grid_size", 120),
        ):
            with self.assertRaises(HTTPException) as raised:
                update_settings(self.session, {key: bad})
            self.assertEqual(422, raised.exception.status_code, key)

        fields = {field["key"]: field for field in settings_payload(self.session)["fields"]}
        self.assertEqual("color", fields["style.shader_color_primary"]["control"])
        self.assertEqual("shader-color", fields["style.shader_color_primary"]["section"])
        self.assertEqual("range", fields["style.shader_flow"]["control"])
        self.assertEqual("shader-motion", fields["style.shader_flow"]["section"])
        self.assertEqual("glass", fields["style.glass_refraction"]["section"])
        self.assertEqual("custom", fields["style.custom_css"]["section"])

    def test_legacy_default_app_name_is_migrated(self) -> None:
        definition = DEFINITION_BY_KEY["web.app_name"]
        row = self.session.get(AppSetting, definition.key)
        assert row is not None
        row.value = json.dumps("Yumi TSBot", ensure_ascii=False)
        self.session.commit()

        initialize_runtime_settings(self.session)

        self.assertEqual("QQ music TSBot", get_value(self.session, definition))

    def test_managed_asset_upload_uses_fixed_path_and_validates_signature(self) -> None:
        icon = ASSET_BY_KEY["web-app-icon"]
        avatar = ASSET_BY_KEY["teamspeak-avatar"]
        png = b"\x89PNG\r\n\x1a\n" + b"test-image"
        self.assertEqual("image/png", save_asset(icon, png))
        self.assertEqual(png, asset_path(icon).read_bytes())
        with self.assertRaises(ValueError):
            validate_image(avatar, b"not-an-image")
        with self.assertRaises(ValueError):
            validate_image(avatar, b"\x00\x00\x01\x00ico")
        self.assertTrue(delete_asset(icon))
        self.assertFalse(asset_path(icon).exists())

    def test_avatar_upload_forces_voice_config_revision(self) -> None:
        avatar = ASSET_BY_KEY["teamspeak-avatar"]
        save_asset(avatar, b"GIF89a" + b"avatar")
        write_voice_config(self.session, force_restart=True)
        first = json.loads(self.voice_file.read_text(encoding="utf-8"))
        write_voice_config(self.session, force_restart=True)
        second = json.loads(self.voice_file.read_text(encoding="utf-8"))
        self.assertEqual(str(asset_path(avatar)), first["TSBOT_TS3_AVATAR_FILE"])
        self.assertTrue(first["TSBOT_VOICE_CONFIG_REVISION"])
        self.assertNotEqual(first["TSBOT_VOICE_CONFIG_REVISION"], second["TSBOT_VOICE_CONFIG_REVISION"])

    def test_default_icons_are_used_until_custom_images_are_uploaded(self) -> None:
        icon = ASSET_BY_KEY["web-app-icon"]
        avatar = ASSET_BY_KEY["teamspeak-avatar"]
        icon_default = default_asset_path(icon)
        avatar_default = default_asset_path(avatar)
        assert icon_default is not None and avatar_default is not None
        self.assertTrue(icon_default.is_file())
        self.assertTrue(avatar_default.is_file())
        self.assertEqual("image/png", detect_image_type(icon_default.read_bytes()))
        self.assertEqual("image/png", detect_image_type(avatar_default.read_bytes()))
        self.assertEqual(icon_default, resolved_asset_path(icon))
        self.assertEqual(avatar_default, resolved_asset_path(avatar))

        assets = {asset["key"]: asset for asset in settings_payload(self.session)["assets"]}
        self.assertFalse(assets["web-app-icon"]["configured"])
        self.assertEqual("", assets["web-app-icon"]["url"])
        self.assertEqual("/assets/web-app-icon", assets["web-app-icon"]["default_url"])
        self.assertEqual(asset_version(icon), assets["web-app-icon"]["version"])
        self.assertEqual("/assets/teamspeak-avatar", assets["teamspeak-avatar"]["default_url"])

        from backend.main import managed_asset_file, public_config

        self.assertEqual(f"/assets/web-app-icon?v={asset_version(icon)}", public_config(self.session)["app_icon"])
        self.assertEqual(str(icon_default), str(managed_asset_file("web-app-icon").path))
        self.assertEqual(str(avatar_default), str(managed_asset_file("teamspeak-avatar").path))

        write_voice_config(self.session, force_restart=True)
        written = json.loads(self.voice_file.read_text(encoding="utf-8"))
        self.assertEqual(str(avatar_default), written["TSBOT_TS3_AVATAR_FILE"])

        save_asset(avatar, b"GIF89a" + b"avatar")
        write_voice_config(self.session, force_restart=True)
        written = json.loads(self.voice_file.read_text(encoding="utf-8"))
        self.assertEqual(str(asset_path(avatar)), written["TSBOT_TS3_AVATAR_FILE"])

        self.assertTrue(delete_asset(avatar))
        write_voice_config(self.session, force_restart=True)
        written = json.loads(self.voice_file.read_text(encoding="utf-8"))
        self.assertEqual(str(avatar_default), written["TSBOT_TS3_AVATAR_FILE"])


if __name__ == "__main__":
    unittest.main()
