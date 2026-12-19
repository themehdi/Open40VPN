# SPDX-License-Identifier: GPL-3.0-or-later
"""Observe Linux resume/default uplink changes without modifying networking."""

from __future__ import annotations

import time
from dataclasses import dataclass
from pathlib import Path

from open40vpn.vpn.models import ConnectionState, VpnSnapshot

Routes = tuple[str, ...]
_TUNNEL_PREFIXES = ("ppp", "tun", "tap", "wg", "ipsec", "xfrm")


def parse_default_routes(ipv4: str, ipv6: str) -> Routes:
    """Read only non-tunnel default routes; ignore metric and packet counters."""
    routes = set()
    for line in ipv4.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 8:
            continue
        interface, destination, gateway, flags = fields[:4]
        try:
            up = int(flags, 16) & 1
        except ValueError:
            continue
        if destination == "00000000" and fields[7] == "00000000" and up:
            if not interface.startswith(_TUNNEL_PREFIXES) and interface != "lo":
                routes.add(f"4:{interface}:{gateway}")
    for line in ipv6.splitlines():
        fields = line.split()
        if len(fields) != 10:
            continue
        interface = fields[-1]
        try:
            up = int(fields[8], 16) & 1
            rejected = int(fields[8], 16) & 0x200
        except ValueError:
            continue
        if fields[0] == "0" * 32 and fields[1] == "00" and up and not rejected:
            if not interface.startswith(_TUNNEL_PREFIXES) and interface != "lo":
                routes.add(f"6:{interface}:{fields[4]}")
    return tuple(sorted(routes))


def read_default_routes() -> Routes | None:
    try:
        ipv4 = Path("/proc/net/route").read_text()
    except OSError:
        return None
    try:
        ipv6 = Path("/proc/net/ipv6_route").read_text()
    except OSError:
        ipv6 = ""
    return parse_default_routes(ipv4, ipv6)


def suspend_offset() -> float | None:
    """CLOCK_BOOTTIME includes suspend whereas Linux monotonic does not."""
    try:
        return time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()
    except (AttributeError, OSError):
        return None


@dataclass
class NetworkRecovery:
    """Debounce uplink changes, act only on the same active opted-in attempt."""

    attempt: int | None = None
    profile_id: str | None = None
    routes: Routes | None = None
    offset: float | None = None
    pending: bool = False
    stable_samples: int = 0
    last_recovery: float = float("-inf")

    def observe(
        self,
        snapshot: VpnSnapshot,
        *,
        enabled: bool,
        routes: Routes | None,
        offset: float | None,
        now: float,
    ) -> bool:
        eligible = (
            enabled
            and snapshot.auto_reconnect_enabled
            and snapshot.state is ConnectionState.CONNECTED
            and snapshot.attempt_id is not None
            and not snapshot.shutdown_in_progress
            and not snapshot.reconnect_pending
            and not snapshot.manual_reconnect
        )
        if not eligible or (snapshot.attempt_id, snapshot.profile_id) != (
            self.attempt,
            self.profile_id,
        ):
            self.attempt = snapshot.attempt_id if eligible else None
            self.profile_id = snapshot.profile_id if eligible else None
            self.routes, self.offset = routes, offset
            self.pending, self.stable_samples = False, 0
            return False
        resumed = offset is not None and self.offset is not None and offset - self.offset > 3
        changed = routes is not None and self.routes is not None and routes != self.routes
        self.offset = offset
        if routes is not None:
            self.routes = routes
        if resumed or changed:
            self.pending = True
            self.stable_samples = 0
        if not self.pending or not routes:
            self.stable_samples = 0
            return False
        self.stable_samples += 1
        if self.stable_samples < 2:
            return False
        self.pending, self.stable_samples = False, 0
        if now - self.last_recovery < 60:
            return False
        self.last_recovery = now
        return True
