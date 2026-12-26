from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Literal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .config import settings
from .crypto import decrypt_text, encrypt_text
from .models import AppSetting
from .logger import reconfigure_logger
from .managed_assets import asset_path, assets_payload, ASSET_BY_KEY, voice_avatar_config_path
from .message_templates import MESSAGE_TEMPLATES


SettingType = Literal["string", "integer", "boolean", "secret", "password", "url", "select", "multiline"]


@dataclass(frozen=True)
class SettingDefinition:
    key: str
    group: str
    label: str
    type: SettingType = "string"
    env: str = ""
    default: Any = ""
    sensitive: bool = False
    restart: str = "none"
    minimum: int | None = None
    maximum: int | None = None
    options: tuple[str, ...] = ()
    help: str = ""
    backend_attr: str = ""
    control: str = ""
    step: float | None = None
    unit: str = ""
    max_length: int | None = None
    section: str = ""


STYLE_DEFINITIONS: tuple[SettingDefinition, ...] = (
    # ---- 玻璃材质 ----
    SettingDefinition(
        "style.glass_blur", "style", "磨砂模糊", type="integer", default=4,
        minimum=0, maximum=48, control="range", step=1, unit="px", section="glass",
        help="玻璃面板的背景模糊半径，0 表示关闭模糊。",
    ),
    SettingDefinition(
        "style.glass_saturation", "style", "玻璃饱和度", type="integer", default=100,
        minimum=100, maximum=220, control="range", step=5, unit="%", section="glass",
        help="透过玻璃看到的背景色彩饱和程度。",
    ),
    SettingDefinition(
        "style.glass_opacity", "style", "玻璃不透明度", type="integer", default=100,
        minimum=40, maximum=120, control="range", step=5, unit="%", section="glass",
        help="控制所有玻璃面板的填充浓度，越高越不透明、越容易阅读。",
    ),
    SettingDefinition(
        "style.glass_brightness", "style", "玻璃亮度", type="integer", default=100,
        minimum=80, maximum=130, control="range", step=1, unit="%", section="glass",
        help="玻璃背景滤镜的亮度增益，越高越明亮。",
    ),
    SettingDefinition(
        "style.glass_contrast", "style", "玻璃对比度", type="integer", default=105,
        minimum=80, maximum=140, control="range", step=1, unit="%", section="glass",
        help="玻璃背景滤镜的对比度，略高能让折射边缘更清晰。",
    ),
    SettingDefinition(
        "style.glass_highlight", "style", "边缘高光", type="integer", default=100,
        minimum=0, maximum=150, control="range", step=5, unit="%", section="glass",
        help="45° 边缘高光的强度，0 表示关闭高光。",
    ),
    SettingDefinition(
        "style.glass_refraction", "style", "折射描边", type="integer", default=100,
        minimum=0, maximum=150, control="range", step=5, unit="%", section="glass",
        help="内层折射描边的强度，模拟厚玻璃边缘的明暗弯折。",
    ),
    SettingDefinition(
        "style.glass_edge", "style", "玻璃描边", type="integer", default=100,
        minimum=0, maximum=200, control="range", step=5, unit="%", section="glass",
        help="玻璃面板外圈描边的强度。",
    ),
    SettingDefinition(
        "style.glass_tint", "style", "玻璃色调", type="string", default="#9fd4f2",
        control="color", section="glass",
        help="给所有玻璃面板叠加的色调，与主题明暗自动融合。",
    ),
    SettingDefinition(
        "style.glass_tint_strength", "style", "色调浓度", type="integer", default=35,
        minimum=0, maximum=100, control="range", step=5, unit="%", section="glass",
        help="玻璃色调的叠加比例，0 表示不使用色调。",
    ),
    SettingDefinition(
        "style.glass_shadow", "style", "投影强度", type="integer", default=100,
        minimum=0, maximum=150, control="range", step=5, unit="%", section="glass",
        help="玻璃面板外部投影的浓度。",
    ),
    SettingDefinition(
        "style.glass_radius", "style", "圆角大小", type="integer", default=24,
        minimum=12, maximum=36, control="range", step=1, unit="px", section="glass",
        help="玻璃面板、卡片与输入框的基础圆角。",
    ),
    # ---- 主题强调色 ----
    SettingDefinition(
        "style.accent_light", "style", "强调色（浅色主题）", type="string", default="#1c6fb0",
        control="color", section="color",
        help="浅色主题下按钮、选中项与图标的主色，深浅渐变会自动推导。",
    ),
    SettingDefinition(
        "style.accent_dark", "style", "强调色（深色主题）", type="string", default="#8ee8ff",
        control="color", section="color",
        help="深色主题下按钮、选中项与图标的主色，深浅渐变会自动推导。",
    ),
    # ---- 背景与网格 ----
    SettingDefinition(
        "style.background_enabled", "style", "动态流体背景", type="boolean", default=True,
        control="switch", section="backdrop",
        help="关闭后隐藏 WebGL 流体背景，仅保留主题渐变底色。",
    ),
    SettingDefinition(
        "style.background_speed", "style", "背景流速", type="integer", default=100,
        minimum=0, maximum=200, control="range", step=10, unit="%", section="backdrop",
        help="流体背景的动画速度，0 表示静止画面。",
    ),
    SettingDefinition(
        "style.grid_enabled", "style", "网格底纹", type="boolean", default=True,
        control="switch", section="backdrop",
        help="在流体背景上叠加网格底纹，为玻璃提供可折射的层次。",
    ),
    SettingDefinition(
        "style.grid_size", "style", "网格尺寸", type="integer", default=55,
        minimum=30, maximum=90, control="range", step=5, unit="px", section="backdrop",
        help="网格底纹的间距。",
    ),
    SettingDefinition(
        "style.grid_opacity", "style", "网格强度", type="integer", default=100,
        minimum=0, maximum=100, control="range", step=5, unit="%", section="backdrop",
        help="网格底纹的不透明度。",
    ),
    SettingDefinition(
        "style.font_scale", "style", "界面字号缩放", type="integer", default=100,
        minimum=85, maximum=115, control="range", step=1, unit="%", section="backdrop",
        help="整体缩放界面字号与间距，100% 为默认大小。",
    ),
    # ---- 着色器配色 ----
    SettingDefinition(
        "style.shader_bg_dark", "style", "深色底色", type="string", default="#050b13",
        control="color", section="shader-color",
        help="深色主题下着色器的基础底色。",
    ),
    SettingDefinition(
        "style.shader_bg_light", "style", "浅色底色", type="string", default="#fafeff",
        control="color", section="shader-color",
        help="浅色主题下着色器的基础底色。",
    ),
    SettingDefinition(
        "style.shader_color_primary", "style", "流体主色", type="string", default="#050d0f",
        control="color", section="shader-color",
        help="流体主体的颜色。",
    ),
    SettingDefinition(
        "style.shader_color_glow", "style", "高光与焦散色", type="string", default="#2a383c",
        control="color", section="shader-color",
        help="焦散光纹、冷色辉光与浅色主题高光的颜色。",
    ),
    SettingDefinition(
        "style.shader_color_warm", "style", "暖色光晕", type="string", default="#d9804a",
        control="color", section="shader-color",
        help="右上角暖色余晖的颜色。",
    ),
    # ---- 着色器动画 ----
    SettingDefinition(
        "style.shader_flow", "style", "流动扭曲", type="integer", default=100,
        minimum=0, maximum=200, control="range", step=10, unit="%", section="shader-motion",
        help="流体域扭曲与漂移的强度，0 表示画面静止。",
    ),
    SettingDefinition(
        "style.shader_scale", "style", "纹理缩放", type="integer", default=100,
        minimum=50, maximum=200, control="range", step=10, unit="%", section="shader-motion",
        help="流体纹理的缩放比例，越大纹理越细密。",
    ),
    SettingDefinition(
        "style.shader_detail", "style", "细节层次", type="integer", default=75,
        minimum=0, maximum=100, control="range", step=5, unit="%", section="shader-motion",
        help="分形噪声的叠加层数，越高细节越丰富。",
    ),
    SettingDefinition(
        "style.shader_caustic", "style", "焦散光纹", type="integer", default=100,
        minimum=0, maximum=200, control="range", step=10, unit="%", section="shader-motion",
        help="焦散光线的亮度。",
    ),
    SettingDefinition(
        "style.shader_glow", "style", "光晕强度", type="integer", default=100,
        minimum=0, maximum=200, control="range", step=10, unit="%", section="shader-motion",
        help="流体主体、辉光与暖色光晕的强度。",
    ),
    SettingDefinition(
        "style.shader_grain", "style", "颗粒噪点", type="integer", default=100,
        minimum=0, maximum=100, control="range", step=10, unit="%", section="shader-motion",
        help="画面颗粒感强度。",
    ),
    SettingDefinition(
        "style.shader_vignette", "style", "暗角强度", type="integer", default=100,
        minimum=0, maximum=150, control="range", step=10, unit="%", section="shader-motion",
        help="画面四周暗角与边缘过渡的强度。",
    ),
    # ---- 着色器调色 ----
    SettingDefinition(
        "style.shader_hue", "style", "色相偏移", type="integer", default=0,
        minimum=-180, maximum=180, control="range", step=5, unit="°", section="shader-grade",
        help="旋转着色器最终颜色的色相。",
    ),
    SettingDefinition(
        "style.shader_saturation", "style", "着色器饱和度", type="integer", default=100,
        minimum=0, maximum=200, control="range", step=5, unit="%", section="shader-grade",
        help="着色器最终颜色的饱和度，0 为黑白。",
    ),
    SettingDefinition(
        "style.shader_brightness", "style", "着色器亮度", type="integer", default=100,
        minimum=50, maximum=150, control="range", step=5, unit="%", section="shader-grade",
        help="着色器最终颜色的亮度。",
    ),
    SettingDefinition(
        "style.shader_contrast", "style", "着色器对比度", type="integer", default=100,
        minimum=50, maximum=150, control="range", step=5, unit="%", section="shader-grade",
        help="着色器最终颜色的对比度。",
    ),
    # ---- 自定义 CSS ----
    SettingDefinition(
        "style.custom_css_enabled", "style", "启用自定义 CSS", type="boolean", default=True,
        control="switch", section="custom",
        help="临时停用自定义样式而无需删除已保存的 CSS。",
    ),
    SettingDefinition(
        "style.custom_css", "style", "自定义 CSS", type="multiline", default="",
        control="code", max_length=20000, section="custom",
        help="追加到页面末尾的样式，对所有访问者生效。支持 CSS 变量覆盖，例如 --glass-blur-base、--accent。",
    ),
)


