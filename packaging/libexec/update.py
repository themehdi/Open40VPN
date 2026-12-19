#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Unprivileged interactive updater; only the native package manager uses sudo.

Keep this runner compatible with the system Python on EL9 (Python 3.9).
"""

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
DEB_TARGETS = {"ubuntu-24.04", "ubuntu-26.04", "debian-13"}
RPM_RELEASES = {"fedora-44": "1.fc44", "rocky-9": "1.el9", "rocky-10": "1.el10"}
RPM_IDENTITY = "%{NAME}\n%{VERSION}\n%{RELEASE}\n%{ARCH}\n"
SEMVER = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
# Anchored executable/module tokens, including native console scripts and
# isolated helper shebangs. Never match sudo/pgrep wrappers or this runner.
APP_PATTERN = (
    r"^([^[:space:]]*/)?(open40vpn|open40vpn-gui|open40vpn-helper)([[:space:]]|$)"
    r"|^([^[:space:]]*/)?python([0-9]+(\.[0-9]+)*)?[[:space:]]+"
    r"(-[A-Za-z]+[[:space:]]+)*"
    r"(-m[[:space:]]+open40vpn(\.helper\.main|\.app)?([[:space:]]|$)"
    r"|([^[:space:]]*/)?(open40vpn|open40vpn-gui|open40vpn-helper)([[:space:]]|$)"
    r"|/usr/libexec/open40vpn/vpn-helper([[:space:]]|$))"
    r"|^/usr/libexec/open40vpn/(vpn-helper|openfortivpn)([[:space:]]|$)"
    r"|^([^[:space:]]*/)?pkexec[[:space:]]+/usr/libexec/open40vpn/vpn-helper([[:space:]]|$)"
)


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "Open40VPN-updater"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if not response.geturl().startswith("https://"):
            raise RuntimeError("Insecure download redirect.")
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
    distro = values.get("ID", "")
    version = values.get("VERSION_ID", "")
    if distro == "rocky":
        version = version.split(".", 1)[0]
    result = f"{distro}-{version}"
    if result in DEB_TARGETS:
        arch = output("dpkg", "--print-architecture")
        expected = "amd64"
    elif result in RPM_RELEASES:
        arch = output("rpm", "--eval", "%{_arch}")
        expected = "x86_64"
    else:
        raise RuntimeError("Unsupported distribution.")
    if arch != expected:
        raise RuntimeError("Unsupported architecture.")
    return result


def wait_for_exit(pid):
    for _ in range(120):
        if not Path(f"/proc/{pid}").exists():
            return
        time.sleep(0.5)
    raise RuntimeError("Application did not exit. No update installed.")


def ensure_idle():
    # Rocky 9's procps does not support -A. Anchored patterns are safe without it.
    help_text = output("pgrep", "--help")
    options = ["-A"] if "--ignore-ancestors" in help_text else []
    result = subprocess.run(["sudo", "pgrep", *options, "-f", APP_PATTERN], check=False)
    if result.returncode != 1:
        raise RuntimeError("Application/helper running or process check failed.")
    for path in (
        "/run/charon.fvl.conf", "/run/charon.fvl.pid", "/run/charon.fvl.vici",
        "/run/charon.fvl.dns", "/run/charon.fvl.gwroute", "/run/charon.fvl.license-info",
        "/run/openfortivpn.fvl.dns", "/run/openfortivpn.fvl.lan-dns",
        "/etc/swanctl/open40vpn", "/usr/lib/open40vpn/dev-src",
        "/usr/libexec/open40vpn/vpn-helper.released",
    ):
        for check in ("-e", "-L"):
            result = subprocess.run(["sudo", "test", check, path], check=False)
            if result.returncode == 0:
                raise RuntimeError(
                    f"Private VPN or development state remains at {path}; "
                    "disconnect and recover first. No state was removed."
                )
            if result.returncode != 1:
                raise RuntimeError(f"Could not check recovery state at {path}; update stopped.")


def package_names(version, distro):
    if not SEMVER.fullmatch(version):
        raise RuntimeError("Invalid version.")
    if distro in RPM_RELEASES:
        return [f"open40vpn-{version}-{RPM_RELEASES[distro]}.x86_64.rpm"]
    if distro not in DEB_TARGETS:
        raise RuntimeError("Unsupported distribution.")
    names = [f"open40vpn_{version}-1_{distro}_amd64.deb"]
    if distro == "ubuntu-24.04":
        names.append(f"open40vpn_{version}-1_amd64.deb")
    return names


def rpm_identity(*args):
    fields = output("rpm", "--qf", RPM_IDENTITY, *args).splitlines()
    if len(fields) != 4 or fields[0] != "open40vpn" or fields[3] != "x86_64":
        raise RuntimeError("RPM package identity mismatch.")
    if not SEMVER.fullmatch(fields[1]):
        raise RuntimeError("RPM version is invalid.")
    return tuple(fields)


def ensure_newer(version, distro):
    if not SEMVER.fullmatch(version):
        raise RuntimeError("Invalid update version.")
    if distro in RPM_RELEASES:
        installed = rpm_identity("-q", "open40vpn")
        # Earlier experimental RPM revisions use the same upstream version format.
        if tuple(map(int, version.split("."))) <= tuple(map(int, installed[1].split("."))):
            raise RuntimeError("Requested RPM is not a newer application version.")
    else:
        installed = output("dpkg-query", "-W", "-f=${Version}", "open40vpn")
        run("dpkg", "--compare-versions", f"{version}-1", "gt", installed)


def validate_rpm(package, version, distro):
    expected = ("open40vpn", version, RPM_RELEASES[distro], "x86_64")
    if rpm_identity("-qp", str(package)) != expected:
        raise RuntimeError("RPM version, distribution, or architecture mismatch.")
    # The application plugin links against the native strongSwan ABI. Do not
    # permit DNF to change the host's VPN backend to satisfy a different build.
    native = output("rpm", "-q", "--qf", "%{EPOCHNUM}:%{VERSION}-%{RELEASE}", "strongswan")
    allowed = {f"strongswan = {native}"}
    if native.startswith("0:"):
        allowed.add(f"strongswan = {native[2:]}")
    requires = output("rpm", "-qpR", str(package)).splitlines()
    pinned = {line for line in requires if line.startswith("strongswan = ")}
    if len(pinned) != 1 or not pinned.issubset(allowed):
        raise RuntimeError(
            "RPM requires a different strongSwan version. "
            "Use the matching source installer; the native VPN backend was not changed."
        )
    return native


def ensure_ike_idle():
    if output("sudo", "ss", "-Hlunp", "( sport = :500 or sport = :4500 )"):
        raise RuntimeError("UDP 500/4500 are occupied. Resolve the VPN conflict manually.")


def verify_installed(version, distro):
    if distro in RPM_RELEASES:
        expected = ("open40vpn", version, RPM_RELEASES[distro], "x86_64")
        if rpm_identity("-q", "open40vpn") != expected:
            raise RuntimeError("Installed RPM differs from requested update.")
    elif output("dpkg-query", "-W", "-f=${Version}", "open40vpn") != f"{version}-1":
        raise RuntimeError("Installed version differs from requested update.")


def install_stable(version, distro, directory):
    names = package_names(version, distro)
    release = json.loads(fetch(f"{ROOT}/releases/tags/v{version}", 2_000_000))
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise RuntimeError("Not a stable release.")
    if release.get("tag_name") != f"v{version}":
        raise RuntimeError("Release version mismatch.")
    assets = release.get("assets", [])
    # Prefer the explicit distro package to the legacy Ubuntu-only alias.
    asset = next((a for name in names for a in assets if a.get("name") == name), None)
    if asset is None:
        raise RuntimeError("No matching binary. Select Development to build locally.")
    name = asset["name"]
    url = f"https://github.com/themehdi/Open40VPN/releases/download/v{version}/{name}"
    if asset.get("browser_download_url") != url:
        raise RuntimeError("Unexpected asset URL.")
    digest = asset.get("digest", "")
    if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise RuntimeError("Release has no GitHub SHA-256 asset digest; refusing installation.")
    print(f"Downloading verified {name}...", flush=True)
    data = fetch(url, MAX_PACKAGE)
    if hashlib.sha256(data).hexdigest() != digest[7:]:
        raise RuntimeError("Package digest mismatch.")
    package = directory / name
    package.write_bytes(data)
    if distro in RPM_RELEASES:
        native = validate_rpm(package, version, distro)
        ensure_newer(version, distro)
        ensure_idle()
        ensure_ike_idle()
        # Re-check immediately before the transaction and exclude strongSwan.
        if validate_rpm(package, version, distro) != native:
            raise RuntimeError("strongSwan changed during update.")
        run("sudo", "dnf", "--exclude=strongswan", "install", str(package))
        verify_installed(version, distro)
        if output("rpm", "-q", "--qf", "%{EPOCHNUM}:%{VERSION}-%{RELEASE}", "strongswan") != native:
            raise RuntimeError("Native strongSwan changed during installation.")
    else:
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
    if not SEMVER.fullmatch(args.version):
        raise RuntimeError("Invalid version.")
    distro = target()
    wait_for_exit(args.wait_pid)
    ensure_newer(args.version, distro)
    run("sudo", "-v")
    ensure_idle()
    if distro in RPM_RELEASES:
        ensure_ike_idle()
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
    verify_installed(args.version, distro)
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
