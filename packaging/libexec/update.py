#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Unprivileged interactive updater; APT alone performs privileged install."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = "https://api.github.com/repos/themehdi/Open40VPN"
RAW = "https://raw.githubusercontent.com/themehdi/Open40VPN"
MAX_PACKAGE = 200 * 1024 * 1024


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "Open40VPN-updater"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise RuntimeError("Download exceeds size limit.")
    return data


def run(*argv):
    subprocess.run(argv, check=True)


def output(*argv):
    return subprocess.check_output(argv, text=True).strip()


def target():
    values = {}
    for line in Path("/etc/os-release").read_text().splitlines():
        if "=" in line:
            key, value = line.split("=", 1)
            values[key] = value.strip('"')
    result = values.get("ID", "") + "-" + values.get("VERSION_ID", "")
    if result not in {"ubuntu-24.04", "ubuntu-26.04", "debian-13"}:
        raise RuntimeError("Unsupported distribution.")
    if output("dpkg", "--print-architecture") != "amd64":
        raise RuntimeError("Unsupported architecture.")
    return result


def wait_for_exit(pid):
    for _ in range(120):
        if not Path(f"/proc/{pid}").exists():
            return
        time.sleep(0.5)
    raise RuntimeError("Application did not exit. No update installed.")


def ensure_idle():
    pattern = (
        r"^([^ ]*/)?python[0-9.]* +-m +open40vpn( |$)"
        r"|^([^ ]*/)?python[0-9.]* +/usr/libexec/open40vpn/vpn-helper( |$)"
        r"|^/usr/libexec/open40vpn/(vpn-helper|openfortivpn)( |$)"
    )
    result = subprocess.run(["sudo", "pgrep", "-A", "-f", pattern], check=False)
    if result.returncode != 1:
        raise RuntimeError("Application/helper running or process check failed.")
    for path in (
        "/run/charon.fvl.conf", "/run/charon.fvl.pid", "/run/charon.fvl.vici",
        "/run/charon.fvl.dns", "/run/charon.fvl.gwroute",
        "/run/openfortivpn.fvl.dns", "/run/openfortivpn.fvl.lan-dns",
    ):
        result = subprocess.run(["sudo", "test", "-e", path], check=False)
        if result.returncode != 1:
            raise RuntimeError("Private VPN state remains; recover/disconnect first.")


def install_stable(version, distro, directory):
    release = json.loads(fetch(f"{ROOT}/releases/tags/v{version}", 2_000_000))
    if release.get("draft") or release.get("prerelease"):
        raise RuntimeError("Not a stable release.")
    if release.get("tag_name") != f"v{version}":
        raise RuntimeError("Release version mismatch.")
    names = [f"open40vpn_{version}-1_{distro}_amd64.deb"]
    if distro == "ubuntu-24.04":
        names.append(f"open40vpn_{version}-1_amd64.deb")
    asset = next((a for a in release.get("assets", []) if a.get("name") in names), None)
    if asset is None:
        raise RuntimeError("No matching binary. Select Development to build locally.")
    name = asset["name"]
    url = f"https://github.com/themehdi/Open40VPN/releases/download/v{version}/{name}"
    if asset.get("browser_download_url") != url:
        raise RuntimeError("Unexpected asset URL.")
    digest = asset.get("digest", "")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise RuntimeError("Release has no GitHub SHA-256 asset digest; refusing installation.")
    data = fetch(url, MAX_PACKAGE)
    if hashlib.sha256(data).hexdigest() != digest[7:]:
        raise RuntimeError("Package digest mismatch.")
    package = directory / name
    package.write_bytes(data)
    for field, expected in (
        ("Package", "open40vpn"), ("Version", f"{version}-1"),
        ("Architecture", "amd64"), ("X-Open40VPN-Target", distro),
    ):
        if output("dpkg-deb", "-f", str(package), field) != expected:
            raise RuntimeError(f"Package {field} mismatch.")
    ensure_idle()
    run("sudo", "apt-get", "-o", "DPkg::Lock::Timeout=300", "--no-remove",
        "install", str(package))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--channel", choices=["stable", "development"], required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--revision", default="")
    parser.add_argument("--wait-pid", type=int, required=True)
    args = parser.parse_args()
    if os.geteuid() == 0 or args.wait_pid <= 1:
        raise RuntimeError("Run from an ordinary desktop session.")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", args.version):
        raise RuntimeError("Invalid version.")
    distro = target()
    wait_for_exit(args.wait_pid)
    installed = output("dpkg-query", "-W", "-f=${Version}", "open40vpn")
    run("dpkg", "--compare-versions", f"{args.version}-1", "gt", installed)
    run("sudo", "-v")
    ensure_idle()
    with tempfile.TemporaryDirectory(prefix="open40vpn-update-") as tmp:
        directory = Path(tmp)
        if args.channel == "stable":
            install_stable(args.version, distro, directory)
        else:
            if not re.fullmatch(r"[0-9a-f]{40}", args.revision):
                raise RuntimeError("Invalid source revision.")
            version_file = fetch(f"{RAW}/{args.revision}/pyproject.toml", 100_000)
            expected = f'version = "{args.version}"'.encode()
            if expected not in version_file.splitlines():
                raise RuntimeError("Source version mismatch.")
            script = directory / "install.sh"
            script.write_bytes(fetch(f"{RAW}/{args.revision}/install.sh", 200_000))
            run("bash", str(script), "--source", "--revision", args.revision, "--experimental")
    actual = output("dpkg-query", "-W", "-f=${Version}", "open40vpn")
    if actual != f"{args.version}-1":
        raise RuntimeError("Installed version differs from requested update.")
    print("Update complete. Starting Open40VPN.")
    subprocess.Popen(["/usr/bin/open40vpn"], start_new_session=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Update stopped: {exc}")
        try:
            input("Press Enter to close.")
        except EOFError:
            pass
        raise SystemExit(1)
