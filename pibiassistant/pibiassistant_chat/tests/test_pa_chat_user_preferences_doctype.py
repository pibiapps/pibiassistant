# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

import frappe

from pibiassistant.tests.base_test import BaseAssistantTest


class TestPAChatUserPreferencesDoctype(BaseAssistantTest):
    """The AIDA User Preferences DocType is migrated as PA Chat User Preferences."""

    def test_doctype_registered_with_renamed_name(self):
        meta = frappe.get_meta("PA Chat User Preferences")
        self.assertEqual(meta.name, "PA Chat User Preferences")

    def test_doctype_is_not_single(self):
        meta = frappe.get_meta("PA Chat User Preferences")
        self.assertFalse(meta.issingle)

    def test_doctype_module_is_chat(self):
        meta = frappe.get_meta("PA Chat User Preferences")
        self.assertEqual(meta.module, "pibiAssistant Chat")

    def test_doctype_autoname_preserved(self):
        meta = frappe.get_meta("PA Chat User Preferences")
        self.assertEqual(meta.autoname, "field:user")

    def test_python_controller_class_renamed(self):
        from pibiassistant.pibiassistant_chat.doctype.pa_chat_user_preferences.pa_chat_user_preferences import (
            PAChatUserPreferences,
        )

        # The controller class must be named PAChatUserPreferences, not PAOUserPreferences.
        self.assertEqual(PAChatUserPreferences.__name__, "PAChatUserPreferences")

    def test_user_field_is_unique(self):
        """Autoname 'field:user' requires the user field to be unique."""
        meta = frappe.get_meta("PA Chat User Preferences")
        user_field = meta.get_field("user")
        self.assertIsNotNone(user_field)
        self.assertTrue(user_field.unique, "user field must be unique for field:user autoname")

    def test_old_pao_user_preferences_name_not_used(self):
        """Safety check: old AIDA name must not resolve. Skips if AIDA is installed."""
        if "frappe_assistant_copilot" in frappe.get_installed_apps():
            self.skipTest(
                "frappe_assistant_copilot is installed on this site; "
                "'PAO User Preferences' resolves legitimately — skipping safety check."
            )
        with self.assertRaises(frappe.DoesNotExistError):
            frappe.get_meta("AIDA User Preferences")

    def test_hide_widget_field_exists_with_default_zero(self):
        """hide_widget Check field exists with default 0 (visible by default)."""
        meta = frappe.get_meta("PA Chat User Preferences")
        field = meta.get_field("hide_widget")
        self.assertIsNotNone(field, "hide_widget field must exist")
        self.assertEqual(field.fieldtype, "Check")
        # Frappe stores defaults as strings in metadata; compare against "0"
        self.assertEqual(field.default, "0")

