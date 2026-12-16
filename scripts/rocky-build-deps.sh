#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
. /etc/os-release
[[ $ID == rocky && ( ${VERSION_ID%%.*} == 9 || ${VERSION_ID%%.*} == 10 ) && $(uname -m) == x86_64 ]]
# EPEL and CRB must be explicitly enabled using rocky-enable-repos.sh.
prefix=()
if [[ $EUID != 0 ]]; then prefix=(sudo); fi
repos="$(dnf -q repolist --enabled)"
grep -Eq '^crb[[:space:]]' <<<"$repos"
grep -Eq '^epel[[:space:]]' <<<"$repos"
"${prefix[@]}" dnf -y install \
  ca-certificates git python3.12 python3.12-pip gcc make autoconf automake \
  binutils rpm-build rpmdevtools pkgconf-pkg-config openssl-devel tar gzip patch \
  strongswan polkit ppp iproute procps-ng xdg-utils gnome-keyring systemd-resolved \
  openssl-libs glib2 dbus-libs fontconfig mesa-libEGL mesa-libGL mesa-libgbm \
  libxcb xcb-util-cursor xcb-util-image xcb-util-keysyms xcb-util-renderutil xcb-util-wm \
  libxkbcommon libxkbcommon-x11 libX11 libX11-xcb libXext libXrender \
  alsa-lib atk at-spi2-atk at-spi2-core cups-libs libdrm nspr nss pango \
  pulseaudio-libs libXcomposite libXdamage libXfixes libXrandr libXScrnSaver \
  libXtst libxkbfile libxshmfence libstdc++ libgcc
