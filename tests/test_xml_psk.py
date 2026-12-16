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


@pytest.mark.parametrize("password", [None, "", PASSWORD])
def test_round_trip(password):
    first = encrypt_psk(PSK, password)
    second = encrypt_psk(PSK, password)
    assert first != second
    assert PSK not in first
    assert requires_password(first) == bool(password)
    assert decrypt_psk(first, password) == PSK


def test_protected_rejects_missing_and_wrong_password():
    encrypted = encrypt_psk(PSK, PASSWORD)
    for password in (None, "", "incorrect"):
        with pytest.raises(XmlPskError):
            decrypt_psk(encrypted, password)


def test_tampering_rejected():
    encrypted = encrypt_psk(PSK)
    mode, body = encrypted.rsplit(":", 1)
    flipped = ("A" if body[0] != "A" else "B") + body[1:]
    with pytest.raises(XmlPskError):
        decrypt_psk(mode + ":" + flipped)


def test_import_multiple_and_save_only_in_keyring(tmp_path):
    xml = write_xml(
        tmp_path,
        connection("First").replace("synthetic-not-a-secret", encrypt_psk(PSK))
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


def test_gui_import_passwordless(qapp, tmp_path):
    from open40vpn.gui.profiles_page import ProfilesPage

    store = MemoryPskStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    path = write_xml(tmp_path, connection().replace("synthetic-not-a-secret", encrypt_psk(PSK)))
    page = ProfilesPage(manager)
    profile = page.import_profile(source=path)
    assert profile is not None
    assert store.get(profile.id) == PSK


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


@pytest.mark.parametrize(
    ("encryption_password", "entered_password", "expected_success"),
    [
        (None, "", True),
        (None, "unused", True),
        (PASSWORD, "", False),
        (PASSWORD, "incorrect", False),
        (PASSWORD, PASSWORD, True),
    ],
)
def test_gui_always_offers_optional_import_password(
    qapp, tmp_path, monkeypatch, encryption_password, entered_password, expected_success
):
    from PySide6.QtWidgets import QInputDialog, QMessageBox

    from open40vpn.gui.profiles_page import ProfilesPage

    store = MemoryPskStore()
    manager = ProfileManager(config_dir=tmp_path, psk_store=store)
    encoded = encrypt_psk(PSK, encryption_password)
    path = write_xml(tmp_path, connection().replace("synthetic-not-a-secret", encoded))
    page = ProfilesPage(manager)
    prompts = []

    def enter_password(*args):
        prompts.append(args[2])
        return entered_password, True

    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Ok)
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: None)
    monkeypatch.setattr(QInputDialog, "getText", enter_password)
    profile = page._import_forticlient_xml(path)
    assert len(prompts) == 1
    assert "leave blank" in prompts[0]
    if expected_success:
        assert profile is not None
        assert store.get(profile.id) == PSK
    else:
        assert profile is None
        assert not manager.list_profiles()
