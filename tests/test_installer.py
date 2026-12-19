# SPDX-License-Identifier: GPL-3.0-or-later
"""Installer safety invariants; no privileged host changes."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_installer_shell_syntax() -> None:
    subprocess.run(["bash", "-n", str(ROOT / "install.sh")], check=True)


def test_installer_protects_existing_vpn_packages() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert "DPkg::Lock::Timeout=300" in script
    assert script.index("charon-systemd is installed") < script.index("[1/5]")
    assert "strongswan-charon strongswan strongswan-swanctl" in script
    assert '"${apt[@]}" --no-remove install --reinstall' in script
    assert "[[ -x /usr/lib/ipsec/charon ]]" in script


def test_installer_checks_dns_before_build() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert "timeout 8 resolvectl status" in script
    assert "getent ahosts pypi.org" in script
    assert script.index("wait_dns || die") < script.index("bash scripts/build-deb.sh")
    assert "cp -a --remove-destination" in script
    assert "nmcli general reload dns-full" in script


def test_debian_and_ubuntu_26_do_not_require_experimental_opt_in() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    debian = script.split("  debian-13)", 1)[1].split(";;", 1)[0]
    ubuntu = script.split("  ubuntu-26.04)", 1)[1].split(";;", 1)[0]
    assert "EXPERIMENTAL" not in debian
    assert "EXPERIMENTAL" not in ubuntu


def test_fedora_uses_native_package_manager_and_preserves_system_vpn() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    marker = "# RPM and Gentoo installers never change"
    fedora = script.split(marker, 1)[1].split("apt=(sudo apt-get", 1)[0]
    assert "scripts/fedora-build-deps.sh" in fedora
    assert "scripts/build-rpm.sh" in fedora
    assert 'sudo dnf -y install "$RPM"' in fedora
    assert "RPM checksum mismatch" in fedora
    assert "RPM needs a different strongSwan version" in fedora
    assert fedora.index("sudo pgrep") < fedora.index("sudo dnf")
    assert fedora.index("UDP 500/4500 are occupied") < fedora.index("sudo dnf")
    assert "systemctl disable" not in fedora
    assert "--allowerasing" not in fedora
    assert 'sudo pgrep -f "$pattern"' in fedora
    assert "--ignore-ancestors" in fedora


def test_rocky_requires_explicit_repository_opt_in() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert "rocky-9|rocky-9.*|rocky-10|rocky-10.*)" in script
    assert "scripts/rocky-build-deps.sh" in script
    assert "((ENABLE_ROCKY_REPOS)) ||" in script
    assert "1.el" in script
    assert "sudo dnf config-manager --set-enabled crb" in script
    assert "sudo dnf -y install epel-release" in script


def test_rocky_installer_prints_tray_setup_without_modifying_desktop() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert 'if [[ "$ID" == rocky ]] && rpm -q gnome-shell' in script
    assert 'echo "  gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com"' in script
    assert "sudo gnome-extensions" not in script
    assert "gsettings set" not in script


def test_gentoo_native_installer_is_opt_in() -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    gentoo = script.split("  gentoo-*)", 1)[1].split(";;", 1)[0]
    assert "((EXPERIMENTAL))" in gentoo
    assert "native Portage source build" in gentoo
    native = ROOT / "scripts" / "install-gentoo.sh"
    subprocess.run(["bash", "-n", str(native)], check=True)
    text = native.read_text(encoding="utf-8")
    assert "Existing strongSwan lacks USE" in text
    assert "--autounmask=n" in text
    assert "--noreplace" in text
    assert "--exclude net-vpn/strongswan" in text
    assert 'ebuild "$ebuild_path" clean unpack prepare' in text
    assert "open40vpn-local" in text
    assert "systemctl disable" not in text
    uninstall = (ROOT / "uninstall.sh").read_text(encoding="utf-8")
    assert 'sudo emerge --ask=n --unmerge "=$installed::open40vpn-local"' in uninstall
    assert "emerge --depclean" not in uninstall


def test_source_workspace_uses_cache_or_explicit_filesystem(tmp_path) -> None:
    script = (ROOT / "install.sh").read_text(encoding="utf-8")
    setup = script[script.index("WORK_BASE=") : script.index("checkout_source()")]
    for base in (None, tmp_path / "alternate build disk"):
        env = {
            "PATH": "/usr/bin:/bin",
            "HOME": str(tmp_path / "home"),
            "XDG_CACHE_HOME": str(tmp_path / "user cache"),
        }
        if base is not None:
            env["OPEN40VPN_BUILD_DIR"] = str(base)
        expected = base or tmp_path / "user cache" / "open40vpn-builds"
        result = subprocess.run(
            [
                "bash",
                "-euc",
                'die() { echo "$*" >&2; exit 1; }\n'
                + setup
                + 'test "$TMPDIR" = "$WORK/tmp"\ntest -d "$TMPDIR"\n'
                + 'printf "WORK=%s\\n" "$WORK"',
            ],
            env=env,
            text=True,
            capture_output=True,
            check=True,
        )
        work = Path(
            next(line[5:] for line in result.stdout.splitlines() if line.startswith("WORK="))
        )
        assert work.parent == expected
        assert not work.exists()


def test_package_builds_do_not_duplicate_wheel_caches() -> None:
    for name in ("build-deb.sh", "build-rpm.sh"):
        script = (ROOT / "scripts" / name).read_text(encoding="utf-8")
        assert script.count("pip install --no-cache-dir --no-compile") == 2
