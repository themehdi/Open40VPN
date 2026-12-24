# SPDX-License-Identifier: GPL-3.0-or-later
"""Construct a fixed, root-approved OpenConnect command; do not accept arbitrary options."""

from __future__ import annotations

import ipaddress
import os
import stat
import tempfile
from pathlib import Path

from open40vpn.helper.protocol import HelperError
from open40vpn.helper.validation import validate_gateway, validate_port
from open40vpn.vpn.openconnect import OpenConnectCredentials, valid_credentials

OPENCONNECT_PATHS = ("/usr/sbin/openconnect", "/usr/bin/openconnect")
VPNC_SCRIPT_PATHS = ("/usr/share/vpnc-scripts/vpnc-script", "/etc/vpnc/vpnc-script")
OPENCONNECT_ENV = {
    "PATH": "/usr/sbin:/usr/bin:/sbin:/bin",
    "HOME": "/root",
    "LANG": "C",
    "LC_ALL": "C",
}


def _trusted_system_file(path: str) -> bool:
    """Accept only a root-owned executable in root-owned, non-writable directories."""
    try:
        target = Path(path).resolve(strict=True)
        info = target.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            return False
        if not info.st_mode & 0o111:
            return False
        for directory in {*target.parents, *Path(path).parents}:
            info = directory.stat()
            if not stat.S_ISDIR(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
                return False
        return True
    except (OSError, RuntimeError):
        return False


def resolve_openconnect() -> tuple[str, str]:
    executable = next((p for p in OPENCONNECT_PATHS if _trusted_system_file(p)), None)
    script = next((p for p in VPNC_SCRIPT_PATHS if _trusted_system_file(p)), None)
    if executable is None or script is None:
        raise HelperError(
            "OPENCONNECT_MISSING",
            "Install the distribution's openconnect and vpnc-script packages, then retry.",
        )
    return executable, script


def create_username_config(
    credentials: OpenConnectCredentials, *, directory: Path = Path("/run")
) -> Path:
    """Keep the username out of process arguments; password is delivered via stdin."""
    if not valid_credentials(credentials.username, credentials.password):
        raise HelperError("OPENCONNECT_CREDENTIALS", "Enter a valid username and password.")
    fd, path = tempfile.mkstemp(prefix="open40vpn-openconnect-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write("user=" + credentials.username.strip() + "\n")
        return Path(path)
    except BaseException:
        Path(path).unlink(missing_ok=True)
        raise


def build_openconnect_argv(
    executable: str, script: str, config: Path, gateway: str, port: int
) -> list[str]:
    if executable not in OPENCONNECT_PATHS or script not in VPNC_SCRIPT_PATHS:
        raise HelperError("INVALID_EXECUTABLE", "OpenConnect or VPN script is not approved.")
    host = validate_gateway(gateway)
    port = validate_port(port)
    try:
        if ipaddress.ip_address(host.strip("[]")).version == 6:
            host = "[" + host.strip("[]") + "]"
    except ValueError:
        pass
    # OpenConnect uses DTLS automatically, and falls back to TLS if unavailable.
    # Do not pass --no-dtls, --no-cert-check, credentials, or arbitrary script paths.
    return [
        executable,
        "--protocol=fortinet",
        "--non-inter",
        "--passwd-on-stdin",
        f"--config={config}",
        f"--script={script}",
        "--no-proxy",
        f"https://{host}:{port}",
    ]
