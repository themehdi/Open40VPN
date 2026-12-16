#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build locally for the installed Rocky x86_64 major version; never as root.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
. /etc/os-release
major="${VERSION_ID%%.*}"
[[ $ID == rocky && ( $major == 9 || $major == 10 ) && $(uname -m) == x86_64 ]] ||
  { echo "Only Rocky Linux 9/10 x86_64 are targeted" >&2; exit 1; }
[[ $EUID != 0 ]] || { echo "Build as an ordinary user" >&2; exit 1; }
version="$(sed -n 's/^version = "\([0-9.]*\)"$/\1/p' pyproject.toml)"
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
python3.12 scripts/check-version-consistency.py
# Pin the whole strongSwan package ABI, not just its upstream version.
strongswan_evr="$(rpm -q --qf '%{EVR}' strongswan)"
[[ $strongswan_evr =~ ^[0-9A-Za-z.:_+-]+$ ]]
bash scripts/build-deb.sh --rpm-stage
[[ $(rpm -q --qf '%{EVR}' strongswan) == "$strongswan_evr" ]]
work="$(mktemp -d "$ROOT/build/rpmbuild.XXXXXXXX")"
mkdir -p "$work"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
tar -C "$ROOT/build/rpm-staging" -czf "$work/SOURCES/open40vpn-stage.tar.gz" usr
rpmbuild -bb --define "_topdir $work" --define "app_version $version" \
  --define "rocky_major $major" --define "strongswan_evr $strongswan_evr" \
  "$ROOT/packaging/rpm/open40vpn.spec"
mapfile -t packages < <(find "$work/RPMS/x86_64" -name 'open40vpn-*.rpm' -type f)
[[ ${#packages[@]} == 1 ]]
mkdir -p dist
name="open40vpn-${version}-1.el${major}.x86_64.rpm"
cp "${packages[0]}" "dist/$name"
[[ $(rpm -qp --qf '%{NAME} %{VERSION} %{RELEASE} %{ARCH}' "dist/$name") == "open40vpn $version 1.el$major x86_64" ]]
(cd dist && sha256sum "$name" > "$name.sha256")
echo "$ROOT/dist/$name"
