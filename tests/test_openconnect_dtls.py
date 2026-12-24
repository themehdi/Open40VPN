# SPDX-License-Identifier: GPL-3.0-or-later
"""OpenConnect DTLS tests use fake processes and no real network or root."""

from __future__ import annotations

import json
import stat
from dataclasses import replace

import pytest

from open40vpn.gui.connection_page import ConnectionPage
from open40vpn.gui.profile_editor_dialog import ProfileEditorDialog
from open40vpn.helper.openconnect import build_openconnect_argv, create_username_config
from open40vpn.helper.protocol import (
    CAPABILITY_SSL_OPENCONNECT,
    HELPER_CAPABILITIES,
    HelperError,
    HelperEventKind,
    HelperProtocolError,
    encode_event,
    event_from_payload,
)
from open40vpn.helper.validation import (
    connect_request_from_fields,
    parse_openconnect_credentials,
    required_helper_capabilities_for_request,
)
from open40vpn.profiles.manager import ProfileManager
from open40vpn.profiles.model import ProfileValidationError, build_profile
from open40vpn.profiles.transfer import export_profile_document, parse_exported_profile
from open40vpn.system.helper_client import InProcessHelperClient
from open40vpn.vpn.backend import VpnBackend
from open40vpn.vpn.models import ConnectionState, VpnErrorCode
from open40vpn.vpn.openconnect import OpenConnectCredentials, parse_transport_report
from tests.vpn_fakes import FakeVpnProcess, VpnHarness

EXE = "/usr/sbin/openconnect"
SCRIPT = "/usr/share/vpnc-scripts/vpnc-script"
DTLS = "Configured as 192.0.2.2, with SSL disconnected and DTLS established"
TLS = "Configured as 192.0.2.2, with SSL connected and DTLS disabled"
UNKNOWN = "Configured as 192.0.2.2, with SSL disconnected and DTLS in progress"


@pytest.mark.parametrize(
    ("line", "transport"),
    [
        (DTLS, "dtls"),
        (TLS, "tls"),
        (UNKNOWN, "unknown"),
        ("Configured as 192.0.2.2+2001:db8::1/64, with SSL connected and DTLS connected", "dtls"),
        ("Established DTLS connection (using GnuTLS).", None),
        ("Connected to HTTPS on vpn.example.com with ciphersuite TLSv1.3", None),
        ("Configured as 192.0.2.2, with SSL connected and DTLS in progress", "tls"),
        ("some arbitrary text DTLS established", None),
    ],
)
def test_transport_requires_data_phase_status(line, transport):
    assert parse_transport_report(line) == transport


def test_safe_argv_and_credentials(tmp_path):
    credentials = OpenConnectCredentials("test-user", "TEST_ONLY_PASSWORD")
    config = create_username_config(credentials, directory=tmp_path)
    assert stat.S_IMODE(config.stat().st_mode) == 0o600
    assert config.read_text() == "user=test-user\n"
    assert "TEST_ONLY_PASSWORD" not in config.read_text()
    argv = build_openconnect_argv(EXE, SCRIPT, config, "2001:db8::1", 10443)
    assert argv[-1] == "https://[2001:db8::1]:10443"
    assert "--protocol=fortinet" in argv
    assert "--passwd-on-stdin" in argv and "--non-inter" in argv
    assert "--no-dtls" not in argv and "--no-cert-check" not in argv
    assert "test-user" not in str(argv) and credentials.password not in str(argv)
    with pytest.raises(HelperError):
        build_openconnect_argv("/tmp/openconnect", SCRIPT, config, "vpn.example.com", 443)
    with pytest.raises(HelperProtocolError):
        parse_openconnect_credentials({"username": "x\nscript=/evil", "password": "x"})
    with pytest.raises(HelperProtocolError):
        parse_openconnect_credentials({"username": "x", "password": "x\nsecond-line"})


def test_backend_profile_roundtrip_and_restrictions(tmp_path):
    manager = ProfileManager(config_dir=tmp_path)
    original = manager.add(name="SSL", gateway="vpn.example.com", use_sso=False)
    assert original.ssl_backend == "openfortivpn"
    selected = manager.update(
        original.id,
        name="SSL",
        gateway="vpn.example.com",
        use_sso=False,
        ssl_backend="openconnect",
    )
    assert selected.uses_openconnect()
    assert ProfileManager(config_dir=tmp_path).get(selected.id).uses_openconnect()
    assert manager.duplicate(selected.id).uses_openconnect()
    assert parse_exported_profile(export_profile_document(selected))["ssl_backend"] == "openconnect"
    for extra in [
        {"use_sso": True},
        {"use_sso": False, "ssl_dns_mode": "split"},
        {"use_sso": False, "trusted_cert_sha256": "a" * 64},
    ]:
        with pytest.raises(ProfileValidationError):
            build_profile(name="SSL", gateway="vpn.example.com", ssl_backend="openconnect", **extra)
    for kwargs in [
        {"auth_mode": "saml"},
        {"auth_mode": "standard", "trusted_certificate_fingerprint": "a" * 64},
    ]:
        with pytest.raises(HelperProtocolError):
            connect_request_from_fields(
                gateway="vpn.example.com", port=443, backend="openconnect", **kwargs
            )
    request = connect_request_from_fields(
        gateway="vpn.example.com", port=443, backend="openconnect", auth_mode="standard"
    )
    assert required_helper_capabilities_for_request(request) == {CAPABILITY_SSL_OPENCONNECT}


