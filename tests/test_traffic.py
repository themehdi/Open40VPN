# SPDX-License-Identifier: GPL-3.0-or-later
from open40vpn.helper.protocol import (
    HelperEvent,
    HelperEventKind,
    encode_event,
    event_from_payload,
)
from open40vpn.helper.traffic import parse_child_counters, read_ppp_counters


def test_child_counters():
    output = "    in  abc123, 1024 bytes, 2 packets\n    out def456, 512 bytes, 1 packets\n"
    assert parse_child_counters(output) == (1024, 512)
    assert parse_child_counters("no installed SAs") is None


def test_ppp_counters(tmp_path):
    stats = tmp_path / "ppp0" / "statistics"
    stats.mkdir(parents=True)
    (stats / "rx_bytes").write_text("100")
    (stats / "tx_bytes").write_text("200")
    assert read_ppp_counters("ppp0", tmp_path) == (100, 200)
    assert read_ppp_counters("eth0", tmp_path) is None


def test_traffic_event():
    event = HelperEvent(kind=HelperEventKind.STATUS, rx_bytes=100, tx_bytes=0)
    assert event_from_payload(encode_event(event)) == event
    assert event_from_payload({"type": "status", "rx_bytes": -1}).rx_bytes is None
    assert event_from_payload({"type": "status", "tx_bytes": True}).tx_bytes is None
