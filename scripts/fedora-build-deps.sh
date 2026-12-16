#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Native Fedora build/runtime dependencies. Never allow package erasures.
set -euo pipefail
. /etc/os-release
[[ "${ID:-}-${VERSION_ID:-}" == fedora-44 && "$(uname -m)" == x86_64 ]] || {
  echo "Fedora 44 x86_64 is required." >&2
  exit 1
}
dnf=(dnf)
if ((EUID != 0)); then dnf=(sudo dnf); fi
"${dnf[@]}" -y install rpm-build rpmdevtools redhat-rpm-config dnf5-plugins patch git \
  ca-certificates curl gcc make binutils autoconf automake pkgconf-pkg-config openssl-devel \
  python3 python3-pip python-pip-wheel strongswan polkit ppp iproute xdg-utils \
  systemd-resolved glib2 libgcc libstdc++ dbus-libs fontconfig libxkbcommon libxkbcommon-x11 \
  libxcb xcb-util-cursor xcb-util-image xcb-util-keysyms xcb-util-renderutil xcb-util-wm \
  libX11 libX11-xcb libXext libXrender libXcomposite libXdamage libXfixes libXrandr libXScrnSaver libXtst libxshmfence libxkbfile \
  libglvnd-egl libglvnd-glx mesa-libgbm libdrm alsa-lib at-spi2-core cups-libs nspr nss pango pulseaudio-libs gnome-keyring
