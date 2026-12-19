# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Profile-aware openfortivpn argv wrapper.

Command construction primitives live in ``open40vpn.command`` so the
privileged helper can import them without loading VpnBackend or Qt.
"""

from __future__ import annotations

from open40vpn.command import (
    OPENFORTIVPN_NAME,
    CommandConstructionError,
    assert_argv_is_controlled,
    build_openfortivpn_argv,
    is_openfortivpn_executable,
)
from open40vpn.profiles.model import ConnectionProfile

_assert_argv_is_controlled = assert_argv_is_controlled

__all__ = [
    "OPENFORTIVPN_NAME",
    "CommandConstructionError",
    "assert_argv_is_controlled",
    "build_connect_argv",
    "build_openfortivpn_argv",
    "is_openfortivpn_executable",
]


def build_connect_argv(
    profile: ConnectionProfile,
    executable: str,
    *,
    saml: bool = False,
    trusted_cert_sha256: str | None = None,
) -> list[str]:
    """Return a list argv for *profile*. Never a shell command string."""
    if profile.is_ipsec():
        raise CommandConstructionError("openfortivpn argv is not used for IPsec profiles")
    return build_openfortivpn_argv(
        executable=executable,
        gateway=profile.gateway,
        port=profile.port,
        saml=saml,
        trusted_cert_sha256=trusted_cert_sha256,
    )
