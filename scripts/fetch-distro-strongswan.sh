#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Obtain exactly the installed distro source from authenticated APT indexes.
# Does not modify the system's APT sources and runs without sudo.
set -euo pipefail
export LC_ALL=C
die() { echo "error: $*" >&2; exit 1; }
[[ $EUID -ne 0 ]] || die "Fetch source as the regular build user"
version="${1:-}"
[[ "$version" =~ ^[0-9][0-9.+:~a-zA-Z-]*$ ]] || die "Invalid source version"
. /etc/os-release
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$root/downloads"
work="$(mktemp -d "$root/downloads/distro-source.XXXXXXXX")"
mkdir -p "$work/lists/partial" "$work/cache/archives/partial" "$work/empty"
case "${ID:-}-${VERSION_ID:-}" in
  ubuntu-26.04)
    key=/usr/share/keyrings/ubuntu-archive-keyring.gpg
    printf 'deb-src [signed-by=%s] https://archive.ubuntu.com/ubuntu resolute main universe\ndeb-src [signed-by=%s] https://archive.ubuntu.com/ubuntu resolute-updates main universe\ndeb-src [signed-by=%s] https://security.ubuntu.com/ubuntu resolute-security main universe\n' "$key" "$key" "$key" > "$work/sources.list"
    ;;
  debian-13)
    key=/usr/share/keyrings/debian-archive-keyring.gpg
    printf 'deb-src [signed-by=%s] https://deb.debian.org/debian trixie main\ndeb-src [signed-by=%s] https://deb.debian.org/debian trixie-updates main\ndeb-src [signed-by=%s] https://security.debian.org/debian-security trixie-security main\n' "$key" "$key" "$key" > "$work/sources.list"
    ;;
  *) die "No experimental distro source configured" ;;
esac
[[ -r "$key" ]] || die "Distribution archive keyring is missing: $key"
cat > "$work/apt.conf" <<'EOF'
#clear APT::Update::Pre-Invoke;
#clear APT::Update::Post-Invoke;
#clear APT::Update::Post-Invoke-Success;
EOF
apt=(apt-get -c "$work/apt.conf"
  -o "Dir::Etc::sourcelist=$work/sources.list"
  -o "Dir::Etc::sourceparts=$work/empty"
  -o "Dir::State::lists=$work/lists"
  -o "Dir::Cache=$work/cache"
  -o "Dir::Cache::pkgcache=$work/cache/pkgcache.bin"
  -o "Dir::Cache::srcpkgcache=$work/cache/srcpkgcache.bin"
  -o Acquire::Retries=3 -o APT::Get::AllowUnauthenticated=false
  -o Acquire::AllowInsecureRepositories=false -o Acquire::AllowDowngradeToInsecureRepositories=false
  -o APT::Update::Error-Mode=any)
"${apt[@]}" update >&2
cd "$work"
"${apt[@]}" source --only-source "strongswan=$version" >&2
shopt -s nullglob
dirs=(strongswan-*/)
(( ${#dirs[@]} == 1 )) || die "Expected exactly one extracted strongSwan source directory"
[[ -d "${dirs[0]}src/libcharon" ]] || die "Source headers missing"
printf '%s/%s\n' "$work" "${dirs[0]%/}"