DEFINITIONS: tuple[SettingDefinition, ...] = (
    SettingDefinition("web.app_name", "web", "界面名称", env="TSBOT_WEB_APP_NAME", default="QQ music TSBot", backend_attr="web_app_name"),
    SettingDefinition("web.log_level", "web", "Web 日志等级", type="select", env="VITE_LOG_LEVEL", default="INFO", options=("DEBUG", "INFO", "WARN", "ERROR"), backend_attr="web_log_level"),
    SettingDefinition("backend.voice_grpc_addr", "backend", "Voice gRPC 地址", env="TSBOT_VOICE_GRPC_ADDR", default="127.0.0.1:50051", backend_attr="voice_grpc_addr"),
    SettingDefinition("backend.log_level", "backend", "后端日志等级", type="select", env="TSBOT_LOG_LEVEL", default="INFO", options=("DEBUG", "INFO", "WARNING", "ERROR"), backend_attr="log_level"),
    SettingDefinition("backend.log_file", "backend", "后端日志文件", env="TSBOT_LOG_FILE", default="logs/backend.log", backend_attr="log_file"),
    SettingDefinition("backend.api_tokens", "access", "外部 API Token", type="secret", env="TSBOT_API_TOKENS", sensitive=True, backend_attr="api_tokens", help="多个 Token 使用逗号分隔"),
    SettingDefinition("voice.ts3_host", "teamspeak", "TeamSpeak 服务器", env="TSBOT_TS3_HOST", default="127.0.0.1", restart="voice"),
    SettingDefinition("voice.ts3_port", "teamspeak", "TeamSpeak 端口", type="integer", env="TSBOT_TS3_PORT", default=9987, minimum=1, maximum=65535, restart="voice"),
    SettingDefinition("voice.ts3_nickname", "teamspeak", "机器人昵称", env="TSBOT_TS3_NICKNAME", default="tsbot", restart="voice"),
    SettingDefinition("voice.ts3_server_password", "teamspeak", "服务器密码", type="password", env="TSBOT_TS3_SERVER_PASSWORD", sensitive=True, restart="voice"),
    SettingDefinition("voice.ts3_channel_id", "teamspeak", "频道 ID", env="TSBOT_TS3_CHANNEL_ID", restart="voice"),
    SettingDefinition("voice.ts3_channel_path", "teamspeak", "频道路径", env="TSBOT_TS3_CHANNEL_PATH", restart="voice"),
    SettingDefinition("voice.ts3_channel_password", "teamspeak", "频道密码", type="password", env="TSBOT_TS3_CHANNEL_PASSWORD", sensitive=True, restart="voice"),
    SettingDefinition("voice.ts3_identity_file", "teamspeak", "Identity 文件", env="TSBOT_TS3_IDENTITY_FILE", default="./logs/identity.json", restart="voice"),
    SettingDefinition("voice.ts3_identity", "teamspeak", "Identity 内容", type="secret", env="TSBOT_TS3_IDENTITY", sensitive=True, restart="voice"),
    SettingDefinition("voice.allow_direct_description", "teamspeak", "允许直接更新客户端简介", type="boolean", env="TSBOT_TS3_ALLOW_DIRECT_CLIENTUPDATE_DESCRIPTION", default=False, restart="voice"),
    SettingDefinition("voice.description_title", "teamspeak", "客户端简介标题", type="multiline", env="TSBOT_TS3_CLIENT_DESCRIPTION_TITLE", default="Yumi TSBot", restart="voice", backend_attr="voice_description_title"),
    SettingDefinition("voice.description_intro", "teamspeak", "客户端简介正文", type="multiline", env="TSBOT_TS3_CLIENT_DESCRIPTION_INTRO", default="TeamSpeak 音乐机器人\\n支持 QQ 音乐", restart="voice", backend_attr="voice_description_intro"),
    SettingDefinition("voice.channel_welcome_message", "teamspeak", "进频道欢迎语", type="multiline", default="", help="有人进入机器人所在频道时自动发送；留空则关闭。支持 {name}（入场者昵称）、{uid}、{now_playing}（当前播放）占位符。"),
    SettingDefinition("voice.channel_auto_play", "teamspeak", "有人进频道自动随机播放", type="boolean", default=True, help="有人进入机器人所在频道且当前空闲时，自动开启随机播放并播放当前队列；频道无人时自动停止。"),
    SettingDefinition("voice.serverquery_user", "serverquery", "ServerQuery 用户名", env="TSBOT_TS3_SERVERQUERY_USER", restart="voice"),
    SettingDefinition("voice.serverquery_password", "serverquery", "ServerQuery 密码", type="password", env="TSBOT_TS3_SERVERQUERY_PASSWORD", sensitive=True, restart="voice"),
    SettingDefinition("voice.serverquery_host", "serverquery", "ServerQuery 主机", env="TSBOT_TS3_SERVERQUERY_HOST", restart="voice"),
    SettingDefinition("voice.serverquery_port", "serverquery", "ServerQuery 端口", type="integer", env="TSBOT_TS3_SERVERQUERY_PORT", default=10011, minimum=1, maximum=65535, restart="voice"),
    SettingDefinition("voice.serverquery_sid", "serverquery", "虚拟服务器 SID", env="TSBOT_TS3_SERVERQUERY_SID", restart="voice"),
    SettingDefinition("voice.serverquery_use_port", "serverquery", "语音端口映射", type="integer", env="TSBOT_TS3_SERVERQUERY_USE_PORT", default=9987, minimum=1, maximum=65535, restart="voice"),
    SettingDefinition("voice.log_level", "backend", "Voice 日志等级", type="select", env="TSBOT_VOICE_LOG_LEVEL", default="INFO", options=("DEBUG", "INFO", "WARNING", "ERROR"), restart="voice"),
    SettingDefinition("voice.state_file", "backend", "播放状态文件", env="TSBOT_VOICE_STATE_FILE", default="./logs/voice_state.json", restart="voice"),
)


