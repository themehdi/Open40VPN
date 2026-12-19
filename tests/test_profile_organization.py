# SPDX-License-Identifier: GPL-3.0-or-later
from open40vpn.profiles.model import build_profile
from open40vpn.profiles.organization import ProfileOrganization


def test_filter_search_groups_favorites_and_prune():
    a = build_profile(name="Office", gateway="office.example.org")
    b = build_profile(name="Home", gateway="home.example.org")
    org = ProfileOrganization()
    org.set_group(a.id, "  Company   VPN ")
    org.toggle_favorite(b.id)
    assert org.filter([a, b]) == [b, a]
    assert org.filter([a, b], group="Company VPN") == [a]
    assert org.filter([a, b], query="company office") == [a]
    assert org.filter([a, b], favorites_only=True) == [b]
    assert ProfileOrganization.from_json(org.to_json()) == org
    assert org.prune([a])
    assert not org.favorites


def test_profile_page_filters_and_local_settings(qapp, profile_manager, tmp_path, monkeypatch):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QCheckBox, QComboBox, QInputDialog, QLineEdit

    from open40vpn.gui.profiles_page import ProfilesPage

    a = profile_manager.add(name="Office", gateway="office.example.org")
    b = profile_manager.add(name="Home", gateway="home.example.org")
    settings = QSettings(str(tmp_path / "org.ini"), QSettings.Format.IniFormat)
    page = ProfilesPage(profile_manager, settings=settings)
    search = page.findChild(QLineEdit, "profileSearch")
    search.setText("office")
    assert page.card_count() == 1
    search.clear()
    page._toggle_favorite(b.id)
    favorite_filter = page.findChild(QCheckBox, "favoritesOnly")
    favorite_filter.setChecked(True)
    assert page.card_count() == 1
    favorite_filter.setChecked(False)
    monkeypatch.setattr(QInputDialog, "getText", lambda *args, **kwargs: ("Work", True))
    page._edit_group(a.id)
    groups = page.findChild(QComboBox, "profileGroupFilter")
    groups.setCurrentIndex(groups.findData("Work"))
    assert page.card_count() == 1
    new_page = ProfilesPage(profile_manager, settings=settings)
    assert new_page._organization.groups[a.id] == "Work"
    assert b.id in new_page._organization.favorites
