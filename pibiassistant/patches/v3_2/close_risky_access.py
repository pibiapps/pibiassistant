"""Block U of the v15 cleanup (15/10/2026): close the risky access left open.

- Dynamic OAuth client registration off (anyone could register a client).
- run_python_code and run_database_query disabled: their sandbox and SQL filter
  can be escaped.
- send_email and the delete/cancel/amend/submit/update tools restricted to listed
  roles (none listed = System Manager only).
- MCP bearer tokens limited to the OAuth clients that use MCP today: those with
  an active token, except the AIDA Mobile and FAC Cloud clients.
"""

import frappe

DISABLED_TOOLS = ("run_python_code", "run_database_query")
RESTRICTED_TOOLS = (
    "send_email",
    "delete_document",
    "cancel_document",
    "amend_document",
    "submit_document",
    "update_document",
)
NOT_MCP_APPS = ("AIDA Mobile", "FAC Cloud")


def execute():
    if not frappe.db.exists("DocType", "PA Core Settings"):
        return

    frappe.db.set_single_value("PA Core Settings", "enable_dynamic_client_registration", 0)

    for tool in DISABLED_TOOLS:
        if frappe.db.exists("PA Tool Configuration", tool):
            frappe.db.set_value("PA Tool Configuration", tool, "enabled", 0)
    for tool in RESTRICTED_TOOLS:
        if frappe.db.exists("PA Tool Configuration", tool):
            frappe.db.set_value("PA Tool Configuration", tool, "role_access_mode", "Restrict to Listed Roles")

    clients = frappe.get_all(
        "OAuth Bearer Token", filters={"status": "Active"}, pluck="client", distinct=True
    )
    allowed = sorted(
        c for c in clients
        if c and frappe.db.get_value("OAuth Client", c, "app_name") not in NOT_MCP_APPS
    )
    if not frappe.db.get_single_value("PA Core Settings", "mcp_allowed_oauth_clients"):
        frappe.db.set_single_value("PA Core Settings", "mcp_allowed_oauth_clients", "\n".join(allowed))

    frappe.cache.delete_value("pa_tool_registry_configs")
    frappe.logger("pibiassistant").info(
        f"close_risky_access: {len(allowed)} MCP clients allowed, "
        f"{len(DISABLED_TOOLS)} tools disabled, {len(RESTRICTED_TOOLS)} restricted"
    )
