# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Qt user interface.

Widgets in this package must not perform networking, authentication, or
privileged operations. Backend work belongs in ``open40vpn.vpn`` and
related non-GUI packages when those features are implemented.
"""

from __future__ import annotations

from open40vpn.gui.main_window import MainWindow

__all__ = ["MainWindow"]
