# SPDX-License-Identifier: GPL-3.0-or-later
from dataclasses import replace

import pytest

from open40vpn.profiles.transfer import ProfileTransferError
from open40vpn.profiles.vpn_xml import load_vpn_xml
from open40vpn.profiles.xml_import_plan import prepare_xml_import
from tests.test_vpn_xml import connection, write_xml


def _initial(manager, tmp_path):
    documents = load_vpn_xml(write_xml(tmp_path, connection()))
    profile = manager.import_profiles(documents)[0]
    manager.set_default(profile.id)
    manager.psk_store.set(profile.id, "synthetic-original-key")
    return profile


def test_update_preview_retains_id_default_local_fields_psk(profile_manager, tmp_path):
    manager = profile_manager
    original = _initial(manager, tmp_path)
    manager.update(
        original.id,
        name=original.name,
        gateway=original.gateway,
        port=original.port,
        description="local description",
        username_hint="local username",
        ipsec=replace(original.ipsec, ike_fragment_size=1350).to_json(),
    )
    before = manager.get(original.id)
    documents = load_vpn_xml(
        write_xml(tmp_path, connection().replace("<key_life>86400", "<key_life>7200"))
    )
    plan = prepare_xml_import(manager.list_profiles(), documents, [True], update_existing=True)
    assert plan.update_count == 1
    assert "86400" in plan.preview() and "7200" in plan.preview()
    assert "synthetic-original-key" not in plan.preview()
    assert "XML PSK not applied" in plan.preview()
    assert manager.get(original.id) == before
    updated = manager.apply_xml_import(plan, psks=[None])[0]
    assert updated.id == original.id and manager.default_profile_id() == original.id
    assert updated.description == "local description"
    assert updated.username_hint == "local username"
    assert updated.ipsec.ike_fragment_size == 1350
    assert updated.ipsec.phase1_lifetime == 7200
    assert manager.psk_store.get(updated.id) == "synthetic-original-key"


def test_changed_gateway_or_default_import_is_separate_copy(profile_manager, tmp_path):
    manager = profile_manager
    original = _initial(manager, tmp_path)
    for update, gateway in [(False, "vpn.example.org"), (True, "other.example.org")]:
        documents = load_vpn_xml(
            write_xml(tmp_path, connection().replace("vpn.example.org", gateway))
        )
        plan = prepare_xml_import(
            manager.list_profiles(), documents, [False], update_existing=update
        )
        assert plan.update_count == 0
        new = manager.apply_xml_import(plan, psks=[None])[0]
        assert new.id != original.id and new.name != original.name
        assert manager.psk_store.get(new.id) is None
    assert manager.psk_store.get(original.id) == "synthetic-original-key"


def test_stale_preview_and_multiple_updates_rejected(profile_manager, tmp_path):
    manager = profile_manager
    _initial(manager, tmp_path)
    docs = load_vpn_xml(write_xml(tmp_path, connection()))
    with pytest.raises(ProfileTransferError, match="multiple updates"):
        prepare_xml_import(manager.list_profiles(), docs * 2, [False, False], update_existing=True)
    plan = prepare_xml_import(manager.list_profiles(), docs, [False], update_existing=True)
    manager.add(name="another", gateway="other.example.org")
    with pytest.raises(ProfileTransferError, match="changed after"):
        manager.apply_xml_import(plan, psks=[None])


def test_failed_save_restores_profiles_and_new_key(profile_manager, tmp_path, monkeypatch):
    manager = profile_manager
    original = _initial(manager, tmp_path)
    docs = load_vpn_xml(write_xml(tmp_path, connection() + connection("New")))
    plan = prepare_xml_import(manager.list_profiles(), docs, [False, True], update_existing=True)

    def fail():
        raise OSError("disk failure")

    monkeypatch.setattr(manager, "save", fail)
    with pytest.raises(OSError):
        manager.apply_xml_import(plan, psks=[None, "synthetic-new-key"])
    assert manager.list_profiles() == plan.original
    assert manager.psk_store.get(plan.entries[1].after.id) is None
    assert manager.psk_store.get(original.id) == "synthetic-original-key"


def test_gui_cancel_preview_does_not_write(qapp, profile_manager, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QMessageBox

    from open40vpn.gui.profiles_page import ProfilesPage

    manager = profile_manager
    original = _initial(manager, tmp_path)
    page = ProfilesPage(manager)
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox, "exec", lambda self: QMessageBox.StandardButton.Cancel)
    assert page._import_vpn_xml(write_xml(tmp_path, connection())) is None
    assert manager.list_profiles() == (original,)
