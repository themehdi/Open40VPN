# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""IPsec backend package.

Config generation and capability probing live here. The GUI never runs
charon or swanctl itself; the privileged helper owns those processes.
"""

from __future__ import annotations
