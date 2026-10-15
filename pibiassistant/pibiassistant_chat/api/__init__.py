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
# ruff: noqa: F401 — this package re-exports its submodules' endpoints so the
# short paths (pibiassistant_chat.api.<name>) keep resolving for Frappe

# PA Chat — REST and streaming API endpoints.

"""
API endpoints for PA Chat.

The endpoints live in feature-based modules. The ones the AIDA SPA, the Desk
widget and the PA Admin page call through the short path
``pibiassistant.pibiassistant_chat.api.<function>`` are re-exported here.

Modules
-------
- chat       — Streaming chat relay, session management
- discovery  — Chat discovery banner and admin chat toggle
- settings   — Access checks, widget config, uploads
- prompts    — Prompt templates
- models     — AI model listing
- voice      — Voice transcription
"""

from .chat import (
    archive_session,
    cancel_stream,
    get_session_history,
    get_user_sessions,
    resume_interrupt,
    send_message,
)

from .discovery import (
    dismiss_banner,
    get_chat_analytics,
    get_chat_status,
    should_show_banner,
    toggle_chat,
)

from .models import get_available_models

from .settings import upload_message_file
