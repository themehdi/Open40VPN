# SPDX-License-Identifier: GPL-3.0-or-later
"""Packaging metadata and production path tests. No network, no dpkg install."""

from __future__ import annotations

import configparser
from pathlib import Path

from open40vpn import __version__
from open40vpn.helper.protocol import (
    APPROVED_OPENFORTIVPN_PATHS,
    HELPER_VERSION,
    INSTALLED_HELPER_PATH,
    PACKAGE_OPENFORTIVPN_PATH,
    POLKIT_ACTION_ID,
    PROTOCOL_VERSION,
)
from open40vpn.metadata import (
    DESKTOP_FILENAME,
    ICON_NAME,
    INSTALLED_LAUNCHER_PATH,
    LAUNCHER_NAME,
)

ROOT = Path(__file__).resolve().parents[1]


def test_application_version_is_2_7_6() -> None:
    assert __version__ == "2.7.6"


def test_helper_protocol_is_0_9_1() -> None:
    assert HELPER_VERSION == "0.9.1"
    assert PROTOCOL_VERSION == 1


def test_production_helper_path(monkeypatch) -> None:
    from open40vpn.system.helper_client import default_helper_client, resolve_helper_path

    monkeypatch.delenv("FORTIGATE_VPN_HELPER", raising=False)
    assert INSTALLED_HELPER_PATH == "/usr/libexec/open40vpn/vpn-helper"
    assert PACKAGE_OPENFORTIVPN_PATH == "/usr/libexec/open40vpn/openfortivpn"
    assert APPROVED_OPENFORTIVPN_PATHS[0] == PACKAGE_OPENFORTIVPN_PATH
    assert resolve_helper_path() == INSTALLED_HELPER_PATH
    assert type(default_helper_client()).__name__ == "PolkitHelperClient"


def test_production_launcher_path() -> None:
    assert LAUNCHER_NAME == "open40vpn"
    assert INSTALLED_LAUNCHER_PATH == "/usr/bin/open40vpn"
    assert not INSTALLED_LAUNCHER_PATH.startswith("/home/")


def test_desktop_entry_static_content() -> None:
    path = ROOT / "packaging" / "desktop" / DESKTOP_FILENAME
    body = path.read_text(encoding="utf-8")
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(body)
    entry = parser["Desktop Entry"]
    assert entry["Type"] == "Application"
    assert entry["Name"] == "Open40VPN"
    assert entry["Exec"] == LAUNCHER_NAME
    assert entry["TryExec"] == LAUNCHER_NAME
    assert entry["Icon"] == ICON_NAME
    assert entry["Terminal"] == "false"
    assert "Network" in entry["Categories"]
    assert "IPsec" in entry["Keywords"]
    assert "IKEv1" in entry["Keywords"]
    assert "IKEv2" in entry["Keywords"]
    assert "Security" in entry["Categories"]
    assert entry["Categories"].startswith("Network")
    assert "/home/" not in body
    assert "pkexec" not in entry["Exec"]
    assert "sudo" not in body
    assert ".venv" not in body


def test_polkit_policy_path_and_action() -> None:
    policy = (ROOT / "packaging" / "polkit" / "com.open40vpn.policy").read_text(encoding="utf-8")
    assert '<action id="com.open40vpn.manage-vpn">' in policy
    assert POLKIT_ACTION_ID in policy
    assert INSTALLED_HELPER_PATH in policy
    assert (
        '<annotate key="org.freedesktop.policykit.exec.path">'
        "/usr/libexec/open40vpn/vpn-helper</annotate>"
    ) in policy
    assert "<allow_any>auth_admin</allow_any>" in policy
    assert "<allow_inactive>auth_admin</allow_inactive>" in policy
    assert "<allow_active>yes</allow_active>" in policy
    assert "auth_admin_keep" not in policy
    assert "<allow_any>yes</allow_any>" not in policy
    assert "<allow_inactive>yes</allow_inactive>" not in policy
    assert "setuid" not in policy.lower()
    assert "sudoers" not in policy.lower()
    rules = list((ROOT / "packaging").rglob("*.rules"))
    assert rules == []


