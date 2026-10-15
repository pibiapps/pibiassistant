"""Transcription language and the attachment notes."""

import unittest
from unittest.mock import MagicMock, patch

import frappe

from pibiassistant.pibiassistant_chat.api import aida
from pibiassistant.pibiassistant_chat.api.chat import helpers


class TestTranscriptionLanguage(unittest.TestCase):
    def test_language_argument_and_fallbacks(self):
        self.assertEqual(aida._transcription_language("en-US"), "en")
        self.assertEqual(aida._transcription_language("FR"), "fr")
        self.assertEqual(aida._transcription_language("../x"), "es")
        with patch.object(aida.frappe.local, "lang", "ca"):
            self.assertEqual(aida._transcription_language(None), "ca")

    def test_language_reaches_the_voice_api(self):
        resp = MagicMock(status_code=200)
        resp.json.return_value = {"text": "hi"}
        with patch.object(aida.requests, "post", return_value=resp) as post:
            text, error = aida.post_transcription("http://v", "k", "a.mp3", b"x", "en")
        self.assertEqual((text, error), ("hi", ""))
        self.assertEqual(post.call_args.kwargs["data"]["language"], "en")


class TestAttachmentNotes(unittest.TestCase):
    def test_unreadable_file_is_reported_to_the_model(self):
        info = frappe._dict(name="F1", file_name="a.pdf", file_url="/files/a.pdf", file_size=10)
        with patch.object(helpers.frappe, "get_all", return_value=[info]), patch(
            "pibiassistant.plugins.data_science.tools.extract_file_content.ExtractFileContent.execute",
            return_value={"success": False, "error": "unreadable"},
        ):
            out = helpers._extract_file_attachments("MSG")
        self.assertIn("could not be read", out)
        self.assertIn("/files/a.pdf", out)


if __name__ == "__main__":
    unittest.main()
