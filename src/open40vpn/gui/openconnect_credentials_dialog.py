# SPDX-License-Identifier: GPL-3.0-or-later
"""Connect-time credentials for the experimental OpenConnect backend."""

from __future__ import annotations

from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QWidget

from open40vpn.profiles.model import ConnectionProfile
from open40vpn.vpn.openconnect import OpenConnectCredentials, valid_credentials


def prompt_openconnect_credentials(
    profile: ConnectionProfile, *, parent: QWidget | None = None
) -> OpenConnectCredentials | None:
    dialog = QDialog(parent)
    dialog.setWindowTitle("OpenConnect SSL VPN")
    form = QFormLayout(dialog)
    note = QLabel("Enter your SSL VPN credentials. The password is not saved.")
    note.setWordWrap(True)
    form.addRow(note)
    username = QLineEdit(profile.username_hint)
    username.setObjectName("openconnectUsername")
    password = QLineEdit()
    password.setObjectName("openconnectPassword")
    password.setEchoMode(QLineEdit.EchoMode.Password)
    form.addRow("Username:", username)
    form.addRow("Password:", password)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
    )
    ok = buttons.button(QDialogButtonBox.StandardButton.Ok)

    def refresh() -> None:
        ok.setEnabled(valid_credentials(username.text(), password.text()))

    username.textChanged.connect(refresh)
    password.textChanged.connect(refresh)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    form.addRow(buttons)
    refresh()
    if username.text():
        password.setFocus()
    try:
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return OpenConnectCredentials(username.text().strip(), password.text())
        return None
    finally:
        password.clear()
        username.clear()
        dialog.deleteLater()
