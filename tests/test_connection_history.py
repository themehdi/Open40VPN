# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import replace
from datetime import datetime, timezone

from open40vpn.vpn.history import MAX_RECORDS, ConnectionHistory
from open40vpn.vpn.models import ConnectionState, VpnErrorCode, VpnSnapshot

_NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)


def test_history_records_completed_attempt_once_and_excludes_error_message():
    history = ConnectionHistory()
    start = VpnSnapshot(ConnectionState.STARTING, "a", "Office", None, None, None, attempt_id=1)
    assert not history.observe(start, 10, _NOW)
    assert not history.observe(replace(start, state=ConnectionState.CONNECTED), 15, _NOW)
    failure = replace(
        start,
        state=ConnectionState.FAILED,
        error_code=VpnErrorCode.CONNECTION_LOST,
        error_message="synthetic-secret",
    )
    assert history.observe(failure, 20, _NOW)
    assert not history.observe(failure, 22, _NOW)
    assert history.records[0].duration_seconds == 10
    assert history.records[0].code == "connection_lost"
    assert "synthetic-secret" not in history.to_json()
    assert ConnectionHistory.from_json(history.to_json()).records == history.records


def test_history_is_bounded_and_clearable():
    history = ConnectionHistory()
    for attempt in range(MAX_RECORDS + 3):
        start = VpnSnapshot(
            ConnectionState.STARTING, "a", "Office", None, None, None, attempt_id=attempt
        )
        history.observe(start, 10, _NOW)
        history.observe(replace(start, state=ConnectionState.DISCONNECTED), 15, _NOW)
    assert len(history.records) == MAX_RECORDS
    history.clear()
    assert not history.records


def test_persistence_requires_opt_in(qapp, tmp_path):
    from PySide6.QtCore import QSettings

    from open40vpn.gui.history_dialog import HISTORY_KEY, HISTORY_PERSIST_KEY, persist_history

    settings = QSettings(str(tmp_path / "prefs.ini"), QSettings.Format.IniFormat)
    history = ConnectionHistory()
    persist_history(history, settings)
    assert not settings.contains(HISTORY_KEY)
    settings.setValue(HISTORY_PERSIST_KEY, True)
    persist_history(history, settings)
    assert settings.contains(HISTORY_KEY)
    settings.setValue(HISTORY_PERSIST_KEY, False)
    persist_history(history, settings)
    assert not settings.contains(HISTORY_KEY)
