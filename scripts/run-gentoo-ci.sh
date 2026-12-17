#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Bootstrap the official Gentoo CI rootfs and repository without Docker Hub.
# Signing fingerprints from Gentoo's maintained stage3.Dockerfile and
# portage.Dockerfile at https://github.com/gentoo/gentoo-docker-images.
set -euo pipefail
readonly STAGE_KEY=13EBBDBEDE7A12775DFDB1BABB572E0E2D182910
readonly SNAPSHOT_KEY=DCD05B71EAB94199527F44ACDB6B8C1F96D8BF6D
readonly STAGE_BASE=https://distfiles.gentoo.org/releases/amd64/autobuilds
readonly SNAPSHOT_BASE=https://distfiles.gentoo.org/snapshots
work="$(mktemp -d)"
image="open40vpn-gentoo-ci:local"
cleanup() {
  docker image rm "$image" >/dev/null 2>&1 || true
  rm -rf -- "$work"
}
trap cleanup EXIT
mkdir -m 0700 "$work/gnupg"
export GNUPGHOME="$work/gnupg"
fetch() {
  curl --fail --location --silent --show-error --retry 4 --connect-timeout 30 \
    --proto '=https' --proto-redir '=https' "$1" -o "$2"
}
keyring() {
  local fingerprint="$1" email="$2" dest="$3"
  gpg --batch --keyserver hkps://keys.gentoo.org --recv-keys "$fingerprint" ||
    gpg --batch --auto-key-locate=clear,nodefault,wkd --locate-key "$email"
  local actual
  actual="$(gpg --batch --with-colons --fingerprint "$fingerprint" | awk -F: '$1=="fpr" && !seen++ {print $10}')"
  [[ "$actual" == "$fingerprint" ]]
  gpg --batch --export "$fingerprint" > "$dest"
  test -s "$dest"
}
keyring "$STAGE_KEY" releng@gentoo.org "$work/stage.gpg"
keyring "$SNAPSHOT_KEY" infrastructure@gentoo.org "$work/snapshot.gpg"
fetch "$STAGE_BASE/latest-stage3-amd64-desktop-systemd.txt" "$work/latest.asc"
gpgv --keyring "$work/stage.gpg" --output "$work/latest.txt" "$work/latest.asc"
mapfile -t stages < <(awk '{print $1}' "$work/latest.txt" | grep -E '^[0-9]{8}T[0-9]{6}Z/stage3-amd64-desktop-systemd-[0-9]{8}T[0-9]{6}Z\.tar\.xz$')
[[ "${#stages[@]}" == 1 ]]
stage="${stages[0]}"
fetch "$STAGE_BASE/$stage" "$work/stage.tar.xz"
fetch "$STAGE_BASE/$stage.asc" "$work/stage.tar.xz.asc"
gpgv --keyring "$work/stage.gpg" "$work/stage.tar.xz.asc" "$work/stage.tar.xz"
# The mutable gentoo-latest aliases may rotate independently or be cached
# by different mirrors. Fetch a matching, date-stamped archive and signature.
# Try only recent snapshots; never extract a snapshot that fails verification.
fetch_verified_snapshot() {
  local days snapshot
  for days in 1 2 3; do
    snapshot="gentoo-$(date -u -d "$days days ago" +%Y%m%d).tar.xz"
    echo "Checking Gentoo repository snapshot: $snapshot"
    rm -f "$work/snapshot.tar.xz" "$work/snapshot.tar.xz.gpgsig"
    if fetch "$SNAPSHOT_BASE/$snapshot" "$work/snapshot.tar.xz" &&
      fetch "$SNAPSHOT_BASE/$snapshot.gpgsig" "$work/snapshot.tar.xz.gpgsig" &&
      gpgv --keyring "$work/snapshot.gpg" "$work/snapshot.tar.xz.gpgsig" "$work/snapshot.tar.xz"; then
      echo "Authenticated Gentoo repository snapshot: $snapshot"
      return 0
    fi
    echo "Snapshot unavailable or signature invalid; trying the next recent date." >&2
  done
  echo "No recent Gentoo repository snapshot passed signature verification." >&2
  return 1
}
fetch_verified_snapshot
# Extract only authenticated files. The official repository is mounted read-only.
mkdir "$work/repo"
tar -xJf "$work/snapshot.tar.xz" -C "$work/repo" --strip-components=1 --no-same-owner
test -f "$work/repo/profiles/repo_name"
test "$(cat "$work/repo/profiles/repo_name")" == gentoo
test -d "$work/repo/net-vpn/strongswan"
docker import --platform linux/amd64 "$work/stage.tar.xz" "$image"
rm "$work/stage.tar.xz" "$work/snapshot.tar.xz"
echo "Verified Gentoo release and Portage snapshot; running native build."
docker run --rm --platform linux/amd64 \
  -v "$work/repo:/var/db/repos/gentoo:ro" -v "$PWD:/work" -w /work \
  -e BUILD_UID="$(id -u)" -e BUILD_GID="$(id -g)" -e BUILD_REVISION="$(git rev-parse HEAD)" \
  "$image" bash scripts/test-gentoo-preflight.sh
