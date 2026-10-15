# pibiAssistant - Send / Resume Message API
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License

"""Whitelisted endpoints that initiate or resume an AIDA chat stream.

Both endpoints save state synchronously, then submit the SSE relay to
the bounded background pool defined in this module. The relay itself
lives in ``relay.py``.
"""

import json
from concurrent.futures import ThreadPoolExecutor

import frappe
from frappe import _

from .._rate_limits import (
    rate_limit,
    session_user_or_ip,
)
from .._helpers import _validate_session_id
from ..chat.helpers import (
    _attach_files_to_message,
    _is_processing_restricted,
)
from ..chat.aida_stream import acquire_turn_waiting, release_turn
from ..chat.cancel import clear as clear_cancel
from ..chat.relay import (
    _relay_ar_interrupt_resume,
    _relay_ar_stream,
)

# Bounded thread pool for relaying AIDA streams to Socket.IO. Replaces
# unbounded ``threading.Thread`` spawning (AIDA-H14). Workers are daemon
# so they don't block process shutdown. Overflow currently queues inside
# the executor — bounded-queue rejection is a documented follow-up.
# 4 per gunicorn worker: each relay thread opens its own database connection, and
# 20 x 25 workers could exhaust MariaDB's max_connections (151 on this server).
_MAX_MESSAGE_CHARS = 32000
_relay_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="pao-relay")


def _parse_json_param(value, default):
    """Parse a JSON request parameter; malformed input is a client error, not a server fault."""
    if not isinstance(value, str):
        return value
    if not value:
        return default
    try:
        return json.loads(value)
    except ValueError:
        frappe.throw(_("Invalid request parameters"), frappe.ValidationError)


_INTERRUPT_ANSWERS = frozenset({"approve", "rejected", "trust", "session"})


def _validate_interrupt_response(value) -> None:
    """A resume answers each pending card: a non-empty list of {interruptId, response} objects."""
    valid = (
        isinstance(value, list)
        and value
        and all(
            isinstance(item, dict)
            and isinstance(item.get("interruptId"), str)
            and item["interruptId"]
            and item.get("response") in _INTERRUPT_ANSWERS
            for item in value
        )
    )
    if not valid:
        frappe.throw(_("Invalid request parameters"), frappe.ValidationError)


def _assert_session_owner(session_id: str) -> None:
    """Refuse to drive a conversation the caller does not own.

    Mirrors the check in ``cancel_stream``. A session with no persisted
    messages has no owner to compare against (zero retention, or M15
    processing restriction), so it passes.
    """
    owner = frappe.db.get_value(
        "PA Chat Message",
        {"session_id": session_id},
        "user",
        order_by="creation desc",
    )
    if owner and owner != frappe.session.user and "System Manager" not in frappe.get_roles():
        frappe.throw(_("You can only continue your own conversation"), frappe.PermissionError)


