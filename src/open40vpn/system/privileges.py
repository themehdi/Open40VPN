# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Privileged-helper interface used by the unprivileged GUI.

The GUI asks a separate helper, authorized with polkit, to start and stop
openfortivpn. This package must not invoke sudo, install systemd units, or
modify the host from the GUI process.
"""

from __future__ import annotations

from open40vpn.system.helper_client import (
    HelperClient,
    InProcessHelperClient,
    PolkitHelperClient,
    default_helper_client,
)
from open40vpn.system.polkit import POLKIT_ACTION_ID

__all__ = [
    "POLKIT_ACTION_ID",
    "HelperClient",
    "InProcessHelperClient",
    "PolkitHelperClient",
    "default_helper_client",
]
