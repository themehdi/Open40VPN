# SPDX-License-Identifier: GPL-3.0-or-later
"""Application icon tests. Offscreen Qt only."""

from __future__ import annotations

from open40vpn.gui.icons import application_icon
from open40vpn.metadata import ICON_NAME


def test_application_icon_is_available(qapp) -> None:
    icon = application_icon()
    assert icon.isNull() is False
    assert ICON_NAME == "open40vpn"
