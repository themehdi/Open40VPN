# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Shared IPsec Connect routing for Connection page, Profiles page, and tray."""

from __future__ import annotations

from PySide6.QtWidgets import QWidget

from open40vpn.gui.ipsec_credentials_dialog import (
    prompt_ipsec_credentials,
    prompt_ipsec_tunnel_psk,
)
from open40vpn.gui.openconnect_credentials_dialog import prompt_openconnect_credentials
from open40vpn.profiles.manager import ProfileManager
from open40vpn.profiles.model import ConnectionProfile
from open40vpn.system.psk_store import PskStore
from open40vpn.vpn.ipsec.secrets import IpsecCredentials
from open40vpn.vpn.openconnect import OpenConnectCredentials


def collect_ipsec_connect_credentials(
    profile: ConnectionProfile,
    *,
    parent: QWidget | None,
    psk_store: PskStore | None,
    manager: ProfileManager | None,
) -> tuple[bool, IpsecCredentials | OpenConnectCredentials | None]:
    """Return ``(proceed, credentials)`` for an IPsec Connect click.

    IKEv2 SSO/SAML asks only for a missing tunnel PSK. It never opens the
    legacy PSK/XAuth dialog. IKEv1 PSK+XAuth still uses that dialog.
    ``proceed`` is False when the user cancels.
    """
    if profile.uses_openconnect():
        credentials = prompt_openconnect_credentials(profile, parent=parent)
        return credentials is not None, credentials
    if not profile.is_ipsec():
        return True, None
    if profile.is_ipsec_saml_preauth():
        credentials = prompt_ipsec_tunnel_psk(
            profile,
            parent=parent,
            psk_store=psk_store,
        )
        if credentials is None:
            return False, None
        return True, credentials
    credentials = prompt_ipsec_credentials(
        profile,
        parent=parent,
        psk_store=psk_store,
        manager=manager,
    )
    if credentials is None:
        return False, None
    return True, credentials
