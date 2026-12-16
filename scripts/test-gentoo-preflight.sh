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
runuser -u builder -- bash /work/install.sh --experimental --enable-gentoo-use --yes --revision "$BUILD_REVISION"
bash /work/scripts/test-gentoo-package.sh
