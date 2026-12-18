#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Disposable release CI only; verify upgrade from the actual prior release.
set -euo pipefail
[[ "${CI:-}" == true && "$EUID" == 0 && "${BUILD_UID:-0}" != 0 ]]
action="${1:?prepare or verify}"
candidate="$(realpath "${2:?candidate package}")"
[[ -f "$candidate" ]]
. /etc/os-release
case "$ID-${VERSION_ID%%.*}" in
  ubuntu-24) prior="open40vpn_2.7.3-1_ubuntu-24.04_amd64.deb"; digest=e493dbe75e35cff8520318544540aa7f31cb64ca6d3c548ab0c31f0dceca73b3 ;;
  ubuntu-26) prior="open40vpn_2.7.3-1_ubuntu-26.04_amd64.deb"; digest=9b326c01991e8b5ec8d033f7910d7db00f69abe63a6ef6c722abb0b31fab84e0 ;;
  debian-13) prior="open40vpn_2.7.3-1_debian-13_amd64.deb"; digest=a0c1f46bfdd6f2e37040a1d38a70d3f0bf6a2d13195f908bd6a96d1d08f9b2c2 ;;
  fedora-44) prior="open40vpn-2.7.3-1.fc44.x86_64.rpm"; digest=c9fdbd4260ee6d66c29dd956c488b0afd3b5c15fc01a4d62fd6579b68b3d5e87 ;;
  rocky-9) prior="open40vpn-2.7.3-1.el9.x86_64.rpm"; digest=f0daa5554bfb08ccb39c99a04717e05307da5983de98e3a718a632de075e6403 ;;
  rocky-10) prior="open40vpn-2.7.3-1.el10.x86_64.rpm"; digest=97f9d62ce2b8f0d493a057899900ed51909871cbdb1bd3df6f9ec619bd17f14f ;;
  *) exit 1 ;;
esac
if [[ "$prior" == *.deb ]]; then
  plugin_dir=/usr/lib/ipsec/plugins
  libdir=/usr/lib/ipsec
  native_version() { dpkg-query -W -f='${Version}' libstrongswan; }
  installed_version() { dpkg-query -W -f='${Version}' open40vpn; }
  candidate_version="$(dpkg-deb -f "$candidate" Version)"
  prior_version=2.7.3-1
else
  plugin_dir=/usr/lib64/strongswan/plugins
  libdir=/usr/lib64/strongswan
  native_version() { rpm -q --qf '%{VERSION}-%{RELEASE}' strongswan; }
  installed_version() { rpm -q --qf '%{VERSION}' open40vpn; }
  candidate_version="$(rpm -qp --qf '%{VERSION}' "$candidate")"
  prior_version=2.7.3
fi
# This fixture verifies the actual v2.7.3 to v2.7.4 upgrade.
[[ "$candidate_version" == 2.7.4 || "$candidate_version" == 2.7.4-1 ]] || exit 0
old_plugin=libstrongswan-fvl-forticlient-vid.so
new_plugin=libstrongswan-fvl-gateway-vid.so
case "$action" in
  prepare)
    work="$(mktemp -d)"
    trap 'rm -rf "$work"' EXIT
    chmod 755 "$work"
    curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' \
      "https://github.com/themehdi/Open40VPN/releases/download/v2.7.3/$prior" -o "$work/$prior"
    (cd "$work" && printf '%s  %s\n' "$digest" "$prior" | sha256sum -c -)
    chmod 644 "$work/$prior"
    native_version > /tmp/open40vpn-ci-native-before
    if [[ "$prior" == *.deb ]]; then
      # Do not start unrelated services in a disposable container.
      printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
      chmod 755 /usr/sbin/policy-rc.d
      apt-get -y --no-remove --no-install-recommends install "$work/$prior"
    else
      dnf -y --exclude=strongswan install "$work/$prior"
    fi
    test "$(installed_version)" = "$prior_version"
    test -f "$plugin_dir/$new_plugin"
    test -f "/usr/libexec/open40vpn/plugins/$new_plugin"
    test ! -e "$plugin_dir/$old_plugin"
    test ! -e "/usr/libexec/open40vpn/plugins/$old_plugin"
    runuser -u builder -- bash -c 'mkdir -p "$HOME/.config/open40vpn"; printf "%s\n" ci-upgrade-profile > "$HOME/.config/open40vpn/profiles.json"'
    ;;
  verify)
    test "$(installed_version)" = "$candidate_version"
    test "$(native_version)" = "$(cat /tmp/open40vpn-ci-native-before)"
    test -f "$plugin_dir/$new_plugin"
    test -f "/usr/libexec/open40vpn/plugins/$new_plugin"
    test ! -e "$plugin_dir/$old_plugin"
    test ! -e "/usr/libexec/open40vpn/plugins/$old_plugin"
    IPSEC_LIBDIR="$libdir" bash scripts/check-fvl-gateway-vid-symbols.sh "$plugin_dir/$new_plugin"
    runuser -u builder -- bash -c 'grep -Fx ci-upgrade-profile "$HOME/.config/open40vpn/profiles.json"'
    runuser -u builder -- env QT_QPA_PLATFORM=offscreen /usr/lib/open40vpn/venv/bin/python -I -c \
      'from open40vpn import __version__; from open40vpn.vpn.ipsec.gateway_vid import plugin_is_installed; from open40vpn.vpn.ipsec.detect import discover_ipsec_backend; from PySide6 import QtWebEngineCore; assert __version__ == "2.7.4"; assert plugin_is_installed(); assert discover_ipsec_backend().available'
    echo "Published v2.7.3 to v2.7.4 upgrade passed."
    ;;
  *) exit 1 ;;
esac