DEFINITIONS = DEFINITIONS + STYLE_DEFINITIONS

DEFINITIONS = DEFINITIONS + tuple(
    SettingDefinition(
        f"messages.{name}", "messages", label, type="multiline", default=default, help=help_text,
    )
    for name, label, default, help_text in MESSAGE_TEMPLATES
)

DEFINITION_BY_KEY = {definition.key: definition for definition in DEFINITIONS}
PUBLIC_STYLE_KEYS: tuple[str, ...] = tuple(
    definition.key for definition in STYLE_DEFINITIONS
)
PENDING_EFFECTS_KEY = "__runtime.pending_effects"


def _env_value(definition: SettingDefinition) -> Any:
    if definition.key == "backend.api_tokens":
        tokens = settings.get_api_tokens()
        return ",".join(tokens)
    if definition.key == "voice.log_level":
        return os.getenv("TSBOT_VOICE_LOG_LEVEL") or os.getenv("TSBOT_LOG_LEVEL") or definition.default
    raw = os.getenv(definition.env) if definition.env else None
    if raw is None and definition.backend_attr:
        raw = getattr(settings, definition.backend_attr, None)
    if raw is None or raw == "":
        return definition.default
    if definition.type == "integer":
        try:
            return int(raw)
        except (TypeError, ValueError):
            return definition.default
    if definition.type == "boolean":
        return str(raw).strip().lower() in {"1", "true", "yes", "on"}
    return str(raw)


