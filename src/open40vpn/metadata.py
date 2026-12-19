# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Project identity: name, URLs, author, and license.

GUI, tray, About, and diagnostics should import from here instead of
duplicating strings.
"""

from __future__ import annotations

from open40vpn import APP_NAME, __version__

PROJECT_URL = "https://github.com/themehdi/Open40VPN"
LAUNCHER_NAME = "open40vpn"
INSTALLED_LAUNCHER_PATH = "/usr/bin/open40vpn"
ICON_NAME = "open40vpn"
DESKTOP_FILENAME = "open40vpn.desktop"
AUTHOR = "Mehdi"
MAINTAINER_GITHUB_URL = "https://github.com/themehdi"
LICENSE_SPDX = "GPL-3.0-or-later"
LICENSE_NAME = "GNU General Public License v3.0 or later"
LICENSE_URL = "https://www.gnu.org/licenses/gpl-3.0.html"
PROJECT_DESCRIPTION = (
    "A native Linux desktop client for compatible SSL VPN and IPsec gateways, with SAML/SSO "
    "via the system browser."
)
ABOUT_LICENSE_TEXT = (
    "Open40VPN is free and open-source software licensed under the "
    "GNU General Public License v3.0 or later.\n\n"
    "You may use, study, modify, and redistribute this software under the terms "
    "of the license.\n\n"
    "Based on FortiGate VPN Linux GUI by TimeWizard007 (Copyright 2026). "
    "Independently modified for Open40VPN since 2026-12-15. "
    "See the project NOTICE for attribution.\n\n"
    "This project is independent and is not affiliated with, sponsored by, or "
    "endorsed by Fortinet."
)
HOW_IT_WORKS_TEXT = (
    "SSO profiles sign in with the system browser (for example Microsoft Entra ID "
    "via the VPN gateway). Connect asks polkit to authorize a privileged helper "
    "that starts openfortivpn or a private strongSwan charon. This application "
    "stays unprivileged and never runs as root. Sign-in URL query parameters are "
    "never shown in the GUI."
)
CONNECTION_SSO_NOTICE = (
    "SSO profiles open your web browser to sign in. See the About page for how this works."
)
FORTINET_DISCLAIMER = (
    "This project is independent and is not affiliated with, sponsored by, or "
    "endorsed by Fortinet. Fortinet, FortiGate, and FortiClient are trademarks "
    "of their respective owner(s)."
)

__all__ = [
    "ABOUT_LICENSE_TEXT",
    "APP_NAME",
    "AUTHOR",
    "CONNECTION_SSO_NOTICE",
    "DESKTOP_FILENAME",
    "FORTINET_DISCLAIMER",
    "HOW_IT_WORKS_TEXT",
    "ICON_NAME",
    "INSTALLED_LAUNCHER_PATH",
    "LAUNCHER_NAME",
    "LICENSE_NAME",
    "LICENSE_SPDX",
    "LICENSE_URL",
    "MAINTAINER_GITHUB_URL",
    "PROJECT_DESCRIPTION",
    "PROJECT_URL",
    "__version__",
]
