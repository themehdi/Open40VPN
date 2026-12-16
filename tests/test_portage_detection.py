# SPDX-License-Identifier: GPL-3.0-or-later
"""Gentoo native packaging regression tests."""

from __future__ import annotations

from open40vpn.diagnostics import platform_info
from open40vpn.updates.checker import UpdateCheckResult
from open40vpn.updates.install_source import detect_install_info, format_update_instructions


def test_portage_uses_installed_database(monkeypatch) -> None:
    monkeypatch.setattr(platform_info.platform, "freedesktop_os_release", lambda: {"ID": "gentoo"})

    def read(argv, **_kwargs):
        assert argv == ["portageq", "best_version", "/", "net-vpn/open40vpn"]
        return "net-vpn/open40vpn-2.6.0-r1"

    monkeypatch.setattr(platform_info, "_local_read", read)
    assert platform_info.package_format() == "portage"
    assert platform_info.query_package_version("open40vpn") == "2.6.0-r1"
    assert platform_info.query_portage_version("--bad-option") == ""


def test_portage_install_method_distinguishes_source() -> None:
    info = detect_install_info(
        portage_version="2.6.0",
        module_path="/usr/lib/python3.13/site-packages/open40vpn/updates/install_source.py",
    )
    assert info.method == "portage"
    assert info.package_label() == "Portage package: 2.6.0"
    assert info.method_label() == "Portage package"
    assert (
        detect_install_info(
            portage_version="2.6.0", module_path="/home/user/open40vpn/install_source.py"
        ).method
        == "source"
    )
    result = UpdateCheckResult(status="update_available", installed="2.6.0", latest="2.7.0")
    assert "Portage installer" in format_update_instructions(result, info)
