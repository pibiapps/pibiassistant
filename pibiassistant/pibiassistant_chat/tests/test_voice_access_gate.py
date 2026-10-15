# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License

"""Regression: voice.transcribe must use the single authoritative access gate (can_use_pao),
never a role check of its own."""

from unittest.mock import patch

import frappe

from pibiassistant.tests.base_test import BaseAssistantTest


class TestVoiceAccessGate(BaseAssistantTest):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def test_voice_gate_uses_membership_not_role(self):
        """voice.transcribe must defer to the single authoritative gate
        (can_use_pao), never to its own Frappe-role check: a user the gate
        admits passes it, a user the gate denies is stopped with PermissionError
        even when they hold System Manager."""
        from types import SimpleNamespace

        from pibiassistant.pibiassistant_chat.api.voice import transcribe

        gate_path = "pibiassistant.pibiassistant_chat.api.settings.can_use_pao"

        def _gate_verdict(verdict):
            # Past the gate the next check is the missing audio part (ValidationError);
            # a denied user stops earlier with PermissionError.
            try:
                with (
                    patch(gate_path, return_value=verdict),
                    patch.object(frappe.local, "request", SimpleNamespace(files={}), create=True),
                ):
                    transcribe.__wrapped__()
            except frappe.PermissionError:
                return False
            except frappe.ValidationError:
                return True
            raise AssertionError("transcribe returned without an audio file")

        admin = self._make_non_admin_user("voice.admin@example.com")
        admin_doc = frappe.get_doc("User", admin)
        admin_doc.append("roles", {"role": "System Manager"})
        admin_doc.save(ignore_permissions=True)

        try:
            frappe.set_user(self._make_non_admin_user("voice.member@example.com"))
            self.assertTrue(_gate_verdict({"can_use": True}), "an admitted member must be allowed voice")
            self.assertFalse(_gate_verdict({"can_use": False}), "a denied user must be denied voice")

            frappe.set_user(admin)
            self.assertFalse(
                _gate_verdict({"can_use": False}),
                "a System Manager the gate denies must be denied voice",
            )
        finally:
            frappe.set_user("Administrator")
