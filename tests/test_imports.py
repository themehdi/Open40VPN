# SPDX-License-Identifier: GPL-3.0-or-later
"""Package import tests. These tests must not access the network."""

from __future__ import annotations


def test_package_imports() -> None:
    import open40vpn

    assert open40vpn.__version__ == "2.7.3"
    assert open40vpn.APP_NAME == "Open40VPN"


def test_helper_protocol_version_unchanged() -> None:
    from open40vpn.helper.protocol import HELPER_VERSION

    assert HELPER_VERSION == "0.9.1"


def test_placeholder_packages_import() -> None:
    from open40vpn import (
        backup,
        desktop,
        diagnostics,
        metadata,
        profiles,
        runtime,
        system,
        updates,
        vpn,
    )
    from open40vpn.diagnostics import collector
    from open40vpn.helper import main as helper_main
    from open40vpn.profiles import manager
    from open40vpn.system import dependencies, privileges, psk_store
    from open40vpn.vpn import backend

    assert runtime.__doc__
    assert vpn.__doc__
    assert backend.__doc__
    assert helper_main.main is not None
    assert profiles.__doc__
    assert manager.__doc__
    assert system.__doc__
    assert privileges.__doc__
    assert dependencies.__doc__
    assert psk_store.PSK_SERVICE_NAME.startswith("com.open40vpn")
    assert diagnostics.__doc__
    assert metadata.PROJECT_URL.startswith("https://github.com/")
    assert metadata.LICENSE_SPDX == "GPL-3.0-or-later"
    assert desktop.__doc__
    assert collector.__doc__
    assert updates.check_for_update is not None
    assert backup.create_backup is not None
