# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Local platform facts for diagnostics. Does not dump the environment."""

from __future__ import annotations

import os
import platform
import re
import subprocess
from collections.abc import Callable
from pathlib import Path

from open40vpn.helper.handshake import HelperHelloResult, parse_helper_hello_output
from open40vpn.helper.protocol import INSTALLED_HELPER_PATH, PACKAGE_OPENFORTIVPN_PATH
from open40vpn.vpn.capabilities import query_openfortivpn_version
from open40vpn.vpn.ipsec.detect import discover_ipsec_backend

ReadText = Callable[[str], str]


def read_os_pretty_name(read_text: ReadText | None = None) -> str:
    """Return a short distribution label from ``/etc/os-release`` when present."""
    reader = read_text or _read_text
    try:
        text = reader("/etc/os-release")
    except OSError:
        return platform.system() or "unknown"
    for line in text.splitlines():
        if line.startswith("PRETTY_NAME="):
            return line.split("=", 1)[1].strip().strip('"')
    return platform.system() or "unknown"


def kernel_release() -> str:
    """Return the kernel release string."""
    return platform.release() or "unknown"


def architecture() -> str:
    """Return the hardware architecture."""
    return platform.machine() or "unknown"


def package_format() -> str:
    """Identify the package database used by the host distribution."""
    try:
        release = platform.freedesktop_os_release()
    except OSError:
        return "deb"
    ids = {release.get("ID", ""), *release.get("ID_LIKE", "").split()}
    if "gentoo" in ids:
        return "portage"
    return "rpm" if ids & {"fedora", "rhel", "rocky", "almalinux", "centos"} else "deb"


def _local_read(argv: list[str], *, timeout: int = 2) -> str:
    """Read a local command's stdout only on success; never use a shell."""
    try:
        completed = subprocess.run(  # noqa: S603 — argv list, shell False
            argv,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            shell=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if completed.returncode != 0:
        return ""
    return (completed.stdout or "").strip()


def query_dpkg_version(package: str) -> str:
    """Return an installed Debian package version without running VPN binaries."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.+:_-]*", package):
        return ""
    return _local_read(["dpkg-query", "-W", "-f=${Version}", package])


def _rpm_version(option: str, target: str) -> str:
    version = _local_read(["rpm", option, "--qf", "%{VERSION}-%{RELEASE}\n", "--", target])
    # A query matching several packages is ambiguous, not a valid version.
    return version if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.+:_~^-]*", version) else ""


def query_rpm_version(package: str) -> str:
    """Return the installed RPM version-release, never a repository candidate."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.+_-]*", package):
        return ""
    return _rpm_version("-q", package)


def query_portage_version(package: str) -> str:
    """Read an installed Gentoo CPV, not the newest repository version."""
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9+_-]*/[a-zA-Z0-9][a-zA-Z0-9+_-]*", package):
        return ""
    cpv = _local_read(["portageq", "best_version", "/", package], timeout=5)
    prefix = package + "-"
    if not cpv.startswith(prefix):
        return ""
    version = cpv[len(prefix) :]
    return version if re.fullmatch(r"[0-9][a-zA-Z0-9._-]*", version) else ""


def query_package_version(package: str) -> str:
    """Look up a package in the host's native package database."""
    native = package_format()
    if native == "portage":
        return query_portage_version(f"net-vpn/{package}")
    return query_rpm_version(package) if native == "rpm" else query_dpkg_version(package)


def installed_strongswan_version() -> str:
    return query_package_version("strongswan")


def installed_swanctl_version() -> str:
    """On Fedora the swanctl executable belongs to the strongSwan RPM."""
    native = package_format()
    if native == "portage":
        return installed_strongswan_version() if discover_ipsec_backend().swanctl_path else ""
    if native != "rpm":
        return query_dpkg_version("strongswan-swanctl")
    path = discover_ipsec_backend().swanctl_path
    if not path:
        return ""
    # Fedora's merged /usr/sbin may be a symlink to /usr/bin.
    return _rpm_version("-qf", path) or _rpm_version("-qf", os.path.realpath(path))


def installed_helper_hello() -> HelperHelloResult:
    """Read the installed helper's actual hello, unprivileged and without pkexec."""
    path = Path(INSTALLED_HELPER_PATH)
    if not path.is_file() or not os.access(path, os.X_OK):
        return parse_helper_hello_output()
    output = _local_read([INSTALLED_HELPER_PATH, "--version"], timeout=3)
    return parse_helper_hello_output(stdout=output)


def ssl_backend_label(*, version: str | None = None) -> str:
    """Return a short SSL backend line for About and diagnostics."""
    detected = (packaged_openfortivpn_version() if version is None else version).strip()
    if detected and detected != "not detected":
        return f"SSL backend: openfortivpn {detected}"
    return "SSL backend: openfortivpn (not detected)"


def packaged_openfortivpn_version() -> str:
    """Read the package-selected executable's actual version without starting a tunnel."""
    if not Path(PACKAGE_OPENFORTIVPN_PATH).is_file():
        return ""
    return query_openfortivpn_version(PACKAGE_OPENFORTIVPN_PATH) or ""


def ipsec_backend_label(*, version: str | None = None) -> str:
    """Return a short IPsec backend line from the native package database."""
    detected = (installed_strongswan_version() if version is None else version).strip()
    if detected and detected != "not detected":
        return f"IPsec backend: strongSwan {detected}"
    return "IPsec backend: strongSwan (not detected)"


def desktop_session_type() -> str:
    """Return X11 / Wayland / unknown from the session type only."""
    value = (os.environ.get("XDG_SESSION_TYPE") or "").strip().lower()
    if value in {"x11", "wayland", "tty", "unspecified"}:
        if value == "x11":
            return "X11"
        if value == "wayland":
            return "Wayland"
        return value
    return "unknown"


def authorization_session_summary(
    *,
    session_id: str | None = None,
    read_command: Callable[[list[str]], str] | None = None,
) -> str:
    """Report logind's session classification without usernames, IDs or hostnames."""
    value = os.environ.get("XDG_SESSION_ID", "") if session_id is None else session_id
    target = value if re.fullmatch(r"[A-Za-z0-9]+", value) else "self"
    reader = read_command or _local_read
    output = reader(
        [
            "loginctl",
            "show-session",
            target,
            "-p",
            "Remote",
            "-p",
            "Active",
            "-p",
            "Service",
            "-p",
            "Seat",
        ]
    )
    fields = dict(line.split("=", 1) for line in output.splitlines() if "=" in line)
    remote = fields.get("Remote")
    service = fields.get("Service", "").lower()
    if service.startswith("xrdp"):
        location = "Remote (XRDP)"
    elif remote == "yes":
        location = "Remote"
    elif remote == "no" and fields.get("Seat"):
        location = "Local"
    elif remote == "no":
        location = "No local seat"
    else:
        location = "Unknown"
    active = fields.get("Active")
    active = active if active in {"yes", "no"} else "unknown"
    seat = ("assigned" if fields["Seat"] else "none") if "Seat" in fields else "unknown"
    return f"{location}; active={active}; seat={seat}"


def _read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")
