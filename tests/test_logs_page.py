# SPDX-License-Identifier: GPL-3.0-or-later
"""Logs page tests. No disk persistence, network, or VPN tools."""

from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings

from open40vpn.gui.logs_page import LogsPage
from open40vpn.vpn.log_buffer import LogBuffer, LogLevel


def test_logs_page_append_clear_and_redaction(qapp) -> None:
    buffer = LogBuffer()
    page = LogsPage(buffer)
    record = buffer.append("openfortivpn", "password=hunter2 connected")
    page.append_record(record)
    text = page.text()
    assert "hunter2" not in text
    assert "password=***" in text
    assert "INFO" in text or "ERROR" in text
    page.clear()
    assert page.text() == ""
    assert buffer.records() == ()
    assert page._auto_scroll.isChecked() is True


def test_logs_page_copy(qapp) -> None:
    buffer = LogBuffer()
    page = LogsPage(buffer)
    record = buffer.append("vpn", "redacted line")
    page.append_record(record)
    page.copy_all()
    assert "redacted line" in qapp.clipboard().text()


@pytest.mark.parametrize(
    "message",
    [
        "09[CFG] vici client 36 disconnected",
        "16[CFG] vici client 37 registered for: list-sa",
        "13[CFG] vici client 37 requests: list-sas",
        "10[IKE] <fortigate|1> sending DPD request",
        "10[IKE] <fortigate|1> queueing IKE_DPD task",
        "15[ENC] <fortigate|1> parsed INFORMATIONAL response 19 []",
    ],
)
def test_routine_ipsec_logs_are_debug(message: str) -> None:
    buffer = LogBuffer()
    assert buffer.append("ipsec", message).severity is LogLevel.DEBUG
    assert buffer.append("vpn", message).severity is LogLevel.INFO


def test_info_debug_filter_and_copy(qapp, tmp_path) -> None:
    buffer = LogBuffer(max_records=4)
    settings = QSettings(str(tmp_path / "logs.ini"), QSettings.Format.IniFormat)
    page = LogsPage(buffer, settings=settings)
    for message in (
        "IKE established.",
        "09[CFG] vici client 36 disconnected",
        "10[IKE] DPD request failed",
        "Warning: rekey delayed",
    ):
        page.append_record(buffer.append("ipsec", message))
    assert page._level.currentText() == "INFO"
    assert "vici client" not in page.text()
    assert "IKE established" in page.text()
    assert "DPD request failed" in page.text()
    assert "Warning: rekey delayed" in page.text()
    page.copy_all()
    assert "vici client" not in qapp.clipboard().text()
    page._level.setCurrentIndex(1)
    assert "vici client" in page.text()
    assert "DEBUG" in page.text()
    assert LogsPage(buffer, settings=settings)._level.currentText() == "DEBUG"
    page.copy_all()
    assert "vici client" in qapp.clipboard().text()
    page._level.setCurrentIndex(0)
    assert "vici client" not in page.text()
    page.append_record(buffer.append("ipsec", "09[CFG] vici client 37 connected"))
    assert "IKE established" not in page.text()
    assert "vici client" not in page.text()
    page.clear()
    page._level.setCurrentIndex(1)
    assert page.text() == ""
