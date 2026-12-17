# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the real Gentoo pre-install guard without a live Portage database."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "libstrongswan-fvl-gateway-vid.so"
CPV = "net-vpn/open40vpn-2.7.2"


def _preinst(tmp_path: Path, *, plugin: bool, installed: bool, owned: bool):
    plugin_dir = tmp_path / "plugins"
    plugin_dir.mkdir()
    if plugin:
        (plugin_dir / PLUGIN).touch()
    vdb = tmp_path / "vdb"
    if installed:
        package = vdb / CPV
        package.mkdir(parents=True)
        contents = f"obj {plugin_dir / PLUGIN} digest 0\n" if owned else ""
        (package / "CONTENTS").write_text(contents, encoding="utf-8")

    template = (ROOT / "packaging/gentoo/open40vpn.ebuild.in").read_text(encoding="utf-8")
    phase_body = template.split("pkg_preinst() {", 1)[1].split("\npkg_postinst()", 1)[0]
    phase = "pkg_preinst() {" + phase_body
    phase = (
        phase.replace("@PLUGINDIR@", "${TEST_PLUGIN_DIR}")
        .replace("/var/db/pkg/", "${TEST_VDB}/")
        .replace("/run/", "${TEST_STATE}/run/")
        .replace("/etc/swanctl/", "${TEST_STATE}/etc/swanctl/")
    )
    helpers = """
die() { printf '%s\\n' "$*" >&2; exit 1; }
pgrep() { return 1; }
portageq() { die "portageq is not allowed in ebuild scope"; }
best_version() {
    [[ "$*" == "-r net-vpn/open40vpn" ]] || die "Unexpected package query"
    printf '%s\\n' "$INSTALLED_CPV"
}
"""
    return subprocess.run(
        ["bash", "-c", helpers + phase + "\npkg_preinst\n"],
        env={
            **os.environ,
            "TEST_PLUGIN_DIR": str(plugin_dir),
            "TEST_VDB": str(vdb),
            "TEST_STATE": str(tmp_path),
            "INSTALLED_CPV": CPV if installed else "",
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )


def test_gentoo_preinst_allows_clean_install(tmp_path: Path) -> None:
    result = _preinst(tmp_path, plugin=False, installed=False, owned=False)
    assert result.returncode == 0, result.stderr


def test_gentoo_preinst_allows_same_name_owned_plugin_upgrade(tmp_path: Path) -> None:
    result = _preinst(tmp_path, plugin=True, installed=True, owned=True)
    assert result.returncode == 0, result.stderr


def test_gentoo_preinst_rejects_foreign_plugin_without_package(tmp_path: Path) -> None:
    result = _preinst(tmp_path, plugin=True, installed=False, owned=False)
    assert result.returncode != 0
    assert "Foreign Open40VPN native plugin" in result.stderr


def test_gentoo_preinst_rejects_plugin_not_owned_by_package(tmp_path: Path) -> None:
    result = _preinst(tmp_path, plugin=True, installed=True, owned=False)
    assert result.returncode != 0
    assert "Installed Open40VPN does not own the native plugin" in result.stderr
