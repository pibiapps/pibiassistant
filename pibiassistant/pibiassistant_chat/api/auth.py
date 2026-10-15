# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License

"""Identity helpers and the widget auth-status check.

The PA Cloud account/MCP-server endpoints (connect/reconnect/disconnect and the user
MCP server list) were retired and answer HTTP 410.
"""

import frappe
from frappe import _

from pibiassistant.pibiassistant_chat.api._helpers import _aida_mode
from pibiassistant.utils.retired import retired


_FRAPPE_PLACEHOLDER_EMAILS = frozenset({"admin@example.com", "guest@example.com"})


def _is_placeholder_email(email) -> bool:
    """True for the addresses Frappe stamps on every site at install.

    `frappe/utils/install.py` gives User "Administrator" the email
    `admin@example.com` and "Guest" `guest@example.com`, and `bench new-site`
    has no option to set a real one. They are shared by every Frappe install
    in existence and, being under an RFC 2606 reserved domain, can never
    receive mail — so they identify nobody. Frappe treats the same pair as
    non-addresses in `core/doctype/role/role.py`.
    """
    return str(email or "").strip().lower() in _FRAPPE_PLACEHOLDER_EMAILS


def _ar_user_id(user=None):
    """Resolve a Frappe user to the email AR keys its AR Tenant User by.

    AR identifies tenant users by email. For ordinary staff the Frappe username
    already IS their email, so this is a pass-through. The account that differs
    is Administrator (username "Administrator"), which must resolve to its
    User.email so the site owner is recognized as the tenant owner on AR rather
    than orphaned under a non-email username. Falls back to the raw username
    only if the User carries no email (should not happen for a real login).

    This deliberately still returns Frappe's `admin@example.com` placeholder
    when that is what the User carries. Resolution has to stay total: every AR
    read path goes through here (membership, boot, privacy, streaming), and
    tenants already registered under the placeholder would lose their seat
    match — and their chat — the moment it resolved to anything else. The
    placeholder is rejected where it would become *durable*, at seat creation
    in `_register_user_with_ar`, not here.

    Note this is the AR-facing identity ONLY. Local OAuth Bearer Tokens still
    key on the Frappe username (the User docname) — see _register_user_with_ar.
    """
    user = user or frappe.session.user
    if "@" in str(user):
        return user
    email = frappe.db.get_value("User", user, "email")
    return email or user


# ============================================================================
# Auto-Recovery Helpers
# ============================================================================
# These functions transparently re-register users and refresh tokens when AR
# doesn't recognize a previously working user (e.g., after data cleanup).


# OAuth callback must accept guest requests by definition; returns a static
# 200 with no state side effects, so it cannot leak anything.
@frappe.whitelist(allow_guest=True, methods=["GET"])  # nosemgrep: guest-whitelisted-method
def oauth_callback() -> dict:
    """
    Placeholder OAuth callback endpoint.
    Not actually used for client_credentials flow, but required by OAuth Client doctype.
    """
    return {"status": "ok"}


# ============================================================================
# Mobile App OAuth Support - Dynamic Client Registration (RFC 7591)
# ============================================================================

def _is_tenant_owner(ar_user_id) -> bool:
    """Always False: tenant ownership lived in PA Cloud, which no longer exists."""
    return False


@frappe.whitelist(methods=["GET"])
def get_user_auth_status() -> dict:
    """Check if the current user is ready to use AIDA (widget onboarding calls this).

    AIDA runs natively, so a configured site is always ready and an unconfigured one
    has nothing to connect to.
    """
    if _aida_mode():
        return {
            "success": True,
            "ready": True,
            "site_registered": True,
            "user_registered": True,
            "has_mcp_servers": False,
            "active_server_count": 0,
            "servers_with_expired_tokens": 0,
            "needs_reconnect": False,
        }
    return {
        "success": True,
        "ready": False,
        "site_registered": False,
        "user_registered": False,
        "has_mcp_servers": False,
        "message": _("AIDA is not configured on this site."),
    }


@frappe.whitelist(methods=["POST"])
def connect_aida_mcp_server(*args, **kwargs):
    retired()


@frappe.whitelist(methods=["GET"])
def get_user_mcp_servers(*args, **kwargs):
    retired()


@frappe.whitelist(methods=["POST"])
def reconnect_mcp_server(*args, **kwargs):
    retired()


@frappe.whitelist(methods=["POST"])
def disconnect_mcp_server(*args, **kwargs):
    retired()
