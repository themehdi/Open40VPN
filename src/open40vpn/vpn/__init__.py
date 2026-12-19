# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""VPN package.

Import leaf modules directly. This package initializer does not import
``VpnBackend`` or other GUI-side services, so the privileged helper can load
``vpn.capabilities``, ``vpn.process``, and similar modules without creating an
import cycle.
"""

from __future__ import annotations
