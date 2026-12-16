#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify actual Portage-owned GUI, backend and helper from an ordinary user."""
import os
import subprocess

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from open40vpn.diagnostics.export import format_environment_section  # noqa: E402
from open40vpn.gui.about_page import AboutPage  # noqa: E402
from open40vpn.helper.protocol import HELPER_VERSION, PROTOCOL_VERSION  # noqa: E402
from open40vpn.updates.components import collect_component_versions  # noqa: E402
from open40vpn.updates.install_source import detect_install_info  # noqa: E402
from open40vpn.vpn.ipsec.detect import discover_ipsec_backend  # noqa: E402
from open40vpn.vpn.ipsec.forticlient_vid import plugin_is_installed  # noqa: E402


def installed(atom: str) -> str:
    cpv = subprocess.check_output(["portageq", "best_version", "/", atom], text=True).strip()
    assert cpv.startswith(atom + "-")
    return cpv[len(atom) + 1:]


def main() -> None:
    assert os.geteuid() != 0
    package = installed("net-vpn/open40vpn")
    strongswan = installed("net-vpn/strongswan")
    info = detect_install_info()
    assert info.method == "portage" and info.portage_version == package, info
    components = collect_component_versions()
    assert components.strongswan == components.swanctl == strongswan, components
    assert components.helper_detected == HELPER_VERSION, components
    assert components.protocol_detected == PROTOCOL_VERSION, components
    assert components.openfortivpn != "not detected", components
    assert components.qt != "not detected" and components.pyside != "not detected"
    assert discover_ipsec_backend().available, discover_ipsec_backend()
    assert plugin_is_installed()
    app = QApplication([])
    page = AboutPage(install_info=info)
    assert page._debian.text() == f"Portage package: {package}"
    assert page._install_method.text() == "Install method: Portage package"
    assert page._strongswan.text() == f"strongSwan: {strongswan}"
    assert page._swanctl.text() == f"swanctl: {strongswan}"
    assert page._helper_detected.text() == f"Helper detected: {HELPER_VERSION}"
    report = format_environment_section()
    assert f"Package: Portage {package}" in report, report
    assert f"strongSwan: {strongswan}" in report, report
    assert f"swanctl package: {strongswan}" in report, report
    assert f"Helper version detected: {HELPER_VERSION}" in report, report
    page.close()
    app.quit()
    print("Installed Gentoo About and Diagnostics component detection passed.")


if __name__ == "__main__":
    main()
