# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Installed-component labels for About. No secrets, no VPN identifiers."""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass
from pathlib import Path

from open40vpn import __version__
from open40vpn.diagnostics.platform_info import (
    installed_helper_hello,
    installed_strongswan_version,
    installed_swanctl_version,
    packaged_openfortivpn_version,
)
from open40vpn.helper.handshake import is_valid_helper_version
from open40vpn.helper.protocol import HELPER_VERSION, PACKAGE_OPENFORTIVPN_PATH


@dataclass(frozen=True)
class ComponentVersions:
    """Safe-to-display runtime versions."""

    application: str
    helper_expected: str
    helper_detected: str
    python: str
    qt: str
    pyside: str
    openfortivpn: str
    openfortivpn_path: str
    strongswan: str
    swanctl: str
    protocol_detected: int | None = None


def collect_component_versions(*, helper_detected: str | None = None) -> ComponentVersions:
    """Gather actual local versions with safe, unprivileged version queries."""
    qt = ""
    pyside = ""
    try:
        from PySide6 import __version__ as pyside_version
        from PySide6.QtCore import qVersion

        pyside = str(pyside_version or "")
        qt = str(qVersion() or "")
    except Exception:
        qt = ""
        pyside = ""
    of_path = PACKAGE_OPENFORTIVPN_PATH if Path(PACKAGE_OPENFORTIVPN_PATH).is_file() else ""
    of_version = packaged_openfortivpn_version() if of_path else ""
    hello = installed_helper_hello()
    detected = helper_detected if is_valid_helper_version(helper_detected) else hello.helper_version
    return ComponentVersions(
        application=__version__,
        helper_expected=HELPER_VERSION,
        helper_detected=detected or "not detected",
        python=platform.python_version() or sys.version.split()[0],
        qt=qt or "not detected",
        pyside=pyside or "not detected",
        openfortivpn=of_version or "not detected",
        openfortivpn_path=of_path or "not detected",
        strongswan=installed_strongswan_version() or "not detected",
        swanctl=installed_swanctl_version() or "not detected",
        protocol_detected=hello.protocol_version,
    )
