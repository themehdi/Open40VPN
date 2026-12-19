# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests for duplicate launches from the desktop or terminal."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from PySide6.QtTest import QTest

from open40vpn.gui.single_instance import SingleInstance


@pytest.fixture
def instance_directory():
    with tempfile.TemporaryDirectory(prefix="o40-") as directory:
        yield Path(directory)


def test_secondary_launch_restores_primary_window(qapp, instance_directory):
    primary = SingleInstance(instance_directory)
    secondary = SingleInstance(instance_directory)
    calls = []
    try:
        assert primary.start()
        primary.set_activation_handler(lambda: calls.append("restore"))
        assert not secondary.start()
        QTest.qWait(350)
        assert calls == ["restore"]
        assert not secondary.start()
        QTest.qWait(350)
        assert calls == ["restore", "restore"]
    finally:
        secondary.close()
        primary.close()


def test_activation_before_window_creation(qapp, instance_directory):
    primary = SingleInstance(instance_directory)
    secondary = SingleInstance(instance_directory)
    calls = []
    try:
        assert primary.start()
        assert not secondary.start()
        QTest.qWait(350)
        primary.set_activation_handler(lambda: calls.append("restore"))
        assert calls == ["restore"]
    finally:
        secondary.close()
        primary.close()


def test_autostart_does_not_restore_or_start_second_gui(qapp, instance_directory):
    primary = SingleInstance(instance_directory)
    secondary = SingleInstance(instance_directory)
    calls = []
    try:
        assert primary.start()
        primary.set_activation_handler(lambda: calls.append("restore"))
        assert not secondary.start(activate_existing=False)
        QTest.qWait(350)
        assert not calls
    finally:
        secondary.close()
        primary.close()


def test_stale_lock_file_does_not_prevent_relaunch(qapp, instance_directory):
    (instance_directory / "gui.lock").touch(mode=0o600)
    primary = SingleInstance(instance_directory)
    try:
        assert primary.start()
        primary.close()
        assert primary.start()
    finally:
        primary.close()


def test_refuses_insecure_runtime_directory(qapp, instance_directory):
    instance_directory.chmod(0o755)
    with pytest.raises(OSError, match="not private"):
        SingleInstance(instance_directory).start()


def test_refuses_symlinked_lock(qapp, instance_directory):
    (instance_directory / "target").touch(mode=0o600)
    (instance_directory / "gui.lock").symlink_to(instance_directory / "target")
    with pytest.raises(OSError):
        SingleInstance(instance_directory).start()


def test_lock_held_during_primary_startup_queues_activation(qapp, instance_directory):
    import fcntl

    fd = os.open(instance_directory / "gui.lock", os.O_CREAT | os.O_RDWR, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        secondary = SingleInstance(instance_directory)
        assert not secondary.start()
        assert (instance_directory / "gui.activate").is_file()
    finally:
        os.close(fd)


def test_separate_process_launch_notifies_primary(qapp, instance_directory):
    primary = SingleInstance(instance_directory)
    calls = []
    try:
        assert primary.start()
        primary.set_activation_handler(lambda: calls.append("restore"))
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                """
import sys
from pathlib import Path
from PySide6.QtCore import QCoreApplication
from open40vpn.gui.single_instance import SingleInstance
app = QCoreApplication([])
instance = SingleInstance(Path(sys.argv[1]))
try:
    sys.exit(1 if instance.start() else 0)
finally:
    instance.close()
""",
                str(instance_directory),
            ],
            timeout=10,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr
        QTest.qWait(350)
        assert calls == ["restore"]
    finally:
        primary.close()


def test_relaunch_after_abrupt_process_exit(qapp, instance_directory):
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            """
import os
import sys
from pathlib import Path
from PySide6.QtCore import QCoreApplication
from open40vpn.gui.single_instance import SingleInstance
app = QCoreApplication([])
instance = SingleInstance(Path(sys.argv[1]))
os._exit(0 if instance.start() else 1)
""",
            str(instance_directory),
        ],
        timeout=10,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    primary = SingleInstance(instance_directory)
    try:
        assert primary.start()
    finally:
        primary.close()
