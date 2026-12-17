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
  ubuntu-24) prior="open40vpn_2.7.1-1_ubuntu-24.04_amd64.deb"; digest=fb44441b0eb73bd93bb2d366fb4fbef707dfdf80225ac5829c511dd15cf800aa ;;
  ubuntu-26) prior="open40vpn_2.7.1-1_ubuntu-26.04_amd64.deb"; digest=eab47818730063e292a45ceeeac70e5831986950d67be244761555159f2309ff ;;
  debian-13) prior="open40vpn_2.7.1-1_debian-13_amd64.deb"; digest=ccaed8af4df0ed5f96ec1877b194d9eee78c6ef9d2537b713c11b71c8755a05c ;;
  fedora-44) prior="open40vpn-2.7.1-1.fc44.x86_64.rpm"; digest=fc79f34f164e2cf684dcacb6be142d78f9ccf340da9604cfbc9f73b925e570cf ;;
  rocky-9) prior="open40vpn-2.7.1-1.el9.x86_64.rpm"; digest=05e5a7ab27c4d63a40a7e1e34c571bc8cb5b29b622e7a3d4fd2bf5ef803086c2 ;;
  rocky-10) prior="open40vpn-2.7.1-1.el10.x86_64.rpm"; digest=4ca1c4f8d9fef395ec53afaded6c468b12674b1982003d5f3b01af354d781cdb ;;
  *) exit 1 ;;
esac
if [[ "$prior" == *.deb ]]; then
  plugin_dir=/usr/lib/ipsec/plugins
  libdir=/usr/lib/ipsec
  native_version() { dpkg-query -W -f='${Version}' libstrongswan; }
  installed_version() { dpkg-query -W -f='${Version}' open40vpn; }
  candidate_version="$(dpkg-deb -f "$candidate" Version)"
  prior_version=2.7.1-1
else
  plugin_dir=/usr/lib64/strongswan/plugins
  libdir=/usr/lib64/strongswan
  native_version() { rpm -q --qf '%{VERSION}-%{RELEASE}' strongswan; }
  installed_version() { rpm -q --qf '%{VERSION}' open40vpn; }
  candidate_version="$(rpm -qp --qf '%{VERSION}' "$candidate")"
  prior_version=2.7.1
fi
# This regression test is specific to the 2.7.2 migration.
[[ "$candidate_version" == 2.7.2 || "$candidate_version" == 2.7.2-1 ]] || exit 0
old_plugin=libstrongswan-fvl-forticlient-vid.so
new_plugin=libstrongswan-fvl-gateway-vid.so
case "$action" in
  prepare)
    work="$(mktemp -d)"
    trap 'rm -rf "$work"' EXIT
    chmod 755 "$work"
    curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' \
      "https://github.com/themehdi/Open40VPN/releases/download/v2.7.1/$prior" -o "$work/$prior"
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
    test -f "$plugin_dir/$old_plugin"
    test -f "/usr/libexec/open40vpn/plugins/$old_plugin"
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
      'from open40vpn import __version__; from open40vpn.vpn.ipsec.gateway_vid import plugin_is_installed; from open40vpn.vpn.ipsec.detect import discover_ipsec_backend; from PySide6 import QtWebEngineCore; assert __version__ == "2.7.2"; assert plugin_is_installed(); assert discover_ipsec_backend().available'
    echo "Published v2.7.1 to v2.7.2 upgrade passed."
    ;;
  *) exit 1 ;;
esac
