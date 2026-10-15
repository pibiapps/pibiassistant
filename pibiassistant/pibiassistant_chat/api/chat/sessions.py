# pibiAssistant - Chat Sessions API
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License

"""Session endpoints — list, history, archive."""

import frappe
from frappe import _

from pibiassistant.pibiassistant_chat.doctype.pa_chat_session_state.pa_chat_session_state import (
    PAChatSessionState,
)

from .._helpers import _safe_error, _validate_session_id


def _int_param(value, default: int, low: int, high: int | None = None) -> int:
    """Parse a numeric request parameter; non-numeric is a client error, out-of-range is clamped."""
    if value in (None, ""):
        return default
    try:
        number = int(value)
    except (TypeError, ValueError):
        frappe.throw(_("Invalid pagination parameter"), frappe.ValidationError)
    number = max(low, number)
    return min(number, high) if high is not None else number


@frappe.whitelist(methods=["GET"])
def get_session_history(session_id: str, limit: int = 30, offset: int = 0) -> dict:
    """
    Get messages for a session with pagination.

    Reads from the local PA Chat Message rows, which are authoritative under
    the stateless default (and a stateful app still mirrors every turn locally).
    Returns most recent messages (ordered chronologically), with has_more flag
    for pagination.

    Args:
            session_id: Conversation session ID
            limit: Max messages to return (default 30, max 100)
            offset: Number of messages to skip from the end (for loading older messages)

    Returns:
            dict: { "messages": [...], "has_more": bool }
    """
    from pibiassistant.pibiassistant_chat.doctype.pa_chat_message.pa_chat_message import (
        PAChatMessage,
    )

    _validate_session_id(session_id)
    limit = _int_param(limit, 30, 1, 100)
    offset = _int_param(offset, 0, 0)

    # Ownership check — prevent cross-user session read (IDOR).
    # A user may only read a session that contains at least one of their own messages.
    user = frappe.session.user
    has_local = frappe.db.exists("PA Chat Message", {"session_id": session_id})
    if has_local and not frappe.db.exists("PA Chat Message", {"session_id": session_id, "user": user}):
        frappe.throw(_("Session not found"), frappe.PermissionError)

    # Local read is authoritative — includes tool_calls and attachments.
    # Pass user to scope the query even for edge cases (e.g. shared assistant rows).
    local_messages = PAChatMessage.get_session_messages(session_id, limit=limit, offset=offset, user=user)
    if local_messages is not None:
        return local_messages

    return {"messages": [], "has_more": False}


@frappe.whitelist(methods=["GET"])
def get_user_sessions(limit: int = 20) -> list:
    """
    Get user's recent chat sessions for history sidebar.

    Returns sessions grouped with preview (first message) and timestamps.

    Args:
            limit: Maximum number of sessions to return (default 20)

    Returns:
            list: Sessions with session_id, preview, started, last_activity
    """
    limit = _int_param(limit, 20, 1, 100)
    try:
        return _sessions_with_previews(frappe.session.user, limit)
    except Exception as e:
        frappe.log_error(title="AIDA Sessions Error", message=f"Error getting user sessions: {e!s}")
        return []


def _sessions_with_previews(user: str, limit: int) -> list:
    from frappe.query_builder.functions import Substring
    from pypika.functions import Count, Max, Min

    FM = frappe.qb.DocType("PA Chat Message")
    sessions = (
        frappe.qb.from_(FM)
        .select(
            FM.session_id,
            Min(FM.creation).as_("started"),
            Max(FM.creation).as_("last_activity"),
            Count(FM.name).as_("message_count"),
        )
        .where(FM.user == user)
        .where(FM.is_archived == 0)
        .groupby(FM.session_id)
        .orderby("last_activity", order=frappe.qb.desc)
        .limit(limit)
        .run(as_dict=True)
    )
    if not sessions:
        return []

    # First user message per session; only its first 101 chars leave the DB.
    first = (
        frappe.qb.from_(FM)
        .select(FM.session_id, Min(FM.creation).as_("first_creation"))
        .where(FM.user == user)
        .where(FM.role == "user")
        .where(FM.session_id.isin([s["session_id"] for s in sessions]))
        .groupby(FM.session_id)
        .as_("f")
    )
    rows = (
        frappe.qb.from_(FM)
        .join(first)
        .on((FM.session_id == first.session_id) & (FM.creation == first.first_creation))
        .select(FM.session_id, Substring(FM.content, 1, 101).as_("content"))
        .where(FM.user == user)
        .where(FM.role == "user")
        .run(as_dict=True)
    )
    preview_map: dict[str, str] = {}
    for row in rows:
        if row.session_id not in preview_map:
            content = row.content or ""
            preview_map[row.session_id] = content[:100] + ("..." if len(content) > 100 else "")
    for session in sessions:
        session["preview"] = preview_map.get(session["session_id"], _("New conversation"))
    return sessions


@frappe.whitelist(methods=["POST"])
def archive_session(session_id: str) -> dict:
    """
    Archive a conversation of the current user.

    The PA Chat Messages are kept (marked is_archived=1) and the session's
    PA Chat Session State row (its AIDA conversation id) is dropped.

    Args:
            session_id: The session ID to archive

    Returns:
            dict: Success status
    """
    _validate_session_id(session_id)
    try:
        user = frappe.session.user

        # Verify the session belongs to the current user
        count = frappe.db.count("PA Chat Message", {"session_id": session_id, "user": user})
        if not count:
            return {"success": False, "error": _("Session not found or access denied")}

        # Archive locally — mark all messages, preserve data
        frappe.db.set_value(
            "PA Chat Message",
            {"session_id": session_id, "user": user},
            "is_archived",
            1,
            update_modified=False,
        )

        # The conversation id must not outlive the conversation it belongs to.
        PAChatSessionState.delete_for_sessions(session_id)

        return {"success": True, "archived_count": count}

    except Exception as e:
        frappe.log_error(title="AIDA Session Archive Error", message=f"Error archiving session: {e!s}")
        return {"success": False, "error": _safe_error(e, "AIDA Session Archive Error")}
