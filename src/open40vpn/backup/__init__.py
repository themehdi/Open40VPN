# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Encrypted profile Backup/Restore. Separate from secret-free Export/Import."""

from __future__ import annotations

from open40vpn.backup.format import (
    AUTH_FAILURE_MESSAGE,
    MIN_PASSWORD_LENGTH,
    RESTORE_FAILED_MESSAGE,
    BackupError,
    BackupFormatError,
)
from open40vpn.backup.payload import RestorePlan, RestoreSummaryRow, format_restore_summary
from open40vpn.backup.service import (
    RestoreBlockedError,
    create_backup,
    preflight_restore,
    restore_backup,
    validate_backup_password,
)

__all__ = [
    "AUTH_FAILURE_MESSAGE",
    "MIN_PASSWORD_LENGTH",
    "RESTORE_FAILED_MESSAGE",
    "BackupError",
    "BackupFormatError",
    "RestoreBlockedError",
    "RestorePlan",
    "RestoreSummaryRow",
    "create_backup",
    "format_restore_summary",
    "preflight_restore",
    "restore_backup",
    "validate_backup_password",
]
