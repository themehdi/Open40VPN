#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Disposable Fedora/Rocky CI only: install an older package fixture containing
# the candidate's updater, then replace it with the real release candidate RPM.
set -euxo pipefail
: "${BUILD_UID:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 ]]
. /etc/os-release
[[ "$ID" == fedora || "$ID" == rocky ]]
rpmfile="$(realpath "${1:?candidate RPM required}")"
[[ -f "$rpmfile" ]]
# The old version is a synthetic RPM, not a compiled historical application.
# It installs the actual updater at its real path and exercises DNF upgrading
# from a lower NEVRA without dependence on historical repository ABI versions.
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
cp /usr/libexec/open40vpn/update.py "$work/SOURCES/update.py"
release="$(rpm -qp --qf '%{RELEASE}' "$rpmfile")"
native="$(rpm -q --qf '%{VERSION}-%{RELEASE}' strongswan)"
cat > "$work/SPECS/fixture.spec" <<EOF
%global __os_install_post %{nil}
Name: open40vpn
Version: 0.0.0
Release: $release
Summary: Disposable CI-only Open40VPN update fixture
License: GPL-3.0-or-later
Source0: update.py
ExclusiveArch: x86_64
Requires: strongswan = $native
%description
Not a usable application. CI updater upgrade transaction fixture.
%prep
%build
%install
mkdir -p %{buildroot}/usr/libexec/open40vpn
install -m 0644 %{SOURCE0} %{buildroot}/usr/libexec/open40vpn/update.py
%files
/usr/libexec/open40vpn/update.py
EOF
rpmbuild -bb --define "_topdir $work" "$work/SPECS/fixture.spec"
fixture="$work/RPMS/x86_64/open40vpn-0.0.0-$release.x86_64.rpm"
test -f "$fixture"
# Downgrade only the disposable package fixture, never the host VPN backend.
rpm -U --oldpackage "$fixture"
test "$(rpm -q --qf '%{VERSION}' open40vpn)" == 0.0.0
runuser -u builder -- /usr/bin/python3 -I /work/scripts/test-rpm-update-transaction.py "$rpmfile"
test "$(rpm -q --qf '%{VERSION}' open40vpn)" == "$(rpm -qp --qf '%{VERSION}' "$rpmfile")"
test -x /usr/bin/open40vpn
