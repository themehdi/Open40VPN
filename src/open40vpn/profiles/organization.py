# SPDX-License-Identifier: GPL-3.0-or-later
"""Local profile organization, separate from connection settings and credentials."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass, field

from open40vpn.profiles.model import ConnectionProfile

ORGANIZATION_KEY = "profiles/organization"


@dataclass
class ProfileOrganization:
    groups: dict[str, str] = field(default_factory=dict)
    favorites: set[str] = field(default_factory=set)

    def set_group(self, profile_id: str, group: str) -> None:
        group = " ".join(group.split())
        if len(group) > 64:
            raise ValueError("Group name must be at most 64 characters.")
        if group:
            self.groups[profile_id] = group
        else:
            self.groups.pop(profile_id, None)

    def toggle_favorite(self, profile_id: str) -> None:
        if profile_id in self.favorites:
            self.favorites.remove(profile_id)
        else:
            self.favorites.add(profile_id)

    def prune(self, profiles: Sequence[ConnectionProfile]) -> bool:
        ids = {profile.id for profile in profiles}
        old = (len(self.groups), len(self.favorites))
        self.groups = {pid: group for pid, group in self.groups.items() if pid in ids}
        self.favorites.intersection_update(ids)
        return old != (len(self.groups), len(self.favorites))

    def filter(
        self,
        profiles: Sequence[ConnectionProfile],
        *,
        query: str = "",
        group: str | None = None,
        favorites_only: bool = False,
    ) -> list[ConnectionProfile]:
        terms = query.casefold().split()
        selected = []
        for profile in profiles:
            membership = self.groups.get(profile.id, "")
            if group is not None and membership != group:
                continue
            if favorites_only and profile.id not in self.favorites:
                continue
            searchable = " ".join(
                (
                    profile.name,
                    profile.gateway,
                    profile.description,
                    profile.vpn_type_label(),
                    membership,
                )
            ).casefold()
            if all(term in searchable for term in terms):
                selected.append(profile)
        return sorted(selected, key=lambda profile: profile.id not in self.favorites)

    def to_json(self) -> str:
        return json.dumps({"groups": self.groups, "favorites": sorted(self.favorites)})

    @classmethod
    def from_json(cls, raw: object) -> ProfileOrganization:
        if not isinstance(raw, str) or len(raw) > 250000:
            return cls()
        try:
            payload = json.loads(raw)
        except ValueError:
            return cls()
        if not isinstance(payload, dict):
            return cls()
        organization = cls()
        groups = payload.get("groups")
        if isinstance(groups, dict):
            for pid, group in groups.items():
                if isinstance(group, str) and len(group) <= 64:
                    organization.set_group(pid, group)
        favorites = payload.get("favorites")
        if isinstance(favorites, list):
            organization.favorites = {pid for pid in favorites if isinstance(pid, str)}
        return organization
