"""One AIDA-mode check, tolerant of a never-saved key, shared by every caller."""

import unittest
from unittest.mock import patch

from pibiassistant.pibiassistant_chat.api import _helpers
from pibiassistant.pibiassistant_chat.api.chat import aida_stream
from pibiassistant.pibiassistant_chat.api.settings import access

PW = "frappe.utils.password.get_decrypted_password"


class TestAidaModeHelper(unittest.TestCase):
    def test_aliases_point_to_one_function(self):
        self.assertIs(_helpers._aida_mode, _helpers.is_aida_mode)
        self.assertIs(aida_stream.is_aida_mode, _helpers.is_aida_mode)

    def test_key_set_and_unset(self):
        with patch(PW, return_value="secret"):
            self.assertTrue(_helpers.is_aida_mode())
        with patch(PW, return_value=None):
            self.assertFalse(_helpers.is_aida_mode())
        with patch(PW, side_effect=Exception("never saved")):
            self.assertFalse(_helpers.is_aida_mode())

    def test_callers_do_not_raise_without_a_key(self):
        with patch(PW, side_effect=Exception("never saved")), patch.object(access, "is_chat_enabled", return_value=True):
            self.assertIn("can_use", access.can_use_pao())

    def test_callers_follow_the_key(self):
        with patch.object(access, "is_chat_enabled", return_value=True):
            with patch(PW, return_value="secret"):
                self.assertNotEqual(access.can_use_pao()["status"], "not_registered")
            with patch(PW, return_value=None):
                self.assertEqual(access.can_use_pao()["status"], "not_registered")


if __name__ == "__main__":
    unittest.main()