class FakeOpenConnect(FakeVpnProcess):
    def __init__(self, argv, on_output, on_exit, *, env, stdin_text):
        super().__init__(argv, on_output, on_exit, env)
        self.stdin_text = stdin_text
        self.stats_requests = 0

    def request_stats(self):
        self.stats_requests += 1


def _fake_helper(monkeypatch, tmp_path):
    monkeypatch.setattr("open40vpn.helper.service.resolve_openconnect", lambda: (EXE, SCRIPT))
    monkeypatch.setattr(
        "open40vpn.helper.service.create_username_config",
        lambda credentials: create_username_config(credentials, directory=tmp_path),
    )
    return InProcessHelperClient(openconnect_factory=FakeOpenConnect)


def test_openconnect_dtls_fallback_status_and_cleanup(qapp, profile_manager, monkeypatch, tmp_path):
    helper = _fake_helper(monkeypatch, tmp_path)
    backend = VpnBackend(helper=helper)
    profile = profile_manager.add(
        name="SSL", gateway="vpn.example.com", use_sso=False, ssl_backend="openconnect"
    )
    page = ConnectionPage(profile_manager, backend, locator=lambda: None)
    credentials = OpenConnectCredentials("test-user", "TEST_ONLY_PASSWORD")
    backend.connect(profile, credentials=credentials)
    process = helper.process
    assert isinstance(process, FakeOpenConnect)
    assert credentials.password == "" and credentials.username == ""
    assert process.stdin_text == "TEST_ONLY_PASSWORD\n"
    assert "TEST_ONLY_PASSWORD" not in str(process.argv)
    config = next(tmp_path.glob("open40vpn-openconnect-*"))
    assert backend.snapshot().state is ConnectionState.CONNECTING
    process.emit("Established DTLS connection (using GnuTLS).")
    assert backend.snapshot().state is ConnectionState.CONNECTING
    backend.request_traffic()
    assert process.stats_requests == 0
    process.emit(UNKNOWN)
    assert backend.snapshot().state is ConnectionState.CONNECTING
    backend.request_traffic()
    assert process.stats_requests == 1
    process.emit(DTLS)
    assert not config.exists()
    snapshot = backend.snapshot()
    assert snapshot.state is ConnectionState.CONNECTED
    assert snapshot.vpn_backend == "openconnect"
    assert snapshot.ssl_transport == "dtls"
    page.apply_snapshot(snapshot)
    assert page._ssl_transport_label.text() == "DTLS (UDP)"
    process.emit(TLS)
    page.apply_snapshot(backend.snapshot())
    assert page._ssl_transport_label.text() == "TLS (TCP)"
    process.emit(UNKNOWN)
    page.apply_snapshot(backend.snapshot())
    assert page._ssl_transport_label.text() == "Not reported"
    process.emit(DTLS)
    process.emit("RX: 5 packets (1000 B); TX: 8 packets (2000 B)")
    backend.request_traffic()
    assert process.stats_requests == 2
    assert backend.snapshot().traffic_sample[:2] == (1000, 2000)
    backend.disconnect()
    assert process.terminate_called
    assert backend.snapshot().ssl_transport is None
    page.apply_snapshot(backend.snapshot())
    assert page._ssl_transport_label.isHidden()


def test_openconnect_pending_credentials_and_event_wire(monkeypatch, tmp_path):
    helper = _fake_helper(monkeypatch, tmp_path)
    events = []
    service = helper._service
    service.set_listener(events.append)
    service.handle_line(
        json.dumps(
            {
                "operation": "connect",
                "backend": "openconnect",
                "gateway": "vpn.example.com",
                "port": 443,
                "auth_mode": "standard",
            }
        )
    )
    assert service.process is None
    service.handle_line(
        json.dumps(
            {
                "operation": "credentials",
                "psk": "",
                "username": "test-user",
                "password": "TEST_ONLY_PASSWORD",
            }
        )
    )
    process = service.process
    assert isinstance(process, FakeOpenConnect)
    process.emit("cookie=TEST_ONLY_COOKIE password=TEST_ONLY_PASSWORD")
    process.emit(TLS)
    assert not any("TEST_ONLY_" in str(encode_event(event)) for event in events)
    event = next(event for event in events if event.kind is HelperEventKind.CONNECTED)
    assert event_from_payload(encode_event(event)).ssl_transport == "tls"
    spoofed = replace(event, ssl_transport="TEST_ONLY_PASSWORD")
    assert "ssl_transport" not in encode_event(spoofed)
    service.disconnect()


def test_old_helper_fails_closed_and_wipes_password():
    harness = VpnHarness(
        helper_capabilities=tuple(
            cap for cap in HELPER_CAPABILITIES if cap != CAPABILITY_SSL_OPENCONNECT
        )
    )
    profile = build_profile(
        name="SSL", gateway="vpn.example.com", use_sso=False, ssl_backend="openconnect"
    )
    creds = OpenConnectCredentials("test-user", "TEST_ONLY_PASSWORD")
    harness.backend.connect(profile, credentials=creds)
    assert harness.process is None
    assert creds.password == ""
    assert harness.backend.snapshot().error_code is VpnErrorCode.HELPER_CAPABILITY_MISMATCH


def test_ssl_editor_opt_in_password_only(qapp, profile_manager):
    editor = ProfileEditorDialog(profile_manager)
    assert not editor._openconnect_dtls.isEnabled()
    editor._password_radio.setChecked(True)
    assert editor._openconnect_dtls.isEnabled()
    editor._openconnect_dtls.setChecked(True)
    editor._saml_radio.setChecked(True)
    assert not editor._openconnect_dtls.isChecked()
    assert not editor._openconnect_dtls.isEnabled()
