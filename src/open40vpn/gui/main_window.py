# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Main application window and navigation."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import replace

from PySide6.QtCore import QSettings, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from open40vpn import APP_NAME, __version__
from open40vpn.desktop.network_recovery import NetworkRecovery, read_default_routes, suspend_offset
from open40vpn.desktop.settings import (
    load_desktop_preferences,
    save_desktop_preferences,
)
from open40vpn.gui.about_page import AboutPage
from open40vpn.gui.connection_page import ConnectionPage
from open40vpn.gui.diagnostics_page import DiagnosticsPage
from open40vpn.gui.embedded_saml import (
    EmbeddedSamlController,
    EmbeddedSamlLauncher,
    embedded_browser_available,
)
from open40vpn.gui.event_pump import BackendEventPump
from open40vpn.gui.icons import application_icon
from open40vpn.gui.logs_page import LogsPage
from open40vpn.gui.profiles_page import ProfilesPage
from open40vpn.gui.settings_page import SettingsPage
from open40vpn.gui.tray import TRAY_STILL_RUNNING_MESSAGE, TrayController
from open40vpn.gui.windowing import (
    apply_always_on_top,
    clear_transient_parent,
    configure_independent_main_window,
)
from open40vpn.helper.ipsec_runtime import inspect_owned_ipsec_state
from open40vpn.profiles.manager import ProfileManager
from open40vpn.updates.cache import (
    record_check,
    record_notified_version,
    should_auto_check,
    should_notify_update,
)
from open40vpn.updates.checker import UpdateCheckResult, check_for_update
from open40vpn.vpn.backend import VpnBackend, VpnEvent
from open40vpn.vpn.detect import detect_openfortivpn
from open40vpn.vpn.ipsec.secrets import IpsecCredentials
from open40vpn.vpn.log_buffer import LogBuffer, LogLevel
from open40vpn.vpn.models import ConnectionState, VpnErrorCode, VpnSnapshot, state_label

_NAV_ITEMS: tuple[str, ...] = (
    "Connection",
    "Profiles",
    "Diagnostics",
    "Logs",
    "Settings",
    "About",
)


