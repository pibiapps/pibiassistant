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
from frappe.model.document import Document
from frappe.utils import now


class PAAuditLog(Document):
    """PA Audit Log DocType controller"""

    def autoname(self):
        self.name = f"ASST-AUDIT-{frappe.utils.nowdate()}-{frappe.generate_hash(length=10)}"

    def before_insert(self):
        """Set default values before inserting"""
        if not self.timestamp:
            self.timestamp = now()

        # Set IP address if available
        if hasattr(frappe.local, "request_ip") and not self.ip_address:
            self.ip_address = frappe.local.request_ip

    def validate(self):
        """Validate audit log entry"""
        # Ensure required fields are set
        if not self.user:
            self.user = frappe.session.user

        if not self.timestamp:
            self.timestamp = now()
