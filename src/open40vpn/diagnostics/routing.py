# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only route and resolver inspection for the active VPN profile."""

from __future__ import annotations

import ipaddress
import json
import re
import shutil
from collections.abc import Callable

from open40vpn.diagnostics.checks import InterfaceInfo, RunArgv, Which
from open40vpn.diagnostics.model import GROUP_TUNNEL, CheckStatus, DiagnosticCheck
from open40vpn.diagnostics.sanitization import sanitize_diagnostic_text
from open40vpn.diagnostics.subprocess_run import CommandResult, run_argv
from open40vpn.diagnostics.timeouts import ROUTE_TIMEOUT_SECONDS
from open40vpn.profiles.model import ConnectionProfile
from open40vpn.vpn.models import ConnectionState, VpnSnapshot

_MAX_ROWS = 40
_LINK = re.compile(r"^(Global|Link [0-9]+ \([a-zA-Z0-9_.:@-]+\)):\s*(.*)$")
_IFACE = re.compile(r"[a-zA-Z0-9_.:@-]{1,64}")
_DOMAIN = re.compile(r"~?(?:\.|[a-zA-Z0-9_-]+(?:\.[a-zA-Z0-9_-]+)*\.?)")


def _check(check_id: str, label: str, status: CheckStatus, summary: str, detail=""):
    return DiagnosticCheck(
        id=check_id,
        label=label,
        status=status,
        summary=sanitize_diagnostic_text(summary),
        detail=sanitize_diagnostic_text(detail, limit=2000),
        group=GROUP_TUNNEL,
    )


def _available(result: CommandResult) -> bool:
    return result.returncode == 0 and not result.timed_out and not result.missing


def _scope(snapshot: VpnSnapshot, profile: ConnectionProfile | None, include_network: bool) -> str:
    if snapshot.state is not ConnectionState.CONNECTED:
        return "Connect a VPN before inspecting its routing and DNS."
    if profile is None or snapshot.profile_id != profile.id:
        return "Select the active VPN profile to inspect its routing and DNS."
    if not include_network:
        return "Run diagnostics to inspect the current routing and DNS."
    return ""


def _route_rows(stdout: str, family: int) -> list[str] | None:
    try:
        data = json.loads(stdout)
    except (ValueError, TypeError):
        return None
    if not isinstance(data, list):
        return None
    routes = []
    for item in data:
        if not isinstance(item, dict):
            continue
        dest = item.get("dst", "default")
        if dest == "default":
            dest = "0.0.0.0/0" if family == 4 else "::/0"
        try:
            network = ipaddress.ip_network(dest, strict=False)
        except (ValueError, TypeError):
            continue
        if network.version != family:
            continue
        parts = [str(network)]
        route_type = item.get("type")
        if route_type in ("unreachable", "blackhole", "prohibit", "throw"):
            parts.append(str(route_type))
        for key, prefix in (("gateway", "via"), ("prefsrc", "src")):
            if key in item:
                try:
                    parts.extend((prefix, str(ipaddress.ip_address(item[key]))))
                except (ValueError, TypeError):
                    pass
        dev = item.get("dev")
        if isinstance(dev, str) and _IFACE.fullmatch(dev):
            parts.extend(("dev", dev))
        for key in ("metric", "mtu"):
            value = item.get(key)
            if type(value) is int and value >= 0:
                parts.extend((key, str(value)))
        routes.append(" ".join(parts))
    return routes


