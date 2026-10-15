"""The app's Custom Fields carry its module so the fixtures can be filtered by module
(§4.3 of the cleanup) and travel with the app."""

import frappe

MODULES = {
    "User-assistant_enabled": "pibiAssistant Core",
    "File-pa_pending_chat_attachment": "pibiAssistant Chat",
}


def execute():
    for name, module in MODULES.items():
        if frappe.db.exists("Custom Field", name):
            frappe.db.set_value("Custom Field", name, "module", module, update_modified=False)