def _serialize(definition: SettingDefinition, value: Any) -> str:
    serialized = json.dumps(value, ensure_ascii=False)
    return encrypt_text(serialized) if definition.sensitive else serialized


def _deserialize(definition: SettingDefinition, value: str) -> Any:
    raw = decrypt_text(value) if definition.sensitive else value
    return json.loads(raw)


def initialize_runtime_settings(session: Session) -> None:
    changed = False
    for definition in DEFINITIONS:
        if session.get(AppSetting, definition.key) is not None:
            continue
        value = _env_value(definition)
        if definition.sensitive and not value:
            continue
        session.add(AppSetting(key=definition.key, value=_serialize(definition, value)))
        changed = True

    # Upgrade the former built-in UI name, but never overwrite an administrator
    # who has already chosen a different custom name.
    app_name_definition = DEFINITION_BY_KEY["web.app_name"]
    app_name = session.get(AppSetting, app_name_definition.key)
    if app_name is not None and get_value(session, app_name_definition) == "Yumi TSBot":
        app_name.value = _serialize(app_name_definition, app_name_definition.default)
        changed = True

    pending = session.get(AppSetting, PENDING_EFFECTS_KEY)
    if pending is not None:
        session.delete(pending)
        changed = True
    if changed:
        session.commit()
    apply_backend_settings(session)
    write_voice_config(session)


