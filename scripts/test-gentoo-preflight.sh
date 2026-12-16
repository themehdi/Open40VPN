#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Development-only: run inside the disposable Gentoo amd64 systemd CI container.
# Never run on a production workstation; this installs packages and sets CI USE flags.
set -euxo pipefail
: "${BUILD_UID:?}" "${BUILD_GID:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 && "$(uname -m)" == x86_64 ]]
. /etc/os-release
[[ "$ID" == gentoo ]]
test -d /var/db/repos/gentoo/net-vpn/strongswan
emerge --info
# Scope configuration to this container; do not edit user host USE settings.
mkdir -p /etc/portage/package.use
cat > /etc/portage/package.use/open40vpn-ci <<'FLAGS'
net-vpn/strongswan eap openssl curl strongswan_plugins_vici -non-root
dev-python/pyside gui network widgets dbus
FLAGS
# First validate the native VPN dependencies and prepare authenticated Gentoo source.
emerge --oneshot --verbose --quiet-build=y --getbinpkg --autounmask=n \
  'net-vpn/strongswan[eap,openssl,curl,strongswan_plugins_vici,-non-root]' \
  '>=net-vpn/openfortivpn-1.24.1' net-dialup/ppp
cpv="$(portageq best_version / net-vpn/strongswan)"
[[ "$cpv" == net-vpn/strongswan-* ]]
vdb="/var/db/pkg/$cpv"
version="${cpv#net-vpn/strongswan-}"
version="${version%-r[0-9]*}"
repository="$(cat "$vdb/repository")"
repo="$(portageq get_repo_path / "$repository")"
ebuild_path="$repo/net-vpn/strongswan/${cpv#net-vpn/}.ebuild"
test -f "$ebuild_path"
# Portage verifies the distfiles against the ebuild Manifest and applies distro patches.
ebuild "$ebuild_path" clean unpack prepare
tmpdir="$(portageq envvar PORTAGE_TMPDIR)"
mapfile -t sources < <(find "$tmpdir/portage/$cpv/work" -type d -path '*/src/libcharon')
[[ "${#sources[@]}" == 1 ]]
mapfile -t libdirs < <(awk '$1=="sym" && $2 ~ /\/libcharon\.so\.0$/ {sub(/\/libcharon\.so\.0$/, "", $2); print $2}' "$vdb/CONTENTS" | sort -u)
[[ "${#libdirs[@]}" == 1 ]]
libdir="${libdirs[0]}"
test -e "$libdir/libcharon.so.0"
test -e "$libdir/libstrongswan.so.0"
# Record native locations for the Portage integration; no system daemon is started.
grep -E '/(charon|swanctl|libstrongswan-vici\.so)( |$)' "$vdb/CONTENTS"
openfortivpn --version
swanctl --version || true
getent group "$BUILD_GID" >/dev/null || groupadd -g "$BUILD_GID" builder
useradd -m -u "$BUILD_UID" -g "$BUILD_GID" -s /bin/bash builder
src="$(mktemp -d /tmp/open40vpn-gentoo-source.XXXXXXXX)"
cp -a "${sources[0]%/src/libcharon}/." "$src/"
chown -R "$BUILD_UID:$BUILD_GID" "$src"
runuser -u builder -- make -C /work/native/fvl-forticlient-vid clean
runuser -u builder -- make -C /work/native/fvl-forticlient-vid \
  SS_SRC="$src" STRONGSWAN_VERSION="$version" IPSEC_LIBDIR="$libdir" \
  LIBS="-L$libdir -Wl,-rpath,$libdir -l:libcharon.so.0 -l:libstrongswan.so.0"
runuser -u builder -- env IPSEC_LIBDIR="$libdir" bash /work/scripts/check-fvl-forticlient-vid-symbols.sh \
  /work/native/fvl-forticlient-vid/libstrongswan-fvl-forticlient-vid.so
# The application package must use Portage-managed GUI dependencies.
# Resolve their dependency graph before implementing a native Open40VPN ebuild.
emerge --pretend --verbose --autounmask=n --oneshot \
  '>=dev-python/pyside-6.6[gui,widgets,network]' \
  '>=dev-python/cryptography-44' '>=dev-python/keyring-25' \
  sys-auth/polkit sys-apps/iproute2 x11-misc/xdg-utils
# Embedded WebEngine is optional; print the dependency plan as diagnostic evidence.
emerge --pretend --verbose --oneshot '>=dev-python/pyside-6.6[webengine,webchannel,printsupport]' || true
echo "Gentoo native VPN ABI and baseline GUI dependency preflight passed."

bash /work/scripts/test-gentoo-package.sh "$src" "$libdir"
