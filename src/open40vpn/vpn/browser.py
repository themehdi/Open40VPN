# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Open SAML sign-in pages in the user's system browser.

Uses ``xdg-open`` with a list argv when available, otherwise the stdlib
``webbrowser`` module. Never uses ``shell=True``. Tests inject a fake launcher.
"""

from __future__ import annotations

import shutil
import subprocess
import threading
import webbrowser
from collections.abc import Callable
from typing import Protocol

from open40vpn.vpn.url_safety import InvalidAuthUrl, validate_auth_url

Which = Callable[[str], str | None]
ProcessRunner = Callable[..., subprocess.CompletedProcess[str]]
WebBrowserOpen = Callable[[str], bool]


class BrowserLaunchError(RuntimeError):
    """The system browser could not be started."""


class BrowserLauncher(Protocol):
    def open(self, url: str) -> None: ...


class SystemBrowserLauncher:
    """Launch the desktop default browser for a validated http(s) URL."""

    def __init__(
        self,
        *,
        which: Which = shutil.which,
        runner: ProcessRunner | None = None,
        webbrowser_open: WebBrowserOpen | None = None,
    ) -> None:
        self._which = which
        self._runner = runner or _default_runner
        self._webbrowser_open = webbrowser_open or _default_webbrowser_open

    def open(self, url: str) -> None:
        try:
            validated = validate_auth_url(url)
        except InvalidAuthUrl as exc:
            raise BrowserLaunchError(
                "The sign-in URL from openfortivpn was not safe to open."
            ) from exc
        xdg = self._which("xdg-open")
        if xdg:
            try:
                completed = self._runner(
                    [xdg, validated],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                    shell=False,
                )
            except OSError:
                pass
            else:
                if completed.returncode == 0:
                    return
        try:
            opened = self._webbrowser_open(validated)
        except Exception as exc:
            raise BrowserLaunchError(_BROWSER_MISSING) from exc
        if not opened:
            raise BrowserLaunchError(_BROWSER_MISSING)


def _default_runner(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
    # xdg-open can remain alive for the entire browser session. Waiting for
    # its exit or inherited output pipes would abort a valid SAML callback.
    process = subprocess.Popen(argv, **kwargs)  # noqa: S603 — list argv, shell=False
    try:
        code = process.wait(timeout=0.5)
    except subprocess.TimeoutExpired:
        threading.Thread(target=process.wait, name="browser-reaper", daemon=True).start()
        code = 0
    return subprocess.CompletedProcess(argv, code)


def _default_webbrowser_open(url: str) -> bool:
    return bool(webbrowser.open(url, new=2, autoraise=True))


_BROWSER_MISSING = (
    "Could not open the system browser for SAML sign-in. "
    "Install a default browser or xdg-utils (xdg-open)."
)
