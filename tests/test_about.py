# SPDX-License-Identifier: GPL-3.0-or-later
"""About page metadata tests. No real browser is opened."""

from __future__ import annotations

import time

from PySide6.QtWidgets import QLabel, QMessageBox

from open40vpn.gui.about_page import AboutPage
from open40vpn.metadata import (
    ABOUT_LICENSE_TEXT,
    AUTHOR,
    FORTINET_DISCLAIMER,
    LICENSE_SPDX,
    LICENSE_URL,
    MAINTAINER_GITHUB_URL,
    PROJECT_URL,
    __version__,
)
from open40vpn.updates.checker import UpdateCheckResult
from open40vpn.updates.install_source import InstallInfo

RELEASE_URL = f"{PROJECT_URL}/releases/tag/v1.5.0"


def _pump_until(qapp, predicate, timeout: float = 3.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        qapp.processEvents()
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("timed out waiting for update-check UI")


def test_about_page_metadata(qapp) -> None:
    opened: list[str] = []
    page = AboutPage(open_url=opened.append)
    assert page.version_text() == f"Application: {__version__}"
    assert page.project_url_text() == PROJECT_URL
    assert PROJECT_URL == "https://github.com/themehdi/Open40VPN"
    assert AUTHOR == "Mehdi"
    assert page.author_text() == "Maintainer: Mehdi"
    assert MAINTAINER_GITHUB_URL == "https://github.com/themehdi"
    assert LICENSE_SPDX == "GPL-3.0-or-later"
    assert "GPL-3.0-or-later" in page._license.text()
    assert "free and open-source" in ABOUT_LICENSE_TEXT
    assert "TimeWizard007 (Copyright 2026)" in ABOUT_LICENSE_TEXT
    assert "2026-12-15" in ABOUT_LICENSE_TEXT
    assert "NOTICE" in ABOUT_LICENSE_TEXT
    assert "not affiliated with, sponsored by, or endorsed by Fortinet" in ABOUT_LICENSE_TEXT
    assert "not affiliated with, sponsored by, or endorsed by Fortinet" in FORTINET_DISCLAIMER
    description = page.findChild(QLabel, "aboutDescription").text()
    assert "SSL VPN and IPsec gateways" in description
    assert "FortiGate" not in description
    assert "via the VPN gateway" in page.how_it_works_text()
    assert "FortiGate" not in page.how_it_works_text()
    assert "FortiGate" in page.findChild(QLabel, "aboutDisclaimer").text()
    assert "privileged helper" in page.how_it_works_text()
    assert "unprivileged" in page.how_it_works_text()
    assert page._ssl_backend.text().startswith("SSL backend:")
    assert page._ipsec_backend.text().startswith("IPsec backend:")
    assert "psk" not in page._ssl_backend.text().lower()
    assert page._helper_expected.text().startswith("Helper expected:")
    assert page._helper_detected.text().startswith("Helper detected:")
    assert page._protocol.text() == "Protocol: 1"
    assert page._debian.text().startswith(("Debian package:", "RPM package:", "Portage package:"))
    assert page._install_method.text().startswith("Install method:")
    assert page._python.text().startswith("Python:")
    assert page._qt.text().startswith("Qt:")
    assert page._pyside.text().startswith("PySide:")
    page._open_project()
    page._open_license()
    page._maintainer_button.click()
    assert opened == [PROJECT_URL, LICENSE_URL, MAINTAINER_GITHUB_URL]


def test_about_check_up_to_date(qapp) -> None:
    opened: list[str] = []
    result = UpdateCheckResult(
        status="up_to_date",
        installed=__version__,
        latest=__version__,
        html_url=RELEASE_URL,
    )
    page = AboutPage(open_url=opened.append, checker=lambda _installed: result)
    page.start_check()
    _pump_until(qapp, lambda: page.update_status_text() != "Checking...")
    assert page.update_status_text() == "Up to date"
    assert page.view_release_enabled() is False
    page._view_release_button.click()
    assert opened == []
    page.shutdown_update_thread()


def test_about_check_update_available_opens_release_only_on_click(qapp) -> None:
    opened: list[str] = []
    result = UpdateCheckResult(
        status="update_available",
        installed="1.4.0",
        latest="1.5.0",
        html_url=RELEASE_URL,
    )
    page = AboutPage(open_url=opened.append, checker=lambda _installed: result)
    page.start_check()
    _pump_until(qapp, lambda: page.update_status_text() != "Checking...")
    assert "Update available" in page.update_status_text()
    assert "Available: 1.5.0" in page.update_status_text()
    assert page.view_release_enabled() is True
    assert opened == []
    page._view_release_button.click()
    assert opened == [RELEASE_URL]
    page.shutdown_update_thread()


def test_about_check_failure(qapp) -> None:
    opened: list[str] = []
    result = UpdateCheckResult(status="error", installed=__version__, detail="timeout")
    page = AboutPage(open_url=opened.append, checker=lambda _installed: result)
    page.start_check()
    _pump_until(qapp, lambda: page.update_status_text() != "Checking...")
    assert page.update_status_text() == "Unable to check for updates"
    assert page.view_release_enabled() is False
    page._view_release_button.click()
    assert opened == []
    page.shutdown_update_thread()


def test_about_rejects_disallowed_release_url(qapp) -> None:
    opened: list[str] = []
    result = UpdateCheckResult(
        status="update_available",
        installed="1.4.0",
        latest="1.5.0",
        html_url="https://evil.example/releases/tag/v1.5.0",
    )
    page = AboutPage(open_url=opened.append, checker=lambda _installed: result)
    page.start_check()
    _pump_until(qapp, lambda: page.update_status_text() != "Checking...")
    assert "Update available" in page.update_status_text()
    assert "Available: 1.5.0" in page.update_status_text()
    assert page.view_release_enabled() is False
    page._view_release_button.click()
    assert opened == []
    page.shutdown_update_thread()


def test_rpm_about_update_launch_requires_disconnect_and_confirmation(qapp, monkeypatch) -> None:
    info = InstallInfo("2.7.2", "", "", "rpm", False, rpm_version="2.7.2-1.fc44")
    launches = []
    quits = []
    connected = [True]
    page = AboutPage(
        install_info=info,
        can_update=lambda: not connected[0],
        quit_for_update=lambda: quits.append(True),
    )
    result = UpdateCheckResult(status="update_available", installed="2.7.2", latest="2.7.3")
    page._apply_result(result)
    assert page._install_update_button.isEnabled()
    warnings = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: warnings.append(args))
    monkeypatch.setattr("open40vpn.gui.about_page.os.path.isfile", lambda _path: True)
    monkeypatch.setattr(
        "open40vpn.updates.terminal.shutil.which",
        lambda name: "/usr/bin/ptyxis" if name == "ptyxis" else None,
    )
    monkeypatch.setattr(
        "open40vpn.gui.about_page.subprocess.Popen",
        lambda argv, **kwargs: launches.append((argv, kwargs)),
    )
    page._install_update_button.click()
    assert warnings and not launches and not quits
    connected[0] = False
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    page._install_update_button.click()
    assert not launches and not quits
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    page._install_update_button.click()
    assert len(launches) == 1 and quits == [True]
    argv, kwargs = launches[0]
    assert argv[:5] == [
        "/usr/bin/ptyxis",
        "--",
        "/usr/bin/python3",
        "-I",
        "/usr/libexec/open40vpn/update.py",
    ]
    assert argv[argv.index("--version") + 1] == "2.7.3"
    assert kwargs["start_new_session"] is True
    page.close()


def test_about_channel_selection_uses_separate_checkers(qapp, monkeypatch) -> None:
    seen: list[str] = []

    def stable(installed: str) -> UpdateCheckResult:
        seen.append("stable")
        return UpdateCheckResult(status="up_to_date", installed=installed, latest=installed)

    def development(installed: str) -> UpdateCheckResult:
        seen.append("development")
        return UpdateCheckResult(
            status="up_to_date", installed=installed, latest=installed, channel="development"
        )

    monkeypatch.setattr("open40vpn.gui.about_page.check_development_update", development)
    page = AboutPage(checker=stable)
    assert page._channel.itemText(0) == "Stable releases"
    assert page._channel.itemText(1) == "Development"
    page._channel.setCurrentIndex(1)
    page.start_check()
    _pump_until(qapp, lambda: page._check_button.isEnabled())
    assert seen == ["development"]
    page._channel.setCurrentIndex(0)
    page.start_check()
    _pump_until(qapp, lambda: page._check_button.isEnabled())
    assert seen == ["development", "stable"]
    page.shutdown_update_thread()
