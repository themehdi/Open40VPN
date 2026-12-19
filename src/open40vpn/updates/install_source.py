# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Read-only local install/APT context. Never upgrades packages."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from open40vpn import __version__
from open40vpn.diagnostics.platform_info import (
    package_format,
    query_dpkg_version,
    query_portage_version,
    query_rpm_version,
)
from open40vpn.helper.protocol import HELPER_VERSION, PROTOCOL_VERSION
from open40vpn.metadata import INSTALLED_LAUNCHER_PATH
from open40vpn.updates.checker import UpdateCheckResult
from open40vpn.updates.semver import compare_semver, parse_semver

PACKAGE_NAME = "open40vpn"
APT_SOURCE_PATH = Path("/etc/apt/sources.list.d/open40vpn.sources")
PACKAGED_VENV_PREFIX = "/usr/lib/open40vpn/"
APT_UPGRADE_COMMANDS = "sudo apt update\nsudo apt install --only-upgrade open40vpn"
NO_SELF_UPDATE_NOTE = "Updates require confirmation and administrator authorization."

InstallMethod = Literal["apt", "deb", "rpm", "portage", "source"]


@dataclass(frozen=True)
class InstallInfo:
    """Safe-to-display installation context. No VPN identifiers."""

    application: str
    debian_version: str
    apt_candidate: str
    method: InstallMethod
    apt_source_present: bool
    helper_expected: str = HELPER_VERSION
    protocol: int = PROTOCOL_VERSION
    rpm_version: str = ""
    native_format: str = "deb"
    portage_version: str = ""

    def method_label(self) -> str:
        if self.method == "apt":
            return "APT"
        if self.method == "deb":
            return "Debian package"
        if self.method == "rpm":
            return "RPM package"
        if self.method == "portage":
            return "Portage package"
        return "source"

    def package_label(self) -> str:
        if self.native_format == "rpm" or self.method == "rpm":
            return f"RPM package: {self.rpm_version or 'not installed as an RPM package'}"
        if self.native_format == "portage" or self.method == "portage":
            version = self.portage_version or "not installed as a Portage package"
            return f"Portage package: {version}"
        return f"Debian package: {self.debian_version or 'not installed as a Debian package'}"


def detect_install_info(
    *,
    application: str | None = None,
    debian_version: str | None = None,
    rpm_version: str | None = None,
    portage_version: str | None = None,
    module_path: str | None = None,
    apt_candidate: str | None = None,
    apt_source_present: bool | None = None,
    executable: str | None = None,
    launcher_path: str = INSTALLED_LAUNCHER_PATH,
    apt_source_path: Path = APT_SOURCE_PATH,
) -> InstallInfo:
    """Inspect local packaging without privilege or network."""
    app = application if application is not None else __version__
    native = package_format()
    if portage_version is not None:
        native = "portage"
    elif rpm_version is not None:
        native = "rpm"
    elif debian_version is not None:
        native = "deb"
    packaged = _looks_packaged(executable=executable, launcher_path=launcher_path)
    if native == "portage":
        version = (
            portage_version
            if portage_version is not None
            else query_portage_version("net-vpn/open40vpn")
        )
        # A system interpreter alone does not mean a development checkout is packaged.
        location = Path(module_path or __file__).resolve()
        system_module = (
            (location.is_relative_to("/usr/lib") or location.is_relative_to("/usr/lib64"))
            and "site-packages" in location.parts
            and "open40vpn" in location.parts
        )
        return InstallInfo(
            application=app,
            debian_version="",
            apt_candidate="",
            method="portage" if system_module and version else "source",
            apt_source_present=False,
            native_format="portage",
            portage_version=version,
        )
    if native == "rpm":
        version = rpm_version if rpm_version is not None else query_rpm_version(PACKAGE_NAME)
        return InstallInfo(
            application=app,
            debian_version="",
            apt_candidate="",
            method="rpm" if packaged and version else "source",
            apt_source_present=False,
            rpm_version=version,
            native_format="rpm",
        )
    dpkg = debian_version if debian_version is not None else query_dpkg_version(PACKAGE_NAME)
    source_present = (
        apt_source_present
        if apt_source_present is not None
        else _apt_source_exists(apt_source_path)
    )
    candidate = apt_candidate if apt_candidate is not None else query_apt_candidate(PACKAGE_NAME)
    if packaged and dpkg and source_present:
        method: InstallMethod = "apt"
    elif packaged and dpkg:
        method = "deb"
    else:
        method = "source"
    return InstallInfo(
        application=app,
        debian_version=dpkg,
        apt_candidate=candidate,
        method=method,
        apt_source_present=source_present,
    )


