# SPDX-License-Identifier: GPL-3.0-or-later
"""RPM package and helper version reporting regression tests."""

from __future__ import annotations

import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from open40vpn.diagnostics import platform_info
from open40vpn.diagnostics.export import format_environment_section
from open40vpn.gui.about_page import AboutPage
from open40vpn.helper.handshake import encode_hello_line
from open40vpn.helper.protocol import HELPER_VERSION, PROTOCOL_VERSION
from open40vpn.updates.checker import UpdateCheckResult
from open40vpn.updates.components import collect_component_versions
from open40vpn.updates.install_source import (
    detect_install_info,
    format_update_instructions,
)

RPM_VERSION = "2.5.5-0.3.rpmtest.fc44"
STRONGSWAN_VERSION = "6.1.0-1.fc44"


@pytest.mark.parametrize("distribution", ["fedora", "rocky"])
def test_native_package_query_uses_rpm_not_dpkg(monkeypatch, distribution: str) -> None:
    monkeypatch.setattr(
        platform_info.platform, "freedesktop_os_release", lambda: {"ID": distribution}
    )
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        assert kwargs["shell"] is False
        assert kwargs["timeout"] == 2
        return subprocess.CompletedProcess(argv, 0, stdout=RPM_VERSION + "\n", stderr="")

    monkeypatch.setattr(platform_info.subprocess, "run", fake_run)
    assert platform_info.query_package_version("open40vpn") == RPM_VERSION
    assert calls == [
        ["rpm", "-q", "--qf", "%{VERSION}-%{RELEASE}\n", "--", "open40vpn"],
    ]
    assert platform_info.query_rpm_version("--bad-option") == ""
    assert len(calls) == 1


def test_swanctl_rpm_ownership_with_merged_sbin(monkeypatch) -> None:
    monkeypatch.setattr(platform_info, "package_format", lambda: "rpm")
    monkeypatch.setattr(
        platform_info,
        "discover_ipsec_backend",
        lambda: SimpleNamespace(swanctl_path="/usr/sbin/swanctl"),
    )
    monkeypatch.setattr(platform_info.os.path, "realpath", lambda path: "/usr/bin/swanctl")

    def fake_read(argv, **_kwargs):
        assert argv[:2] == ["rpm", "-qf"]
        return STRONGSWAN_VERSION if argv[-1] == "/usr/bin/swanctl" else ""

    monkeypatch.setattr(platform_info, "_local_read", fake_read)
    assert platform_info.installed_swanctl_version() == STRONGSWAN_VERSION


def test_debian_uses_separate_swanctl_package(monkeypatch) -> None:
    monkeypatch.setattr(platform_info, "package_format", lambda: "deb")
    monkeypatch.setattr(platform_info, "query_dpkg_version", lambda name: name + "-version")
    assert platform_info.installed_strongswan_version() == "strongswan-version"
    assert platform_info.installed_swanctl_version() == "strongswan-swanctl-version"


def test_helper_reads_actual_version_without_pkexec(tmp_path: Path, monkeypatch) -> None:
    helper = tmp_path / "vpn-helper"
    helper.write_text("")
    helper.chmod(0o755)
    monkeypatch.setattr(platform_info, "INSTALLED_HELPER_PATH", str(helper))

    def fake_read(argv, **kwargs):
        assert argv == [str(helper), "--version"]
        assert kwargs["timeout"] == 3
        return encode_hello_line(helper_version="9.8.7", protocol_version=2)

    monkeypatch.setattr(platform_info, "_local_read", fake_read)
    hello = platform_info.installed_helper_hello()
    assert hello.helper_version == "9.8.7"
    assert hello.protocol_version == 2
    helper.unlink()
    assert platform_info.installed_helper_hello().helper_version is None


def test_rpm_install_method_and_native_updates(monkeypatch) -> None:
    monkeypatch.setattr("open40vpn.updates.install_source.package_format", lambda: "rpm")
    monkeypatch.setattr(
        "open40vpn.updates.install_source.query_rpm_version", lambda name: RPM_VERSION
    )

    def no_apt(*_args, **_kwargs):
        raise AssertionError("RPM installations must not query Debian/APT")

    monkeypatch.setattr("open40vpn.updates.install_source.query_dpkg_version", no_apt)
    monkeypatch.setattr("open40vpn.updates.install_source.query_apt_candidate", no_apt)
    info = detect_install_info(executable="/usr/lib/open40vpn/venv/bin/python")
    assert info.method == "rpm"
    assert info.package_label() == f"RPM package: {RPM_VERSION}"
    source = detect_install_info(executable="/home/user/venv/bin/python")
    assert source.method == "source"
    result = UpdateCheckResult(status="update_available", installed="2.5.5", latest="2.6.0")
    assert "DNF" in format_update_instructions(result, info)
    assert "APT" not in format_update_instructions(result, info)


def test_about_and_diagnostics_share_actual_components(qapp, monkeypatch) -> None:
    from open40vpn.helper.handshake import parse_helper_hello_output
    from open40vpn.updates import components

    monkeypatch.setattr(
        components,
        "installed_helper_hello",
        lambda: parse_helper_hello_output(stdout=encode_hello_line()),
    )
    monkeypatch.setattr(components, "installed_strongswan_version", lambda: STRONGSWAN_VERSION)
    monkeypatch.setattr(components, "installed_swanctl_version", lambda: STRONGSWAN_VERSION)
    monkeypatch.setattr("open40vpn.diagnostics.export.package_format", lambda: "rpm")
    monkeypatch.setattr(
        "open40vpn.diagnostics.export.installed_package_version", lambda: RPM_VERSION
    )
    info = detect_install_info(
        rpm_version=RPM_VERSION, executable="/usr/lib/open40vpn/venv/bin/python"
    )
    page = AboutPage(install_info=info)
    assert page._debian.text() == f"RPM package: {RPM_VERSION}"
    assert page._install_method.text() == "Install method: RPM package"
    assert page._strongswan.text() == f"strongSwan: {STRONGSWAN_VERSION}"
    assert page._swanctl.text() == f"swanctl: {STRONGSWAN_VERSION}"
    assert page._helper_detected.text() == f"Helper detected: {HELPER_VERSION}"
    assert page._protocol_detected.text() == f"Helper protocol detected: {PROTOCOL_VERSION}"
    assert collect_component_versions().protocol_detected == PROTOCOL_VERSION
    report = format_environment_section()
    assert f"Package: RPM {RPM_VERSION}" in report
    assert f"strongSwan: {STRONGSWAN_VERSION}" in report
    assert f"swanctl package: {STRONGSWAN_VERSION}" in report
    assert f"Helper version detected: {HELPER_VERSION}" in report
    assert f"Helper wire protocol detected: {PROTOCOL_VERSION}" in report
    assert "Qt:" in report and "PySide:" in report