def get_value(session: Session, definition: SettingDefinition) -> Any:
    row = session.get(AppSetting, definition.key)
    if row is None:
        return _env_value(definition)
    try:
        return _deserialize(definition, row.value)
    except Exception as exc:
        raise RuntimeError(f"无法读取配置 {definition.key}") from exc


def validate_value(definition: SettingDefinition, value: Any) -> Any:
    if definition.type == "integer":
        if isinstance(value, bool):
            raise ValueError("必须是整数")
        value = int(value)
        if definition.minimum is not None and value < definition.minimum:
            raise ValueError(f"不能小于 {definition.minimum}")
        if definition.maximum is not None and value > definition.maximum:
            raise ValueError(f"不能大于 {definition.maximum}")
    elif definition.type == "boolean":
        if not isinstance(value, bool):
            raise ValueError("必须是布尔值")
    else:
        value = str(value).strip()
        if definition.key == "web.app_name" and not value:
            raise ValueError("界面名称不能为空")
        if definition.max_length is not None and len(value) > definition.max_length:
            raise ValueError(f"不能超过 {definition.max_length} 个字符")
        if definition.type == "url" and not re.match(r"^https?://", value, re.IGNORECASE):
            raise ValueError("必须是 http:// 或 https:// 地址")
        if definition.control == "color":
            if not re.match(r"^#[0-9a-fA-F]{6}$", value):
                raise ValueError("必须是 #RRGGBB 格式的颜色")
            value = value.lower()
        if definition.options and value.upper() not in definition.options:
            raise ValueError("不支持的选项")
        if definition.options:
            value = value.upper()
    return value


