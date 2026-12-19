# SPDX-License-Identifier: GPL-3.0-or-later
"""Keep one GUI per Linux user, regardless of the desktop launcher.

An advisory lock establishes ownership, even during startup. An atomic,
empty marker allows an interactive relaunch to request window restoration.
No credentials, VPN data, or executable commands are exchanged.
"""

from __future__ import annotations

import errno
import fcntl
import os
import stat
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QTimer


def _private_directory(path: Path) -> bool:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077


def _instance_directory() -> Path:
    # A stable per-user location also covers launchers with different
    # environment variables and distributions without systemd.
    uid = os.getuid()
    runtime = Path(f"/run/user/{uid}")
    if _private_directory(runtime):
        return runtime / "open40vpn"
    return Path(f"/tmp/open40vpn-{uid}")


class SingleInstance:
    """Own the GUI lock, or notify the existing GUI and exit."""

    def __init__(self, directory: Path | None = None) -> None:
        self._directory = directory if directory is not None else _instance_directory()
        self._marker = self._directory / "gui.activate"
        self._fd: int | None = None
        self._timer: QTimer | None = None
        self._activate: Callable[[], None] | None = None
        self._pending_activation = False

    def start(self, *, activate_existing: bool = True) -> bool:
        """Return True for the owner, False for a successfully handled duplicate.

        Raise OSError if ownership or activation cannot be safely established.
        """
        self._directory.mkdir(mode=0o700, exist_ok=True)
        if not _private_directory(self._directory):
            raise OSError("Open40VPN runtime directory is not private")
        fd = os.open(
            self._directory / "gui.lock",
            os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW,
            0o600,
        )
        try:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or info.st_mode & 0o077
                or info.st_nlink != 1
            ):
                raise OSError("Open40VPN instance lock is not private")

            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                if exc.errno not in (errno.EACCES, errno.EAGAIN):
                    raise
                if activate_existing:
                    self._request_activation()
                return False

            self._fd = fd
            fd = None
            try:
                self._timer = QTimer()
                self._timer.setInterval(250)
                self._timer.timeout.connect(self._receive_activation)
                self._timer.start()
            except Exception:
                self.close()
                raise
            return True
        finally:
            if fd is not None:
                os.close(fd)

    def _request_activation(self) -> None:
        # Coalesce simultaneous requests. O_EXCL and the private directory
        # prevent following symlinks or writing a payload to an existing file.
        try:
            fd = os.open(
                self._marker,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_CLOEXEC,
                0o600,
            )
        except FileExistsError:
            return
        os.close(fd)

    def _receive_activation(self) -> None:
        try:
            self._marker.unlink()
        except FileNotFoundError:
            return
        if self._activate is None:
            self._pending_activation = True
        else:
            self._activate()

    def set_activation_handler(self, handler: Callable[[], None]) -> None:
        self._activate = handler
        if self._pending_activation:
            self._pending_activation = False
            handler()

    def close(self) -> None:
        if self._timer is not None:
            self._timer.stop()
            self._timer.deleteLater()
            self._timer = None
        if self._fd is not None:
            # Leave the lock file in place: unlinking it while another process
            # has it open would allow two different lock inodes. Kernel locks
            # are released automatically even on abrupt process termination.
            os.close(self._fd)
            self._fd = None
        self._activate = None
        self._pending_activation = False
