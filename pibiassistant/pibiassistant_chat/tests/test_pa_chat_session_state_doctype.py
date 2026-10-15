# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""Tests for PA Chat Session State — the per-session row holding the AIDA conversation id.

Uses plain ``unittest.TestCase`` (not ``FrappeTestCase``) to match the rest of
the PA suite: this is an ERPNext site and ``FrappeTestCase.setUpClass`` can
crash on fiscal-year fixtures. Each test cleans up its own rows in tearDown.

Lives here rather than beside the DocType for the same reason. Frappe's test
runner calls ``make_test_records`` for any ``test_*.py`` found inside a
``doctype/`` folder, which walks that DocType's Link fields — reaching Company
and ERPNext's default-warehouse bootstrap, which fails on a bare CI site. The
base class is irrelevant to that; the file's location is what triggers it.
"""

import unittest

import frappe
from frappe.utils import add_days, now_datetime

from pibiassistant.pibiassistant_chat.doctype.pa_chat_session_state.pa_chat_session_state import (
    PAChatSessionState,
    get_permission_query_conditions,
    has_permission,
)

TEST_USER = "Administrator"


def _seed_state(sid, user=TEST_USER):
    """Create the session's state row the way the AIDA relay does."""
    from pibiassistant.pibiassistant_chat.api.chat.aida_stream import set_conversation_id

    set_conversation_id(sid, user, "conv-test")