@frappe.whitelist(methods=["POST"])
@rate_limit(session_user_or_ip, limit=30, seconds=60)
def send_message(
    session_id: str,
    message: str,
    context: str | None = None,
    include_context: bool = True,
    file_urls: str | None = None,
    model_id: str | None = None,
    attachments: str | None = None,
    system_prompt_addendum: str | None = None,
) -> dict:
    """
    Send a message to AIDA and stream AI response via Socket.IO.

    This endpoint saves the user message, then spawns a background thread
    that relays the AIDA stream to the frontend via Socket.IO.

    Args:
            session_id (str): Conversation session ID
            message (str): User's message
            context (str): JSON string of page context (deprecated - LLM uses browser tools instead)
            include_context (bool): Whether to include page context in prompt (deprecated)
            file_urls (str): JSON array of file URLs to attach
            model_id (str): Optional model ID to use for this request (per-request model selection)
            attachments (str): JSON array of attachments for Vision API
                    Each: {type: "image", format: "png|jpeg|...", data: "<base64>", name: "...", file_url: "..."}
            system_prompt_addendum (str): Optional per-request addition to the system prompt (e.g., onboarding mode)

    Returns:
            dict: Acknowledgment that processing has started
    """
    turn_held = False
    try:
        if not isinstance(message, str):
            frappe.throw(_("Invalid request parameters"), frappe.ValidationError)
        message = message.strip()
        if len(message) > _MAX_MESSAGE_CHARS:
            frappe.throw(
                _("The message is too long (maximum {0} characters).").format(_MAX_MESSAGE_CHARS),
                frappe.ValidationError,
            )

        _validate_session_id(session_id)

        # Parse context if provided as string (for backwards compatibility)
        context = _parse_json_param(context, {})
        if context and not isinstance(context, dict):
            frappe.throw(_("Invalid request parameters"), frappe.ValidationError)

        # Parse file_urls if provided as string
        file_urls = _parse_json_param(file_urls, [])
        if not file_urls:
            file_urls = []
        elif not isinstance(file_urls, list) or not all(isinstance(u, str) for u in file_urls):
            frappe.throw(_("Invalid request parameters"), frappe.ValidationError)
        else:
            file_urls = list(dict.fromkeys(file_urls))  # Deduplicate preserving order

        # Parse attachments if provided as string (for Vision API)
        attachments = _parse_json_param(attachments, [])
        if not attachments:
            attachments = []
        if not isinstance(attachments, list) or not all(isinstance(a, dict) for a in attachments):
            frappe.throw(_("Invalid request parameters"), frappe.ValidationError)

        if not message:
            if not file_urls and not attachments:
                frappe.throw(_("Write a message before sending."), frappe.ValidationError)
            message = _("Please review the attached files.")

        _assert_session_owner(session_id)

        # Check if user can use AIDA
        from ..settings import can_use_pao

        access_check = can_use_pao()
        if not access_check.get("can_use"):
            frappe.throw(access_check.get("reason", _("Cannot use AIDA")))
        from pibiassistant.pibiassistant_chat.api.privacy import has_acknowledged_privacy

        if not has_acknowledged_privacy():
            frappe.throw(_("Read and accept the AIDA privacy notice before sending messages."))

        if not acquire_turn_waiting(session_id):
            frappe.throw(
                _("AIDA is still answering the previous message. Wait for it to finish."),
                frappe.ValidationError,
            )
        turn_held = True

        # AIDA-M15: respect GDPR Article 18 processing restriction. When set,
        # skip message persistence entirely — the chat still runs, but no
        # content survives in PA Chat Message.
        restricted = _is_processing_restricted(frappe.session.user)

        # Save user message to database
        from pibiassistant.pibiassistant_chat.doctype.pa_chat_message.pa_chat_message import (
            PAChatMessage,
        )

        user_msg = None
        if not restricted:
            user_msg = PAChatMessage.create_message(
                session_id=session_id,
                role="user",
                content=message,
                context=context if include_context and context else None,
            )
            frappe.db.commit()  # nosemgrep: frappe-manual-commit — background thread / streaming context (not a request handler), explicit commit required to flush progress to DB.

        # Attach files to the message — only meaningful when we persisted one.
        if file_urls and user_msg is not None:
            _attach_files_to_message(file_urls, user_msg.name)

        # File attachments depend on a persisted user message row (none under the M15
        # restriction). The (slow) conversion runs in the relay thread after stream_start, so
        # this request returns at once instead of pinning a web worker for the whole conversion.
        extract_in_relay = user_msg is not None and bool(file_urls)

        if file_urls:
            scope = (
                {"attached_to_doctype": "PA Chat Message", "attached_to_name": user_msg.name}
                if user_msg is not None
                else {"pa_pending_chat_attachment": 1}
            )
            stored = frappe.get_all(
                "File",
                filters={"file_url": ["in", file_urls], "owner": frappe.session.user, **scope},
                fields=["file_name", "file_url"],
                limit_page_length=20,
            )
            if stored:
                from pibiassistant.utils.attachments import clean_filename

                lines = "\n".join(f"- {clean_filename(f.file_name)}: {f.file_url}" for f in stored)
                system_prompt_addendum = (
                    (system_prompt_addendum or "")
                    + "\n\nFiles the user attached to this message (stored in Frappe). If you create a document from "
                    "one of them, attach the source file to it afterwards with attach_file, using exactly this file_url:\n"
                    + lines
                )

        # Process in background via bounded pool (AIDA-H14).
        # user_msg_name may be None under M15 restriction — relay tolerates.
        # Cleared here, not in the relay thread, so a Stop pressed while the
        # relay is still queued is not wiped.
        clear_cancel(session_id)
        _relay_pool.submit(
            _relay_ar_stream,
            session_id,
            message,
            context,
            user_msg.name if user_msg is not None else None,
            frappe.session.user,
            frappe.local.site,
            model_id=model_id,
            system_prompt_addendum=system_prompt_addendum,
            restricted=restricted,
            extract_files=extract_in_relay,
        )

        return {
            "status": "processing",
            "session_id": session_id,
            "message": _("Message is being processed. Response will be streamed via Socket.IO."),
        }

    # frappe.PermissionError does not subclass ValidationError, so the blanket
    # handler below would mask the ownership refusal as a generic error.
    except frappe.PermissionError:
        # the turn lock would otherwise stay taken for _TURN_LOCK_TTL (10 min)
        if turn_held:
            release_turn(session_id)
        raise
    except frappe.ValidationError:
        if turn_held:
            release_turn(session_id)
        raise
    except Exception as e:
        if turn_held:
            release_turn(session_id)
        frappe.log_error(title="AIDA Agent Error", message=f"Error in send_message: {e!s}")
        frappe.throw(_("AIDA could not process the message. Please try again."))


