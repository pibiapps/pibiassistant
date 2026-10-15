# pibiAssistant - AI Assistant integration for Frappe Framework
# Copyright (C) 2025 Paul Clinton
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.

"""
Prompt Category DocType controller.
Manages hierarchical categories for prompt template organization.
"""

import re

import frappe
from frappe import _
from frappe.utils.nestedset import NestedSet


class PromptCategory(NestedSet):
    nsm_parent_field = "parent_prompt_category"

    def validate(self):
        """Validate category before save."""
        self.validate_category_id()

    def validate_category_id(self):
        """Ensure category_id is URL-safe."""
        if not self.category_id:
            frappe.throw(_("Category ID is required"))

        # Only allow lowercase alphanumeric with hyphens
        if not re.match(r"^[a-z0-9-]+$", self.category_id):
            frappe.throw(_("Category ID must contain only lowercase letters, numbers, and hyphens"))

    def on_update(self):
        """Clear cache after update."""
        super().on_update()
        self.clear_category_cache()

    def on_trash(self):
        """Check for linked prompts before deletion."""
        super().on_trash()
        self._check_linked_prompts()
        self.clear_category_cache()

    def _check_linked_prompts(self):
        """Prevent deletion if prompts are linked to this category."""
        linked_prompts = frappe.db.count("Prompt Template", {"category": self.name})
        if linked_prompts:
            frappe.throw(
                _(
                    "Cannot delete category with {0} linked prompt template(s). "
                    "Move or delete the prompts first."
                ).format(linked_prompts)
            )

    def clear_category_cache(self):
        """Clear category-related caches."""
        frappe.cache.hdel("prompt_categories", frappe.local.site)
