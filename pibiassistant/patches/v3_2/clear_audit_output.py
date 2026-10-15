"""Block A of the v15 cleanup: the audit log no longer stores the output of successful
tool calls (it held the business and personal data the tool read). Clear the output
already stored on successful rows; who, what, when and the target stay."""

import frappe


def execute():
    if not frappe.db.has_column("PA Audit Log", "output_data"):
        return
    frappe.db.sql(
        "update `tabPA Audit Log` set output_data = null, output_truncated = 0 "
        "where status = 'Success' and output_data is not null"
    )
