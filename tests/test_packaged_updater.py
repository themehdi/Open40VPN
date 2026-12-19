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


RPM_TARGETS = {
    "fedora-44": "1.fc44",
    "rocky-9": "1.el9",
    "rocky-10": "1.el10",
}


def rpm_asset(target):
    name = f"open40vpn-{VERSION}-{RPM_TARGETS[target]}.x86_64.rpm"
    return {
        "name": name,
        "browser_download_url": (
            f"https://github.com/themehdi/Open40VPN/releases/download/v{VERSION}/{name}"
        ),
        "digest": f"sha256:{hashlib.sha256(PACKAGE).hexdigest()}",
    }


class RPMUpdaterTests(unittest.TestCase):
    def install(
        self,
        distro,
        *,
        assets=None,
        package=PACKAGE,
        release=None,
        native=None,
        installed="2.5.2",
        required=None,
    ):
        expected = rpm_asset(distro)
        release_doc = {
            "tag_name": f"v{VERSION}",
            "draft": False,
            "prerelease": False,
            "assets": list(map(rpm_asset, RPM_TARGETS)) if assets is None else assets,
        }
        self.downloads = []
        self.native = "0:6.1.0-1.fc44" if native is None else native
        current = ["open40vpn", installed, "0.1.rpmtest.fc44", "x86_64"]

        def fetch(url, limit):
            if url.endswith(f"/releases/tags/v{VERSION}"):
                return json.dumps(release_doc).encode()
            self.downloads.append(url)
            return package

        def output(*args):
            if args[:2] == ("rpm", "--qf"):
                if "-qp" in args:
                    return "\n".join(
                        ["open40vpn", VERSION, release or RPM_TARGETS[distro], "x86_64"]
                    )
                return "\n".join(current)
            if args[:2] == ("rpm", "-qpR"):
                return required if required is not None else f"strongswan = {self.native}"
            if args[-1] == "strongswan":
                return self.native
            raise AssertionError(args)

        def run(*args):
            self.assertEqual(args[:4], ("sudo", "dnf", "--exclude=strongswan", "install"))
            current[1:3] = [VERSION, RPM_TARGETS[distro]]

        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.object(UPDATER, "fetch", side_effect=fetch),
            patch.object(UPDATER, "output", side_effect=output),
            patch.object(UPDATER, "ensure_idle"),
            patch.object(UPDATER, "ensure_ike_idle"),
            patch.object(UPDATER, "run", side_effect=run) as transaction,
        ):
            self.transaction = transaction
            UPDATER.install_stable(VERSION, distro, Path(tmp))
            self.assertEqual(Path(transaction.call_args.args[-1]).name, expected["name"])
            self.assertEqual(self.downloads, [expected["browser_download_url"]])

    def test_selects_fedora_and_both_rocky_majors(self):
        for target in RPM_TARGETS:
            with self.subTest(target=target):
                self.install(target)

    def test_accepts_epochless_zero_epoch_requirement(self):
        self.install("rocky-9", native="0:6.0.7-1.el9", required="strongswan = 6.0.7-1.el9")

    def test_missing_matching_rpm_never_falls_back_to_other_distro(self):
        with self.assertRaisesRegex(RuntimeError, "No matching binary"):
            self.install("rocky-10", assets=[rpm_asset("rocky-9"), asset("debian-13")])
        self.transaction.assert_not_called()
        self.assertEqual(self.downloads, [])

    def test_bad_rpm_hash_never_installs(self):
        with self.assertRaisesRegex(RuntimeError, "Package digest mismatch"):
            self.install("fedora-44", package=b"corrupted")
        self.transaction.assert_not_called()

    def test_rpm_metadata_cannot_disagree_with_filename(self):
        with self.assertRaisesRegex(RuntimeError, "RPM version, distribution"):
            self.install("rocky-10", release="1.el9")
        self.transaction.assert_not_called()

    def test_wrong_or_unpinned_native_abi_never_installs(self):
        for required in ("strongswan = 6.0.0-1.el9", "strongswan >= 6.0.0"):
            with self.subTest(required=required):
                with self.assertRaisesRegex(RuntimeError, "different strongSwan"):
                    self.install("rocky-9", required=required)
                self.transaction.assert_not_called()

    def test_downgrade_and_same_version_are_refused(self):
        for installed in (VERSION, "99.0.0"):
            with self.subTest(installed=installed):
                with self.assertRaisesRegex(RuntimeError, "not a newer"):
                    self.install("fedora-44", installed=installed)
                self.transaction.assert_not_called()

    def test_target_normalizes_rocky_minor_version(self):
        for version, expected in (("9.9", "rocky-9"), ("10.1", "rocky-10")):
            with (
                patch.object(Path, "read_text", return_value=f'ID=rocky\nVERSION_ID="{version}"'),
                patch.object(UPDATER, "output", return_value="x86_64"),
            ):
                self.assertEqual(UPDATER.target(), expected)

    def test_target_refuses_wrong_architecture(self):
        with (
            patch.object(Path, "read_text", return_value='ID=fedora\nVERSION_ID="44"'),
            patch.object(UPDATER, "output", return_value="aarch64"),
            self.assertRaisesRegex(RuntimeError, "Unsupported architecture"),
        ):
            UPDATER.target()


class RecoveryGuardTests(unittest.TestCase):
    def test_reports_the_path_that_blocks_the_update(self):
        state = "/run/charon.fvl.dns"

        def run(args, **kwargs):
            return type(
                "Result", (), {"returncode": 0 if args == ["sudo", "test", "-e", state] else 1}
            )()

        with (
            patch.object(UPDATER, "output", return_value=""),
            patch.object(UPDATER.subprocess, "run", side_effect=run),
            self.assertRaisesRegex(RuntimeError, state),
        ):
            UPDATER.ensure_idle()

    def test_failed_state_probe_is_not_treated_as_absent(self):
        def run(args, **kwargs):
            return type("Result", (), {"returncode": 2 if args[1] == "test" else 1})()

        with (
            patch.object(UPDATER, "output", return_value=""),
            patch.object(UPDATER.subprocess, "run", side_effect=run),
            self.assertRaisesRegex(
                RuntimeError, "Could not check recovery state at /run/charon.fvl.conf"
            ),
        ):
            UPDATER.ensure_idle()
