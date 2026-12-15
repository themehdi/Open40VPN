# SPDX-License-Identifier: GPL-3.0-or-later
"""Privileged helper CLI tests. Never run as root."""

from __future__ import annotations

from open40vpn.helper.handshake import parse_helper_hello_output
from open40vpn.helper.main import main
from open40vpn.helper.protocol import (
    CAPABILITY_IPSEC_IKEV2_EAP,
    HELPER_VERSION,
    PROTOCOL_VERSION,
)


def test_helper_version_flag(capsys) -> None:
    assert main(["--version"]) == 0
    parsed = parse_helper_hello_output(stdout=capsys.readouterr().out, returncode=0)
    assert parsed.status == "ok"
    assert parsed.helper_version == HELPER_VERSION
    assert parsed.protocol_version == PROTOCOL_VERSION
    assert CAPABILITY_IPSEC_IKEV2_EAP in parsed.capabilities


def test_helper_protocol_version_flag(capsys) -> None:
    assert main(["--protocol-version"]) == 0
    assert capsys.readouterr().out.strip() == str(PROTOCOL_VERSION)
