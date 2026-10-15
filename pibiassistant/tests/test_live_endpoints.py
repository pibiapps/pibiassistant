# pibiAssistant - AI Assistant integration for Frappe Framework
# AGPL-3.0 License

"""Pins the endpoints that are still live (called by the AIDA SPA, the widget, Desk forms
and PA Admin) and checks that the removed PA Cloud modules stay gone.
"""

import importlib

import frappe

from pibiassistant.tests.base_test import BaseAssistantTest

API = "pibiassistant.pibiassistant_chat.api."

# Endpoints something live still calls: AIDA SPA (public/aida/js), chat widget, Desk form JS,
# PA Admin sidebar, hooks.py, patches. They must stay whitelisted functions.
LIVE = {
    "aida": ["get_overview", "get_models", "test_connections"],
    "chat.cancel": ["cancel_stream"],
    "chat.hitl": ["get_pending_interrupt"],
    "chat.messages": ["send_message", "resume_interrupt"],
    "chat.sessions": ["get_session_history", "get_user_sessions", "archive_session"],
    "discovery": ["should_show_banner", "dismiss_banner", "get_chat_status", "toggle_chat", "get_chat_analytics"],
    "models": ["get_available_models"],
    "privacy": ["acknowledge_privacy", "export_my_data", "erase_my_data", "restrict_my_processing"],
    "prompts": ["get_prompt_templates", "get_rendered_prompt"],
    "settings.access": ["can_use_pao"],
    "settings.uploads": ["upload_message_file"],
    "settings.widget": ["get_widget_settings"],
    "tools": ["get_skipped_tools"],
    "voice": ["transcribe"],
}

# Modules that only held PA Cloud endpoints, or nothing anything called, and were removed.
REMOVED_MODULES = [
    "_attachment_validation",
    "admin_stats",
    "analytics",
    "auth",
    "billing",
    "chat.debug_bundle",
    "connections",
    "documents",
    "events",
    "init",
    "marketplace",
    "memories",
    "notifications",
    "packs",
    "profile",
    "routing_preferences",
    "security",
    "settings.capabilities",
    "settings.mobile_usage",
    "settings.registration",
    "support",
    "team_instructions",
    "users",
    "workflow_triggers",
    "workflows",
]


class TestLiveEndpoints(BaseAssistantTest):
    def test_live_endpoints_are_whitelisted_functions(self):
        for module, names in LIVE.items():
            for name in names:
                fn = getattr(importlib.import_module(API + module), name)
                with self.subTest(path=f"{module}.{name}"):
                    self.assertTrue(callable(fn))
                    self.assertIn(fn, frappe.whitelisted)

    def test_removed_modules_do_not_import(self):
        for module in REMOVED_MODULES:
            with self.subTest(module=module):
                with self.assertRaises(ImportError):
                    importlib.import_module(API + module)
