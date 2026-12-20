import unittest
from unittest.mock import MagicMock, patch

from backend import main
from backend.message_templates import MESSAGE_TEMPLATES
from backend.runtime_config import DEFINITION_BY_KEY


class MessageTemplateTests(unittest.TestCase):
    def test_all_templates_are_registered_as_settings(self):
        for name, _label, _default, _help in MESSAGE_TEMPLATES:
            self.assertIn(f"messages.{name}", DEFINITION_BY_KEY)

    def test_message_template_renders_placeholders(self):
        session = MagicMock()
        with patch.object(main, "new_session", return_value=session), patch.object(
            main, "get_value", return_value="hi {name}"
        ):
            self.assertEqual("hi Bob", main._message_template("queued", name="Bob"))
        session.close.assert_called_once_with()

    def test_message_template_falls_back_to_default_when_settings_unavailable(self):
        with patch.object(main, "new_session", side_effect=RuntimeError("db unavailable")):
            self.assertEqual("unknown command, try !help", main._message_template("unknown_command"))


if __name__ == "__main__":
    unittest.main()
