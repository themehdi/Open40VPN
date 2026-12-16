#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Remove the packaged application only. Never stop or modify system VPNs.
set -euo pipefail
export LC_ALL=C
export PATH=/usr/sbin:/usr/bin:/sbin:/bin

die() { printf 'Error: %s\n' "$*" >&2; exit 1; }
usage() {
  cat <<'EOF'
Usage: bash open40vpn-uninstall.sh [--help]

Uninstall the Open40VPN package on Ubuntu, Debian, Fedora 44, Rocky Linux 9/10 or Gentoo.
Run as your ordinary desktop user with sudo access.
Disconnect all Open40VPN tunnels and fully quit the GUI first.
Preserves user profiles, settings, credentials and exported backups.
Removes this user's Open40VPN desktop autostart entry.
Does not remove shared dependencies, alter DNS, or enable/disable VPN services.
Development checkouts and manually installed helpers are not removed.
EOF
}
case $# in
  0) ;;
  1) case "$1" in -h|--help) usage; exit 0;; *) usage >&2; exit 2;; esac ;;
  *) usage >&2; exit 2 ;;
esac
[[ $EUID -ne 0 ]] || die "Run as your ordinary desktop user, not root."
. /etc/os-release
case "${ID:-}-${VERSION_ID:-}" in
  fedora-44|rocky-9|rocky-9.*|rocky-10|rocky-10.*) command -v rpm >/dev/null || die "rpm is required." ;;
  gentoo-*) command -v emerge >/dev/null && command -v portageq >/dev/null || die "Portage is required." ;;
  ubuntu-*|debian-*) command -v dpkg >/dev/null || die "dpkg is required." ;;
  *) die "Unsupported distribution." ;;
esac
command -v sudo >/dev/null || die "sudo is required."
command -v pgrep >/dev/null || die "pgrep is required."
sudo -v
# Match executable/module tokens, never a filename prefix such as
# open40vpn-uninstall.sh. Use ancestor suppression where supported and
# report only PIDs, not potentially sensitive argv.
pattern='^([^[:space:]]*/)?(open40vpn|open40vpn-gui|open40vpn-helper)([[:space:]]|$)|^([^[:space:]]*/)?python([0-9]+(\.[0-9]+)*)?[[:space:]]+(-[A-Za-z]+[[:space:]]+)*(-m[[:space:]]+open40vpn(\.helper\.main|\.app)?([[:space:]]|$)|([^[:space:]]*/)?(open40vpn|open40vpn-gui|open40vpn-helper)([[:space:]]|$)|/usr/libexec/open40vpn/vpn-helper([[:space:]]|$))|^/usr/libexec/open40vpn/(vpn-helper|openfortivpn)([[:space:]]|$)|^([^[:space:]]*/)?pkexec[[:space:]]+/usr/libexec/open40vpn/vpn-helper([[:space:]]|$)'
find_app_pids() {
  # EL9's procps-ng lacks -A. The regex is anchored at argv[0], so the
  # fallback does not match sudo/pgrep/bash wrapper command lines.
  if pgrep --help 2>&1 | grep -q -- '--ignore-ancestors'; then
    sudo pgrep -A -f "$pattern"
  else
    sudo pgrep -f "$pattern"
  fi
}
if pids=$(find_app_pids); then
  die "Open40VPN is running (PID(s): $(tr '\n' ' ' <<<"$pids")). Disconnect and quit it on every desktop before uninstalling."
else
  rc=$?
  ((rc == 1)) || die "Could not check running processes."
fi
# Even when the GUI has crashed, a private daemon or DNS/route journal may
# remain. Recovery must happen while the privileged helper is installed.
for path in /run/charon.fvl.conf /run/charon.fvl.pid \
    /run/charon.fvl.vici /run/charon.fvl.dns /run/charon.fvl.gwroute \
    /run/charon.fvl.license-info /run/openfortivpn.fvl.dns \
    /run/openfortivpn.fvl.lan-dns /etc/swanctl/open40vpn; do
  if sudo test -e "$path" || sudo test -L "$path"; then
    die "Private VPN runtime state remains at $path. Use the application's diagnostics/recovery and disconnect before retrying."
  fi
done
if sudo test -d /usr/lib/open40vpn/dev-src ||
   sudo test -e /usr/libexec/open40vpn/vpn-helper.released; then
  die "Development helper artifacts detected. Review the development helper restoration procedure before removing the package."
fi
if [[ ${ID:-} == fedora || ${ID:-} == rocky ]]; then
  if rpm -q open40vpn >/dev/null 2>&1; then
    # Erase only the application; RPM checks reverse dependencies.
    sudo rpm -e open40vpn
  elif sudo test -e /usr/libexec/open40vpn/vpn-helper; then
    die "A non-package helper remains; manual development cleanup is required."
  else
    echo "Open40VPN package is not installed."
  fi
elif [[ ${ID:-} == gentoo ]]; then
  installed="$(portageq best_version / net-vpn/open40vpn)"
  if [[ -n $installed ]]; then
    [[ "$installed" =~ ^net-vpn/open40vpn-[0-9]+\.[0-9]+\.[0-9]+(-r[0-9]+)?$ ]] || die "Unexpected installed package."
    [[ "$(cat "/var/db/pkg/$installed/repository")" == open40vpn-local ]] || die "Package is owned by another overlay; use its own removal procedure."
    sudo emerge --ask=n --unmerge "=$installed::open40vpn-local"
  elif sudo test -e /usr/libexec/open40vpn/vpn-helper; then
    die "A non-package helper remains; manual development cleanup is required."
  else
    echo "Open40VPN package is not installed."
  fi
else
  status="$(dpkg-query -W -f='${db:Status-Status}' open40vpn 2>/dev/null || true)"
  case "$status" in
    ""|not-installed)
      if sudo test -e /usr/libexec/open40vpn/vpn-helper; then
        die "A non-package helper remains; manual development cleanup is required."
      fi
      echo "Open40VPN package is not installed."
      ;;
    *)
      # dpkg purges only the named package and refuses dependency violations.
      # Do not use autoremove or force options.
      sudo dpkg --purge open40vpn
      ;;
  esac
fi
# Remove only the current user's app-specific autostart file without sudo.
# XDG_CONFIG_HOME must be absolute; reject an invalid path.
config_home="${XDG_CONFIG_HOME:-$HOME/.config}"
[[ "$config_home" == /* && "$config_home" != / ]] || die "Invalid XDG config directory; autostart was not changed."
autostart="$config_home/autostart/open40vpn.desktop"
if [[ -f "$autostart" || -L "$autostart" ]]; then
  rm -f -- "$autostart"
fi
echo "Open40VPN package removed. Profiles, settings, and credentials preserved."
echo "Shared dependencies, system VPN services and resolver configuration were not changed."
echo "If you previously disabled strongswan-starter for Open40VPN, restore it manually only if needed."
