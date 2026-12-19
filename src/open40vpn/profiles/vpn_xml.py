# SPDX-License-Identifier: GPL-3.0-or-later
# Open40VPN project source (2026).
# Part of Open40VPN, independently maintained since 2026-12-15. See NOTICE.
"""Import IKEv2 SAML settings and optional Open40VPN PSK envelopes."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from open40vpn.profiles.ipsec import default_ikev2_saml_settings, validate_packet_size
from open40vpn.profiles.transfer import (
    EXPORT_FORMAT,
    EXPORT_VERSION,
    ProfileTransferError,
    parse_exported_profile,
)
from open40vpn.profiles.xml_psk import PREFIX

MAX_XML_BYTES = 8 * 1024 * 1024
MAX_PROFILES = 200


def _value(node: ET.Element, path: str, default: str | None = None) -> str:
    matches = node.findall(path)
    if len(matches) > 1:
        raise ProfileTransferError(f"Duplicate XML field: {path}.")
    if not matches:
        if default is None:
            raise ProfileTransferError(f"Missing XML field: {path}.")
        return default
    if len(matches[0]):
        raise ProfileTransferError(f"Unexpected nested XML field: {path}.")
    return (matches[0].text or "").strip()


def _flag(node: ET.Element, path: str, default: str | None = None) -> bool:
    value = _value(node, path, default)
    if value not in ("0", "1"):
        raise ProfileTransferError(f"Invalid boolean: {path}.")
    return value == "1"


def _number(node: ET.Element, path: str, default: str | None = None) -> int:
    value = _value(node, path, default)
    if not re.fullmatch(r"[0-9]{1,9}", value):
        raise ProfileTransferError(f"Invalid integer: {path}.")
    return int(value)


def _groups(node: ET.Element) -> list[int]:
    value = _value(node, "dhgroup")
    if not re.fullmatch(r"[0-9]+(?:[ ,;]+[0-9]+)*", value) or len(value) > 100:
        raise ProfileTransferError("Invalid DH groups.")
    return list(dict.fromkeys(int(v) for v in re.split(r"[ ,;]+", value)))


def _proposals(node: ET.Element) -> list[dict[str, str]]:
    result = []
    for proposal in node.findall("proposals/proposal"):
        if len(proposal):
            raise ProfileTransferError("Invalid nested proposal.")
        parts = (proposal.text or "").strip().lower().split("|")
        if len(parts) != 2:
            raise ProfileTransferError("Unsupported crypto proposal format.")
        result.append({"encryption": parts[0], "integrity": parts[1]})
    if not result:
        raise ProfileTransferError("Missing crypto proposals.")
    return result


def _parse_connection(node: ET.Element, *, route_mtu: int = 0) -> dict[str, object]:
    ike = node.find("ike_settings")
    esp = node.find("ipsec_settings")
    if ike is None or esp is None:
        raise ProfileTransferError("Missing IKE or IPsec settings.")
    if len(node.findall("ike_settings")) != 1 or len(node.findall("ipsec_settings")) != 1:
        raise ProfileTransferError("Duplicate IKE or IPsec settings.")
    if (
        _value(ike, "version") != "2"
        or not _flag(ike, "sso_enabled", "0")
        or _value(ike, "authentication_method").casefold() != "preshared key"
        or not _flag(ike, "mode_config")
        or _value(ike, "transport_mode", "0") != "0"
        or _number(ike, "udp_port", "500") not in (0, 500)
        or _value(esp, "key_life_type", "seconds").casefold() != "seconds"
        or _value(esp, "virtualip/type", "modeconfig").casefold() != "modeconfig"
    ):
        raise ProfileTransferError(
            "Only IKEv2 SAML, PSK, UDP, Mode Config and time-based lifetimes are supported."
        )
    settings = default_ikev2_saml_settings().to_json()
    settings.update(
        local_id=_value(ike, "localid", ""),
        ike_proposals=_proposals(ike),
        ike_dh_groups=_groups(ike),
        phase1_lifetime=_number(ike, "key_life"),
        child_proposals=_proposals(esp),
        pfs=_flag(esp, "pfs"),
        pfs_dh_groups=_groups(esp),
        phase2_lifetime=_number(esp, "key_life_seconds"),
        nat_traversal=_flag(ike, "nat_traversal"),
        ike_fragmentation=_flag(ike, "enable_ike_fragmentation", "1"),
        # FortiClient's global IPsec MTU is a data-plane setting, not an IKE fragment size.
        route_mtu=route_mtu,
        dpd=_flag(ike, "dpd"),
        dpd_interval=_number(ike, "dpd_retry_interval", "60"),
        replay_detection=_flag(esp, "replay_detection"),
        local_lan_access=_flag(ike, "enable_local_lan", "0"),
        saml_port=_number(ike, "ike_saml_port", "1001"),
    )
    # The FortiClient IKEv1 mode field has no meaning in IKEv2.
    # Do not transfer auth_data, usernames, scripts or certificate exceptions.
    document = {
        "format": EXPORT_FORMAT,
        "version": EXPORT_VERSION,
        "profile": {
            "name": _value(node, "name"),
            "gateway": _value(ike, "server"),
            # IKE uses UDP 500; SAML uses its separate HTTPS port.
            "port": 500,
            "vpn_type": "ipsec",
            "use_sso": True,
            "ipsec": settings,
        },
    }
    parse_exported_profile(document)
    return document


def load_vpn_xml(path: Path) -> list[dict[str, object]]:
    """Read only non-secret settings; keep the legacy public API secret-free."""
    documents, _ = load_xml_import(path)
    return documents


def read_xml_tree(path: Path) -> tuple[ET.Element, list[ET.Element]]:
    """Read a bounded XML and identify its IPsec connections without decoding secrets."""
    try:
        with path.open("rb") as stream:
            raw = stream.read(MAX_XML_BYTES + 1)
        if len(raw) > MAX_XML_BYTES:
            raise ProfileTransferError("XML file exceeds the 8 MiB limit.")
        if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
            source = raw.decode("utf-16")
        else:
            source = raw.decode("utf-8-sig")
    except (OSError, UnicodeError) as exc:
        raise ProfileTransferError("Cannot read XML; expected UTF-8 or BOM-marked UTF-16.") from exc
    if "\x00" in source or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", source, re.I):
        raise ProfileTransferError("XML DTDs and entities are not allowed.")
    try:
        root = ET.fromstring(source)
    except ET.ParseError as exc:
        raise ProfileTransferError("Invalid or encrypted VPN XML.") from exc
    if root.tag == "forticlient_configuration":
        nodes = root.findall("vpn/ipsecvpn/connections/connection")
    elif root.tag == "vpn":
        nodes = root.findall("ipsecvpn/connections/connection")
    elif root.tag == "ipsecvpn":
        nodes = root.findall("connections/connection")
    else:
        raise ProfileTransferError("Not a supported FortiClient configuration.")
    if not nodes or len(nodes) > MAX_PROFILES:
        raise ProfileTransferError("Expected between 1 and 200 IPsec connections.")
    return root, nodes


def load_xml_import(path: Path) -> tuple[list[dict[str, object]], list[str | None]]:
    """Return validated profiles and separate Open40VPN ciphertext fields."""
    root, nodes = read_xml_tree(path)
    mtu_paths = {
        "forticlient_configuration": "vpn/ipsecvpn/options/mtu_size",
        "vpn": "ipsecvpn/options/mtu_size",
        "ipsecvpn": "options/mtu_size",
    }
    try:
        route_mtu = validate_packet_size(
            _number(root, mtu_paths[root.tag], "0"), "IPsec route MTU", allow_auto=True
        )
    except ValueError as exc:
        raise ProfileTransferError(str(exc)) from exc
    documents = []
    encrypted_psks: list[str | None] = []
    for index, node in enumerate(nodes, 1):
        try:
            documents.append(_parse_connection(node, route_mtu=route_mtu))
            # Fortinet and plaintext PSKs remain ignored. Only our tagged format is accepted.
            fields = node.findall("ike_settings/auth_data/preshared_key")
            candidates = [
                (field.text or "").strip()
                for field in fields
                if (field.text or "").strip().startswith(PREFIX)
            ]
            if candidates and (len(fields) != 1 or len(fields[0]) or fields[0].attrib):
                raise ProfileTransferError("Invalid or duplicate encrypted PSK field.")
            encrypted_psks.append(candidates[0] if candidates else None)
        except ProfileTransferError as exc:
            # Never echo raw XML values or credentials in diagnostics.
            raise ProfileTransferError(f"IPsec connection {index}: {exc}") from exc
    return documents, encrypted_psks
