# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

"""PA Tool Configuration DocType for individual tool enable/disable and access control."""

import frappe
from frappe import _
from frappe.model.document import Document


class PAToolConfiguration(Document):
    """
    Document class for PA Tool Configuration.

    Fields:
        tool_name: Unique identifier for the tool
        plugin_name: Name of the plugin that provides this tool
        description: Tool description
        enabled: Whether the tool is enabled (default: 1)
        tool_category: Category of the tool (read_only, write, read_write, privileged)
        auto_detected_category: Automatically detected category
        category_override: Whether the category has been manually overridden
        role_access_mode: Access mode (Allow All, Restrict to Listed Roles)
        role_access: Child table of roles with access
        source_app: Source application providing the tool
        module_path: Python module path for the tool
    """

    def validate(self):
        """Validate tool configuration."""
        self._validate_category()
        self._validate_role_access()

    def _validate_category(self):
        """Ensure category is set and handle override logic."""
        if self.category_override and not self.tool_category:
            frappe.throw(_("Please select a Tool Category when override is enabled"))

        # If not overridden, use auto-detected category
        if not self.category_override and self.auto_detected_category:
            self.tool_category = self.auto_detected_category

    def _validate_role_access(self):
        """Validate role access configuration."""
        if self.role_access_mode == "Restrict to Listed Roles" and not self.role_access:
            frappe.throw(_("Please add at least one role when using 'Restrict to Listed Roles' mode"))

    def on_update(self):
        """Clear caches when tool configuration changes."""
        self._clear_tool_caches()

    def on_trash(self):
        """Clear caches when tool configuration is deleted."""
        self._clear_tool_caches()

    def _clear_tool_caches(self):
        """Clear all tool-related caches."""
        cache = frappe.cache()
        cache.delete_keys(f"pa_tool_config_{self.tool_name}")
        cache.delete_keys("pa_tool_configurations")
        cache.delete_keys("pa_tool_registry_*")
