"""AIDA chat round payload, model listing gate and document conversion without the chat gate."""

from unittest.mock import MagicMock, patch

import frappe

from pibiassistant.pibiassistant_chat.api import aida, models
from pibiassistant.pibiassistant_chat.api.chat import aida_tools
from pibiassistant.tests.base_test import BaseAssistantTest


class TestAidaRound(BaseAssistantTest):
    def test_aida_body_and_headers(self):
        sent = {}

        class Http:
            def post(self, url, json=None, headers=None, timeout=None):
                sent.update(url=url, body=json, headers=headers, timeout=timeout)
                r = MagicMock()
                r.status_code = 200
                r.json.return_value = {"message": {"content": "ok"}}
                return r

        msgs = [{"role": "user", "content": "q"}]
        state = {"provider": "", "model": "m", "messages": msgs, "collected": []}
        ctx = {"api_key": "k", "api_url": "https://aida.example", "http": Http(), "specs": [{"s": 1}]}
        out = aida_tools._chat_round(ctx, state, False)
        self.assertEqual(out, {"message": {"content": "ok"}})
        self.assertEqual(sent["url"], "https://aida.example/api/v1/llm/chat")
        self.assertEqual(sent["body"], {"provider": "ollama", "model": "m", "messages": msgs, "max_tokens": 4096, "tools": [{"s": 1}]})
        self.assertEqual(sent["headers"], {"X-API-Key": "k", "Content-Type": "application/json"})
        self.assertEqual(sent["timeout"], (10, 120))
        sent.clear()
        aida_tools._chat_round(ctx, state, True)
        self.assertNotIn("tools", sent["body"])

    def test_get_available_models_needs_the_aida_key(self):
        with patch.object(models, "_aida_mode", return_value=True), patch.object(
            models, "_aida_models", return_value={"sentinel": 1}
        ):
            self.assertEqual(models.get_available_models(), {"sentinel": 1})
        with patch.object(models, "_aida_mode", return_value=False):
            self.assertIn("error", models.get_available_models())


class TestConvertWithoutChatGate(BaseAssistantTest):
    def test_convert_document_does_not_need_chat_gate(self):
        file_doc = frappe.get_doc(
            {"doctype": "File", "file_name": "zz-conv.txt", "content": b"hello", "is_private": 1}
        ).insert(ignore_permissions=True)
        self.addCleanup(lambda: frappe.delete_doc("File", file_doc.name, force=1, ignore_permissions=True))
        with patch("pibiassistant.pibiassistant_chat.api.settings.can_use_pao", return_value={"can_use": False}), patch.object(
            aida, "convert_bytes_to_markdown", return_value=("# md", "")
        ):
            out = aida.convert_document(file_url=file_doc.file_url)
        self.assertEqual(out, {"ok": True, "markdown": "# md", "filename": "zz-conv.txt"})

    def test_convert_missing_config_message(self):
        with patch.object(aida, "_get_convert_config", return_value=("", "")):
            md, err = aida.convert_bytes_to_markdown(b"x", "a.txt")
        self.assertEqual(md, "")
        self.assertIn("Document conversion is not configured", err)

    def test_guest_is_refused(self):
        with patch("frappe.session", MagicMock(user="Guest")):
            with self.assertRaises(frappe.PermissionError):
                aida._assert_chat_user()

    def test_user_without_role_is_refused(self):
        with patch("frappe.get_roles", return_value=["Guest"]), patch("frappe.session", MagicMock(user="nobody@example.com")):
            with self.assertRaises(frappe.PermissionError):
                aida._assert_chat_user()
