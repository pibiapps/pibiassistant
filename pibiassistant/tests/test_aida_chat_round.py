"""AIDA chat round payload, model listing gate and the convert configuration message."""

from unittest.mock import MagicMock, patch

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


class TestConvertConfig(BaseAssistantTest):
    def test_convert_missing_config_message(self):
        with patch.object(aida, "_get_convert_config", return_value=("", "")):
            md, err = aida.convert_bytes_to_markdown(b"x", "a.txt")
        self.assertEqual(md, "")
        self.assertIn("Document conversion is not configured", err)
