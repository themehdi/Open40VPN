# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Read only counters belonging to the application-owned VPN."""

from __future__ import annotations

import re
from pathlib import Path


def parse_child_counters(output: str) -> tuple[int, int] | None:
    """Sum inbound/outbound byte counters from the private daemon's CHILD SAs."""
    incoming = re.findall(r"^\s+in\s+\S+.*?,\s*(\d+)\s+bytes,", output, re.M)
    outgoing = re.findall(r"^\s+out\s+\S+.*?,\s*(\d+)\s+bytes,", output, re.M)
    if not incoming or len(incoming) != len(outgoing):
        return None
    return sum(map(int, incoming)), sum(map(int, outgoing))


def read_ppp_counters(
    interface: str | None, root: Path = Path("/sys/class/net")
) -> tuple[int, int] | None:
    """Read the known VPN PPP interface, never an arbitrary physical interface."""
    if interface is None or not re.fullmatch(r"ppp[0-9]+", interface):
        return None
    try:
        stats = root / interface / "statistics"
        rx = int((stats / "rx_bytes").read_text())
        tx = int((stats / "tx_bytes").read_text())
        return (rx, tx) if min(rx, tx) >= 0 else None
    except (OSError, ValueError):
        return None


# Strict suite grammar: only known strongSwan algorithm family names plus
# numeric variants. Never forward the raw list-sas output or peer identities.
_COMPONENT = (
    r"(?:AES(?:_CBC|_CTR|_GCM(?:_8|_12|_16)?|_CCM(?:_8|_12|_16)?)?"
    r"|CHACHA20_POLY1305|3DES|DES|CAMELLIA(?:_CBC|_CTR)?|NULL"
    r"|HMAC_SHA(?:1|2_256|2_384|2_512)(?:_\d+)?|HMAC_MD5(?:_\d+)?"
    r"|PRF_(?:HMAC_SHA(?:1|2_256|2_384|2_512)|HMAC_MD5|AES128_XCBC|AES128_CMAC)"
    r"|MODP_\d+|ECP_\d+|CURVE_?25519|CURVE_?448|AES_XCBC_96|AES_CMAC_96)"
    r"(?:-\d+)?"
)
_SUITE = re.compile(rf"{_COMPONENT}(?:/{_COMPONENT}){{0,5}}")
_SA_LABEL = re.compile(rf"(?:IKEv[12]|ESP): {_SUITE.pattern}")


def validate_negotiated_suites(value: object) -> tuple[str, ...]:
    """Accept only bounded, validated IKE/ESP algorithm labels on IPC."""
    if not isinstance(value, (tuple, list)):
        return ()
    return tuple(
        dict.fromkeys(
            item
            for item in value[:16]
            if isinstance(item, str) and len(item) <= 200 and _SA_LABEL.fullmatch(item)
        )
    )


def parse_negotiated_suites(output: str) -> tuple[str, ...]:
    """Extract installed SA suites from the private daemon's human-readable output."""
    rows: list[str] = []
    version = None
    for raw in output.splitlines():
        header = re.match(r"^fortigate: #\d+, ESTABLISHED, (IKEv[12])\b", raw)
        if header:
            version = header.group(1)
            continue
        if raw and not raw[0].isspace():
            version = None
        if version is None:
            continue
        line = raw.strip()
        if _SUITE.fullmatch(line):
            rows.append(f"{version}: {line}")
        child = re.match(
            r"^fortigate: #\d+, reqid \d+, INSTALLED, (?:TUNNEL|TRANSPORT), ESP:(\S+)",
            line,
        )
        if child and _SUITE.fullmatch(child.group(1)):
            rows.append(f"ESP: {child.group(1)}")
    return validate_negotiated_suites(rows)
