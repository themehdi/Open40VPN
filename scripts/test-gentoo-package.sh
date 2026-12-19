#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Verify the actual installed package in the disposable Gentoo CI container.
set -euxo pipefail
: "${BUILD_UID:?}" "${BUILD_GID:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 && "$(uname -m)" == x86_64 ]]
. /etc/os-release
[[ "$ID" == gentoo ]]
version="$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')"
test "$(portageq best_version / net-vpn/open40vpn)" == "net-vpn/open40vpn-$version"
test "$(cat "/var/db/pkg/net-vpn/open40vpn-$version/repository")" == open40vpn-local
test -x /usr/bin/open40vpn
test -x /usr/libexec/open40vpn/vpn-helper
test "$(readlink /usr/libexec/open40vpn/openfortivpn)" == "$(readlink -e -- "$(command -v openfortivpn)")"
ss_cpv="$(portageq best_version / net-vpn/strongswan)"
libdir="$(awk '$1=="sym" && $2 ~ /\/libcharon\.so\.0$/ {sub(/\/libcharon\.so\.0$/, "", $2); print $2}' "/var/db/pkg/$ss_cpv/CONTENTS" | sort -u)"
plugindir="$(awk '$1=="obj" && $2 ~ /\/libstrongswan-vici\.so$/ {sub(/\/libstrongswan-vici\.so$/, "", $2); print $2}' "/var/db/pkg/$ss_cpv/CONTENTS" | sort -u)"
test -e "$plugindir/libstrongswan-fvl-gateway-vid.so"
IPSEC_LIBDIR="$libdir" bash /work/scripts/check-fvl-gateway-vid-symbols.sh "$plugindir/libstrongswan-fvl-gateway-vid.so"
runuser -u builder -- /usr/libexec/open40vpn/vpn-helper --version
read -r interpreter _ < /usr/libexec/open40vpn/vpn-helper
interpreter="${interpreter#\#!}"
[[ "$interpreter" =~ ^/usr/bin/python3\.[0-9]+$ ]]
(cd /tmp && runuser -u builder -- env QT_QPA_PLATFORM=offscreen "$interpreter" -I /work/scripts/check-installed-gentoo.py)
(cd /tmp && runuser -u builder -- env QT_QPA_PLATFORM=offscreen "$interpreter" -I /work/scripts/check-installed-single-instance.py)
# Refuse uninstallation with private recovery state; do not remove profiles or shared deps.
touch /run/charon.fvl.dns
if runuser -u builder -- bash /work/uninstall.sh; then
  echo "Uninstall unexpectedly allowed private VPN state" >&2
  exit 1
fi
rm /run/charon.fvl.dns
runuser -u builder -- bash -c 'mkdir -p "$HOME/.config/open40vpn" "$HOME/.config/autostart"; echo retained > "$HOME/.config/open40vpn/profiles.json"; touch "$HOME/.config/autostart/open40vpn.desktop"'
runuser -u builder -- bash /work/uninstall.sh
test ! -e /usr/bin/open40vpn
test ! -e /usr/libexec/open40vpn/vpn-helper
test ! -e "$plugindir/libstrongswan-fvl-gateway-vid.so"
test ! -e /home/builder/.config/autostart/open40vpn.desktop
test -z "$(portageq best_version / net-vpn/open40vpn)"
test "$(portageq best_version / net-vpn/strongswan)" == "$ss_cpv"
test -n "$(portageq best_version / net-vpn/openfortivpn)"
grep -Fx retained /home/builder/.config/open40vpn/profiles.json
echo "Gentoo one-command installer, native ABI/component checks and uninstaller passed."