def inspect_routes(
    snapshot: VpnSnapshot,
    profile: ConnectionProfile | None,
    interface: InterfaceInfo | None,
    *,
    include_network: bool,
    which: Which | None = None,
    run_command: RunArgv = run_argv,
) -> DiagnosticCheck:
    """List observed IPv4/IPv6 routes without changing routes or assuming ownership."""
    check_id, label = "tunnel.route_inspector", "Routing inspector"
    reason = _scope(snapshot, profile, include_network)
    if reason:
        return _check(check_id, label, CheckStatus.NOT_TESTED, reason)
    assert profile is not None
    ip = (which or shutil.which)("ip")
    if not ip:
        return _check(check_id, label, CheckStatus.NOT_TESTED, "ip command unavailable.")
    if profile.is_ipsec():
        scope, args = "IPsec table 220 (system-wide)", ["table", "220"]
    elif interface is not None and _IFACE.fullmatch(interface.name):
        scope, args = f"Candidate tunnel link {interface.name}", ["dev", interface.name]
    else:
        return _check(
            check_id, label, CheckStatus.NOT_TESTED, "No candidate tunnel link was identified."
        )

    rows, unavailable = [], []
    for family in (4, 6):
        result = run_command(
            [ip, "-j", f"-{family}", "route", "show", *args],
            timeout=ROUTE_TIMEOUT_SECONDS,
        )
        parsed = _route_rows(result.stdout, family) if _available(result) else None
        if parsed is None:
            unavailable.append(f"IPv{family}")
        else:
            rows.extend(parsed)
    if len(unavailable) == 2:
        return _check(check_id, label, CheckStatus.NOT_TESTED, f"{scope}: routes unavailable.")
    summary = f"{scope}: {len(rows)} observed routes."
    if unavailable:
        summary += f" {' / '.join(unavailable)} unavailable."
    detail = "\n".join(rows[:_MAX_ROWS]) or "No routes returned by the available queries."
    if len(rows) > _MAX_ROWS:
        detail += f"\n… {len(rows) - _MAX_ROWS} more routes"
    detail += "\nObserved routes alone do not prove tunnel ownership or packet delivery."
    return _check(check_id, label, CheckStatus.INFO, summary, detail)


def _resolver_rows(stdout: str, validate: Callable[[str], bool]) -> dict[str, tuple[str, ...]]:
    rows = {}
    for line in stdout.splitlines():
        match = _LINK.fullmatch(line.strip())
        if match:
            link, values = match.groups()
            rows[link] = tuple(value for value in values.split() if validate(value))
    return rows


def _valid_dns(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return False
    return True


def inspect_split_dns(
    snapshot: VpnSnapshot,
    profile: ConnectionProfile | None,
    *,
    include_network: bool,
    which: Which | None = None,
    run_command: RunArgv = run_argv,
) -> DiagnosticCheck:
    """Show per-link resolver domains and servers without issuing DNS lookups."""
    check_id, label = "tunnel.split_dns_inspector", "Split DNS inspector"
    reason = _scope(snapshot, profile, include_network)
    if reason:
        return _check(check_id, label, CheckStatus.NOT_TESTED, reason)
    tool = (which or shutil.which)("resolvectl")
    if not tool:
        return _check(
            check_id, label, CheckStatus.NOT_TESTED, "systemd-resolved inspection unavailable."
        )
    fields: dict[str, dict[str, tuple[str, ...]]] = {}
    validators = {
        "dns": _valid_dns,
        "domain": lambda value: _DOMAIN.fullmatch(value) is not None,
        "default-route": lambda value: value in ("yes", "no"),
    }
    for command, validator in validators.items():
        result = run_command([tool, command], timeout=ROUTE_TIMEOUT_SECONDS)
        if _available(result):
            fields[command] = _resolver_rows(result.stdout, validator)
    if not fields:
        return _check(
            check_id, label, CheckStatus.NOT_TESTED, "Resolver settings could not be read."
        )
    names = list(dict.fromkeys(name for values in fields.values() for name in values))
    lines = []
    for name in names[:_MAX_ROWS]:
        parts = [name]
        for field, title in (("dns", "DNS"), ("domain", "domains"), ("default-route", "default")):
            values = fields.get(field, {}).get(name)
            parts.append(f"{title}={', '.join(values) or 'none' if values is not None else '?'}")
        lines.append("; ".join(parts))
    if len(names) > _MAX_ROWS:
        lines.append(f"… {len(names) - _MAX_ROWS} more links")
    detail = "\n".join(lines) or "No resolver links returned."
    detail += "\n~. routes all DNS names; ~domain routes matching names. ? means unavailable."
    summary = f"Observed system resolver settings for {len(names)} scopes."
    if len(fields) < len(validators):
        summary += " Partial result."
    return _check(check_id, label, CheckStatus.INFO, summary, detail)
