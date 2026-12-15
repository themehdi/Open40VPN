# SPDX-License-Identifier: GPL-3.0-or-later
from open40vpn.vpn.embedded_policy import allowed_url, valid_callback

CALLBACK = "http://127.0.0.1:49152/"


def test_embedded_callback():
    assert valid_callback(CALLBACK)
    assert allowed_url(CALLBACK + "?tokenid=example", CALLBACK)
    assert allowed_url("http://localhost:49152/?tokenid=example", CALLBACK)
    assert not allowed_url("http://localhost:49153/", CALLBACK)
    assert not allowed_url("http://127.0.0.1:49153/", CALLBACK)
    assert not allowed_url("http://127.0.0.1:49152/admin", CALLBACK)
    assert not valid_callback("http://0.0.0.0:49152/")


def test_embedded_https_and_blocked_schemes():
    assert allowed_url("https://login.example.org/sso", CALLBACK)
    assert not allowed_url("http://login.example.org/sso", CALLBACK)
    assert not allowed_url("file:///etc/passwd", CALLBACK)
    assert not allowed_url("https://user@host.example.org/", CALLBACK)
    assert not allowed_url("https://127.0.0.1/", CALLBACK)
    assert not allowed_url("javascript:alert(1)", CALLBACK)
