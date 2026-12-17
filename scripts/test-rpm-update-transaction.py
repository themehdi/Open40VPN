#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Feed a candidate RPM to the installed updater in a disposable CI container.

Only the unpublished GitHub response and DNF's interactive confirmation are
substituted. Identity checks, idle guards, native ABI checks and DNF's upgrade
are real. Run as the ordinary CI desktop user.
"""

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    assert os.geteuid() != 0
    rpmfile = Path(sys.argv[1]).resolve(strict=True)
    runner = Path("/usr/libexec/open40vpn/update.py")
    spec = importlib.util.spec_from_file_location("installed_updater", runner)
    assert spec is not None and spec.loader is not None
    updater = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(updater)
    distro = updater.target()
    version = subprocess.check_output(
        ["rpm", "-qp", "--qf", "%{VERSION}", str(rpmfile)], text=True
    )
    app_before = updater.rpm_identity("-q", "open40vpn")
    assert app_before[1] == "0.0.0", app_before
    native_before = updater.output("rpm", "-q", "strongswan")
    data = rpmfile.read_bytes()
    name = updater.package_names(version, distro)[0]
    assert name == rpmfile.name
    url = f"https://github.com/themehdi/Open40VPN/releases/download/v{version}/{name}"
    release = json.dumps(
        {
            "tag_name": f"v{version}",
            "draft": False,
            "prerelease": False,
            "assets": [
                {"name": name, "browser_download_url": url,
                 "digest": "sha256:" + hashlib.sha256(data).hexdigest()}
            ],
        }
    ).encode()

    def fetch(address, limit):
        if address == f"{updater.ROOT}/releases/tags/v{version}":
            response = release
        elif address == url:
            response = data
        else:
            raise AssertionError(f"Unexpected URL: {address}")
        assert len(response) <= limit
        return response

    original_run = updater.run
    transactions = []

    def confirm_dnf(*argv):
        if argv[:4] != ("sudo", "dnf", "--exclude=strongswan", "install"):
            return original_run(*argv)
        transactions.append(argv)
        subprocess.run([*argv[:2], "-y", *argv[2:]], check=True)

    updater.fetch = fetch
    updater.run = confirm_dnf
    updater.ensure_newer(version, distro)
    updater.ensure_idle()
    updater.ensure_ike_idle()
    profile = Path.home() / ".config/open40vpn/profiles.json"
    profile.parent.mkdir(parents=True, exist_ok=True)
    profile.write_text("ci-profile-retained\n")
    with tempfile.TemporaryDirectory(prefix="open40vpn-ci-update-") as tmp:
        updater.install_stable(version, distro, Path(tmp))
    updater.verify_installed(version, distro)
    assert len(transactions) == 1
    assert updater.output("rpm", "-q", "strongswan") == native_before
    assert profile.read_text() == "ci-profile-retained\n"
    print(f"Real DNF updater transaction passed on {distro}; profiles and native ABI retained.")


if __name__ == "__main__":
    main()
