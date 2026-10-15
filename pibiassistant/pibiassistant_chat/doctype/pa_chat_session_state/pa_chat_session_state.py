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

"""PA Chat Session State — one row per chat session.

AIDA keeps the session's AIDA conversation id here (see
``api/chat/aida_stream.set_conversation_id``). The row is deleted together with
its messages by ``archive_session`` and the retention scheduler, so it never
outlives the conversation it belongs to.
"""

import frappe
from frappe.model.document import Document


class PAChatSessionState(Document):
    """One state row per session."""

    @staticmethod
    def delete_for_sessions(session_ids):
        """Delete state rows for one or many ``session_id`` values.

        Used by archive and the retention cleanup so the row never outlives
        its messages (delete-with-messages, no separate TTL).
        """
        if not session_ids:
            return
        if isinstance(session_ids, str):
            session_ids = [session_ids]
        frappe.db.delete("PA Chat Session State", {"session_id": ["in", session_ids]})


def get_permission_query_conditions(user: str | None = None) -> str:
    """Row-level scope: a user only sees their own session-state blobs in any
    list/report/desk query. System Manager is intentionally NOT exempted here —
    the blob is zero-retention conversation state and must not be browsable
    cross-user even by an admin via the desk UI."""
    user = user or frappe.session.user
    if user == "Administrator":
        return ""
    return f"`tabPA Chat Session State`.`user` = {frappe.db.escape(user)}"


def has_permission(doc, user: str | None = None, permission_type: str | None = None) -> bool:
    """Document-level scope: only the owning user (or Administrator) may access a
    given session-state blob through permission-checked paths."""
    user = user or frappe.session.user
    if user == "Administrator":
        return True
    return getattr(doc, "user", None) == user
