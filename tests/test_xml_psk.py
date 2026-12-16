# SPDX-License-Identifier: GPL-3.0-or-later
"""Tests for XML PSK import. All values are synthetic."""

import pytest

from open40vpn.profiles.forticlient_xml import load_forticlient_xml, load_xml_import
from open40vpn.profiles.manager import ProfileManager
from open40vpn.profiles.transfer import ProfileTransferError
from open40vpn.profiles.xml_psk import XmlPskError, decrypt_psk, encrypt_psk, requires_password
from open40vpn.system.psk_store import MemoryPskStore, PskStoreError
from tests.test_forticlient_xml import connection, write_xml

PSK = "synthetic-test-only-key"
PASSWORD = "test-only-strong-password"


def test_round_trip():
    password = PASSWORD
    first = encrypt_psk(PSK, password)
    second = encrypt_psk(PSK, password)
    assert first != second
    assert PSK not in first
    assert requires_password(first)
    assert decrypt_psk(first, password) == PSK


def test_protected_rejects_missing_and_wrong_password():
    encrypted = encrypt_psk(PSK, PASSWORD)
    for password in (None, "", "incorrect"):
        with pytest.raises(XmlPskError):
            decrypt_psk(encrypted, password)


def test_tampering_rejected():
    encrypted = encrypt_psk(PSK, PASSWORD)
    mode, body = encrypted.rsplit(":", 1)
    flipped = ("A" if body[0] != "A" else "B") + body[1:]
    with pytest.raises(XmlPskError):
        decrypt_psk(mode + ":" + flipped, PASSWORD)


def test_import_multiple_and_save_only_in_keyring(tmp_path):
    xml = write_xml(
        tmp_path,
        connection("First").replace("synthetic-not-a-secret", encrypt_psk(PSK, PASSWORD))
        + connection("Second").replace("synthetic-not-a-secret", encrypt_psk("second", PASSWORD)),
    )
    records, encrypted = load_xml_import(xml)
    assert load_forticlient_xml(xml) == records
    store = MemoryPskStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    profiles = manager.import_profiles(
        records, psks=[decrypt_psk(item, PASSWORD) for item in encrypted]
    )
    assert [store.get(item.id) for item in profiles] == [PSK, "second"]
    assert PSK not in manager.storage_path.read_text()
    assert PSK not in repr(manager.export_profile(profiles[0].id))


def test_legacy_ignored(tmp_path):
    records, encrypted = load_xml_import(write_xml(tmp_path, connection()))
    assert len(records) == 1
    assert encrypted == [None]


def test_keyring_failure_rolls_back(tmp_path):
    class FailingStore(MemoryPskStore):
        def set(self, profile_id, psk):
            if psk == "second":
                raise PskStoreError("failure")
            super().set(profile_id, psk)

    store = FailingStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    records = load_forticlient_xml(write_xml(tmp_path, connection("A") + connection("B")))
    with pytest.raises(ProfileTransferError):
        manager.import_profiles(records, psks=[PSK, "second"])
    assert not manager.list_profiles()
    assert not store._secrets


@pytest.mark.parametrize("password", [None, "", "too-short"])
def test_admin_password_mandatory(password):
    with pytest.raises(XmlPskError):
        encrypt_psk(PSK, password)


def test_reject_obfuscation_marker():
    with pytest.raises(XmlPskError):
        requires_password("ENC40:v1:nopass:fake")


def test_gui_legacy_import_without_secret(qapp, tmp_path):
    from open40vpn.gui.profiles_page import ProfilesPage

    store = MemoryPskStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    page = ProfilesPage(manager)
    profile = page.import_profile(source=write_xml(tmp_path, connection()))
    assert profile is not None
    assert store.get(profile.id) is None


def test_gui_import_password_protected(qapp, tmp_path, monkeypatch):
    from open40vpn.gui.profiles_page import ProfilesPage

    store = MemoryPskStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    path = write_xml(
        tmp_path, connection().replace("synthetic-not-a-secret", encrypt_psk(PSK, PASSWORD))
    )
    page = ProfilesPage(manager)
    monkeypatch.setattr("open40vpn.gui.profiles_page.QMessageBox.warning", lambda *args: None)
    assert page.import_profile(source=path, import_password="wrong") is None
    assert not manager.list_profiles()
    profile = page.import_profile(source=path, import_password=PASSWORD)
    assert profile is not None
    assert store.get(profile.id) == PSK


def test_gui_protected_cancel_or_bad_password_does_not_import(qapp, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from open40vpn.gui.profiles_page import ProfilesPage

    store = MemoryPskStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    first = connection("First").replace("synthetic-not-a-secret", encrypt_psk(PSK, PASSWORD))
    second = connection("Second").replace(
        "synthetic-not-a-secret", encrypt_psk(PSK, "another-test-password")
    )
    path = write_xml(tmp_path, first + second)
    page = ProfilesPage(manager)
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: None)
    monkeypatch.setattr(
        "open40vpn.gui.profiles_page.QInputDialog.getText", lambda *args: ("", False)
    )
    assert page._import_forticlient_xml(path) is None
    assert not manager.list_profiles()
    monkeypatch.setattr(
        "open40vpn.gui.profiles_page.QInputDialog.getText", lambda *args: (PASSWORD, True)
    )
    assert page._import_forticlient_xml(path) is None
    assert not manager.list_profiles()
    assert not store._secrets