def test_helper_wrapper_uses_system_python_in_source() -> None:
    text = (ROOT / "packaging" / "libexec" / "vpn-helper").read_text(encoding="utf-8")
    assert text.startswith("#!/usr/bin/python3\n")
    assert "open40vpn.helper.main" in text
    assert "sudo" not in text
    assert "/home/" not in text


def test_launcher_script_has_no_shell_injection() -> None:
    text = (ROOT / "scripts" / "build-deb.sh").read_text(encoding="utf-8")
    assert "-m open40vpn" in text
    assert "exec ${VENV_DIR}/bin/python -m open40vpn" in text
    assert "shell=True" not in text
    assert "/home/mwi/Development" not in (ROOT / "packaging/desktop" / DESKTOP_FILENAME).read_text(
        encoding="utf-8"
    )


def test_debian_control_metadata() -> None:
    control = (ROOT / "packaging" / "debian" / "control").read_text(encoding="utf-8")
    assert "Package: open40vpn" in control
    assert "Version: 2.7.6-1" in control
    assert "1.5.0-1" not in control.split("Depends:", 1)[0]
    assert "1.4.0-1" not in control.split("Depends:", 1)[0]
    assert "1.3.0-1" not in control.split("Depends:", 1)[0]
    assert "1.2.0-1" not in control.split("Depends:", 1)[0]
    assert "1.0.0-2" not in control
    assert "Architecture: amd64" in control
    assert "Depends:" in control
    depends = next(line for line in control.splitlines() if line.startswith("Depends:"))
    assert "openfortivpn" not in depends
    assert "libssl3" in depends
    assert "ppp" in depends
    assert "pkexec" in depends
    assert "strongswan," in depends
    assert "strongswan-charon" in depends
    assert "strongswan-swanctl" in depends
    assert "libcharon-extra-plugins" in depends
    assert "libcharon-extauth-plugins" in depends
    assert "Recommends:" not in control
    bundle = (ROOT / "packaging" / "requirements-bundle.txt").read_text(encoding="utf-8")
    assert "PySide6_Essentials==6.11.2" in bundle
    assert "PySide6_Addons==6.11.2" in bundle
    assert "keyring==25.7.0" in bundle
    assert "SecretStorage==3.5.0" in bundle
    assert "jeepney==0.9.0" in bundle
    assert "cryptography==50.0.1" in bundle
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert "PySide6-Essentials>=6.6" in pyproject
    assert "keyring" in pyproject
    assert "cryptography" in pyproject
    changelog = (ROOT / "packaging" / "debian" / "changelog").read_text(encoding="utf-8")
    assert changelog.startswith("open40vpn (2.7.6-1)")
    script = (ROOT / "scripts" / "build-deb.sh").read_text(encoding="utf-8")
    assert 'VERSION="2.7.6"' in script
    assert 'REVISION="1"' in script
    assert "import keyring" in script
    assert "QtWebEngineCore, QtWebEngineWidgets" in script
    assert "QtWebEngineProcess" in script
    assert 'OPENFORTIVPN_VERSION="1.24.1"' in script
    assert "apparmor/usr.sbin.swanctl.local" in script
    assert 'SYSTEM_PYTHON="/usr/bin/python3.12"' in script
    assert "build-fvl-gateway-vid.sh" in script
    assert "libstrongswan-fvl-gateway-vid.so" in script
    assert "build_package_gateway_vid" in script
    assert "/usr/lib/ipsec/plugins" in script
    assert '"${SYSTEM_PYTHON}" -m venv' in script
    assert "python3.12 -m venv" not in script
    assert "staging still contains the development checkout path" in script
    postinst = (ROOT / "packaging" / "debian" / "postinst").read_text(encoding="utf-8")
    postrm = (ROOT / "packaging" / "debian" / "postrm").read_text(encoding="utf-8")
    for text in (postinst, postrm):
        assert "fvl-gateway-vid.conf" not in text
        assert "/etc/strongswan.conf" not in text


