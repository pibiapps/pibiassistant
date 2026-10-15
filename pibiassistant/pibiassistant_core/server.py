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

from typing import Optional

import frappe
from frappe import _


class assistantServer:
    """Main assistant Server class - manages MCP API state"""

    def __init__(self):
        self.running = False

    def enable(self):
        """Enable the assistant MCP API endpoints"""
        try:
            settings = frappe.get_single("PA Core Settings")

            if not settings.server_enabled:
                return {"success": False, "message": _("MCP API is disabled in settings")}

            # Mark as enabled (API endpoints are always available when enabled)
            self.running = True

            frappe.logger().info("assistant PA API endpoints enabled")
            return {
                "success": True,
                "message": _("PA API enabled - available at /api/method/pibiassistant.api.pa_endpoint.handle_mcp"),
            }

        except Exception as e:
            frappe.log_error(title=_("Failed to enable MCP API"), message=str(e))
            return {"success": False, "message": _("Failed to enable MCP API: {0}").format(str(e))}

    def disable(self):
        """Disable the assistant MCP API endpoints"""
        if not self.running:
            return {"success": False, "message": _("MCP API is not enabled")}

        try:
            self.running = False

            frappe.logger().info("assistant MCP API endpoints disabled")
            return {"success": True, "message": _("MCP API endpoints disabled")}

        except Exception as e:
            frappe.log_error(title=_("Failed to disable MCP API"), message=str(e))
            return {"success": False, "message": _("Failed to disable MCP API: {0}").format(str(e))}

# Global server instance
_server_instance: Optional[assistantServer] = None


def get_server_instance() -> assistantServer:
    """Get or create the global server instance"""
    global _server_instance
    if _server_instance is None:
        _server_instance = assistantServer()
    return _server_instance


def enable_api():
    """Enable the assistant MCP API"""
    server = get_server_instance()
    return server.enable()


# Legacy functions for backward compatibility
def start_server():
    """Legacy: Enable the assistant MCP API"""
    return enable_api()


def cleanup_old_logs():
    """Cleanup old audit log entries (scheduled task, runs daily).

    Retention period is configured in PA Core Settings > Security > Audit Log Retention.
    Defaults to 180 days. Set to 0 to disable automatic cleanup.
    """
    try:
        days_to_keep = frappe.db.get_single_value("PA Core Settings", "audit_log_retention_days")
        if days_to_keep is None:
            days_to_keep = 180

        days_to_keep = int(days_to_keep)
        if days_to_keep <= 0:
            frappe.logger().info("Audit log cleanup disabled (retention set to 0)")
            return

        frappe.db.sql(
            """
            DELETE FROM `tabPA Audit Log`
            WHERE creation < DATE_SUB(NOW(), INTERVAL %s DAY)
        """,
            (days_to_keep,),
        )

        frappe.db.commit()
        frappe.logger().info(f"Cleaned up assistant audit logs older than {days_to_keep} days")

    except Exception as e:
        frappe.log_error(title=_("Failed to cleanup assistant logs"), message=str(e))


def enable_background_api():
    """Enable API in background job"""
    return enable_api()
