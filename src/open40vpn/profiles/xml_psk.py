# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Password-protected, versioned Open40VPN XML PSK envelopes."""

from __future__ import annotations

import base64
import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id

PREFIX = "ENC40:"
_PASSWORD = "ENC40:v2:password:"
MIN_PASSWORD_LENGTH = 16
_MAX_PSK_BYTES = 4096
_MAX_PASSWORD_BYTES = 1024
_MAX_ENVELOPE = 6000


class XmlPskError(ValueError):
    """Safe error with no credential values."""


def _key(password: str | None, salt: bytes) -> bytes:
    if not isinstance(password, str) or not password:
        raise XmlPskError("An import password is required.")
    data = password.encode("utf-8")
    if len(data) > _MAX_PASSWORD_BYTES:
        raise XmlPskError("Import password is too long.")
    return Argon2id(salt=salt, length=32, iterations=3, lanes=4, memory_cost=65536).derive(data)


def _validate_psk(psk: str) -> bytes:
    raw = psk.encode("utf-8")
    if not raw or len(raw) > _MAX_PSK_BYTES or any(ord(c) < 32 or ord(c) == 127 for c in psk):
        raise XmlPskError("Invalid pre-shared key.")
    return raw


def validate_password(password: str | None) -> None:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise XmlPskError("Choose an import password of at least 16 characters.")
    if len(password.encode("utf-8")) > _MAX_PASSWORD_BYTES:
        raise XmlPskError("Import password is too long.")


def encrypt_psk(psk: str, password: str) -> str:
    """Return XML-safe, authenticated ciphertext; no passwordless mode."""
    validate_password(password)
    raw = _validate_psk(psk)
    salt, nonce = os.urandom(16), os.urandom(12)
    encrypted = AESGCM(_key(password, salt)).encrypt(nonce, raw, _PASSWORD.encode())
    return _PASSWORD + base64.urlsafe_b64encode(salt + nonce + encrypted).decode("ascii")


def requires_password(value: str) -> bool:
    if len(value) > _MAX_ENVELOPE:
        raise XmlPskError("Encrypted PSK field is too large.")
    if value.startswith(_PASSWORD):
        return True
    raise XmlPskError("Unsupported Open40VPN PSK format. Ask your administrator for a new XML.")


def decrypt_psk(value: str, password: str | None = None) -> str:
    requires_password(value)
    if not password:
        raise XmlPskError("An import password is required.")
    try:
        data = base64.b64decode(value[len(_PASSWORD) :], altchars=b"-_", validate=True)
        if not 45 <= len(data) <= 44 + _MAX_PSK_BYTES:
            raise XmlPskError("Invalid encrypted PSK field.")
        salt, nonce, encrypted = data[:16], data[16:28], data[28:]
        plain = AESGCM(_key(password, salt)).decrypt(nonce, encrypted, _PASSWORD.encode())
        psk = plain.decode("utf-8")
        _validate_psk(psk)
        return psk
    except (InvalidTag, ValueError):
        raise XmlPskError("Incorrect import password or damaged encrypted PSK.") from None
