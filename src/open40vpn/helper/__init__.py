# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Minimal privileged VPN helper.

The helper is not a general command executor. It accepts structured connect,
disconnect, and status requests, validates every field again, and constructs
the openfortivpn argument vector itself.
"""

from __future__ import annotations

from open40vpn.helper.protocol import (
    HELPER_VERSION,
    INSTALLED_HELPER_PATH,
    POLKIT_ACTION_ID,
    PROTOCOL_VERSION,
)

__all__ = [
    "HELPER_VERSION",
    "INSTALLED_HELPER_PATH",
    "POLKIT_ACTION_ID",
    "PROTOCOL_VERSION",
]
