# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""In-memory logs page with redacted VPN and application messages."""

from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from open40vpn.vpn.log_buffer import LogBuffer, LogLevel, LogRecord

LOG_LEVEL_KEY = "ui/log_level"


class LogsPage(QWidget):
    """Read-only log view. Logs are not written to disk."""

    def __init__(
        self,
        log_buffer: LogBuffer,
        parent: QWidget | None = None,
        *,
        settings: QSettings | None = None,
    ) -> None:
        super().__init__(parent)
        self._buffer = log_buffer
        self._settings = settings
        self._rendered: tuple[LogRecord, ...] = ()

        title = QLabel("Logs")
        title.setObjectName("pageTitle")
        intro = QLabel(
            "Application and VPN output. Secrets are redacted. "
            "Logs stay in memory for this session and are not saved to disk."
        )
        intro.setWordWrap(True)

        self._view = QPlainTextEdit()
        self._view.setObjectName("logsView")
        self._view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._view.setReadOnly(True)
        self._view.setMaximumBlockCount(self._buffer.max_records)
        self._view.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        self._level = QComboBox()
        self._level.setObjectName("logsLevel")
        self._level.addItem("INFO", LogLevel.INFO.value)
        self._level.addItem("DEBUG", LogLevel.DEBUG.value)
        self._level.setToolTip(
            "INFO shows events, warnings and errors. DEBUG includes routine diagnostics."
        )
        if settings is not None and settings.value(LOG_LEVEL_KEY) == LogLevel.DEBUG.value:
            self._level.setCurrentIndex(1)
        self._level.currentIndexChanged.connect(self._level_changed)

        filters = QHBoxLayout()
        filters.addWidget(QLabel("Log level:"))
        filters.addWidget(self._level)
        filters.addStretch(1)

        self._auto_scroll = QCheckBox("Auto-scroll")
        self._auto_scroll.setObjectName("logsAutoScroll")
        self._auto_scroll.setChecked(True)

        clear_button = QPushButton("Clear")
        clear_button.setObjectName("logsClearButton")
        clear_button.clicked.connect(self.clear)
        copy_button = QPushButton("Copy")
        copy_button.setObjectName("logsCopyButton")
        copy_button.clicked.connect(self.copy_all)

        buttons = QHBoxLayout()
        buttons.addWidget(clear_button)
        buttons.addWidget(copy_button)
        buttons.addWidget(self._auto_scroll)
        buttons.addStretch(1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 24, 16)
        layout.setSpacing(12)
        layout.addWidget(title)
        layout.addWidget(intro)
        layout.addLayout(filters)
        layout.addWidget(self._view, stretch=1)
        layout.addLayout(buttons)
        self.reload()

    def _level_changed(self, _index: int) -> None:
        if self._settings is not None:
            self._settings.setValue(LOG_LEVEL_KEY, self._level.currentData())
        self.reload()

    def _visible_records(self) -> tuple[LogRecord, ...]:
        debug = self._level.currentData() == LogLevel.DEBUG.value
        return tuple(
            record
            for record in self._buffer.records()
            if debug or record.severity is not LogLevel.DEBUG
        )

    def reload(self) -> None:
        records = self._visible_records()
        scrollbar = self._view.verticalScrollBar()
        position = scrollbar.value()
        self._view.setPlainText("\n".join(record.format_line() for record in records))
        self._rendered = records
        if self._auto_scroll.isChecked():
            self._scroll_to_end()
        else:
            scrollbar.setValue(position)

    def append_record(self, record: LogRecord) -> None:
        # Render from the bounded buffer rather than queued event payloads.
        # This also prevents duplicate or stale records after filter changes.
        records = self._visible_records()
        if records == self._rendered:
            return
        if len(records) == len(self._rendered) + 1 and records[:-1] == self._rendered:
            position = self._view.verticalScrollBar().value()
            self._view.appendPlainText(records[-1].format_line())
            self._rendered = records
            if self._auto_scroll.isChecked():
                self._scroll_to_end()
            else:
                self._view.verticalScrollBar().setValue(position)
        else:
            self.reload()

    def clear(self) -> None:
        self._buffer.clear()
        self._rendered = ()
        self._view.clear()

    def copy_all(self) -> None:
        self._view.selectAll()
        self._view.copy()
        cursor = self._view.textCursor()
        cursor.clearSelection()
        self._view.setTextCursor(cursor)

    def text(self) -> str:
        return self._view.toPlainText()

    def _scroll_to_end(self) -> None:
        scrollbar = self._view.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
