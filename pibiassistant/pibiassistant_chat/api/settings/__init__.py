# pibiAssistant - Settings API package
# Copyright (C) 2025 Paul Clinton
# AGPL-3.0 License
# ruff: noqa: F401 — this package re-exports its submodules' endpoints so the
# short paths (pibiassistant_chat.api.<name>) keep resolving for Frappe

"""
Core access, widget and uploads APIs.

Submodule layout (kept as a package so each topical surface has its own
file, since the original flat module exceeded 1,200 lines):

- ``access``         — pre-auth gate + widget-show decision (``can_use_pao``)
- ``widget``         — widget settings, AIDA status figures
- ``uploads``        — message-file upload + AIDA-H11 validators

Every public endpoint is re-exported here so the dotted whitelist path
``pibiassistant.pibiassistant_chat.api.settings.<func>``
continues to resolve unchanged. Tests import directly from this module
path; that contract is preserved.

Re-export aggregator: F401 is globally ignored in this app's ruff
config, so no per-line noqa is necessary.
"""

from pibiassistant.pibiassistant_chat.api.settings.access import (
    can_use_pao,
)
from pibiassistant.pibiassistant_chat.api.settings.uploads import (
    upload_message_file,
)
from pibiassistant.pibiassistant_chat.api.settings.widget import (
    get_widget_settings,
)
