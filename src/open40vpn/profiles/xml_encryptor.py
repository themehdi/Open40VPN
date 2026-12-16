# SPDX-License-Identifier: GPL-3.0-or-later
"""Administrator-only utility to encode PSKs in a copy of a VPN XML file."""

from __future__ import annotations

import os
import xml.etree.ElementTree as ET
from pathlib import Path

from open40vpn.profiles.forticlient_xml import (
    MAX_XML_BYTES,
    _parse_connection,
    read_xml_tree,
)
from open40vpn.profiles.transfer import ProfileTransferError
from open40vpn.profiles.xml_psk import XmlPskError, encrypt_psk


def encrypt_xml_file(source: Path, destination: Path, password: str | None = None) -> int:
    """Write a new XML file with only the supported IPsec PSK fields encrypted.

    The original is never modified. Existing output files are never overwritten.
    """
    root, connections = read_xml_tree(source)
    fields = []
    for index, connection in enumerate(connections, 1):
        matches = connection.findall("ike_settings/auth_data/preshared_key")
        if len(matches) != 1 or len(matches[0]) or matches[0].attrib or not matches[0].text:
            raise XmlPskError(f"Connection {index}: exactly one plaintext PSK is required.")
        field = matches[0]
        value = field.text
        if value.lstrip().casefold().startswith(("encx", "enc40:", "enc ")):
            raise XmlPskError(
                f"Connection {index}: replace the existing encrypted value with the actual PSK."
            )
        try:
            _parse_connection(connection)
        except ProfileTransferError as exc:
            raise XmlPskError(f"Connection {index}: {exc}") from exc
        fields.append(field)

    all_psk_fields = {
        node
        for node in root.iter()
        if isinstance(node.tag, str) and node.tag.rsplit("}", 1)[-1] == "preshared_key"
    }
    if all_psk_fields != set(fields):
        raise XmlPskError("Unexpected PSK field outside the supported IPsec connections.")

    # Encrypt every field before creating any output. Never emit plaintext on failure.
    for field in fields:
        field.text = encrypt_psk(field.text or "", password)
    data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
    if len(data) > MAX_XML_BYTES:
        raise XmlPskError("Encoded XML exceeds the import size limit.")
    fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except OSError:
        destination.unlink(missing_ok=True)
        raise
    return len(fields)


def main() -> int:
    """Launch a standalone local XML encryptor, with no network access."""
    from PySide6.QtWidgets import (
        QApplication,
        QFileDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMessageBox,
        QPushButton,
        QVBoxLayout,
        QWidget,
    )

    app = QApplication.instance() or QApplication([])
    window = QWidget()
    window.setWindowTitle("Open40VPN XML Encryptor — Admin Tool")
    window.resize(650, 300)
    layout = QVBoxLayout(window)
    info = QLabel(
        "Select an XML whose IPsec PSK fields contain the actual plaintext keys. "
        "The output contains encoded PSKs; all other XML settings remain readable. "
        "Only IPsec PSK fields are processed. Review other fields before sharing."
    )
    info.setWordWrap(True)
    layout.addWidget(info)

    form = QFormLayout()
    source = QLineEdit()
    output = QLineEdit()
    password = QLineEdit()
    confirm = QLineEdit()
    password.setEchoMode(QLineEdit.EchoMode.Password)
    confirm.setEchoMode(QLineEdit.EchoMode.Password)
    password.setPlaceholderText("Leave blank for passwordless import")
    browse = QPushButton("Browse…")
    save_as = QPushButton("Browse…")

    def select_source() -> None:
        filename, _ = QFileDialog.getOpenFileName(window, "Select XML", "", "XML files (*.xml)")
        if filename:
            source.setText(filename)
            path = Path(filename)
            output.setText(str(path.with_name(path.stem + "-open40vpn.xml")))

    def select_output() -> None:
        filename, _ = QFileDialog.getSaveFileName(
            window, "Export XML", output.text(), "XML files (*.xml)"
        )
        if filename:
            output.setText(filename)

    for label, field, button in (
        ("Source XML", source, browse),
        ("Export XML", output, save_as),
    ):
        row = QHBoxLayout()
        row.addWidget(field)
        row.addWidget(button)
        form.addRow(label, row)
    form.addRow("Import password (optional)", password)
    form.addRow("Confirm password", confirm)
    layout.addLayout(form)
    warning = QLabel(
        "No-password mode prevents casual viewing only; a knowledgeable user can decode it. "
        "Keep the original plaintext XML private."
    )
    warning.setWordWrap(True)
    layout.addWidget(warning)

    export = QPushButton("Encrypt PSKs and Export XML")
    layout.addWidget(export)

    def process() -> None:
        if not source.text() or not output.text():
            QMessageBox.warning(window, "Export failed", "Select an input and output XML file.")
            return
        if password.text() != confirm.text():
            QMessageBox.warning(window, "Export failed", "Import passwords do not match.")
            return
        try:
            count = encrypt_xml_file(Path(source.text()), Path(output.text()), password.text())
        except (XmlPskError, ProfileTransferError) as exc:
            QMessageBox.warning(window, "Export failed", str(exc))
            return
        except FileExistsError:
            QMessageBox.warning(
                window, "Export failed", "Output already exists. Choose a new file."
            )
            return
        except OSError:
            QMessageBox.warning(window, "Export failed", "Unable to read or write the XML file.")
            return
        password.clear()
        confirm.clear()
        QMessageBox.information(window, "Export complete", f"Encoded {count} IPsec PSK fields.")

    browse.clicked.connect(select_source)
    save_as.clicked.connect(select_output)
    export.clicked.connect(process)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