class MainWindow(QMainWindow):
    """Primary window: sidebar navigation plus stacked pages."""

    # Queued so helper/timeout worker threads cannot nest inside closeEvent and
    # cannot create a QTimer on a thread that has no Qt event loop.
    _shutdown_complete = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        profile_manager: ProfileManager | None = None,
        vpn_backend: VpnBackend | None = None,
        log_buffer: LogBuffer | None = None,
        detect=detect_openfortivpn,
        settings: QSettings | None = None,
        tray_available: bool | None = None,
        update_checker: Callable[[str], UpdateCheckResult] | None = None,
        auto_check_delay_ms: int = 2500,
    ) -> None:
        super().__init__(None)
        _ = parent
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(application_icon())
        self.setMinimumSize(640, 420)
        self.resize(960, 640)
        self._settings = settings or QSettings(
            "open40vpn",
            "open40vpn",
        )
        self._prefs = load_desktop_preferences(self._settings)
        self._always_on_top = self._prefs.always_on_top
        configure_independent_main_window(self, always_on_top=self._always_on_top)

        self._profile_manager = profile_manager or ProfileManager()
        self._log_buffer = log_buffer if log_buffer is not None else LogBuffer()
        self._saml_launcher = EmbeddedSamlLauncher(lambda: self._vpn.snapshot())
        self._vpn = vpn_backend or VpnBackend(
            log_buffer=self._log_buffer, browser=self._saml_launcher
        )
        self._saml_controller = EmbeddedSamlController(self._saml_launcher, self._vpn, self)
        if vpn_backend is not None and log_buffer is None:
            self._log_buffer = vpn_backend.log_buffer
        self._vpn.set_auto_reconnect(self._prefs.auto_reconnect)
        self._vpn.set_reconnect_credentials_provider(self._saved_retry_credentials)
        self._load_profile_reconnect_modes()
        self._log_owned_ipsec_leftover()

        self._quit_started = False
        self._can_finish_close = False
        self._close_finalized = False
        self._force_quit = False
        self._interactive_tray_hint = True
        self._last_notified_state: ConnectionState | None = None
        self._tray: TrayController | None = None
        self._shutdown_complete.connect(self._finish_close, Qt.ConnectionType.QueuedConnection)

        self._connection_page = ConnectionPage(
            self._profile_manager, self._vpn, settings=self._settings
        )
        self._profiles_page = ProfilesPage(
            self._profile_manager,
            self._vpn,
            on_connect=lambda: self.show_page("Connection"),
            select_profile=self._connection_page.select_profile,
            settings=self._settings,
        )
        self._diagnostics_page = DiagnosticsPage(
            self._profile_manager,
            self._vpn,
            self._connection_page.selected_profile,
            detect=detect,
            desktop_info=self._desktop_diagnostics,
        )
        self._logs_page = LogsPage(self._log_buffer, settings=self._settings)
        self._settings_page = SettingsPage(
            self._profile_manager,
            preferences=self._prefs,
            on_always_on_top=self.set_always_on_top,
            on_close_to_tray=self.set_close_to_tray,
            on_auto_reconnect=self.set_auto_reconnect,
            on_network_recovery=self.set_network_recovery,
            on_auto_check_updates=self.set_auto_check_updates,
            on_autostart=self.set_autostart,
            log_buffer=self._log_buffer,
            tray_available=True,
        )
        self._update_checker = update_checker or (lambda installed: check_for_update(installed))
        self._auto_check_delay_ms = max(0, int(auto_check_delay_ms))
        self._about_page = AboutPage(
            checker=self._update_checker,
            on_check_finished=self._on_update_check_finished,
            settings=self._settings,
            can_update=self._can_update,
            quit_for_update=self.request_quit,
        )

        self._stack = QStackedWidget()
        self._stack.addWidget(self._connection_page)
        self._stack.addWidget(self._profiles_page)
        self._stack.addWidget(self._diagnostics_page)
        self._stack.addWidget(self._logs_page)
        self._stack.addWidget(self._settings_page)
        self._stack.addWidget(self._about_page)

        self._nav = QListWidget()
        self._nav.setObjectName("navList")
        self._nav.setFixedWidth(160)
        for label in _NAV_ITEMS:
            QListWidgetItem(label, self._nav)
        self._nav.setCurrentRow(0)
        self._nav.currentRowChanged.connect(self._on_nav_changed)

        header = QLabel(f'Open40<span style="color:#2583DB;">VPN</span>  ·  v{__version__}')
        header.setTextFormat(Qt.TextFormat.RichText)
        header.setObjectName("appHeader")
        header.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        body = QWidget()
        body_layout = QHBoxLayout(body)
        body_layout.setContentsMargins(12, 8, 12, 12)
        body_layout.setSpacing(12)
        body_layout.addWidget(self._nav)
        body_layout.addWidget(self._stack, stretch=1)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        policy_button = QPushButton("Connection automation…")
        policy_button.clicked.connect(self._edit_connection_policy)
        layout.addWidget(header)
        layout.addWidget(policy_button)
        layout.addWidget(body, stretch=1)
        self.setCentralWidget(central)

        self.statusBar().showMessage("Disconnected")
        self._pump = BackendEventPump(self._vpn, self._log_buffer, parent=self)
        self._pump.state_changed.connect(self._on_vpn_snapshot)
        self._pump.user_error.connect(self._on_vpn_error)
        self._pump.log_record.connect(self._logs_page.append_record)
        self._pump.shutdown_complete.connect(self._shutdown_complete)

        self._tray = TrayController(
            self,
            available=tray_available,
            on_show=self.restore_from_tray,
            on_hide=self.hide,
            on_connect=self._tray_connect,
            on_disconnect=self._vpn.disconnect,
            on_reconnect=self._tray_reconnect,
            on_settings=lambda: self.show_page("Settings"),
            on_about=lambda: self.show_page("About"),
            on_quit=self.request_quit,
            on_profile=self._tray_connect_profile,
        )
        self._profile_manager.add_change_listener(self._refresh_tray_profiles)
        self._profile_manager.add_change_listener(self._load_profile_reconnect_modes)
        self._refresh_tray_profiles()
        self._settings_page.apply_preferences(self._prefs, tray_available=self._tray.available)
        if self._tray.available:
            app = QApplication.instance()
            if isinstance(app, QApplication):
                app.setQuitOnLastWindowClosed(False)
            self._tray.apply_snapshot(self._vpn.snapshot())
            self._tray.show()
        self._diagnostics_page.refresh(include_version=False)

        self._network_recovery = NetworkRecovery()
        self._network_timer = QTimer(self)
        self._network_timer.setInterval(3000)
        self._network_timer.timeout.connect(self._poll_network_recovery)
        self._network_timer.start()

        self._apply_style()
        if self._prefs.auto_check_updates:
            QTimer.singleShot(self._auto_check_delay_ms, self._maybe_auto_check)

    def _saved_retry_credentials(self, profile):
        store = self._profile_manager.psk_store
        psk = store.get(profile.id)
        if not psk:
            return None
        if profile.is_ipsec_saml_preauth():
            return IpsecCredentials(psk, "", "")
        password = store.get_xauth_password(profile.id)
        if not password or not profile.username_hint:
            return None
        return IpsecCredentials(psk, profile.username_hint, password)

    def _load_profile_reconnect_modes(self) -> None:
        embedded = set()
        for profile in self._profile_manager.list_profiles():
            if (
                profile.is_ipsec_saml_preauth()
                and self._settings.value(f"vpn/embedded_saml/{profile.id}", False, type=bool)
                and embedded_browser_available()
            ):
                embedded.add(profile.id)
            mode = self._settings.value(f"vpn/profile_policy/{profile.id}", "inherit")
            if mode not in {"inherit", "off", "reconnect", "always_up"}:
                mode = "inherit"
            self._vpn.set_profile_reconnect_mode(profile.id, mode)
        self._saml_launcher.set_profiles(embedded)

    def _edit_connection_policy(self) -> None:
        profile = self._connection_page.selected_profile()
        if profile is None:
            QMessageBox.information(self, APP_NAME, "Select a VPN profile first.")
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Connection automation")
        form = QFormLayout(dialog)
        name = QLabel(profile.name)
        name.setTextFormat(Qt.TextFormat.PlainText)
        form.addRow("Profile:", name)
        mode = QComboBox(dialog)
        for label, value in (
            ("Use global setting", "inherit"),
            ("Off", "off"),
            ("Reconnect on tunnel loss", "reconnect"),
            ("Always Up (bounded recovery)", "always_up"),
        ):
            mode.addItem(label, value)
        current = self._settings.value(f"vpn/profile_policy/{profile.id}", "inherit")
        mode.setCurrentIndex(max(0, mode.findData(current)))
        form.addRow("Recovery:", mode)
        login = QCheckBox("Connect this profile at desktop login")
        login.setChecked(self._settings.value("vpn/login_profile", "") == profile.id)
        form.addRow(login)
        login_note = QLabel(
            "Enable application autostart in Settings. Only one profile can connect "
            "at login; SAML/MFA still requires sign-in."
        )
        login_note.setWordWrap(True)
        form.addRow(login_note)
        embedded = QCheckBox("Use embedded SAML browser (experimental)")
        available = embedded_browser_available() if profile.is_ipsec_saml_preauth() else False
        embedded.setEnabled(available)
        embedded.setChecked(
            available and self._settings.value(f"vpn/embedded_saml/{profile.id}", False, type=bool)
        )
        form.addRow(embedded)
        if profile.is_ipsec_saml_preauth() and not available:
            browser_note = QLabel("Qt WebEngine is unavailable. The system browser will be used.")
        else:
            browser_note = QLabel(
                "IKEv2 SAML only. Use the system browser if your identity provider "
                "blocks embedded sign-in."
            )
        browser_note.setWordWrap(True)
        form.addRow(browser_note)
        note = QLabel(
            "Always Up retries transient recovery failures within the existing retry limit. "
            "Manual Disconnect and Quit stop recovery. Authentication and certificate "
            "failures are not retried automatically. IPsec recovery requires saved credentials."
        )
        note.setWordWrap(True)
        form.addRow(note)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            selected = str(mode.currentData())
            self._settings.setValue(f"vpn/profile_policy/{profile.id}", selected)
            self._vpn.set_profile_reconnect_mode(profile.id, selected)
            self._settings.setValue(f"vpn/embedded_saml/{profile.id}", embedded.isChecked())
            self._load_profile_reconnect_modes()
            if login.isChecked():
                self._settings.setValue("vpn/login_profile", profile.id)
            elif self._settings.value("vpn/login_profile", "") == profile.id:
                self._settings.remove("vpn/login_profile")

    def schedule_login_connect(self) -> None:
        """Called only for an explicit desktop autostart launch."""
        QTimer.singleShot(3000, self._login_connect)

    def _login_connect(self) -> None:
        if self._quit_started or not self._prefs.autostart:
            return
        profile_id = self._settings.value("vpn/login_profile", "")
        if not isinstance(profile_id, str) or not profile_id:
            return
        if self._profile_manager.get(profile_id) is None:
            return
        snapshot = self._vpn.snapshot()
        if snapshot.state is not ConnectionState.DISCONNECTED or snapshot.attempt_id:
            return
        self._tray_connect_profile(profile_id)

    def _desktop_diagnostics(self) -> dict[str, str]:
        tray = self._tray
        available = bool(tray is not None and tray.available)
        active = bool(tray is not None and tray.active)
        return {
            "tray_available": "Yes" if available else "No",
            "tray_active": "Yes" if active else "No",
            "close_behavior": (
                "Minimize to system tray" if self._prefs.close_to_tray else "Exit application"
            ),
            "autostart_enabled": "Yes" if self._prefs.autostart else "No",
        }

    def _log_owned_ipsec_leftover(self) -> None:
        leftover = inspect_owned_ipsec_state()
        if not leftover.has_owned_leftover:
            return
        self._log_buffer.append(
            "vpn",
            "Leftover application-owned IPsec state was detected. See Diagnostics. "
            "The next IPsec or SSL connect cleans only that owned state.",
            severity=LogLevel.WARNING,
        )

    @property
    def profile_manager(self) -> ProfileManager:
        return self._profile_manager

    @property
    def vpn_backend(self) -> VpnBackend:
        return self._vpn

    @property
    def connection_page(self) -> ConnectionPage:
        return self._connection_page

    @property
    def profiles_page(self) -> ProfilesPage:
        return self._profiles_page

    @property
    def logs_page(self) -> LogsPage:
        return self._logs_page

    @property
    def diagnostics_page(self) -> DiagnosticsPage:
        return self._diagnostics_page

    @property
    def settings_page(self) -> SettingsPage:
        return self._settings_page

    @property
    def about_page(self) -> AboutPage:
        return self._about_page

    @property
    def tray(self) -> TrayController:
        assert self._tray is not None
        return self._tray

    def always_on_top(self) -> bool:
        return self._always_on_top

    def set_always_on_top(self, enabled: bool) -> None:
        self._always_on_top = bool(enabled)
        self._prefs = replace(self._prefs, always_on_top=self._always_on_top)
        save_desktop_preferences(self._settings, self._prefs)
        apply_always_on_top(self, self._always_on_top)

    def set_close_to_tray(self, enabled: bool) -> None:
        self._prefs = replace(
            self._prefs,
            close_to_tray=bool(enabled) and self.tray.available,
        )
        save_desktop_preferences(self._settings, self._prefs)

    def set_network_recovery(self, enabled: bool) -> None:
        self._prefs = replace(self._prefs, network_recovery=bool(enabled))
        save_desktop_preferences(self._settings, self._prefs)
        self._network_recovery = NetworkRecovery()

    def _poll_network_recovery(self) -> None:
        if self._quit_started or not self._prefs.network_recovery:
            return
        snapshot = self._vpn.snapshot()
        if self._network_recovery.observe(
            snapshot,
            enabled=self._prefs.network_recovery,
            routes=read_default_routes(),
            offset=suspend_offset(),
            now=time.monotonic(),
        ):
            self._vpn.reconnect(expected_active_attempt=snapshot.attempt_id)

    def set_auto_reconnect(self, enabled: bool) -> None:
        self._prefs = replace(self._prefs, auto_reconnect=bool(enabled))
        save_desktop_preferences(self._settings, self._prefs)
        self._vpn.set_auto_reconnect(enabled)

    def set_auto_check_updates(self, enabled: bool) -> None:
        self._prefs = replace(self._prefs, auto_check_updates=bool(enabled))
        save_desktop_preferences(self._settings, self._prefs)

    def set_autostart(self, enabled: bool) -> None:
        self._prefs = replace(self._prefs, autostart=bool(enabled))
        save_desktop_preferences(self._settings, self._prefs)

    def _maybe_auto_check(self) -> None:
        if self._close_finalized or self._quit_started:
            return
        if not self._prefs.auto_check_updates:
            return
        if not should_auto_check(self._settings):
            return
        self._about_page.start_check()

    def _on_update_check_finished(self, result: UpdateCheckResult) -> None:
        record_check(
            self._settings,
            version=result.latest,
            html_url=result.html_url if result.status != "error" else None,
        )
        if result.status != "update_available" or not result.latest:
            return
        if not should_notify_update(self._settings, result.latest):
            return
        self.tray.notify(
            APP_NAME,
            f"Update available: {result.installed} → {result.latest}",
        )
        record_notified_version(self._settings, result.latest)

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802 — Qt API
        super().showEvent(event)
        clear_transient_parent(self)

    def connection_status(self) -> str:
        return self._connection_page.status_text()

    def show_page(self, name: str) -> None:
        try:
            index = _NAV_ITEMS.index(name)
        except ValueError:
            return
        self._nav.setCurrentRow(index)
        self.restore_from_tray()

    def restore_from_tray(self) -> None:
        if self._quit_started or self._close_finalized:
            return
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def _can_update(self) -> bool:
        snapshot = self._vpn.snapshot()
        return (
            snapshot.state is ConnectionState.DISCONNECTED
            and not snapshot.reconnect_pending
            and not snapshot.manual_reconnect
            and not self._quit_started
        )

    def request_quit(self) -> None:
        self._force_quit = True
        self.close()

    def closeEvent(self, event: QCloseEvent) -> None:
        if (
            not self._force_quit
            and self._prefs.close_to_tray
            and self.tray.available
            and not self._quit_started
        ):
            event.ignore()
            self.hide()
            self._log_buffer.append("vpn", "Application minimized to system tray.")
            if not self._prefs.tray_hint_shown:
                self.tray.notify(APP_NAME, TRAY_STILL_RUNNING_MESSAGE)
                if self._interactive_tray_hint:
                    QMessageBox.information(self, APP_NAME, TRAY_STILL_RUNNING_MESSAGE)
                self._prefs = replace(self._prefs, tray_hint_shown=True)
                save_desktop_preferences(self._settings, self._prefs)
            return
        if self._can_finish_close:
            event.accept()
            super().closeEvent(event)
            return
        event.ignore()
        if self._quit_started:
            return
        self._quit_started = True
        self.statusBar().showMessage("Closing...")
        self._vpn.begin_shutdown(on_complete=self._pump.shutdown_mailbox.post_shutdown)
        self._connection_page.apply_snapshot(self._vpn.snapshot())
        self.tray.apply_snapshot(self._vpn.snapshot())
        self._pump.schedule_drain()

    def close_finalized(self) -> bool:
        return self._close_finalized

    def _finish_close(self) -> None:
        if self._close_finalized:
            return
        self._close_finalized = True
        self._can_finish_close = True
        self._about_page.shutdown_update_thread()
        self._saml_controller.stop()
        self._pump.stop()
        if self._tray is not None:
            self._tray.dispose()
        app = QApplication.instance()
        if isinstance(app, QApplication):
            app.setQuitOnLastWindowClosed(True)
        self.close()
        # Closing an already-hidden window (X -> tray, then Tray -> Quit) does
        # not emit lastWindowClosed, so QuitOnLastWindowClosed cannot end
        # app.exec(). quit() is the tray-app termination path.
        if isinstance(app, QApplication):
            app.quit()

    def _refresh_tray_profiles(self) -> None:
        self.tray.set_profiles(
            [
                (profile.id, profile.name)
                for profile in self._profile_manager.list_profiles()
                if profile.is_connectable()
            ]
        )
        self.tray.apply_snapshot(self._vpn.snapshot())

    def _tray_connect_profile(self, profile_id: str) -> None:
        snapshot = self._vpn.snapshot()
        if snapshot.state not in {ConnectionState.DISCONNECTED, ConnectionState.FAILED}:
            return
        if snapshot.reconnect_pending or snapshot.manual_reconnect or self._quit_started:
            return
        self.show_page("Connection")
        if self._connection_page.select_profile(profile_id):
            self._connection_page._on_action_clicked()

    def _tray_connect(self) -> None:
        self._connection_page._on_action_clicked()

    def _tray_reconnect(self) -> None:
        self._vpn.reconnect(self._connection_page.selected_profile())

    def _on_nav_changed(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        if index == 2:
            self._diagnostics_page.refresh()

    def _on_vpn_snapshot(self, snapshot: VpnSnapshot) -> None:
        self._saml_controller.apply_snapshot(snapshot)
        self._connection_page.apply_snapshot(snapshot)
        self._profiles_page.apply_snapshot(snapshot)
        if snapshot.manual_reconnect:
            self.statusBar().showMessage("Reconnecting...")
        else:
            self.statusBar().showMessage(state_label(snapshot.state))
        self.tray.apply_snapshot(snapshot)
        self._notify_state(snapshot)

    def _notify_state(self, snapshot: VpnSnapshot) -> None:
        if snapshot.state is self._last_notified_state and not snapshot.reconnect_pending:
            return
        previous = self._last_notified_state
        self._last_notified_state = snapshot.state
        if snapshot.reconnect_pending and previous is ConnectionState.FAILED:
            self.tray.notify(APP_NAME, "Reconnecting in 5 seconds...")
            return
        connected = snapshot.state is ConnectionState.CONNECTED
        if connected and previous is not ConnectionState.CONNECTED:
            if previous is ConnectionState.FAILED:
                self.tray.notify(APP_NAME, "VPN reconnected successfully.")
            else:
                self.tray.notify(APP_NAME, "VPN connected.")
        elif (
            snapshot.state is ConnectionState.FAILED
            and snapshot.error_code is VpnErrorCode.CONNECTION_LOST
            and not snapshot.shutdown_in_progress
        ):
            self.tray.notify(APP_NAME, "VPN connection was lost.")

    def _on_vpn_error(self, event: VpnEvent) -> None:
        if self._quit_started:
            return
        self._connection_page.show_user_error(event)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QLabel#appHeader {
                font-size: 16px;
                font-weight: 600;
                padding: 14px 16px 8px 16px;
            }
            QListWidget#navList {
                border: none;
                outline: none;
                padding: 8px 0;
                font-size: 14px;
            }
            QListWidget#navList::item {
                padding: 10px 14px;
            }
            QLabel#pageTitle {
                font-size: 20px;
                font-weight: 600;
            }
            QPushButton#connectButton {
                font-size: 16px;
                font-weight: 600;
                min-height: 48px;
                padding: 12px 24px;
            }
            QPushButton#reconnectButton {
                font-size: 14px;
                min-height: 36px;
                padding: 8px 16px;
            }
            QFrame#profileCard {
                border: 1px solid palette(mid);
                border-radius: 6px;
            }
            QLabel#profileCardName {
                font-size: 16px;
                font-weight: 600;
            }
            QLabel#profileDefaultBadge {
                font-weight: 600;
            }
            QLabel#profileConnectFeedback {
                font-weight: 600;
            }
            """
        )
