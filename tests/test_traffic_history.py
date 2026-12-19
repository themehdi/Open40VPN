# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import replace

from open40vpn.vpn.models import ConnectionState, VpnSnapshot
from open40vpn.vpn.traffic_history import TrafficHistory, format_bytes


def test_history_deduplicates_expires_and_resets_on_reconnect():
    history = TrafficHistory()
    snapshot = VpnSnapshot(
        ConnectionState.CONNECTED,
        "a",
        "A",
        None,
        None,
        None,
        attempt_id=1,
        connected_since=10,
        traffic_sample=(100, 200, 12),
        traffic_rates=(1024, 2048),
    )
    history.observe(snapshot, 12)
    history.observe(snapshot, 13)
    assert len(history.samples) == 1
    assert history.peak() == (1024, 2048)
    history.observe(replace(snapshot, traffic_sample=(200, 400, 20)), 20)
    assert len(history.samples) == 2
    history.observe(snapshot, 82)
    assert not history.samples
    history.observe(replace(snapshot, traffic_sample=(100, 100, 83)), 83)
    history.observe(replace(snapshot, attempt_id=2, traffic_sample=None), 84)
    assert not history.samples
    assert format_bytes(1024) == "1.0 KiB"


def test_graph_renders_in_offscreen_qt(qapp):
    from open40vpn.gui.traffic_graph import TrafficGraph

    graph = TrafficGraph()
    graph.resize(420, 145)
    graph.set_samples([(30.0, 1024, 200), (32.0, 2048, 400)], 33)
    image = graph.grab()
    assert not image.isNull()