def test_apparmor_local_snippet_is_private_vici_only() -> None:
    snippet = (ROOT / "packaging" / "apparmor" / "usr.sbin.swanctl.local").read_text(
        encoding="utf-8"
    )
    assert "/run/charon.fvl.vici rw," in snippet
    assert "/run/charon.fvl.conf r," in snippet
    assert "/run/charon.vici rw" not in snippet
    postinst = (ROOT / "packaging" / "debian" / "postinst").read_text(encoding="utf-8")
    assert "BEGIN open40vpn vici" in postinst
    postrm = (ROOT / "packaging" / "debian" / "postrm").read_text(encoding="utf-8")
    assert "BEGIN open40vpn vici" in postrm
    for text in (postinst, postrm):
        assert "strongswan-starter" not in text
        assert "systemctl" not in text
        assert "charon.pid" not in text


def test_dev_helper_install_script_keeps_polkit_path() -> None:
    script = (ROOT / "scripts" / "install-dev-helper.sh").read_text(encoding="utf-8")
    assert "/usr/libexec/${PACKAGE_NAME}/vpn-helper" in script
    assert "install-dev-helper.sh" in script
    assert "does not install a setuid" in script.lower()
    assert "chmod 4755" not in script
    assert "chmod u+s" not in script
    assert "pkexec" in script
    assert "restore" in script
    assert "apt install --reinstall open40vpn" in script
    assert "Install kind" in script
    assert "capabilities" in script
    assert "system strongSwan" in script
    assert "/usr/lib/ipsec/plugins" in script
    assert "libstrongswan-fvl-gateway-vid.so" in script
    assert "/etc/strongswan.d/charon/fvl-gateway-vid.conf" in script
    assert "systemctl" not in script
    assert "/home/" not in script
    assert (ROOT / "scripts" / "install-dev-helper.sh").stat().st_mode & 0o111


def test_icon_resource_is_packaged() -> None:
    icon = ROOT / "src" / "open40vpn" / "resources" / "icons" / f"{ICON_NAME}.svg"
    assert icon.is_file()
    svg = icon.read_text(encoding="utf-8")
    assert "<svg" in svg
    assert "fortinet" not in svg.lower()
    from importlib.resources import files

    bundled = files("open40vpn.resources").joinpath("icons", f"{ICON_NAME}.svg")
    assert bundled.is_file()


def test_fvbackup_files_are_gitignored() -> None:
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "*.fvbackup" in lines


def test_fedora_release_rpm_metadata() -> None:
    spec = (ROOT / "packaging" / "rpm" / "open40vpn.spec").read_text(encoding="utf-8")
    build = (ROOT / "scripts" / "build-rpm.sh").read_text(encoding="utf-8")
    assert "Version: %{app_version}" in spec
    assert "Release: 1%{?dist}" in spec
    assert "Requires: strongswan = %{ss_evr}" in spec
    assert "gnome-shell-extension-appindicator if gnome-shell" in spec
    assert "open40vpn-$VERSION-1.fc44.x86_64.rpm" in build


def test_rocky_rpm_requires_appindicator_only_on_gnome() -> None:
    spec = (ROOT / "packaging" / "rpm" / "open40vpn-rocky.spec").read_text(encoding="utf-8")
    assert "Requires: (gnome-shell-extension-appindicator if gnome-shell)" in spec
    assert "Release: 1.el%{rocky_major}" in spec
    assert "Recommends: (gnome-shell-extension-appindicator if gnome-shell)" not in spec


def test_project_attribution_and_package_notices() -> None:
    notice = (ROOT / "NOTICE").read_text(encoding="utf-8")
    assert "Copyright (C) 2026 TimeWizard007" in notice
    assert "GPL-3.0-or-later" in notice
    assert "2026-12-15" in notice
    assert "[NOTICE](NOTICE)" in (ROOT / "README.md").read_text(encoding="utf-8")
    for name in ("build-deb.sh", "build-rpm.sh"):
        script = (ROOT / "scripts" / name).read_text(encoding="utf-8")
        assert '"${ROOT}/NOTICE"' in script
        assert '"${STAGING}/usr/share/doc/${PACKAGE_NAME}/NOTICE"' in script
    gentoo = (ROOT / "scripts/install-gentoo.sh").read_text(encoding="utf-8")
    assert "LICENSE NOTICE CHANGELOG.md" in gentoo
    ebuild = (ROOT / "packaging/gentoo/open40vpn.ebuild.in").read_text(encoding="utf-8")
    assert "dodoc NOTICE LICENSE" in ebuild
