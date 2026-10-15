import frappe

from pibiassistant.api.admin import tools as admin_tools
from pibiassistant.tests.base_test import BaseAssistantTest


class TestAdminToolsRoleAccessInput(BaseAssistantTest):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def test_role_access_rejects_malformed_json(self):
        result = admin_tools.update_tool_role_access("list_documents", "Restrict to Listed Roles", "{bad")
        self.assertFalse(result["success"])

    def test_restrict_mode_requires_roles(self):
        for roles in ([], "[]", None):
            result = admin_tools.update_tool_role_access("list_documents", "Restrict to Listed Roles", roles)
            self.assertFalse(result["success"], roles)
