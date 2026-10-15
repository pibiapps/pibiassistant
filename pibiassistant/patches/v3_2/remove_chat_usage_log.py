"""PA Chat Usage Log leaves pibiassistant (block C, approved by Paco): nothing ever wrote to
it and it had no rows on erp.espib.co nor demo.pibico.es.

frappe.delete_doc("DocType") does not drop the table: it is dropped here. If it has rows
it is kept and reported instead."""

import frappe

DOCTYPE = "PA Chat Usage Log"


def execute():
    table = f"tab{DOCTYPE}"
    if frappe.db.table_exists(DOCTYPE) and frappe.db.sql(f"SELECT COUNT(*) FROM `{table}`")[0][0]:
        frappe.logger("pibiassistant").warning(f"{DOCTYPE} has records, kept")
        return
    if frappe.db.exists("DocType", DOCTYPE):
        frappe.delete_doc("DocType", DOCTYPE, ignore_permissions=True, force=True)
    frappe.db.sql_ddl(f"DROP TABLE IF EXISTS `{table}`")
