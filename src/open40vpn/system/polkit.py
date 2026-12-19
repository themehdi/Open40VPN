# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""polkit action identifiers for the privileged VPN helper.

The GUI never launches itself with pkexec. pkexec is used only to start the
minimal helper. This module does not invoke pkexec.
"""

from __future__ import annotations

from open40vpn.helper.protocol import INSTALLED_HELPER_PATH, POLKIT_ACTION_ID

POLKIT_POLICY_FILENAME = "com.open40vpn.policy"
POLKIT_POLICY_INSTALL_PATH = "/usr/share/polkit-1/actions/com.open40vpn.policy"

__all__ = [
    "INSTALLED_HELPER_PATH",
    "POLKIT_ACTION_ID",
    "POLKIT_POLICY_FILENAME",
    "POLKIT_POLICY_INSTALL_PATH",
]
