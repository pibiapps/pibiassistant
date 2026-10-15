"""AIDA Mobile was removed on 15/10/2026 (decision of Paco: never used, no token was ever
issued to it). Delete its OAuth Clients ("pao-mobile", "pao-mobile-<device>") with any
token or authorization code they might have, so nobody can sign in through them."""

import frappe


def execute():
    clients = frappe.get_all("OAuth Client", filters={"app_name": "AIDA Mobile"}, pluck="name")
    for client in clients:
        for doctype in ("OAuth Bearer Token", "OAuth Authorization Code"):
            for name in frappe.get_all(doctype, filters={"client": client}, pluck="name"):
                frappe.delete_doc(doctype, name, ignore_permissions=True)
        frappe.delete_doc("OAuth Client", client, ignore_permissions=True)
    frappe.logger("pibiassistant").info(f"remove_aida_mobile_clients: {len(clients)} clients deleted")
