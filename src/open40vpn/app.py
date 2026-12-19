# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 TimeWizard007 (upstream).
# Copyright (C) 2026 Mehdi and Open40VPN contributors (modifications).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Application entry point.

This module constructs the Qt application and main window. It does not
perform networking, authentication, or privileged operations.
"""

from __future__ import annotations

import sys
from collections.abc import Callable

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from open40vpn import APP_NAME, __version__
from open40vpn.gui.dependency_dialog import show_missing_dependency_dialog
from open40vpn.gui.icons import application_icon
from open40vpn.gui.main_window import MainWindow
from open40vpn.gui.single_instance import SingleInstance
from open40vpn.metadata import DESKTOP_FILENAME
from open40vpn.runtime import detach_from_launcher_window, is_running_as_root
from open40vpn.system.dependencies import (
    PreflightReport,
    check_gui_startup,
    format_missing_dependencies_message,
    prepare_qt_platform_for_missing_dependencies,
    qt_platform_can_start_safely,
)


def main(
    argv: list[str] | None = None,
    *,
    running_as_root: Callable[[], bool] = is_running_as_root,
    check_dependencies: Callable[[], PreflightReport] = check_gui_startup,
    present_root_error: Callable[[], None] | None = None,
    present_dependency_error: Callable[[PreflightReport], None] | None = None,
    create_window: Callable[[], MainWindow] | None = None,
    create_application: Callable[[list[str]], QApplication] | None = None,
) -> int:
    """Start the GUI.

    Preflight runs before the main window is created. Missing libraries produce
    a dialog (when Qt can start) and a stderr message. Nothing is installed.

    Returns:
        ``1`` if the process is root or required runtime libraries are missing.
        Also returns ``1`` if instance ownership cannot be safely established,
        ``0`` if an existing GUI handles the launch, or the Qt event-loop exit code.
    """
    args = list(sys.argv if argv is None else argv)
    desktop_autostart = "--desktop-autostart" in args[1:]
    args = [arg for index, arg in enumerate(args) if index == 0 or arg != "--desktop-autostart"]
    detach_from_launcher_window()
    report = check_dependencies()

    if running_as_root():
        _present_root_block(
            args,
            report,
            present_root_error=present_root_error,
            create_application=create_application,
        )
        return 1

    if not report.ok:
        _present_dependency_block(
            args,
            report,
            present_dependency_error=present_dependency_error,
            create_application=create_application,
        )
        return 1

    app = _ensure_application(args, create_application)
    _configure_application(app)
    instance = SingleInstance()
    try:
        try:
            if not instance.start(activate_existing=not desktop_autostart):
                return 0
        except OSError as exc:
            print(f"{APP_NAME}: {exc}", file=sys.stderr)
            return 1
        window = (create_window or MainWindow)()
        instance.set_activation_handler(window.restore_from_tray)
        window.show()
        if desktop_autostart:
            window.schedule_login_connect()
        return app.exec()
    finally:
        instance.close()


def _present_root_block(
    args: list[str],
    report: PreflightReport,
    *,
    present_root_error: Callable[[], None] | None,
    create_application: Callable[[list[str]], QApplication] | None,
) -> None:
    if present_root_error is not None:
        _ensure_application(args, create_application)
        present_root_error()
        return
    if _can_show_qt_dialog(report):
        app = _ensure_application(args, create_application)
        _configure_application(app)
        _show_root_error()
        return
    print(
        "This application must never run as root.\nThe GUI stays unprivileged.",
        file=sys.stderr,
    )


def _present_dependency_block(
    args: list[str],
    report: PreflightReport,
    *,
    present_dependency_error: Callable[[PreflightReport], None] | None,
    create_application: Callable[[list[str]], QApplication] | None,
) -> None:
    prepare_qt_platform_for_missing_dependencies(report)
    print(format_missing_dependencies_message(report), file=sys.stderr, end="")
    if present_dependency_error is not None:
        _ensure_application(args, create_application)
        present_dependency_error(report)
        return
    if _can_show_qt_dialog(report):
        app = _ensure_application(args, create_application)
        _configure_application(app)
        show_missing_dependency_dialog(report)


def _can_show_qt_dialog(report: PreflightReport) -> bool:
    return QApplication.instance() is not None or qt_platform_can_start_safely(report)


def _configure_application(app: QApplication) -> None:
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("open40vpn")
    app.setDesktopFileName(DESKTOP_FILENAME.removesuffix(".desktop"))
    app.setWindowIcon(application_icon())
    app.setStyle("Fusion")


def _ensure_application(
    args: list[str],
    factory: Callable[[list[str]], QApplication] | None,
) -> QApplication:
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    create = factory or QApplication
    return create(args)


def _show_root_error() -> None:
    QMessageBox.critical(
        None,
        APP_NAME,
        "This application must never run as root.\n\n"
        "The GUI stays unprivileged. Privileged VPN operations use a "
        "minimal polkit helper, not a root GUI.",
    )


if __name__ == "__main__":
    raise SystemExit(main())
