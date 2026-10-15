# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License

"""Regression: the sidebar list (get_user_sessions) must leave archived conversations out."""

import frappe

from pibiassistant.tests.base_test import BaseAssistantTest


class TestUserSessionsArchived(BaseAssistantTest):
    def setUp(self):
        super().setUp()
        # nosemgrep: frappe-setuser — test bootstrap; runs in an isolated transaction
        frappe.set_user("Administrator")
        self.active_sid = "test-boot-active"
        self.archived_sid = "test-boot-archived"
        for sid, archived in ((self.active_sid, 0), (self.archived_sid, 1)):
            frappe.db.delete("PA Chat Message", {"session_id": sid})
            frappe.get_doc(
                {
                    "doctype": "PA Chat Message",
                    "session_id": sid,
                    "role": "user",
                    "content": f"Question in {sid}",
                    "user": "Administrator",
                    "timestamp": frappe.utils.now(),
                    "is_archived": archived,
                    "idx": 1,
                }
            ).insert(ignore_permissions=True)

    def test_user_sessions_exclude_archived_conversations(self):
        """A conversation the user archived must not come back in the sidebar list."""
        from pibiassistant.pibiassistant_chat.api.chat.sessions import get_user_sessions

        ids = {s["session_id"] for s in get_user_sessions(limit=100)}

        self.assertIn(self.active_sid, ids)
        self.assertNotIn(self.archived_sid, ids)
