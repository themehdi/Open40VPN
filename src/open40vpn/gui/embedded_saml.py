# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Opt-in IKEv2 SAML web view; worker threads never access Qt widgets."""

from __future__ import annotations

import importlib
import queue
import threading
from collections.abc import Callable

from PySide6.QtCore import QObject, Qt, QTimer, QUrl
from PySide6.QtWidgets import QDialog, QLabel, QMessageBox, QPushButton, QVBoxLayout

from open40vpn.vpn.browser import BrowserLaunchError, SystemBrowserLauncher
from open40vpn.vpn.embedded_policy import allowed_url, valid_callback
from open40vpn.vpn.models import ConnectionState, VpnSnapshot

_AUTH_STATES = {ConnectionState.STARTING, ConnectionState.WAITING_FOR_AUTH}


def embedded_browser_available() -> bool:
    """Check optional WebEngine imports without creating a browser or network request."""
    try:
        importlib.import_module("PySide6.QtWebEngineCore")
        importlib.import_module("PySide6.QtWebEngineWidgets")
    except (ImportError, OSError, RuntimeError):
        return False
    return True


class EmbeddedSamlLauncher:
    """Queue authenticated attempt metadata; leave normal browser behavior unchanged."""

    def __init__(self, snapshot: Callable[[], VpnSnapshot]) -> None:
        self._snapshot = snapshot
        self._lock = threading.Lock()
        self._profiles: frozenset[str] = frozenset()
        self.requests: queue.SimpleQueue[tuple[int | None, str, str]] = queue.SimpleQueue()
        self._system = SystemBrowserLauncher()

    def set_profiles(self, profiles: set[str]) -> None:
        with self._lock:
            self._profiles = frozenset(profiles)

    def open(self, url: str) -> None:
        self._system.open(url)

    def open_with_callback(self, url: str, callback: str) -> None:
        snapshot = self._snapshot()
        with self._lock:
            embedded = snapshot.profile_id in self._profiles
        if not embedded:
            self.open(url)
            return
        if snapshot.state not in _AUTH_STATES:
            raise BrowserLaunchError("SAML connection attempt is no longer active.")
        if not valid_callback(callback) or not url.startswith("https://"):
            raise BrowserLaunchError("Embedded SAML requires HTTPS and a valid local callback.")
        if not allowed_url(url, callback):
            raise BrowserLaunchError("Embedded SAML sign-in URL is not allowed.")
        self.requests.put((snapshot.attempt_id, url, callback))


def _create_dialog(parent, url: str, callback: str):
    """Load WebEngine lazily; packages without it keep the ordinary browser."""
    from PySide6.QtWebEngineCore import (
        QWebEnginePage,
        QWebEngineProfile,
        QWebEngineSettings,
        QWebEngineUrlRequestInterceptor,
    )
    from PySide6.QtWebEngineWidgets import QWebEngineView

    class Filter(QWebEngineUrlRequestInterceptor):
        def interceptRequest(self, info):
            info.block(not allowed_url(info.requestUrl().toString(), callback, resource=True))

    class Page(QWebEnginePage):
        def acceptNavigationRequest(self, url, kind, is_main_frame):
            return allowed_url(url.toString(), callback, resource=not is_main_frame)

        def createWindow(self, kind):
            return None

        def chooseFiles(self, mode, old_files, accepted_mime_types):
            return []

    dialog = QDialog(parent)
    dialog.setWindowTitle("Open40VPN — SAML sign-in")
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.resize(900, 700)
    layout = QVBoxLayout(dialog)
    note = QLabel("Sign in with your organization's identity provider. Cancel to stop VPN sign-in.")
    note.setWordWrap(True)
    layout.addWidget(note)
    origin = QLabel()
    origin.setTextFormat(Qt.TextFormat.PlainText)
    origin.setWordWrap(True)
    layout.addWidget(origin)
    view = QWebEngineView(dialog)
    profile = QWebEngineProfile(dialog)
    interceptor = Filter(profile)
    profile.setUrlRequestInterceptor(interceptor)
    profile.downloadRequested.connect(lambda download: download.cancel())
    page = Page(profile, view)
    page.certificateError.connect(lambda error: error.rejectCertificate())
    if hasattr(page, "permissionRequested"):
        page.permissionRequested.connect(lambda permission: permission.deny())
    else:
        page.featurePermissionRequested.connect(
            lambda host, feature: page.setFeaturePermission(
                host, feature, QWebEnginePage.PermissionPolicy.PermissionDeniedByUser
            )
        )
    settings = page.settings()
    for name in (
        "JavascriptCanOpenWindows",
        "JavascriptCanAccessClipboard",
        "LocalContentCanAccessFileUrls",
        "LocalContentCanAccessRemoteUrls",
        "AllowRunningInsecureContent",
    ):
        attribute = getattr(QWebEngineSettings.WebAttribute, name, None)
        if attribute is not None:
            settings.setAttribute(attribute, False)
    view.setPage(page)
    view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def show_origin(current):
        origin.setText(f"{current.scheme()}://{current.host()}")

    view.urlChanged.connect(show_origin)
    layout.addWidget(view, 1)
    cancel = QPushButton("Cancel sign-in")
    cancel.clicked.connect(dialog.reject)
    layout.addWidget(cancel)
    dialog._web_profile = profile
    dialog._web_interceptor = interceptor
    dialog._web_view = view
    view.load(QUrl(url))
    return dialog


class EmbeddedSamlController(QObject):
    """Own the sign-in dialog on the GUI thread and cancel stale attempts."""

    def __init__(self, launcher: EmbeddedSamlLauncher, backend, parent) -> None:
        super().__init__(parent)
        self._launcher = launcher
        self._backend = backend
        self._window = parent
        self._dialog = None
        self._attempt: int | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(100)
        self._timer.timeout.connect(self._drain)
        self._timer.start()

    def _drain(self) -> None:
        while True:
            try:
                attempt, url, callback = self._launcher.requests.get_nowait()
            except queue.Empty:
                return
            snapshot = self._backend.snapshot()
            if snapshot.attempt_id != attempt or snapshot.state not in _AUTH_STATES:
                continue
            if self._dialog is not None:
                continue
            try:
                self._dialog = _create_dialog(self._window, url, callback)
            except (ImportError, OSError, RuntimeError, AttributeError):
                self._backend.disconnect(wait=False)
                QMessageBox.warning(
                    self._window,
                    "Embedded SAML unavailable",
                    "Qt WebEngine is unavailable. Disable the embedded option and reconnect.",
                )
                continue
            self._attempt = attempt
            self._dialog.finished.connect(self._user_closed)
            self._dialog.show()

    def _user_closed(self, result: int) -> None:
        if self._dialog is None:
            return
        self._dialog = None
        snapshot = self._backend.snapshot()
        if snapshot.attempt_id == self._attempt and snapshot.state in _AUTH_STATES:
            self._backend.disconnect(wait=False)
        self._attempt = None

    def apply_snapshot(self, snapshot: VpnSnapshot) -> None:
        if self._dialog is not None and (
            snapshot.attempt_id != self._attempt or snapshot.state not in _AUTH_STATES
        ):
            self._dismiss()

    def _dismiss(self) -> None:
        dialog = self._dialog
        self._dialog = None
        self._attempt = None
        if dialog is not None:
            dialog.reject()

    def stop(self) -> None:
        self._timer.stop()
        self._dismiss()
        while True:
            try:
                self._launcher.requests.get_nowait()
            except queue.Empty:
                return
