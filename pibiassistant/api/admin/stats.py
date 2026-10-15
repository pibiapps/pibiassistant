# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
#
# AGPL-3.0-or-later — see <https://www.gnu.org/licenses/>.

import frappe


@frappe.whitelist(methods=["GET", "POST"])
def get_usage_statistics() -> dict:
    """Get usage statistics for the assistant."""
    from pibiassistant.utils.logger import api_logger
    from pibiassistant.utils.permissions import check_assistant_admin_permission

    if not check_assistant_admin_permission(frappe.session.user):
        api_logger.warning(
            f"Usage statistics denied for non-admin user: {frappe.session.user} "
            f"with roles: {frappe.get_roles(frappe.session.user)}"
        )

    frappe.only_for(["System Manager", "PA Admin"])

    try:
        api_logger.info(f"Usage statistics requested by user: {frappe.session.user}")

        from pibiassistant.utils.usage_statistics import collect_usage_statistics

        return {"success": True, "data": collect_usage_statistics()}

    except Exception as e:
        api_logger.error(f"Error getting usage statistics: {e}")
        return {"success": False, "error": str(e)}
