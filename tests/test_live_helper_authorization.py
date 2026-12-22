# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise asynchronous authorization over real pipes, without root or polkit."""

from __future__ import annotations

import json
import subprocess
import sys
import time

import pytest

from open40vpn.diagnostics.platform_info import authorization_session_summary
from open40vpn.helper.handshake import encode_hello_line
from open40vpn.helper.protocol import HelperEventKind
from open40vpn.helper.validation import connect_request_from_fields
from open40vpn.profiles.ipsec import default_ikev2_saml_settings
from open40vpn.profiles.model import build_profile
from open40vpn.system.helper_client import PolkitHelperClient
from open40vpn.vpn.backend import VpnBackend
from open40vpn.vpn.capabilities import OpenfortivpnCapabilities
from open40vpn.vpn.ipsec.secrets import IpsecCredentials
from open40vpn.vpn.models import VpnErrorCode
from open40vpn.vpn.progress import failure_guidance


def _client(script, *, timeout=5.0):
    processes = []

    def spawn(argv, **kwargs):
        assert argv == ["/usr/bin/pkexec", "/usr/libexec/open40vpn/vpn-helper"]
        assert kwargs["shell"] is False
        proc = subprocess.Popen([sys.executable, "-u", "-c", script], **kwargs)
        processes.append(proc)
        return proc

    client = PolkitHelperClient(
        which=lambda _: "/usr/bin/pkexec",
        path_exists=lambda _: True,
        popen=spawn,
        version_runner=lambda argv: subprocess.CompletedProcess(
            argv, 0, encode_hello_line() + "\n", ""
        ),
        authorization_timeout=timeout,
    )
    return client, processes


def _request():
    return connect_request_from_fields(
        gateway="vpn.example.com",
        port=500,
        auth_mode="standard",
        backend="ipsec",
        ipsec=default_ikev2_saml_settings().to_json(),
    )


def _wait(predicate):
    deadline = time.monotonic() + 5
    while not predicate():
        assert time.monotonic() < deadline
        time.sleep(0.01)


def _wait_file_script(gate, ready):
    return f"""
import pathlib, select, sys, time
gate = pathlib.Path({str(gate)!r})
pathlib.Path({str(ready)!r}).touch()
while not gate.exists():
    if select.select([sys.stdin], [], [], 0.02)[0]:
        # A connect request before the privileged hello is a test failure.
        sys.exit(14 if sys.stdin.readline() else 0)
"""


def test_waits_for_live_hello_before_sending_connect_and_credentials(tmp_path):
    gate, ready = tmp_path / "gate", tmp_path / "ready"
    script = (
        _wait_file_script(gate, ready)
        + f"""
import json
print({encode_hello_line()!r}, flush=True)
request = json.loads(sys.stdin.readline())
credentials = json.loads(sys.stdin.readline())
assert request["operation"] == "connect"
assert credentials["operation"] == "credentials"
assert credentials["psk"] == "test-psk"
assert credentials["password"] == "test-password"
print(json.dumps({{"type": "started", "pid": 1234}}), flush=True)
print(json.dumps({{"type": "exit", "exit_code": 0}}), flush=True)
"""
    )
    client, processes = _client(script)
    events = []
    credentials = IpsecCredentials("test-psk", "test-user", "test-password")
    try:
        client.connect(_request(), events.append, credentials)
        _wait(ready.exists)
        assert client.is_running()
        assert client.pid() is None
        assert events == []
        assert credentials.psk == "test-psk"
        gate.touch()
        _wait(lambda: len(events) == 3)
        assert [event.kind for event in events] == [
            HelperEventKind.HELLO,
            HelperEventKind.STARTED,
            HelperEventKind.EXIT,
        ]
        assert credentials.psk == credentials.password == credentials.username == ""
        assert not client.is_running()
    finally:
        client.close()
        for proc in processes:
            proc.wait(timeout=5)


@pytest.mark.parametrize(
    ("hello", "expected"),
    [
        (encode_hello_line(protocol_version=99), "HELPER_VERSION_MISMATCH"),
        (encode_hello_line(helper_version="0.1.0"), "HELPER_VERSION_MISMATCH"),
        (encode_hello_line(capabilities=()), "HELPER_CAPABILITY_MISMATCH"),
        (
            json.dumps({**json.loads(encode_hello_line()), "message": "unprivileged"}),
            "HELPER_STARTUP_FAILED",
        ),
    ],
)
def test_invalid_live_hello_never_receives_secrets(hello, expected):
    script = f"""
import sys, time
time.sleep(0.05)
print({hello!r}, flush=True)
# Only EOF is permitted; no request or credentials.
sys.exit(7 if sys.stdin.readline() else 0)
"""
    client, processes = _client(script)
    events = []
    credentials = IpsecCredentials("test-psk", "test-user", "test-password")
    client.connect(_request(), events.append, credentials)
    _wait(lambda: len(events) == 1)
    assert events[0].kind is HelperEventKind.ERROR
    assert events[0].code == expected
    assert credentials.psk == credentials.password == credentials.username == ""
    assert not client.is_running()
    for proc in processes:
        assert proc.wait(timeout=5) in {0, -15}


