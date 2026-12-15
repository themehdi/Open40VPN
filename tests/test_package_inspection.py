# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise package inspection against synthetic Debian archives."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(shutil.which("dpkg-deb") is None, reason="requires dpkg-deb")


@pytest.mark.parametrize(
    ("path", "content", "accepted"),
    [
        (
            "usr/lib/open40vpn/venv/lib/python3.12/site-packages/cryptography/ssh.py",
            b'_BEGIN = b"-----BEGIN OPENSSH PRIVATE KEY-----"\n',
            True,
        ),
        (
            "usr/lib/open40vpn/venv/lib/python3.12/site-packages/open40vpn/check.py",
            b'PREFIX = "ghp_"\nBLOCKED = "license-info.raw"\n',
            True,
        ),
        (
            "usr/lib/open40vpn/venv/lib/python3.12/site-packages/cryptography/data.txt",
            b"-----BEGIN OPENSSH PRIVATE KEY-----\nsynthetic-test-only\n",
            False,
        ),
        ("usr/share/open40vpn/profiles.json", b"{}", False),
        ("usr/share/open40vpn/example.txt", b"ghp_" + b"A" * 36, False),
        (
            "usr/share/open40vpn/example.txt",
            b"A" * 2_100_000 + b"\n-----BEGIN PRIVATE KEY-----\n",
            False,
        ),
    ],
)
def test_inspect_package(tmp_path: Path, path: str, content: bytes, accepted: bool) -> None:
    staging = tmp_path / "staging"
    control = staging / "DEBIAN" / "control"
    control.parent.mkdir(parents=True)
    control.write_text(
        "Package: open40vpn-test\nVersion: 1\nArchitecture: all\n"
        "Maintainer: Test <test@example.invalid>\nDescription: Synthetic fixture\n",
        encoding="utf-8",
    )
    payload = staging / path
    payload.parent.mkdir(parents=True)
    payload.write_bytes(content)
    deb = tmp_path / "test.deb"
    subprocess.run(["dpkg-deb", "--build", str(staging), str(deb)], check=True)
    result = subprocess.run(
        ["bash", str(ROOT / "scripts/inspect-deb.sh"), str(deb)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode == 0) == accepted, result.stdout + result.stderr
