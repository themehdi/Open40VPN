# SPDX-License-Identifier: GPL-3.0-or-later
"""Uninstaller checks without changing the test host."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_uninstaller_syntax_and_help() -> None:
    script = ROOT / "uninstall.sh"
    subprocess.run(["bash", "-n", str(script)], check=True)
    result = subprocess.run(
        ["bash", str(script), "--help"], check=True, capture_output=True, text=True
    )
    assert "Preserves user profiles" in result.stdout


def test_uninstaller_safety_guards() -> None:
    script = (ROOT / "uninstall.sh").read_text(encoding="utf-8")
    purge = script.index("sudo dpkg --purge open40vpn")
    assert script.index("sudo pgrep") < purge
    assert script.index("/run/charon.fvl.dns") < script.index("sudo rpm -e open40vpn")
    assert "--noautoremove" not in script
    assert "--nodeps" not in script
    assert script.index("/run/charon.fvl.dns") < purge
    assert script.index("/run/openfortivpn.fvl.dns") < purge
    assert "sudo rm" not in script
    assert "apt-get autoremove" not in script
    assert "systemctl " not in script
    assert "--force" not in script
    assert 'rm -f -- "$autostart"' in script


def test_uninstaller_process_pattern_matches_apps_not_scripts() -> None:
    script = (ROOT / "uninstall.sh").read_text(encoding="utf-8")
    pattern = next(line for line in script.splitlines() if line.startswith("pattern='"))[9:-1]
    matches = [
        "/usr/lib/open40vpn/venv/bin/python -m open40vpn",
        "python3.13 -m open40vpn --desktop-autostart",
        "/usr/bin/python3 /usr/libexec/open40vpn/vpn-helper",
        "/usr/libexec/open40vpn/openfortivpn --some-option",
        "/usr/bin/pkexec /usr/libexec/open40vpn/vpn-helper",
        "/home/example/.venv/bin/python /home/example/.venv/bin/open40vpn",
        "/usr/bin/open40vpn",
    ]
    nonmatches = [
        "bash open40vpn-uninstall.sh",
        "bash /home/example/open40vpn-uninstall.sh",
        "bash open40vpn-install.sh",
        "sudo bash open40vpn-uninstall.sh",
        "sudo pgrep -f ^/usr/bin/open40vpn",
        "/usr/bin/pgrep -f ^/usr/bin/open40vpn",
        "python3 open40vpn-uninstall.sh",
        "python3 -m open40vpn_unrelated",
        "/usr/bin/vim /home/example/open40vpn",
        "/usr/lib/ipsec/charon",
    ]
    for argv in matches:
        result = subprocess.run(["grep", "-Eq", pattern], input=argv, text=True, check=False)
        assert result.returncode == 0, argv
    for argv in nonmatches:
        result = subprocess.run(["grep", "-Eq", pattern], input=argv, text=True, check=False)
        assert result.returncode == 1, argv
    assert "sudo pgrep -A -f" in script
    assert 'sudo pgrep -f "$pattern"' in script
    assert "--ignore-ancestors" in script
