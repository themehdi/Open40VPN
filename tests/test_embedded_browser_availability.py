# SPDX-License-Identifier: GPL-3.0-or-later
"""Check optional WebEngine availability without creating a web view."""

from open40vpn.gui import embedded_saml


def test_webengine_available(monkeypatch) -> None:
    imported = []

    def fake_import(name):
        imported.append(name)

    monkeypatch.setattr(embedded_saml.importlib, "import_module", fake_import)
    assert embedded_saml.embedded_browser_available()
    assert imported == ["PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets"]


def test_webengine_missing(monkeypatch) -> None:
    def missing(name):
        raise ImportError(name)

    monkeypatch.setattr(embedded_saml.importlib, "import_module", missing)
    assert not embedded_saml.embedded_browser_available()


def test_webengine_native_library_missing(monkeypatch) -> None:
    def missing(name):
        raise OSError(name)

    monkeypatch.setattr(embedded_saml.importlib, "import_module", missing)
    assert not embedded_saml.embedded_browser_available()
