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

# PA Chat — REST and streaming API endpoints.

"""
API endpoints for PA Chat.

This package was refactored from a single ``api.py`` monolith into
feature-based modules for maintainability.  Every public function is
re-exported here so that existing Frappe API paths
(``pibiassistant.pibiassistant_chat.api.<function>``)
continue to resolve without any callsite changes.

Modules
-------
- chat       — Streaming chat relay, session management
- auth       — Identity helpers, OAuth callback, widget auth status
- discovery  — Chat discovery banner and admin chat toggle
- init       — SPA initialization
- settings   — Access checks, widget config, uploads
- prompts    — Prompt templates
- models     — AI model listing
- voice      — Voice transcription
"""

# ── Auth ────────────────────────────────────────────────────────────
from .auth import (
    get_user_auth_status,
    oauth_callback,
)

# ── Chat & Streaming ────────────────────────────────────────────────
from .chat import (
    archive_all_conversations,
    archive_session,
    cancel_stream,
    clear_all_conversations,
    continue_archived_session,
    create_session,
    delete_session,
    get_archived_sessions,
    get_session_history,
    get_user_sessions,
    resume_interrupt,
    send_message,
)

# ── Discovery banner ────────────────────────────────────────────────
from .discovery import (
    dismiss_banner,
    get_chat_analytics,
    get_chat_status,
    should_show_banner,
    toggle_chat,
)

# ── SPA Initialization ─────────────────────────────────────────────
from .init import initialize_spa

# ── Models ───────────────────────────────────────────────────────────
from .models import get_available_models

# ── Prompts ──────────────────────────────────────────────────────────
from .prompts import (
    get_prompt_templates,
    get_rendered_prompt,
)

# ── Settings & Config ───────────────────────────────────────────────
from .settings import (
    can_use_pao,
    extract_screen_content,
    get_aida_status,
    get_widget_settings,
    update_user_preference,
    upload_message_file,
)

# ── Voice ────────────────────────────────────────────────────────────
from .voice import transcribe as voice_transcribe  # noqa: F401

