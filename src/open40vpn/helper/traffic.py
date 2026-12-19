# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Read only counters belonging to the application-owned VPN."""

from __future__ import annotations

import re
from pathlib import Path


def parse_child_counters(output: str) -> tuple[int, int] | None:
    """Sum inbound/outbound byte counters from the private daemon's CHILD SAs."""
    incoming = re.findall(r"^\s+in\s+\S+.*?,\s*(\d+)\s+bytes,", output, re.M)
    outgoing = re.findall(r"^\s+out\s+\S+.*?,\s*(\d+)\s+bytes,", output, re.M)
    if not incoming or len(incoming) != len(outgoing):
        return None
    return sum(map(int, incoming)), sum(map(int, outgoing))


def read_ppp_counters(
    interface: str | None, root: Path = Path("/sys/class/net")
) -> tuple[int, int] | None:
    """Read the known VPN PPP interface, never an arbitrary physical interface."""
    if interface is None or not re.fullmatch(r"ppp[0-9]+", interface):
        return None
    try:
        stats = root / interface / "statistics"
        rx = int((stats / "rx_bytes").read_text())
        tx = int((stats / "tx_bytes").read_text())
        return (rx, tx) if min(rx, tx) >= 0 else None
    except (OSError, ValueError):
        return None