def query_apt_candidate(package: str) -> str:
    """Return the APT Candidate version, or empty when unknown."""
    installed, candidate = query_apt_policy(package)
    del installed
    if candidate in {"", "(none)"}:
        return ""
    return candidate


def query_apt_policy(package: str) -> tuple[str, str]:
    """Return ``(Installed, Candidate)`` from ``apt-cache policy``. Read-only."""
    if not package or any(ch in package for ch in " \t\n/;|&"):
        return "", ""
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    try:
        completed = subprocess.run(  # noqa: S603 — argv list, shell False
            ["apt-cache", "policy", package],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
            shell=False,
            env=env,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "", ""
    if completed.returncode != 0:
        return "", ""
    return parse_apt_policy(completed.stdout or "")


def parse_apt_policy(text: str) -> tuple[str, str]:
    """Parse ``apt-cache policy`` C-locale output."""
    installed = ""
    candidate = ""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("Installed:"):
            installed = stripped.split(":", 1)[1].strip()
        elif stripped.startswith("Candidate:"):
            candidate = stripped.split(":", 1)[1].strip()
    if installed == "(none)":
        installed = ""
    if candidate == "(none)":
        candidate = ""
    return installed, candidate


def debian_upstream_version(value: str) -> str:
    """Return the X.Y.Z upstream from a Debian ``X.Y.Z-N`` version."""
    text = str(value or "").strip()
    if not text or text == "(none)":
        return ""
    upstream = text.split("-", 1)[0]
    if parse_semver(upstream) is None:
        return ""
    return upstream


def format_update_status(result: UpdateCheckResult, info: InstallInfo) -> str:
    """User-facing update text. Errors never become update-available."""
    lines: list[str] = []
    if result.status == "up_to_date":
        lines.append("Up to date")
    elif result.status == "update_available" and result.latest:
        lines.append("Update available")
        lines.append(f"Installed: {result.installed}")
        lines.append(f"Available: {result.latest}")
    else:
        lines.append("Unable to check for updates")
    if info.debian_version or info.rpm_version or info.portage_version:
        lines.append(info.package_label())
    if info.apt_candidate:
        lines.append(f"APT candidate: {info.apt_candidate}")
    lines.append(f"Install method: {info.method_label()}")
    lines.extend(format_update_instructions(result, info).splitlines())
    return "\n".join(line for line in lines if line)


def format_update_instructions(result: UpdateCheckResult, info: InstallInfo) -> str:
    """Copyable instructions. Never executed by the application."""
    if result.status != "update_available" or not result.latest:
        return NO_SELF_UPDATE_NOTE
    parts = [NO_SELF_UPDATE_NOTE]
    github_newer_than_candidate = _github_newer_than_debian(result.latest, info.apt_candidate)
    if info.method == "apt":
        parts.append("Install with:")
        parts.append(APT_UPGRADE_COMMANDS)
        if github_newer_than_candidate and info.apt_candidate:
            parts.append(
                f"GitHub has {result.latest}; the APT candidate is still {info.apt_candidate}."
            )
    elif info.method == "deb":
        parts.append(
            "Use Download & Install Update. Stable builds use verified GitHub Releases; "
            "development builds compile locally. No uninstall is required."
        )
    elif info.method == "rpm":
        parts.append(
            "Use Download & Install Update. Stable releases use a verified matching Fedora "
            "or Rocky RPM and DNF; development builds compile locally. Disconnect first. "
            "No uninstall or automatic strongSwan change is required."
        )
    elif info.method == "portage":
        parts.append(
            "Gentoo upgrades are manual: use the matching Open40VPN Portage installer "
            "after disconnecting and quitting. Do not install RPM or Debian packages."
        )
    else:
        parts.append(
            "You are running from source. A newer GitHub release exists; "
            "this checkout is not upgraded by the system package manager."
        )
    return "\n".join(parts)


def _github_newer_than_debian(latest: str, debian_version: str) -> bool:
    upstream = debian_upstream_version(debian_version)
    if not upstream:
        return False
    order = compare_semver(upstream, latest)
    return order is not None and order < 0


def _looks_packaged(*, executable: str | None, launcher_path: str) -> bool:
    python = executable if executable is not None else sys.executable
    if python.startswith(PACKAGED_VENV_PREFIX):
        return True
    try:
        if (
            launcher_path
            and Path(launcher_path).is_file()
            and os.path.realpath(python) == os.path.realpath(launcher_path)
        ):
            return True
    except OSError:
        return False
    return False


def _apt_source_exists(path: Path) -> bool:
    try:
        return path.is_file()
    except OSError:
        return False
