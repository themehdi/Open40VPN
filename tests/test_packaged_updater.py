# SPDX-License-Identifier: GPL-3.0-or-later
"""Stable updater contract tests; never execute APT or access the network."""

import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "packaged_updater", ROOT / "packaging/libexec/update.py"
)
assert SPEC is not None and SPEC.loader is not None
UPDATER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(UPDATER)

VERSION = "2.5.3"
TARGETS = ("ubuntu-24.04", "debian-13", "ubuntu-26.04")
PACKAGE = b"mock package bytes"


def asset(target):
    suffix = f"_{target}" if target else ""
    name = f"open40vpn_{VERSION}-1{suffix}_amd64.deb"
    return {
        "name": name,
        "browser_download_url": (
            f"https://github.com/themehdi/Open40VPN/releases/download/v{VERSION}/{name}"
        ),
        "digest": f"sha256:{hashlib.sha256(PACKAGE).hexdigest()}",
    }


class StableUpdaterTests(unittest.TestCase):
    def install(self, distro, assets, *, package=PACKAGE, metadata_target=None):
        release = {
            "tag_name": f"v{VERSION}",
            "draft": False,
            "prerelease": False,
            "assets": assets,
        }

        def fetch(url, limit):
            if url.endswith(f"/releases/tags/v{VERSION}"):
                return json.dumps(release).encode()
            self.downloads.append(url)
            return package

        def output(*args):
            return {
                "Package": "open40vpn",
                "Version": f"{VERSION}-1",
                "Architecture": "amd64",
                "X-Open40VPN-Target": metadata_target or distro,
            }[args[-1]]

        self.downloads = []
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(UPDATER, "fetch", side_effect=fetch),
            patch.object(UPDATER, "output", side_effect=output),
            patch.object(UPDATER, "ensure_idle"),
            patch.object(UPDATER, "run") as run,
        ):
            self.run_mock = run
            UPDATER.install_stable(VERSION, distro, Path(tmp))
            installed = run.call_args.args
            self.assertEqual(installed[:2], ("sudo", "apt-get"))
            self.assertIn("--no-remove", installed)
            return Path(installed[-1]).name

    def test_selects_each_distribution(self):
        assets = [asset(target) for target in TARGETS]
        for target in TARGETS:
            with self.subTest(target=target):
                self.assertEqual(self.install(target, assets), asset(target)["name"])
                self.assertEqual(self.downloads, [asset(target)["browser_download_url"]])

    def test_legacy_package_is_only_for_ubuntu_24_04(self):
        self.assertEqual(self.install("ubuntu-24.04", [asset(None)]), asset(None)["name"])
        for target in ("debian-13", "ubuntu-26.04"):
            with self.subTest(target=target):
                with self.assertRaisesRegex(RuntimeError, "No matching binary"):
                    self.install(target, [asset(None)])
                self.run_mock.assert_not_called()
                self.assertEqual(self.downloads, [])

    def test_rejects_wrong_target_before_installing(self):
        with self.assertRaisesRegex(RuntimeError, "Package X-Open40VPN-Target mismatch"):
            self.install("debian-13", [asset("debian-13")], metadata_target="ubuntu-24.04")
        self.run_mock.assert_not_called()

    def test_rejects_corrupted_download_before_installing(self):
        with self.assertRaisesRegex(RuntimeError, "Package digest mismatch"):
            self.install("debian-13", [asset("debian-13")], package=b"corrupted")
        self.run_mock.assert_not_called()
