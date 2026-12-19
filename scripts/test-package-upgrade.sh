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
  ubuntu-24) prior="open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb"; digest=f20547c656cb49e38a082b1f123677a6efc9ee4b8cc5bc26bb69e91524ed9bf2 ;;
  ubuntu-26) prior="open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb"; digest=63edc089fab6bd202ff036243e1d606206421113d1cd6a4a205ca8343426cc3f ;;
  debian-13) prior="open40vpn_2.7.4-1_debian-13_amd64.deb"; digest=1c43529d6ebb9a71250580b9163516a42796574ef2053c11a18e6b7fd4a6a1aa ;;
  fedora-44) prior="open40vpn-2.7.4-1.fc44.x86_64.rpm"; digest=6e783eca5278f26c2159bd53abf60c1aaa8f3b478c2c02aa457df205cee38071 ;;
  rocky-9) prior="open40vpn-2.7.4-1.el9.x86_64.rpm"; digest=1bdde822bf8728dafd8185365826082dc28caad3d5f420eba55be35be5ef0049 ;;
  rocky-10) prior="open40vpn-2.7.4-1.el10.x86_64.rpm"; digest=2eb098b9185036f3acf0df0d16e5e83e7197a392071c104a679915005c921af9 ;;
  *) exit 1 ;;
esac
if [[ "$prior" == *.deb ]]; then
  plugin_dir=/usr/lib/ipsec/plugins
  libdir=/usr/lib/ipsec
  native_version() { dpkg-query -W -f='${Version}' libstrongswan; }
  installed_version() { dpkg-query -W -f='${Version}' open40vpn; }
  candidate_version="$(dpkg-deb -f "$candidate" Version)"
  prior_version=2.7.4-1
else
  plugin_dir=/usr/lib64/strongswan/plugins
  libdir=/usr/lib64/strongswan
  native_version() { rpm -q --qf '%{VERSION}-%{RELEASE}' strongswan; }
  installed_version() { rpm -q --qf '%{VERSION}' open40vpn; }
  candidate_version="$(rpm -qp --qf '%{VERSION}' "$candidate")"
  prior_version=2.7.4
fi
# This fixture verifies the actual v2.7.4 to v2.7.5 upgrade.
[[ "$candidate_version" == 2.7.5 || "$candidate_version" == 2.7.5-1 ]] || exit 0
old_plugin=libstrongswan-fvl-forticlient-vid.so
new_plugin=libstrongswan-fvl-gateway-vid.so
case "$action" in
  prepare)
    work="$(mktemp -d)"
    trap 'rm -rf "$work"' EXIT
    chmod 755 "$work"
    curl -fsSL --retry 3 --proto '=https' --proto-redir '=https' \
      "https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/$prior" -o "$work/$prior"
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
    # Exercise the migration on the exact installed stable package before
    # upgrading, including its reversible behavior.
    python3 -I /work/scripts/enable-development-channel-2.7.4.py
    runuser -u builder -- /usr/lib/open40vpn/venv/bin/python -I /work/scripts/check-installed-development-channel.py 2.7.4
    python3 -I /work/scripts/enable-development-channel-2.7.4.py --undo
    python3 -I /work/scripts/enable-development-channel-2.7.4.py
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
      'from open40vpn import __version__; from open40vpn.vpn.ipsec.gateway_vid import plugin_is_installed; from open40vpn.vpn.ipsec.detect import discover_ipsec_backend; from PySide6 import QtWebEngineCore; assert __version__ == "2.7.5"; assert plugin_is_installed(); assert discover_ipsec_backend().available'
    runuser -u builder -- /usr/lib/open40vpn/venv/bin/python -I /work/scripts/check-installed-development-channel.py 2.7.5
    echo "Published v2.7.4 to v2.7.5 upgrade passed."
    ;;
  *) exit 1 ;;
esac
