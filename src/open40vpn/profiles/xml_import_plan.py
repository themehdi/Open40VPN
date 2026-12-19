# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare a secret-free XML import preview before changing persisted profiles."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, replace

from open40vpn.profiles.model import ConnectionProfile, build_profile, unique_imported_name
from open40vpn.profiles.transfer import ProfileTransferError, parse_exported_profile


@dataclass(frozen=True)
class XmlImportEntry:
    before: ConnectionProfile | None
    after: ConnectionProfile
    encrypted_psk: bool


@dataclass(frozen=True)
class XmlImportPlan:
    original: tuple[ConnectionProfile, ...]
    entries: tuple[XmlImportEntry, ...]

    @property
    def update_count(self) -> int:
        return sum(entry.before is not None for entry in self.entries)

    def preview(self) -> str:
        lines = []
        for entry in self.entries:
            after = entry.after
            if entry.before is None:
                status = "encrypted PSK available" if entry.encrypted_psk else "no imported PSK"
                lines.append(f"ADD: {after.name} — {after.gateway} ({status})")
                continue
            lines.append(f"UPDATE: {after.name} — {after.gateway} (saved credentials retained)")
            old = entry.before.ipsec_payload() or {}
            new = after.ipsec_payload() or {}
            changes = [
                f"  {key}: {json.dumps(old.get(key))} → {json.dumps(value)}"
                for key, value in new.items()
                if old.get(key) != value
            ]
            lines.extend(changes or ["  No settings changed."])
            if entry.encrypted_psk:
                lines.append("  XML PSK not applied to existing profile.")
        return "\n".join(lines)


def _eligible(existing: ConnectionProfile, candidate: ConnectionProfile) -> bool:
    # Do not carry credentials to a different gateway or authentication mode.
    return (
        existing.name.casefold() == candidate.name.casefold()
        and existing.gateway.casefold() == candidate.gateway.casefold()
        and existing.port == candidate.port
        and existing.is_ipsec()
        and candidate.is_ipsec()
        and existing.use_sso == candidate.use_sso
        and existing.ipsec is not None
        and candidate.ipsec is not None
        and existing.ipsec.ike_version == candidate.ipsec.ike_version
        and existing.ipsec.auth_method == candidate.ipsec.auth_method
    )


def prepare_xml_import(
    existing: Sequence[ConnectionProfile],
    payloads: Sequence[dict[str, object]],
    encrypted_flags: Sequence[bool],
    *,
    update_existing: bool = False,
) -> XmlImportPlan:
    """Plan additions and opt-in updates against the exact current profile list."""
    if len(payloads) != len(encrypted_flags):
        raise ProfileTransferError("Invalid XML import batch.")
    original = tuple(existing)
    names = [profile.name for profile in original]
    updated_ids: set[str] = set()
    entries = []
    for payload, encrypted in zip(payloads, encrypted_flags, strict=True):
        fields = parse_exported_profile(payload)
        candidate = build_profile(**fields)
        if not candidate.is_ipsec() or candidate.ipsec is None:
            raise ProfileTransferError("XML update requires an IPsec profile.")
        match = next((item for item in original if _eligible(item, candidate)), None)
        if update_existing and match is not None:
            if match.id in updated_ids:
                raise ProfileTransferError("XML contains multiple updates for the same profile.")
            assert match.ipsec is not None
            updated_ids.add(match.id)
            # Keep user-editable local metadata, identity and credentials. XML does
            # not specify the IKE fragment size, so keep that local override too.
            after = replace(
                match,
                ipsec=replace(candidate.ipsec, ike_fragment_size=match.ipsec.ike_fragment_size),
            )
            entries.append(XmlImportEntry(match, after, encrypted))
        else:
            name = unique_imported_name(candidate.name, names)
            names.append(name)
            entries.append(XmlImportEntry(None, replace(candidate, name=name), encrypted))
    return XmlImportPlan(original, tuple(entries))
