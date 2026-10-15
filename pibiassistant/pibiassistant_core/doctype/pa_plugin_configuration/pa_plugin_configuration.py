# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

"""PA Plugin Configuration DocType for individual plugin enable/disable control."""

import frappe
from frappe.model.document import Document


class PAPluginConfiguration(Document):
    """
    Document class for PA Plugin Configuration.

    Each plugin gets its own configuration record for atomic toggle operations.
    This replaces the JSON array approach in PA Core Settings.

    Fields:
        plugin_name: Unique identifier for the plugin
        display_name: Human-readable name shown in the UI
        enabled: Whether the plugin is enabled (default: 1)
        description: Description of what this plugin provides
        discovered_at: When this plugin was first discovered
        last_toggled_at: When this plugin was last enabled or disabled
    """

    def on_update(self):
        """Clear caches when plugin configuration changes."""
        self._clear_caches()

    def on_trash(self):
        """Clear caches when plugin configuration is deleted."""
        self._clear_caches()

    def _clear_caches(self):
        """Clear all plugin-related caches across workers."""
        cache = frappe.cache()

        # Clear plugin-specific caches
        cache.delete_keys(f"pa_plugin_config_{self.plugin_name}")
        cache.delete_keys("pa_plugin_configurations")
        cache.delete_keys("plugin_*")
        cache.delete_keys("tool_registry_*")

        # Clear document cache for this specific document
        frappe.clear_document_cache("PA Plugin Configuration", self.plugin_name)

        # Also clear the PA Core Settings cache (for backward compatibility)
        frappe.clear_document_cache("PA Core Settings", "PA Core Settings")
