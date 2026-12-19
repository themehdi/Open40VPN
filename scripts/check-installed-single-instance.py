#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify the installed desktop launcher in a disposable package test container."""

import os
import subprocess
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QWidget  # noqa: E402

from open40vpn.gui.single_instance import SingleInstance  # noqa: E402


def main() -> None:
    assert os.geteuid() != 0, "Run without privilege"
    app = QApplication([])
    original = QWidget()
    original.hide()
    primary = SingleInstance()
    assert primary.start(), "Run only in a disposable test user session"
    calls = []

    def restore() -> None:
        calls.append(True)
        original.showNormal()

    primary.set_activation_handler(restore)
    try:
        with tempfile.TemporaryDirectory() as cwd:
            for args in ([], [], ["--desktop-autostart"]):
                original.hide()
                before = len(calls)
                result = subprocess.run(
                    ["/usr/bin/open40vpn", *args],
                    cwd=cwd,
                    capture_output=True,
                    timeout=20,
                    text=True,
                )
                assert result.returncode == 0, result.stderr
                QTest.qWait(400)
                assert len(calls) == before + (not args), calls
                assert original.isVisible() == (not args)
    finally:
        primary.close()
        original.close()
        app.quit()
    print("Installed launcher restores one GUI; duplicate autostart stays silent.")


if __name__ == "__main__":
    main()
