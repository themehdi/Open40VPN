#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Explicit opt-in: enable the repositories required by the Rocky RPM.
set -euo pipefail
. /etc/os-release
[[ $ID == rocky && ( ${VERSION_ID%%.*} == 9 || ${VERSION_ID%%.*} == 10 ) && $(uname -m) == x86_64 ]]
prefix=()
if [[ $EUID != 0 ]]; then prefix=(sudo); fi
"${prefix[@]}" dnf -y install dnf-plugins-core
"${prefix[@]}" dnf config-manager --set-enabled crb
"${prefix[@]}" dnf -y install epel-release