def _pending_effects(session: Session) -> set[str]:
    row = session.get(AppSetting, PENDING_EFFECTS_KEY)
    if row is None:
        return set()
    try:
        values = json.loads(row.value)
    except (TypeError, ValueError, json.JSONDecodeError):
        return set()
    if not isinstance(values, list):
        return set()
    return {str(value) for value in values if str(value) in {"none", "voice", "backend"}}


def _store_pending_effects(session: Session, effects: set[str]) -> None:
    row = session.get(AppSetting, PENDING_EFFECTS_KEY)
    if not effects:
        if row is not None:
            session.delete(row)
        return
    value = json.dumps(sorted(effects), ensure_ascii=False)
    if row is None:
        session.add(AppSetting(key=PENDING_EFFECTS_KEY, value=value))
    else:
        row.value = value


def update_settings(session: Session, values: dict[str, Any], *, apply: bool = True) -> set[str]:
    effects: set[str] = set()
    errors: dict[str, str] = {}
    normalized: dict[str, Any] = {}
    for key, value in values.items():
        definition = DEFINITION_BY_KEY.get(key)
        if definition is None:
            errors[key] = "未知配置项"
            continue
        if definition.sensitive and value == "":
            continue
        if value is None:
            normalized[key] = None
            continue
        try:
            normalized[key] = validate_value(definition, value)
        except (TypeError, ValueError) as exc:
            errors[key] = str(exc)
    if errors:
        raise HTTPException(status_code=422, detail={"fields": errors})

    for key, value in normalized.items():
        definition = DEFINITION_BY_KEY[key]
        row = session.get(AppSetting, key)
        if value is None:
            if definition.sensitive:
                if row is None:
                    session.add(AppSetting(key=key, value=_serialize(definition, "")))
                elif get_value(session, definition) != "":
                    row.value = _serialize(definition, "")
                else:
                    continue
            elif row is not None:
                session.delete(row)
            else:
                continue
        elif row is None:
            session.add(AppSetting(key=key, value=_serialize(definition, value)))
        else:
            if get_value(session, definition) == value:
                continue
            row.value = _serialize(definition, value)
        effects.add(definition.restart)
    if apply:
        effects.update(_pending_effects(session))
        _store_pending_effects(session, set())
    else:
        _store_pending_effects(session, _pending_effects(session) | effects)
    session.commit()
    if not apply:
        return effects

    apply_backend_settings(session)
    if "voice" in effects:
        write_voice_config(session, force_restart=True)
    return effects


def apply_backend_settings(session: Session) -> None:
    for definition in DEFINITIONS:
        if definition.backend_attr:
            setattr(settings, definition.backend_attr, get_value(session, definition))
    settings.api_token = ""
    reconfigure_logger(str(settings.log_level or "INFO"), str(settings.log_file or ""))


