# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import replace

from open40vpn.desktop.network_recovery import NetworkRecovery, parse_default_routes
from open40vpn.vpn.models import ConnectionState, VpnSnapshot


def _snapshot():
    return VpnSnapshot(
        ConnectionState.CONNECTED,
        "a",
        "A",
        None,
        None,
        None,
        attempt_id=1,
        auto_reconnect_enabled=True,
    )


def test_default_route_parser_ignores_tunnel_and_nondefault_routes():
    ipv4 = """Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT
eth0 00000000 0101000A 0003 0 0 100 00000000 0 0 0
ppp0 00000000 0102000A 0003 0 0 10 00000000 0 0 0
eth0 0000000A 00000000 0001 0 0 1 00FFFFFF 0 0 0
"""
    assert parse_default_routes(ipv4, "") == ("4:eth0:0101000A",)


def test_recovery_debounces_uplink_changes_and_has_cooldown():
    monitor = NetworkRecovery()
    snapshot = _snapshot()

    def tick(routes, now, offset=0):
        return monitor.observe(snapshot, enabled=True, routes=routes, offset=offset, now=now)

    assert not tick(("a",), 0)
    assert not tick((), 3)
    assert not tick(("b",), 6)
    assert tick(("b",), 9)
    assert not tick(("c",), 12)
    assert not tick(("c",), 15)
    assert not tick(("c",), 100, 10)
    assert tick(("c",), 103, 10)


def test_recovery_never_reconnects_disabled_disconnected_or_new_attempt():
    monitor = NetworkRecovery()
    snapshot = _snapshot()
    assert not monitor.observe(snapshot, enabled=True, routes=("a",), offset=0, now=0)
    assert not monitor.observe(snapshot, enabled=False, routes=("b",), offset=0, now=3)
    assert not monitor.observe(snapshot, enabled=True, routes=("b",), offset=0, now=6)
    assert not monitor.observe(snapshot, enabled=True, routes=("c",), offset=0, now=9)
    new = replace(snapshot, attempt_id=2)
    assert not monitor.observe(new, enabled=True, routes=("c",), offset=0, now=12)
    disconnected = replace(new, state=ConnectionState.DISCONNECTED)
    assert not monitor.observe(disconnected, enabled=True, routes=("d",), offset=10, now=15)
