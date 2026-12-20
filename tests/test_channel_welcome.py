import unittest
from unittest.mock import MagicMock, patch

from backend import main
from backend.runtime_config import DEFINITION_BY_KEY


class ChannelWelcomeTests(unittest.TestCase):
    def test_channel_welcome_setting_is_editable_multiline_text(self):
        definition = DEFINITION_BY_KEY["voice.channel_welcome_message"]
        self.assertEqual("teamspeak", definition.group)
        self.assertEqual("multiline", definition.type)
        self.assertEqual("", definition.default)

    def test_channel_welcome_renders_name_and_uid_placeholders(self):
        session = MagicMock()
        with patch.object(main, "new_session", return_value=session), patch.object(
            main, "get_value", return_value="欢迎 {name} ({uid}) 进入频道"
        ):
            text = main._channel_welcome_text("小明", "uid-123")
        self.assertEqual("欢迎 小明 (uid-123) 进入频道", text)
        session.close.assert_called_once_with()

    def test_channel_welcome_is_disabled_when_template_is_empty(self):
        session = MagicMock()
        with patch.object(main, "new_session", return_value=session), patch.object(main, "get_value", return_value="   "):
            self.assertEqual("", main._channel_welcome_text("小明"))
        session.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
