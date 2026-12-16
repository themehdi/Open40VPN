#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Run only inside a disposable Rocky Linux 9/10 container.
set -euxo pipefail
: "${BUILD_UID:?}" "${BUILD_GID:?}" "${MAJOR:?}"
[[ "$EUID" == 0 && "$BUILD_UID" != 0 ]]
. /etc/os-release
[[ "$ID" == rocky && "${VERSION_ID%%.*}" == "$MAJOR" ]]
bash scripts/rocky-enable-repos.sh
bash scripts/rocky-build-deps.sh
dnf -y install sudo
# Weak dependencies may not be available from EPEL on every Rocky release.
dnf -q repoquery --available gnome-shell-extension-appindicator || true
getent group "$BUILD_GID" >/dev/null || groupadd -g "$BUILD_GID" builder
useradd -m -u "$BUILD_UID" -g "$BUILD_GID" -s /bin/bash builder
printf 'builder ALL=(root) NOPASSWD: ALL\n' > /etc/sudoers.d/open40vpn-ci
chmod 0440 /etc/sudoers.d/open40vpn-ci
runuser -u builder -- bash -euxo pipefail -c '
  /usr/bin/python3.12 -m venv /home/builder/test-venv
  . /home/builder/test-venv/bin/activate
  python -m pip install -e ".[dev]"
  python scripts/check-version-consistency.py
  ruff check src tests
  ruff format --check src tests
  QT_QPA_PLATFORM=offscreen python -m pytest
  bash scripts/build-rpm.sh
'
version="$(/usr/bin/python3.12 -c 'import tomllib; print(tomllib.load(open("pyproject.toml", "rb"))["project"]["version"])')"
name="open40vpn-$version-0.1.rpmtest.el$MAJOR.x86_64.rpm"
rpmfile="$PWD/dist/$name"
test -s "$rpmfile"
(cd dist && sha256sum -c "$name.sha256")
rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}.rpm\n' "$rpmfile" | grep -Fx "$name"
rpm -qpl "$rpmfile" | grep -Fx /usr/lib64/strongswan/plugins/libstrongswan-fvl-forticlient-vid.so
rpm -qp --recommends "$rpmfile" | grep -F 'gnome-shell-extension-appindicator if gnome-shell'
runuser -u builder -- bash install.sh --experimental --rpm "$rpmfile"
rpm -q open40vpn
runuser -u builder -- /usr/lib/open40vpn/venv/bin/python -c "from PySide6 import QtWidgets, QtWebEngineWidgets; from open40vpn.vpn.ipsec.detect import discover_ipsec_backend; from open40vpn.vpn.ipsec.forticlient_vid import plugin_is_installed; assert discover_ipsec_backend().available; assert plugin_is_installed()"
runuser -u builder -- env QT_QPA_PLATFORM=offscreen /usr/lib/open40vpn/venv/bin/python /work/scripts/check-installed-rpm.py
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
