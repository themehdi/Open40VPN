#!/usr/bin/env bash
# Fetch the exact signed EPEL source RPM and prepare its distro-patched headers.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_rpm="$(rpm -q --qf '%{SOURCERPM}' strongswan)"
[[ $source_rpm =~ ^strongswan-[0-9][A-Za-z0-9._+-]*\.src\.rpm$ ]]
work="$(mktemp -d "$ROOT/build/rpm-strongswan.XXXXXXXX")"
mkdir -p "$work"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
dnf -q download --source --enablerepo=epel-source --destdir="$work" \
  "${source_rpm%.src.rpm}" >&2
test -s "$work/$source_rpm"
# rpmkeys must validate an actual signature, not merely payload digests.
signature="$(rpmkeys --checksig -v "$work/$source_rpm")"
printf '%s\n' "$signature" >&2
grep -Eiq 'Signature.*: OK' <<<"$signature"
rpm -i --define "_topdir $work" "$work/$source_rpm" >&2
rpmbuild -bp --nodeps --define "_topdir $work" "$work/SPECS/strongswan.spec" >&2
mapfile -t candidates < <(find "$work/BUILD" -type d -path '*/src/libcharon')
[[ ${#candidates[@]} == 1 ]]
printf '%s\n' "${candidates[0]%/src/libcharon}"
