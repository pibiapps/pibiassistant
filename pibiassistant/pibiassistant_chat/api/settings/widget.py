# pibiAssistant - Widget, Status & Preferences API
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License

"""Widget customization and the AIDA status figures."""

from __future__ import annotations

import frappe

from pibiassistant.pibiassistant_chat.gate import is_chat_enabled

from .._helpers import (
    _aida_mode,
    _require_system_manager,
    _safe_error,
)


def get_aida_status() -> dict:
    """AIDA usage figures for the get_aida_status tool (System Manager only).

    AIDA-M13: tenant-wide aggregates (``total_conversations``, ``total_users``)
    are admin-only signal, so they are gated to System Manager.
    """
    _require_system_manager()
    try:
        from frappe.query_builder.functions import Count
        from frappe.utils import get_first_day, now

        message = frappe.qb.DocType("PA Chat Message")
        total_conversations = (
            frappe.qb.from_(message).select(Count(message.session_id).distinct()).run()[0][0] or 0
        )
        monthly_conversations = (
            frappe.qb.from_(message)
            .select(Count(message.session_id).distinct())
            .where(message.creation >= get_first_day(now()))
            .run()[0][0]
            or 0
        )

        total_users = frappe.db.count("PA Chat User Preferences")

        chat_enabled = is_chat_enabled()
        aida = _aida_mode()
        return {
            "status": "active" if chat_enabled and aida else "disabled",
            "enabled": chat_enabled,
            "configured": aida,
            "stats": {
                "total_conversations": total_conversations,
                "monthly_conversations": monthly_conversations,
                "total_users": total_users,
            },
        }

    except Exception as e:
        frappe.log_error(title="AIDA Status Error", message=f"Error getting copilot status: {e!s}")
        return {"status": "error", "error": _safe_error(e, "AIDA Status Error")}


@frappe.whitelist(methods=["GET"])
def get_widget_settings() -> dict:
    """Get widget customization settings."""
    try:
        settings = frappe.get_single("PA Chat Settings")

        return {
            "button": {
                "size": 72,
                "icon": "aida",
                "enable_pulse": True,
                "shadow": "0 4px 20px rgba(0,0,0,0.15)",
            },
            "window": {"width": 400, "height": 650, "border_radius": 12, "font_size": "14px"},
            "messages": {},
            "privacy": {
                "enable_dom_extraction": bool(getattr(settings, "enable_dom_extraction", True)),
                "enable_browser_diagnostics": bool(getattr(settings, "enable_browser_diagnostics", True)),
            },
            "custom_css": "",
        }

    except Exception as e:
        frappe.log_error(title="AIDA Widget Error", message=f"Error getting widget settings: {e!s}")
        return {
            "button": {"size": 72, "icon": "aida"},
            "window": {"width": 400, "height": 650},
            "messages": {},
            "custom_css": "",
        }