class TestPAChatSessionState(unittest.TestCase):
    def setUp(self):
        self._session_ids = set()

    def tearDown(self):
        # Drop any state rows + chat messages this test created.
        for sid in self._session_ids:
            frappe.db.delete("PA Chat Session State", {"session_id": sid})
            frappe.db.delete("PA Chat Message", {"session_id": sid})
        frappe.db.commit()  # nosemgrep: frappe-manual-commit — test seeds rows then asserts across the real archive / retention commit boundary

    def _sid(self, suffix):
        sid = f"test-zr-{suffix}-{frappe.generate_hash(length=8)}"
        self._session_ids.add(sid)
        return sid

    # --- delete_for_sessions: archive paths ---

    def test_archive_session_deletes_state_row(self):
        from pibiassistant.pibiassistant_chat.api.chat.sessions import archive_session
        from pibiassistant.pibiassistant_chat.doctype.pa_chat_message.pa_chat_message import (
            PAChatMessage,
        )

        sid = self._sid("archive-one")
        frappe.set_user(TEST_USER)
        PAChatMessage.create_message(session_id=sid, role="user", content="hello")
        _seed_state(sid)
        frappe.db.commit()  # nosemgrep: frappe-manual-commit — test seeds rows then asserts across the real archive / retention commit boundary

        self.assertTrue(frappe.db.exists("PA Chat Session State", {"session_id": sid}))
        archive_session(sid)
        self.assertFalse(frappe.db.exists("PA Chat Session State", {"session_id": sid}))

    def test_delete_for_sessions_accepts_string_and_list(self):
        sid_a = self._sid("del-a")
        sid_b = self._sid("del-b")
        _seed_state(sid_a)
        _seed_state(sid_b)

        PAChatSessionState.delete_for_sessions(sid_a)  # string
        self.assertFalse(frappe.db.exists("PA Chat Session State", {"session_id": sid_a}))
        self.assertTrue(frappe.db.exists("PA Chat Session State", {"session_id": sid_b}))

        PAChatSessionState.delete_for_sessions([sid_b])  # list
        self.assertFalse(frappe.db.exists("PA Chat Session State", {"session_id": sid_b}))

    # --- delete-with-messages via retention (the headline privacy guarantee) ---

    def test_cleanup_old_messages_deletes_state_row_for_purged_session(self):
        from pibiassistant.pibiassistant_chat.doctype.pa_chat_message.pa_chat_message import (
            PAChatMessage,
        )
        from pibiassistant.pibiassistant_chat.scheduler.retention import cleanup_old_messages

        sid = self._sid("retention")
        frappe.set_user(TEST_USER)

        # Seed an archived message well past any sane retention window, plus its
        # session state row.
        msg = PAChatMessage.create_message(session_id=sid, role="user", content="old message")
        old = add_days(now_datetime(), -400)
        frappe.db.set_value(
            "PA Chat Message",
            msg.name,
            {"is_archived": 1, "creation": old},
            update_modified=False,
        )
        _seed_state(sid)
        frappe.db.commit()  # nosemgrep: frappe-manual-commit — test seeds rows then asserts across the real archive / retention commit boundary

        self.assertTrue(frappe.db.exists("PA Chat Session State", {"session_id": sid}))

        # Ensure the gate + retention settings let the scheduler run.
        self._enable_retention()
        try:
            result = cleanup_old_messages()
        finally:
            self._restore_retention()

        self.assertEqual(result.get("status"), "success")
        # Message purged AND its state row deleted — no orphan.
        self.assertFalse(frappe.db.exists("PA Chat Message", msg.name))
        self.assertFalse(
            frappe.db.exists("PA Chat Session State", {"session_id": sid}),
            "retention must delete the session state with its messages",
        )

    # --- owner-scoping permission hooks (IDOR fix) ---

    def test_query_conditions_scope_normal_user_to_own_rows(self):
        cond = get_permission_query_conditions("alice@example.com")
        self.assertIn("`tabPA Chat Session State`.`user`", cond)
        self.assertIn(frappe.db.escape("alice@example.com"), cond)

    def test_query_conditions_empty_for_administrator(self):
        self.assertEqual(get_permission_query_conditions("Administrator"), "")

    def test_has_permission_true_for_owner(self):
        doc = frappe._dict(user="alice@example.com")
        self.assertTrue(has_permission(doc, user="alice@example.com"))

    def test_has_permission_false_for_non_owner(self):
        doc = frappe._dict(user="alice@example.com")
        self.assertFalse(has_permission(doc, user="bob@example.com"))

    def test_has_permission_true_for_administrator_regardless_of_owner(self):
        doc = frappe._dict(user="alice@example.com")
        self.assertTrue(has_permission(doc, user="Administrator"))

    # --- retention gate helpers ---

    def _enable_retention(self):
        self._prev_chat_enabled = frappe.db.get_single_value("PA Core Settings", "enable_pa_chat")
        frappe.db.set_single_value("PA Core Settings", "enable_pa_chat", 1)

        settings = frappe.get_doc("PA Chat Settings")
        self._prev_retention = {
            "enable_retention_cleanup": settings.get("enable_retention_cleanup"),
            "message_retention_days": settings.get("message_retention_days"),
        }
        settings.enable_retention_cleanup = 1
        settings.message_retention_days = 30
        settings.save(ignore_permissions=True)
        frappe.db.commit()  # nosemgrep: frappe-manual-commit — test seeds rows then asserts across the real archive / retention commit boundary
        frappe.clear_cache(doctype="PA Chat Settings")
        from pibiassistant.pibiassistant_chat.gate import clear_chat_gate_cache

        clear_chat_gate_cache()

    def _restore_retention(self):
        frappe.db.set_single_value("PA Core Settings", "enable_pa_chat", self._prev_chat_enabled)
        settings = frappe.get_doc("PA Chat Settings")
        for k, v in self._prev_retention.items():
            settings.set(k, v)
        settings.save(ignore_permissions=True)
        frappe.db.commit()  # nosemgrep: frappe-manual-commit — test seeds rows then asserts across the real archive / retention commit boundary
        frappe.clear_cache(doctype="PA Chat Settings")
        from pibiassistant.pibiassistant_chat.gate import clear_chat_gate_cache

        clear_chat_gate_cache()


if __name__ == "__main__":
    unittest.main()
