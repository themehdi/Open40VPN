# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Run the application with ``python -m open40vpn``."""

from __future__ import annotations

from open40vpn.app import main

if __name__ == "__main__":
    raise SystemExit(main())
