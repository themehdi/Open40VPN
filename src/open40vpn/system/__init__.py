# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""System integration.

This package covers Linux host checks that sit outside Qt widgets, plus the
unprivileged client for the polkit VPN helper.

``open40vpn.system.dependencies`` implements the startup preflight
checker. It never installs packages and never invokes sudo or pkexec.

Security constraints:

* The GUI must never run as root.
* Privileged operations use a minimal helper via polkit, not sudo from the GUI.
* The helper only starts, stops, and reports VPN status. It is not a root shell.
* Certificate verification must not be silently disabled.
* Package-manager commands shown to users must come from static catalog
  metadata, never from untrusted input, and must not be executed by the app.
"""
