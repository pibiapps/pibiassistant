"""run_python_code and run_database_query were removed (decision of Paco, 15/10/2026). Their
skills and tool configurations are deleted by the after_migrate sync; the values of the
removed sandbox fields stay in Singles, so they are deleted here."""

import frappe


def execute():
    frappe.db.delete("Singles", {"doctype": "PA Core Settings", "field": ["like", "code_execution_%"]})
