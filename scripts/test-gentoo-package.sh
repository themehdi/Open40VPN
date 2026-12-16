#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Only for the disposable official Gentoo desktop systemd CI container.
# The caller supplies the Portage-prepared native source, never an unverified tarball.
set -euxo pipefail
: "${BUILD_UID:?}" "${BUILD_GID:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 && "$(uname -m)" == x86_64 ]]
. /etc/os-release
[[ "$ID" == gentoo && -d /var/db/repos/gentoo ]]
ss_src="${1:?matching source required}"
libdir="${2:?native library directory required}"
[[ -d "$ss_src/src/libcharon" ]]
case "$libdir" in /usr/lib64/ipsec|/usr/lib/ipsec|/usr/lib64/strongswan) ;; *) echo "Unsupported libdir: $libdir"; exit 1 ;; esac
cpv="$(portageq best_version / net-vpn/strongswan)"
ss_version="${cpv#net-vpn/strongswan-}"
[[ "$ss_version" =~ ^6\.0\.[0-9]+(-r[0-9]+)?$ ]]
ss_upstream="${ss_version%-r[0-9]*}"
vdb="/var/db/pkg/$cpv"
mapfile -t plugin_dirs < <(awk '$1=="obj" && $2 ~ /\/libstrongswan-vici\.so$/ {sub(/\/libstrongswan-vici\.so$/, "", $2); print $2}' "$vdb/CONTENTS" | sort -u)
[[ "${#plugin_dirs[@]}" == 1 ]]
plugindir="${plugin_dirs[0]}"
case "$plugindir" in /usr/lib64/ipsec/plugins|/usr/lib/ipsec/plugins|/usr/lib64/strongswan/plugins) ;; *) echo "Unsupported native plugin dir: $plugindir"; exit 1 ;; esac
# Merged-sbin Gentoo resolves /usr/sbin/openfortivpn to /usr/bin/openfortivpn.
# Check the canonical executable against the installed package's CONTENTS.
of="$(readlink -e -- "$(command -v openfortivpn)")"
case "$of" in /usr/bin/openfortivpn|/usr/sbin/openfortivpn) ;; *) echo "Unsupported SSL binary: $of"; exit 1 ;; esac
of_cpv="$(portageq best_version / net-vpn/openfortivpn)"
test -x "$of"
awk -v path="$of" '$1=="obj" && $2==path {found=1} END {exit !found}' "/var/db/pkg/$of_cpv/CONTENTS"
test ! -e "$plugindir/libstrongswan-fvl-forticlient-vid.so"
# A private CI-only overlay, not a modification to the official Gentoo repository.
overlay=/var/db/repos/open40vpn-ci
[[ ! -e "$overlay" ]]
mkdir -p "$overlay"/{profiles,metadata,net-vpn/open40vpn} /etc/portage/repos.conf
printf 'open40vpn-ci\n' > "$overlay/profiles/repo_name"
printf 'net-vpn\n' > "$overlay/profiles/categories"
printf 'masters = gentoo\nauto-sync = no\nthin-manifests = true\n' > "$overlay/metadata/layout.conf"
printf '[open40vpn-ci]\nlocation = %s\nmasters = gentoo\nauto-sync = no\n' "$overlay" > /etc/portage/repos.conf/open40vpn-ci.conf
version="$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
distfile="open40vpn-$version-ci-strongswan-$ss_version.tar.gz"
distdir="$(portageq envvar DISTDIR)"
mkdir -p "$distdir"
staging="$(mktemp -d)"
trap 'rm -rf -- "$staging"' EXIT
mkdir "$staging/open40vpn-$version"
target="$staging/open40vpn-$version"
cp -a src pyproject.toml README.md LICENSE CHANGELOG.md packaging native scripts "$target/"
rm -f "$target/native/fvl-forticlient-vid/"*.so "$target/native/fvl-forticlient-vid/"*.o
cp -a "$ss_src" "$target/strongswan-source"
tar -C "$staging" -czf "$distdir/$distfile" "open40vpn-$version"
chmod 0644 "$distdir/$distfile"
ebuild="$overlay/net-vpn/open40vpn/open40vpn-$version.ebuild"
sed -e "s|@DISTFILE@|$distfile|g" -e "s|@SS_VERSION@|$ss_version|g" \
    -e "s|@SS_UPSTREAM@|$ss_upstream|g" -e "s|@LIBDIR@|$libdir|g" \
    -e "s|@PLUGINDIR@|$plugindir|g" -e "s|@OPENFORTIVPN@|$of|g" \
    packaging/gentoo/open40vpn.ebuild.in > "$ebuild"
ebuild "$ebuild" manifest
atom="=net-vpn/open40vpn-$version::open40vpn-ci"
emerge --pretend --verbose --autounmask=n "$atom"
emerge --ask=n --verbose --quiet-build=y --getbinpkg --autounmask=n "$atom"
test "$(portageq best_version / net-vpn/open40vpn)" == "net-vpn/open40vpn-$version"
test -x /usr/bin/open40vpn
test -x /usr/libexec/open40vpn/vpn-helper
test "$(readlink /usr/libexec/open40vpn/openfortivpn)" == "$of"
test -e "$plugindir/libstrongswan-fvl-forticlient-vid.so"
IPSEC_LIBDIR="$libdir" bash scripts/check-fvl-forticlient-vid-symbols.sh "$plugindir/libstrongswan-fvl-forticlient-vid.so"
runuser -u builder -- /usr/libexec/open40vpn/vpn-helper --version
# Use the same interpreter as the installed root helper, without executing the checkout.
read -r interpreter _ < /usr/libexec/open40vpn/vpn-helper
interpreter="${interpreter#\#!}"
[[ "$interpreter" =~ ^/usr/bin/python3\.[0-9]+$ ]]
(cd /tmp && runuser -u builder -- env QT_QPA_PLATFORM=offscreen "$interpreter" -I /work/scripts/check-installed-gentoo.py)
# Exercise native removal and ensure saved profiles and shared VPN dependencies remain.
runuser -u builder -- bash -c 'mkdir -p "$HOME/.config/open40vpn"; echo retained > "$HOME/.config/open40vpn/profiles.json"'
emerge --ask=n --unmerge "$atom"
test ! -e /usr/bin/open40vpn
test ! -e /usr/libexec/open40vpn/vpn-helper
test ! -e "$plugindir/libstrongswan-fvl-forticlient-vid.so"
test -n "$(portageq best_version / net-vpn/strongswan)"
test -n "$(portageq best_version / net-vpn/openfortivpn)"
grep -Fx retained /home/builder/.config/open40vpn/profiles.json
echo "Gentoo native Portage install/component checks/unmerge passed."
