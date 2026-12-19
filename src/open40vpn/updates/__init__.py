# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Public GitHub Releases update checking. No telemetry."""

from __future__ import annotations

from open40vpn.updates.checker import (
    GITHUB_API_LATEST,
    UpdateCheckResult,
    check_for_update,
)
from open40vpn.updates.semver import compare_semver, parse_semver

__all__ = [
    "GITHUB_API_LATEST",
    "UpdateCheckResult",
    "check_for_update",
    "compare_semver",
    "parse_semver",
]
