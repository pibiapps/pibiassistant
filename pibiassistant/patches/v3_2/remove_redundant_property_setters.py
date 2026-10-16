"""Property Setters with no module that repeat what pa_audit_log.json already sets
(naming series options and default): they did not travel with the app."""

import frappe

REDUNDANT = ("PA Audit Log-naming_series-default", "PA Audit Log-naming_series-options")


def execute():
	for name in REDUNDANT:
		if frappe.db.exists("Property Setter", name):
			frappe.delete_doc("Property Setter", name, ignore_permissions=True, force=True)
