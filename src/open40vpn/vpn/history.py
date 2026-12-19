# SPDX-License-Identifier: GPL-3.0-or-later
"""Bounded connection history; no gateways, credentials, URLs or log content."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from open40vpn.vpn.models import ConnectionState, VpnErrorCode, VpnSnapshot

MAX_RECORDS = 100


@dataclass(frozen=True)
class ConnectionRecord:
    profile: str
    started: str
    duration_seconds: int
    outcome: str
    code: str = ""


class ConnectionHistory:
    def __init__(self, records: tuple[ConnectionRecord, ...] = ()):
        self.records = list(records)[-MAX_RECORDS:]
        self._active: tuple[tuple[str | None, int | None], str, str, float] | None = None

    def observe(self, snapshot: VpnSnapshot, now: float, utc: datetime) -> bool:
        key = (snapshot.profile_id, snapshot.attempt_id)
        changed = False
        if self._active is not None and key != self._active[0]:
            self._finish(now, "Ended")
            changed = True
        if (
            snapshot.state
            in {
                ConnectionState.STARTING,
                ConnectionState.CONNECTING,
                ConnectionState.WAITING_FOR_AUTH,
                ConnectionState.WAITING_FOR_CERTIFICATE_TRUST,
                ConnectionState.CONNECTED,
            }
            and self._active is None
            and snapshot.profile_id is not None
        ):
            self._active = (
                key,
                (snapshot.profile_name or "Unnamed profile")[:120],
                utc.astimezone(timezone.utc).isoformat(),
                now,
            )
        if self._active is not None and snapshot.state in {
            ConnectionState.FAILED,
            ConnectionState.DISCONNECTED,
            ConnectionState.CLOSING,
        }:
            outcome = {
                ConnectionState.FAILED: "Failed",
                ConnectionState.DISCONNECTED: "Disconnected",
                ConnectionState.CLOSING: "Application closing",
            }[snapshot.state]
            code = (
                snapshot.error_code.value
                if snapshot.state is ConnectionState.FAILED and (snapshot.error_code is not None)
                else ""
            )
            self._finish(now, outcome, code)
            changed = True
        return changed

    def _finish(self, now: float, outcome: str, code: str = "") -> None:
        if self._active is None:
            return
        _, profile, started, start = self._active
        self.records.append(
            ConnectionRecord(profile, started, max(0, int(now - start)), outcome, code)
        )
        del self.records[:-MAX_RECORDS]
        self._active = None

    def clear(self) -> None:
        self.records.clear()
        self._active = None

    def to_json(self) -> str:
        return json.dumps([asdict(record) for record in self.records], ensure_ascii=False)

    @classmethod
    def from_json(cls, raw: object) -> ConnectionHistory:
        if not isinstance(raw, str) or len(raw) > 100000:
            return cls()
        try:
            items = json.loads(raw)
        except ValueError:
            return cls()
        if not isinstance(items, list):
            return cls()
        records = []
        valid_errors = {code.value for code in VpnErrorCode} | {""}
        for item in items[-MAX_RECORDS:]:
            try:
                if not isinstance(item, dict):
                    continue
                profile, started, seconds, outcome, code = (
                    item["profile"],
                    item["started"],
                    item["duration_seconds"],
                    item["outcome"],
                    item.get("code", ""),
                )
                if not isinstance(started, str) or not datetime.fromisoformat(started).tzinfo:
                    continue
                if not isinstance(profile, str) or len(profile) > 120:
                    continue
                if type(seconds) is not int or not 0 <= seconds <= 10**9:
                    continue
                if outcome not in ("Failed", "Disconnected", "Application closing", "Ended"):
                    continue
                if not isinstance(code, str) or code not in valid_errors:
                    continue
                records.append(ConnectionRecord(profile, started, seconds, outcome, code))
            except (KeyError, ValueError, TypeError):
                continue
        return cls(tuple(records))