@frappe.whitelist(methods=["POST"])
@rate_limit(session_user_or_ip, limit=30, seconds=60)
def resume_interrupt(
    session_id: str,
    interrupt_response: str,
    model_id: str | None = None,
) -> dict:
    """
    Resume a HITL-interrupted agent stream with the user's approval/rejection.

    Called after the frontend receives an ``approval_required`` event
    and the user clicks Approve / Reject / Trust.

    Args:
            session_id: Conversation session ID (same session that was interrupted)
            interrupt_response: JSON array of responses.
                    Each: {"interruptId": str, "response": "approve"|"rejected"|"trust"|"session"}
            model_id: Model the interrupted turn was sent with, carried so the
                    resume finishes on it. Sent only for an explicit user choice —
                    in auto mode it is omitted, never the literal "auto".

    Returns:
            dict: Acknowledgment that resume processing has started
    """
    turn_held = False
    try:
        _validate_session_id(session_id)
        interrupt_response = _parse_json_param(interrupt_response, [])

        if not interrupt_response:
            frappe.throw(_("interrupt_response is required"))
        _validate_interrupt_response(interrupt_response)

        _assert_session_owner(session_id)

        # Check access
        from ..settings import can_use_pao

        access_check = can_use_pao()
        if not access_check.get("can_use"):
            frappe.throw(access_check.get("reason", _("Cannot use AIDA")))
        from pibiassistant.pibiassistant_chat.api.privacy import has_acknowledged_privacy

        if not has_acknowledged_privacy():
            frappe.throw(_("Read and accept the AIDA privacy notice before sending messages."))

        # The AIDA relay releases the turn lock when it ends, so the resume has to hold it.
        if not acquire_turn_waiting(session_id):
            frappe.throw(
                _("AIDA is still answering the previous message. Wait for it to finish."),
                frappe.ValidationError,
            )
        turn_held = True

        restricted = _is_processing_restricted(frappe.session.user)

        # Resume in background via bounded pool (AIDA-H14) — same relay
        # pattern as send_message.
        _relay_pool.submit(
            _relay_ar_interrupt_resume,
            session_id,
            interrupt_response,
            frappe.session.user,
            frappe.local.site,
            restricted=restricted,
            # The turn the user approved was sent with this model; the resume is the
            # same turn continuing, so it has to carry it too.
            model_id=model_id,
        )

        return {
            "status": "processing",
            "session_id": session_id,
            "message": _("Resuming agent with approval response."),
        }

    # frappe.PermissionError does not subclass ValidationError, so the blanket
    # handler below would mask the ownership refusal as a generic error.
    except frappe.PermissionError:
        # the turn lock would otherwise stay taken for _TURN_LOCK_TTL (10 min)
        if turn_held:
            release_turn(session_id)
        raise
    except frappe.ValidationError:
        if turn_held:
            release_turn(session_id)
        raise
    except Exception as e:
        if turn_held:
            release_turn(session_id)
        frappe.log_error(title="AIDA Agent Error", message=f"Error in resume_interrupt: {e!s}")
        frappe.throw(_("Error resuming the interrupted response. Please try again."))
