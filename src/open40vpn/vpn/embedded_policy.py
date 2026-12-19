# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Pure URL policy for the experimental embedded SAML window."""

from __future__ import annotations

from urllib.parse import urlsplit


def valid_callback(url: str) -> bool:
    try:
        parsed = urlsplit(url)
        return (
            parsed.scheme == "http"
            and parsed.hostname == "127.0.0.1"
            and parsed.username is None
            and parsed.password is None
            and parsed.port is not None
            and 1 <= parsed.port <= 65535
            and parsed.path in ("", "/")
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        return False


def allowed_url(url: str, callback: str, *, resource: bool = False) -> bool:
    """HTTPS, or the registered loopback port and callback path."""
    try:
        parsed = urlsplit(url)
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.scheme == "https":
            return bool(parsed.hostname) and parsed.hostname not in {
                "127.0.0.1",
                "localhost",
                "::1",
            }
        if resource and parsed.scheme in {"data", "blob", "about"}:
            return True
        if parsed.scheme != "http" or not valid_callback(callback):
            return False
        target = urlsplit(callback)
        return (
            parsed.hostname in {target.hostname, "localhost"}
            and parsed.port == target.port
            and parsed.path in ("", "/")
        )
    except ValueError:
        return False
