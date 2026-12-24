# SPDX-License-Identifier: GPL-3.0-or-later
"""Opt-in OpenConnect SSL VPN credentials and strictly parsed status reports."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class OpenConnectCredentials:
    username: str
    password: str

    def wipe(self) -> None:
        self.username = ""
        self.password = ""

    def __repr__(self) -> str:
        return "OpenConnectCredentials(username=***, password=***)"


def valid_credentials(username: object, password: object) -> bool:
    """A single-line username and password, bounded before writing a pipe."""

    def valid(value: object, limit: int) -> bool:
        return (
            isinstance(value, str)
            and bool(value)
            and not any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value)
            and len(value.encode("utf-8")) <= limit
        )

    return valid(username, 512) and bool(str(username).strip()) and valid(password, 4095)


# OpenConnect prints this after TUN/script setup and on SIGUSR1 statistics requests.
# Do not confuse the HTTPS authentication connection with the VPN data transport.
_STATUS = re.compile(
    r"Configured as [0-9A-Fa-f.:/ +]+, with SSL(?: \+ [A-Za-z0-9_-]+)? "
    r"(connected|disconnected) and DTLS(?: \+ [A-Za-z0-9_-]+)? "
    r"(established|connected|disconnected|disabled|in progress|unsuccessful|"
    r"connecting|failed|sleeping)\.?\s*"
)
_COUNTERS = re.compile(
    r"RX: \d{1,20} packets \((\d{1,20}) B\); "
    r"TX: \d{1,20} packets \((\d{1,20}) B\)\s*"
)


def parse_transport_report(line: str) -> str | None:
    """Return a confirmed data transport, 'unknown', or None for non-status output."""
    if len(line) > 512:
        return None
    match = _STATUS.fullmatch(line.strip())
    if not match:
        return None
    if match[2] in {"established", "connected"}:
        return "dtls"
    if match[1] == "connected":
        return "tls"
    return "unknown"


def parse_counters(line: str) -> tuple[int, int] | None:
    match = _COUNTERS.fullmatch(line.strip())
    if not match:
        return None
    rx, tx = int(match[1]), int(match[2])
    return (rx, tx) if max(rx, tx) < 2**64 else None
