#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Disposable official Gentoo desktop systemd CI container only.
set -euxo pipefail
: "${BUILD_UID:?}" "${BUILD_GID:?}" "${BUILD_REVISION:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 && "$(uname -m)" == x86_64 ]]
. /etc/os-release
[[ "$ID" == gentoo && -d /var/db/repos/gentoo/net-vpn/strongswan ]]
emerge --info
emerge --oneshot --ask=n --quiet-build=y --getbinpkg --autounmask=n app-admin/sudo dev-vcs/git sys-process/procps
getent group "$BUILD_GID" >/dev/null || groupadd -g "$BUILD_GID" builder
useradd -m -u "$BUILD_UID" -g "$BUILD_GID" -s /bin/bash builder
# Gentoo stage3 sudo may not ship /etc/sudoers.d or include it.
# This is a throwaway CI image, not a user workstation.
printf '\nbuilder ALL=(root) NOPASSWD: ALL\n' >> /etc/sudoers
visudo -c
runuser -u builder -- sudo -n true
# Exercise the real one-command installer with a pinned repository commit.
version="$(python3 -c 'import tomllib; print(tomllib.load(open("/work/pyproject.toml", "rb"))["project"]["version"])')"
if [[ "$version" == 2.7.5 ]]; then
  runuser -u builder -- bash /work/install.sh --experimental --enable-gentoo-use --yes --revision aa1b985f74cc8177c5087c35b9645f3ada4901b0
  test "$(portageq best_version / net-vpn/open40vpn)" == net-vpn/open40vpn-2.7.4
  ss_before="$(portageq best_version / net-vpn/strongswan)"
  plugindir="$(awk '$1=="obj" && $2 ~ /\/libstrongswan-vici\.so$/ {sub(/\/libstrongswan-vici\.so$/, "", $2); print $2}' "/var/db/pkg/$ss_before/CONTENTS" | sort -u)"
  # Confirm the same-name upgrade actually exercises pkg_preinst ownership validation.
  test -f "$plugindir/libstrongswan-fvl-gateway-vid.so"
  grep -F "obj $plugindir/libstrongswan-fvl-gateway-vid.so " /var/db/pkg/net-vpn/open40vpn-2.7.4/CONTENTS
  test -f /usr/libexec/open40vpn/plugins/libstrongswan-fvl-gateway-vid.so
  runuser -u builder -- bash -c 'mkdir -p "$HOME/.config/open40vpn"; printf "%s\n" ci-upgrade-profile > "$HOME/.config/open40vpn/profiles.json"'
fi
runuser -u builder -- bash /work/install.sh --experimental --enable-gentoo-use --yes --revision "$BUILD_REVISION"
if [[ "$version" == 2.7.5 ]]; then
  test "$(portageq best_version / net-vpn/strongswan)" == "$ss_before"
  test ! -e "$plugindir/libstrongswan-fvl-forticlient-vid.so"
  test ! -e /usr/libexec/open40vpn/plugins/libstrongswan-fvl-forticlient-vid.so
  runuser -u builder -- bash -c 'grep -Fx ci-upgrade-profile "$HOME/.config/open40vpn/profiles.json"'
fi
bash /work/scripts/test-gentoo-package.sh
