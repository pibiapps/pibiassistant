"""Chat/MCP write tools must not reach privilege or credential data, System Manager included."""

import unittest

import frappe

from pibiassistant.core.security_config import filter_sensitive_fields, is_doctype_accessible
from pibiassistant.plugins.core.field_guard import privileged_fields_attempted


class TestPrivilegeGuards(unittest.TestCase):
    def test_privilege_doctypes_closed_for_system_manager(self):
        for dt in ("Role", "Custom DocPerm", "User Permission", "Has Role", "OAuth Client"):
            self.assertFalse(is_doctype_accessible(dt, "System Manager", "write"), dt)
            self.assertFalse(is_doctype_accessible(dt, "System Manager", "create"), dt)
            self.assertTrue(is_doctype_accessible(dt, "System Manager", "read"), dt)
        self.assertTrue(is_doctype_accessible("ToDo", "System Manager", "write"))
        self.assertTrue(is_doctype_accessible("Custom Field", "System Manager", "write"))

    def test_user_privilege_fields(self):
        self.assertEqual(sorted(privileged_fields_attempted("User", ["roles", "first_name", "enabled"])), ["enabled", "roles"])
        self.assertEqual(privileged_fields_attempted("ToDo", ["roles", "enabled"]), [])

    def test_system_manager_never_sees_secrets(self):
        doc = {"name": "x", "reset_password_key": "abc", "api_secret": "s", "client_secret": "c", "email": "a@b.c"}
        for dt in ("User", "OAuth Client"):
            out = filter_sensitive_fields(doc, dt, "System Manager")
            self.assertEqual(out["email"], "a@b.c")
            for k in ("reset_password_key", "api_secret", "client_secret"):
                self.assertEqual(out[k], "***RESTRICTED***", (dt, k))

