# SPDX-License-Identifier: GPL-3.0-or-later
"""Versioned Open40VPN XML PSK envelopes.

Passwordless envelopes conceal casual inspection only: their key derivation
input is public. Password-protected envelopes provide password-based encryption.
"""

from __future__ import annotations

import base64
import getpass
import os
import sys
import warnings

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

PREFIX = "ENC40:"
_FREE = "ENC40:v1:nopass:"
_PASSWORD = "ENC40:v1:password:"
_PUBLIC_INPUT = b"Open40VPN XML v1 public obfuscation input"
_MAX_PSK_BYTES = 4096
_MAX_PASSWORD_BYTES = 1024
_MAX_ENVELOPE = 6000


class XmlPskError(ValueError):
    """Safe error with no credential values."""


def _key(password: str | None, salt: bytes) -> bytes:
    data = password.encode("utf-8") if password else _PUBLIC_INPUT
    if len(data) > _MAX_PASSWORD_BYTES:
        raise XmlPskError("Import password is too long.")
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(data)


def _validate_psk(psk: str) -> bytes:
    raw = psk.encode("utf-8")
    if not raw or len(raw) > _MAX_PSK_BYTES or any(ord(c) < 32 or ord(c) == 127 for c in psk):
        raise XmlPskError("Invalid pre-shared key.")
    return raw


def encrypt_psk(psk: str, password: str | None = None) -> str:
    """Return XML-safe ciphertext, using a random salt and nonce."""
    raw = _validate_psk(psk)
    prefix = _PASSWORD if password else _FREE
    salt, nonce = os.urandom(16), os.urandom(12)
    encrypted = AESGCM(_key(password, salt)).encrypt(nonce, raw, prefix.encode())
    return prefix + base64.urlsafe_b64encode(salt + nonce + encrypted).decode("ascii")


def requires_password(value: str) -> bool:
    if len(value) > _MAX_ENVELOPE:
        raise XmlPskError("Encrypted PSK field is too large.")
    if value.startswith(_PASSWORD):
        return True
    if value.startswith(_FREE):
        return False
    raise XmlPskError("Unsupported Open40VPN encrypted PSK format.")


def decrypt_psk(value: str, password: str | None = None) -> str:
    protected = requires_password(value)
    if protected and not password:
        raise XmlPskError("An import password is required.")
    prefix = _PASSWORD if protected else _FREE
    try:
        data = base64.b64decode(value[len(prefix) :], altchars=b"-_", validate=True)
        if not 45 <= len(data) <= 44 + _MAX_PSK_BYTES:
            raise XmlPskError("Invalid encrypted PSK field.")
        salt, nonce, encrypted = data[:16], data[16:28], data[28:]
        plain = AESGCM(_key(password if protected else None, salt)).decrypt(
            nonce, encrypted, prefix.encode()
        )
        psk = plain.decode("utf-8")
        _validate_psk(psk)
        return psk
    except (InvalidTag, ValueError) as exc:
        raise XmlPskError("Incorrect import password or damaged encrypted PSK.") from exc


def main() -> int:
    """Interactive admin utility: never accept secrets via command-line arguments."""
    if not sys.stdin.isatty():
        print("Use an interactive terminal to enter secrets safely.", file=sys.stderr)
        return 1
    try:
        warnings.simplefilter("error", getpass.GetPassWarning)
        psk = getpass.getpass("IPsec pre-shared key: ")
        password = getpass.getpass("Optional import password (Enter for no password): ")
        if password:
            confirmation = getpass.getpass("Confirm import password: ")
            if confirmation != password:
                raise XmlPskError("Import passwords do not match.")
        else:
            print(
                "Warning: passwordless mode is obfuscation, not confidentiality.", file=sys.stderr
            )
        print(encrypt_psk(psk, password))
        return 0
    except (XmlPskError, EOFError, KeyboardInterrupt, getpass.GetPassWarning) as exc:
        print(str(exc) or "Cancelled.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
