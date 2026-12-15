# SPDX-License-Identifier: GPL-3.0-or-later
"""Regression tests for a missing host plugin directory."""

from open40vpn.vpn.ipsec import swanctl


def test_missing_plugin_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(swanctl, "PLUGINDIR", tmp_path / "missing")
    assert swanctl.charon_plugin_load_list() == ""
    assert swanctl.charon_plugin_load_list(forticlient_vids=True) == swanctl.PLUGIN_NAME


def test_inventory_excludes_unapproved_plugins(tmp_path, monkeypatch):
    monkeypatch.setattr(swanctl, "PLUGINDIR", tmp_path)
    (tmp_path / "libstrongswan-kernel-netlink.so").touch()
    (tmp_path / "libstrongswan-kernel-libipsec.so").touch()
    assert swanctl.charon_plugin_load_list() == "kernel-netlink"
