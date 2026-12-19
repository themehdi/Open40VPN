# SPDX-License-Identifier: GPL-3.0-or-later
"""Explicit, bounded ICMP probe for destination reachability and packet size."""

from __future__ import annotations

import ipaddress
import re
import shutil

from open40vpn.diagnostics.checks import RunArgv, Which
from open40vpn.diagnostics.model import GROUP_NETWORK, CheckStatus, DiagnosticCheck
from open40vpn.diagnostics.subprocess_run import run_argv

_MIN_PACKET = 576
_MAX_PACKET = 9000


def check_packet_size(
    target: str,
    packet_size: int,
    *,
    include_network: bool,
    which: Which | None = None,
    run_command: RunArgv = run_argv,
) -> DiagnosticCheck:
    """Send at most one echo request with the requested total IP packet size."""

    def check(status, summary, detail=""):
        return DiagnosticCheck(
            "network.packet_size",
            "Connectivity / MTU",
            status,
            summary,
            detail,
            group=GROUP_NETWORK,
        )

    if not include_network or not target.strip():
        return check(
            CheckStatus.NOT_TESTED, "Enter a destination IP to opt in to a packet-size test."
        )
    try:
        address = ipaddress.ip_address(target.strip())
    except ValueError:
        return check(CheckStatus.NOT_TESTED, "Enter a valid IPv4 or IPv6 literal, not a hostname.")
    if address.is_multicast or address.is_unspecified or "%" in str(address):
        return check(CheckStatus.NOT_TESTED, "Enter a unicast, unscoped destination address.")
    if type(packet_size) is not int or not _MIN_PACKET <= packet_size <= _MAX_PACKET:
        return check(CheckStatus.NOT_TESTED, "Packet size must be between 576 and 9000 bytes.")
    ping = (which or shutil.which)("ping")
    if not ping:
        return check(CheckStatus.NOT_TESTED, "The ping command is unavailable.")
    payload = packet_size - (28 if address.version == 4 else 48)
    result = run_command(
        [
            ping,
            f"-{address.version}",
            "-n",
            "-c",
            "1",
            "-W",
            "2",
            "-M",
            "do",
            "-s",
            str(payload),
            "--",
            str(address),
        ],
        timeout=4.0,
    )
    scope = f"{address}: {packet_size} byte IP packet ({payload} byte ICMP payload)."
    if result.timed_out or result.missing:
        return check(CheckStatus.NOT_TESTED, f"{scope} Probe unavailable or timed out.")
    if result.returncode == 0:
        return check(
            CheckStatus.PASS,
            f"{scope} Echo reply received.",
            "This size reached the destination using the system route; "
            "it does not prove VPN encryption or the maximum path MTU.",
        )
    output = f"{result.stdout}\n{result.stderr}"
    mtu = re.search(r"\bmtu\s*[=:]?\s*(\d{2,5})\b", output, flags=re.I)
    if re.search(r"message too long|frag needed|packet too big", output, flags=re.I):
        detail = "Path or local interface reported that the packet was too large."
        if mtu and 68 <= int(mtu.group(1)) <= 65535:
            detail += f" Reported MTU: {mtu.group(1)} bytes."
        return check(CheckStatus.WARNING, f"{scope} Packet too large.", detail)
    if result.returncode == 1:
        return check(
            CheckStatus.WARNING,
            f"{scope} No echo reply.",
            "ICMP may be filtered, the destination unreachable, or the tested size unsupported. "
            "This is not proof of an MTU problem.",
        )
    return check(
        CheckStatus.NOT_TESTED,
        f"{scope} The ping operation could not complete.",
        "The installed ping may not support this option, or ICMP permission may be unavailable.",
    )
