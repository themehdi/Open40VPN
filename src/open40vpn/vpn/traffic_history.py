# SPDX-License-Identifier: GPL-3.0-or-later
"""Bounded in-memory traffic rate samples for the active tunnel."""

from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass, field

from open40vpn.vpn.models import ConnectionState, VpnSnapshot

WINDOW_SECONDS = 60.0
MAX_SAMPLES = 120


@dataclass
class TrafficHistory:
    session: tuple[str | None, int | None, float | None] | None = None
    samples: deque[tuple[float, float, float]] = field(
        default_factory=lambda: deque(maxlen=MAX_SAMPLES)
    )

    def observe(self, snapshot: VpnSnapshot, now: float) -> None:
        key = (snapshot.profile_id, snapshot.attempt_id, snapshot.connected_since)
        if snapshot.state is not ConnectionState.CONNECTED or key != self.session:
            self.samples.clear()
            self.session = key if snapshot.state is ConnectionState.CONNECTED else None
        while self.samples and self.samples[0][0] < now - WINDOW_SECONDS:
            self.samples.popleft()
        if snapshot.state is not ConnectionState.CONNECTED:
            return
        sample, rates = snapshot.traffic_sample, snapshot.traffic_rates
        if sample is None or rates is None:
            return
        stamp = sample[2]
        if not math.isfinite(stamp) or not now - 7 <= stamp <= now:
            return
        if self.samples and stamp <= self.samples[-1][0]:
            return
        if not all(math.isfinite(rate) and rate >= 0 for rate in rates):
            return
        self.samples.append((stamp, rates[0], rates[1]))

    def peak(self) -> tuple[float, float]:
        return (
            max((sample[1] for sample in self.samples), default=0),
            max((sample[2] for sample in self.samples), default=0),
        )


def format_bytes(value: float) -> str:
    amount = float(value)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if amount < 1024 or unit == "TiB":
            return f"{amount:,.1f} {unit}" if unit != "B" else f"{amount:,.0f} B"
        amount /= 1024
    return f"{amount:,.1f} TiB"
