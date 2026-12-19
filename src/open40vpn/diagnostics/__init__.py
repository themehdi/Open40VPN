# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Diagnostics.

Collects troubleshooting information that is safe to share: application
version, helper and polkit status, selected profile metadata (never secrets),
openfortivpn presence, DNS/routing/TCP reachability, and tunnel state.
Copied reports and Export diagnostics are sanitized.
"""
