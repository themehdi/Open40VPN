#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Run only inside a disposable Fedora 44 container as root.
set -euxo pipefail
: "${BUILD_UID:?}" "${BUILD_GID:?}" "${TAG:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 ]]
bash scripts/fedora-build-deps.sh
dnf -y install sudo procps-ng
getent group "$BUILD_GID" >/dev/null || groupadd -g "$BUILD_GID" builder
useradd -m -u "$BUILD_UID" -g "$BUILD_GID" -s /bin/bash builder
printf 'builder ALL=(root) NOPASSWD: ALL\n' > /etc/sudoers.d/open40vpn-ci
chmod 0440 /etc/sudoers.d/open40vpn-ci
runuser -u builder -- bash -euxo pipefail -c '
  python3 -m venv /home/builder/test-venv
  . /home/builder/test-venv/bin/activate
  python -m pip install -e ".[dev]"
  python scripts/check-version-consistency.py --expected-tag "$TAG"
  ruff check src tests
  ruff format --check src tests
  QT_QPA_PLATFORM=offscreen python -m pytest
  bash scripts/build-rpm.sh
'
rpmfile="$PWD/dist/open40vpn-${TAG#v}-1.fc44.x86_64.rpm"
test -s "$rpmfile"
(cd dist && sha256sum -c "$(basename "$rpmfile").sha256")
rpm -qp --queryformat '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}\n' "$rpmfile" | grep -Fx "open40vpn-${TAG#v}-1.fc44.x86_64"
rpm -qpl "$rpmfile" | grep -Fx /usr/lib64/strongswan/plugins/libstrongswan-fvl-gateway-vid.so
rpm -qp --recommends "$rpmfile" | grep -F "gnome-shell-extension-appindicator if gnome-shell"
# Exercise the actual user-facing installer, including checksum and native ABI checks.
if [[ "$(rpm -qp --qf '%{VERSION}' "$rpmfile")" == 2.7.4 ]]; then
  CI=true bash scripts/test-package-upgrade.sh prepare "$rpmfile"
fi
runuser -u builder -- bash install.sh --rpm "$rpmfile"
runuser -u builder -- /usr/lib/open40vpn/venv/bin/python -c "from open40vpn.vpn.ipsec.detect import discover_ipsec_backend; from open40vpn.vpn.ipsec.gateway_vid import plugin_is_installed; from PySide6 import QtWebEngineCore; assert discover_ipsec_backend().available; assert plugin_is_installed()"
runuser -u builder -- env QT_QPA_PLATFORM=offscreen /usr/lib/open40vpn/venv/bin/python /work/scripts/check-installed-rpm.py
runuser -u builder -- env QT_QPA_PLATFORM=offscreen /usr/lib/open40vpn/venv/bin/python -I /work/scripts/check-installed-single-instance.py
if [[ "$(rpm -qp --qf '%{VERSION}' "$rpmfile")" == 2.7.4 ]]; then
  CI=true bash scripts/test-package-upgrade.sh verify "$rpmfile"
fi
# Validate a real DNF upgrade from a lower-version CI fixture.
bash /work/scripts/test-rpm-updater.sh "$rpmfile"
runuser -u builder -- env QT_QPA_PLATFORM=offscreen /usr/lib/open40vpn/venv/bin/python /work/scripts/check-installed-rpm.py
runuser -u builder -- env QT_QPA_PLATFORM=offscreen /usr/lib/open40vpn/venv/bin/python -I /work/scripts/check-installed-single-instance.py
# Removal must refuse stale tunnel state and preserve data/shared dependencies.
touch /run/charon.fvl.dns
if runuser -u builder -- bash uninstall.sh; then
  echo "Uninstall unexpectedly allowed private VPN state" >&2
  exit 1
fi
rm /run/charon.fvl.dns
runuser -u builder -- bash -c 'mkdir -p "$HOME/.config/open40vpn" "$HOME/.config/autostart"; echo retained > "$HOME/.config/open40vpn/profiles.json"; touch "$HOME/.config/autostart/open40vpn.desktop"'
runuser -u builder -- bash uninstall.sh
test ! -e /usr/bin/open40vpn
test ! -e /home/builder/.config/autostart/open40vpn.desktop
grep -Fx retained /home/builder/.config/open40vpn/profiles.json
rpm -q strongswan
if rpm -q open40vpn; then exit 1; fi
