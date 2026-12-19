# SPDX-License-Identifier: GPL-3.0-or-later
"""Review completed connection attempts and control local history persistence."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from open40vpn.vpn.history import ConnectionHistory

HISTORY_KEY = "vpn/connection_history"
HISTORY_PERSIST_KEY = "vpn/persist_connection_history"


def persistence_enabled(settings) -> bool:
    return settings is not None and str(settings.value(HISTORY_PERSIST_KEY, False)).lower() in (
        "true",
        "1",
    )


def persist_history(history: ConnectionHistory, settings) -> None:
    if settings is None:
        return
    if persistence_enabled(settings):
        settings.setValue(HISTORY_KEY, history.to_json())
    else:
        settings.remove(HISTORY_KEY)


class HistoryDialog(QDialog):
    def __init__(self, history: ConnectionHistory, settings, parent=None):
        super().__init__(parent)
        self._history = history
        self._settings = settings
        self.setWindowTitle("Connection history")
        self.resize(760, 390)
        note = QLabel(
            "The last 100 completed attempts. Profile name, start time, elapsed time "
            "and outcome only; no gateway addresses, credentials or logs."
        )
        note.setWordWrap(True)
        self._persist = QCheckBox("Keep history on this device between application sessions")
        self._persist.setChecked(persistence_enabled(settings))
        self._persist.setEnabled(settings is not None)
        self._persist.toggled.connect(self._set_persistence)
        self._table = QTableWidget(0, 5)
        self._table.setHorizontalHeaderLabels(["Profile", "Started", "Elapsed", "Outcome", "Code"])
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._clear = QPushButton("Clear history")
        self._clear.clicked.connect(self._clear_history)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(note)
        layout.addWidget(self._persist)
        layout.addWidget(self._table)
        layout.addWidget(self._clear)
        layout.addWidget(buttons)
        self._render()

    def _render(self) -> None:
        records = list(reversed(self._history.records))
        self._table.setRowCount(len(records))
        for row, entry in enumerate(records):
            local = datetime.fromisoformat(entry.started).astimezone().strftime("%Y-%m-%d %H:%M:%S")
            seconds = entry.duration_seconds
            hours, rest = divmod(seconds, 3600)
            minutes, seconds = divmod(rest, 60)
            for col, value in enumerate(
                (
                    entry.profile,
                    local,
                    f"{hours:02d}:{minutes:02d}:{seconds:02d}",
                    entry.outcome,
                    entry.code,
                )
            ):
                self._table.setItem(row, col, QTableWidgetItem(value))
        self._clear.setEnabled(bool(records))

    def _set_persistence(self, checked: bool) -> None:
        if self._settings is not None:
            self._settings.setValue(HISTORY_PERSIST_KEY, checked)
            persist_history(self._history, self._settings)

    def _clear_history(self) -> None:
        if (
            QMessageBox.question(
                self,
                "Clear connection history",
                "Delete the saved connection history?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        ):
            self._history.clear()
            persist_history(self._history, self._settings)
            self._render()