def _voice_env(session: Session) -> dict[str, str]:
    result: dict[str, str] = {}
    for definition in DEFINITIONS:
        if not definition.key.startswith("voice.") or not definition.env:
            continue
        value = get_value(session, definition)
        if isinstance(value, bool):
            result[definition.env] = "1" if value else "0"
        else:
            result[definition.env] = str(value or "")
    # The voice logger historically reads TSBOT_LOG_LEVEL.
    result["TSBOT_LOG_LEVEL"] = result.pop("TSBOT_VOICE_LOG_LEVEL", "INFO")
    avatar = ASSET_BY_KEY["teamspeak-avatar"]
    result["TSBOT_TS3_AVATAR_FILE"] = voice_avatar_config_path() if asset_path(avatar).is_file() else ""
    result["TSBOT_TS3_AVATAR_DIR"] = ""
    return result


def write_voice_config(session: Session, *, force_restart: bool = False) -> str:
    path = Path(settings.voice_config_file)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent.parent / path
    path.parent.mkdir(parents=True, exist_ok=True)
    values = _voice_env(session)
    try:
        previous = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        previous = {}
    revision = str(previous.get("TSBOT_VOICE_CONFIG_REVISION") or "")
    if force_restart:
        revision = str(time.time_ns())
    if revision:
        values["TSBOT_VOICE_CONFIG_REVISION"] = revision
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(values, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.chmod(temporary, 0o600)
    temporary.replace(path)
    return revision


def voice_config_revision() -> str:
    path = Path(settings.voice_config_file)
    if not path.is_absolute():
        path = Path(__file__).resolve().parent.parent / path
    try:
        values = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return ""
    return str(values.get("TSBOT_VOICE_CONFIG_REVISION") or "")


def style_payload(session: Session) -> dict[str, Any]:
    """Appearance settings that are safe to expose to every signed-in visitor."""
    result: dict[str, Any] = {}
    for key in PUBLIC_STYLE_KEYS:
        definition = DEFINITION_BY_KEY[key]
        value = get_value(session, definition)
        if key == "style.custom_css" and not get_value(session, DEFINITION_BY_KEY["style.custom_css_enabled"]):
            value = ""
        result[key.removeprefix("style.")] = value
    return result


def settings_payload(session: Session) -> dict[str, Any]:
    fields: list[dict[str, Any]] = []
    for definition in DEFINITIONS:
        value = get_value(session, definition)
        fields.append({
            "key": definition.key,
            "group": definition.group,
            "label": definition.label,
            "type": definition.type,
            "value": None if definition.sensitive else value,
            "configured": bool(value) if definition.sensitive else True,
            "sensitive": definition.sensitive,
            "restart": definition.restart,
            "minimum": definition.minimum,
            "maximum": definition.maximum,
            "options": list(definition.options),
            "help": definition.help,
            "control": definition.control,
            "section": definition.section,
            "step": definition.step,
            "unit": definition.unit,
            "max_length": definition.max_length,
            "default": None if definition.sensitive else definition.default,
        })
    return {
        "fields": fields,
        "assets": assets_payload(),
        "apply_pending": bool(_pending_effects(session)),
        "bootstrap": {
            "backend_host": settings.host,
            "backend_port": settings.port,
            "database": os.getenv("DATABASE_URL") or os.getenv("TSBOT_DATABASE_URL") or "sqlite:///./tsbot.db",
            "cookie_key_configured": bool(settings.cookie_key and settings.cookie_key != "dev-cookie-key"),
            "voice_config_file": settings.voice_config_file,
            "initial_password_file": settings.initial_password_file,
            "web_host": os.getenv("TSBOT_WEB_HOST", "127.0.0.1"),
            "web_port": os.getenv("TSBOT_WEB_PORT", "8080"),
            "web_api_proxy_target": os.getenv("TSBOT_WEB_API_PROXY_TARGET", "自动推导"),
            "web_allowed_hosts": os.getenv("TSBOT_WEB_ALLOWED_HOSTS", "未限制"),
        },
    }