@pytest.mark.parametrize(
    ("status", "stderr", "expected"),
    [
        (127, "Not authorized: password=test-secret", "PRIVILEGE_DENIED"),
        (126, "Authentication cancelled", "PRIVILEGE_DENIED"),
        (127, "Error executing command: No such file or directory", "HELPER_STARTUP_FAILED"),
        (1, "Traceback (most recent call last): import error", "HELPER_STARTUP_FAILED"),
    ],
)
def test_async_startup_errors_include_code_and_redacted_detail(status, stderr, expected):
    script = f"""
import sys, time
time.sleep(0.05)
sys.stderr.write({stderr!r})
sys.stderr.flush()
sys.exit({status})
"""
    client, processes = _client(script)
    events = []
    credentials = IpsecCredentials("test-psk", "test-user", "test-password")
    client.connect(_request(), events.append, credentials)
    _wait(lambda: len(events) == 1)
    assert events[0].kind is HelperEventKind.ERROR
    assert events[0].code == expected
    assert f"exit code: {status}" in events[0].message
    assert "test-secret" not in events[0].message
    assert credentials.psk == credentials.password == ""
    assert not client.is_running()
    assert processes[0].wait(timeout=5) == status


def test_exit_127_after_valid_hello_is_not_polkit_denial():
    script = f"""
import sys, time
print({encode_hello_line()!r}, flush=True)
sys.stdin.readline()
sys.stdin.readline()
sys.stderr.write("password=never-export-this")
sys.exit(127)
"""
    client, _ = _client(script)
    events = []
    client.connect(_request(), events.append, IpsecCredentials("test", "test", "test"))
    _wait(lambda: len(events) == 2)
    assert events[0].kind is HelperEventKind.HELLO
    assert events[1].kind is HelperEventKind.EXIT
    assert events[1].exit_code == 127
    assert events[1].message is None


@pytest.mark.parametrize("cancel", [True, False])
def test_pending_prompt_cancel_and_timeout_wipe_secrets(tmp_path, cancel):
    gate, ready = tmp_path / "gate", tmp_path / "ready"
    script = _wait_file_script(gate, ready)
    client, processes = _client(script, timeout=5 if cancel else 0.3)
    events = []
    creds = IpsecCredentials("test", "test", "test")
    client.connect(_request(), events.append, creds)
    _wait(ready.exists)
    if cancel:
        client.disconnect()
    _wait(lambda: len(events) == 1)
    assert events[0].kind is (HelperEventKind.EXIT if cancel else HelperEventKind.ERROR)
    assert creds.password == creds.psk == creds.username == ""
    assert not client.is_running()
    for proc in processes:
        assert proc.wait(timeout=5) in {0, -15}


def test_backend_never_reports_authorized_for_denied_prompt(tmp_path):
    gate, ready = tmp_path / "gate", tmp_path / "ready"
    script = _wait_file_script(gate, ready) + '\nsys.stderr.write("Not authorized")\nsys.exit(127)'
    client, _ = _client(script)
    caps = OpenfortivpnCapabilities(
        executable_path="/usr/bin/openfortivpn",
        version="1.24.1",
        supports_saml=True,
        supports_cookie_stdin=True,
        source="test",
    )
    backend = VpnBackend(helper=client, selector=lambda _: caps)
    try:
        backend.connect(build_profile(name="Office", gateway="vpn.example.com", use_sso=True))
        _wait(ready.exists)
        messages = [record.message for record in backend.log_buffer.records()]
        assert "Waiting for local VPN authorization." in messages
        assert "Privileged helper authorized." not in messages
        gate.touch()
        _wait(lambda: backend.snapshot().error_code is VpnErrorCode.PRIVILEGE_DENIED)
        messages = [record.message for record in backend.log_buffer.records()]
        assert "Privileged helper authorized." not in messages
        assert any("exit code: 127" in message for message in messages)
    finally:
        backend.shutdown()


def test_session_report_does_not_collect_session_id_or_remote_host():
    def read(argv):
        assert argv[:3] == ["loginctl", "show-session", "c2"]
        assert "RemoteHost" not in argv
        return "Remote=yes\nActive=yes\nService=xrdp-sesman\nSeat=\nRemoteHost=secret\n"

    summary = authorization_session_summary(session_id="c2", read_command=read)
    assert summary == "Remote (XRDP); active=yes; seat=none"
    assert authorization_session_summary(session_id="", read_command=lambda _: "") == (
        "Unknown; active=unknown; seat=unknown"
    )
    assert "XRDP" in failure_guidance(VpnErrorCode.PRIVILEGE_DENIED)


def test_disconnect_authorized_helper_preserves_exit_and_cleans_up():
    script = f"""
import json, sys
print({encode_hello_line()!r}, flush=True)
assert json.loads(sys.stdin.readline())["operation"] == "connect"
assert json.loads(sys.stdin.readline())["operation"] == "credentials"
print(json.dumps({{"type": "started", "pid": 1234}}), flush=True)
assert json.loads(sys.stdin.readline())["operation"] == "disconnect"
print(json.dumps({{"type": "exit", "exit_code": 0}}), flush=True)
assert not sys.stdin.readline()
"""
    client, processes = _client(script)
    events = []
    client.connect(_request(), events.append, IpsecCredentials("test", "test", "test"))
    _wait(lambda: client.pid() == 1234)
    client.disconnect(wait=True)
    _wait(lambda: events[-1].kind is HelperEventKind.EXIT)
    assert not client.is_running()
    assert client.pid() is None
    assert processes[0].wait(timeout=5) == 0


def test_version_probe_wire_mismatch_wipes_credentials_before_spawn():
    client = PolkitHelperClient(
        which=lambda _: "/usr/bin/pkexec",
        path_exists=lambda _: True,
        popen=lambda *_, **__: pytest.fail("must not start pkexec"),
        version_runner=lambda argv: subprocess.CompletedProcess(
            argv, 0, encode_hello_line(protocol_version=99), ""
        ),
    )
    creds = IpsecCredentials("test", "test", "test")
    from open40vpn.helper.protocol import HelperError

    with pytest.raises(HelperError, match="HELPER_VERSION_MISMATCH"):
        client.connect(_request(), lambda _: None, creds)
    assert creds.psk == creds.username == creds.password == ""
