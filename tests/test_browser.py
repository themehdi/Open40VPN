# SPDX-License-Identifier: GPL-3.0-or-later
"""System browser launcher tests. No real browser is opened."""

from __future__ import annotations

import subprocess

import pytest

from open40vpn.vpn.browser import BrowserLaunchError, SystemBrowserLauncher


def test_xdg_open_uses_list_argv_and_no_shell() -> None:
    seen: dict[str, object] = {}

    def runner(argv, **kwargs):
        seen["argv"] = argv
        seen["shell"] = kwargs.get("shell", False)
        return subprocess.CompletedProcess(argv, 0, "", "")

    launcher = SystemBrowserLauncher(
        which=lambda name: "/usr/bin/xdg-open" if name == "xdg-open" else None,
        runner=runner,
        webbrowser_open=lambda _url: (_ for _ in ()).throw(AssertionError("webbrowser")),
    )
    launcher.open("https://vpn.example.com/remote/saml/start")
    assert seen["argv"] == ["/usr/bin/xdg-open", "https://vpn.example.com/remote/saml/start"]
    assert seen["shell"] is False


def test_missing_browser_raises() -> None:
    launcher = SystemBrowserLauncher(
        which=lambda _name: None,
        runner=lambda *args, **kwargs: subprocess.CompletedProcess([], 1, "", ""),
        webbrowser_open=lambda _url: False,
    )
    with pytest.raises(BrowserLaunchError):
        launcher.open("https://vpn.example.com/remote/saml/start")


def test_long_running_xdg_open_is_not_a_launch_failure(monkeypatch) -> None:
    seen = {}

    class RunningBrowser:
        def wait(self, timeout=None):
            if timeout is not None:
                raise subprocess.TimeoutExpired("xdg-open", timeout)
            return 0

    def spawn(argv, **kwargs):
        assert "check" not in kwargs
        seen.update(kwargs)
        return RunningBrowser()

    monkeypatch.setattr("open40vpn.vpn.browser.subprocess.Popen", spawn)
    launcher = SystemBrowserLauncher(
        which=lambda _name: "/usr/bin/xdg-open",
        webbrowser_open=lambda _url: pytest.fail("unexpected fallback"),
    )
    launcher.open("https://vpn.example.com/remote/saml/start")
    assert seen["stdout"] == subprocess.DEVNULL
    assert seen["stderr"] == subprocess.DEVNULL
    assert seen["start_new_session"] is True


def test_immediate_xdg_failure_uses_fallback() -> None:
    launcher = SystemBrowserLauncher(
        which=lambda _name: "/usr/bin/xdg-open",
        runner=lambda *args, **kwargs: subprocess.CompletedProcess([], 1),
        webbrowser_open=lambda _url: True,
    )
    launcher.open("https://vpn.example.com/remote/saml/start")
