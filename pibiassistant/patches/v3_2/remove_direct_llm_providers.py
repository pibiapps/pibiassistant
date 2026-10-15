"""The chat goes only through AIDA (decision of Paco, 15/10/2026): the "Direct providers"
mode and its PA LLM Provider table leave pibiassistant; provider keys belong to pibiaid.
The table had no rows on erp.espib.co nor demo.pibico.es.

frappe.delete_doc("DocType") does not drop the table: it is dropped here. If it has rows
it is kept and reported instead."""

import frappe

DOCTYPE = "PA LLM Provider"


def execute():
    # the mode field is gone from PA Core Settings; Frappe keeps its stored value
    frappe.db.delete("Singles", {"doctype": "PA Core Settings", "field": "llm_backend_mode"})
    table = f"tab{DOCTYPE}"
    if frappe.db.table_exists(DOCTYPE) and frappe.db.sql(f"SELECT COUNT(*) FROM `{table}`")[0][0]:
        frappe.logger("pibiassistant").warning(f"{DOCTYPE} has records, kept")
        return
    if frappe.db.exists("DocType", DOCTYPE):
        frappe.delete_doc("DocType", DOCTYPE, ignore_permissions=True, force=True)
    frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `{table}`")
