#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Test the actual installed RPM from its packaged, unprivileged Python."""

import os
import platform
import subprocess

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from open40vpn.diagnostics.export import format_environment_section  # noqa: E402
from open40vpn.gui.about_page import AboutPage  # noqa: E402
from open40vpn.helper.protocol import HELPER_VERSION, PROTOCOL_VERSION  # noqa: E402
from open40vpn.updates.components import collect_component_versions  # noqa: E402
from open40vpn.updates.install_source import detect_install_info  # noqa: E402


def rpm_version(name: str) -> str:
    return subprocess.check_output(
        ["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}", name],
        text=True,
        timeout=3,
    )


def main() -> None:
    assert os.geteuid() != 0, "Run without privilege"
    package = rpm_version("open40vpn")
    strongswan = rpm_version("strongswan")
    info = detect_install_info()
    assert info.method == "rpm", info
    assert info.rpm_version == package, info
    components = collect_component_versions()
    assert components.strongswan == strongswan, components
    assert components.swanctl == strongswan, components
    assert components.helper_detected == HELPER_VERSION, components
    assert components.protocol_detected == PROTOCOL_VERSION, components
    assert components.openfortivpn == "1.24.1", components
    distribution = platform.freedesktop_os_release()["ID"]
    minor = {"fedora": "3.14.", "rocky": "3.12."}[distribution]
    assert components.python.startswith(minor), components
    assert components.qt != "not detected" and components.pyside != "not detected", components
    app = QApplication([])
    page = AboutPage(install_info=info)
    assert page._debian.text() == f"RPM package: {package}"
    assert page._install_method.text() == "Install method: RPM package"
    assert page._strongswan.text() == f"strongSwan: {strongswan}"
    assert page._swanctl.text() == f"swanctl: {strongswan}"
    assert page._helper_detected.text() == f"Helper detected: {HELPER_VERSION}"
    assert page._protocol_detected.text() == f"Helper protocol detected: {PROTOCOL_VERSION}"
    report = format_environment_section()
    assert f"Package: RPM {package}" in report, report
    assert f"strongSwan: {strongswan}" in report, report
    assert f"swanctl package: {strongswan}" in report, report
    assert f"Helper version detected: {HELPER_VERSION}" in report, report
    assert f"Helper wire protocol detected: {PROTOCOL_VERSION}" in report, report
    assert "openfortivpn: 1.24.1" in report, report
    page.close()
    app.quit()
    print("Installed RPM About and Diagnostics component detection passed.")


if __name__ == "__main__":
    main()
