#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Invoked by the distro-aware installer, after its process/recovery checks.
# Portage itself builds the package with its regular userpriv sandbox.
set -euo pipefail
export LC_ALL=C PATH=/usr/sbin:/usr/bin:/sbin:/bin
unset PYTHONPATH PYTHONHOME VIRTUAL_ENV
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }
[[ $# == 3 && "$1" =~ ^[01]$ && "$2" =~ ^[01]$ && "$3" =~ ^[yn]$ ]] || die "Use install.sh --experimental."
enable_use=$1
webengine=$2
ask=$3
[[ $EUID == 0 && ${SUDO_UID:-0} != 0 && $(uname -m) == x86_64 ]] || die "Use install.sh from an ordinary desktop user."
. /etc/os-release
[[ $ID == gentoo ]] && getconf GNU_LIBC_VERSION >/dev/null || die "Gentoo amd64 glibc required."
profile="$(readlink -e /etc/portage/make.profile)"
[[ "$profile" == */systemd || "$profile" == */systemd/* ]] || die "A Gentoo systemd profile is required."
[[ -x /usr/lib/systemd/systemd || -x /lib/systemd/systemd ]] || die "systemd is required."
[[ "$(portageq envvar ROOT)" == / ]] || die "Custom Portage ROOT is not supported."
repo="$(portageq get_repo_path / gentoo)"
[[ -d "$repo/net-vpn/strongswan" ]] || die "Sync the official Gentoo Portage repository first."
cd "$(dirname "$0")/.."
version="$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "Invalid app version."
# Check active IKE sockets and private recovery state again as root.
if command -v ss >/dev/null; then
  ports="$(ss -Hlunp '( sport = :500 or sport = :4500 )')"
  [[ -z $ports ]] || die "UDP 500/4500 are occupied; resolve the conflict manually."
fi
for path in /run/charon.fvl.* /run/openfortivpn.fvl.* /etc/swanctl/open40vpn; do
  [[ ! -e $path && ! -L $path ]] || die "Private VPN state remains: $path"
done
ss_atom='net-vpn/strongswan[eap,openssl,curl,strongswan_plugins_vici,-non-root]'
cpv="$(portageq best_version / net-vpn/strongswan)"
if [[ -n $cpv ]]; then
  # Refuse to rebuild/upgrade the existing native backend or change its USE.
  use="$(cat "/var/db/pkg/$cpv/USE")"
  for flag in eap openssl curl strongswan_plugins_vici; do
    [[ " $use " == *" $flag "* ]] || die "Existing strongSwan lacks USE=$flag; review and rebuild it manually if appropriate."
  done
  [[ " $use " != *" non-root "* ]] || die "Existing strongSwan uses non-root; review before adapting it."
  [[ "$(cat "/var/db/pkg/$cpv/repository")" == gentoo ]] || die "Only official Gentoo strongSwan is supported."
  [[ "$cpv" =~ ^net-vpn/strongswan-6\.0\.[0-9]+(-r[0-9]+)?$ ]] || die "This Gentoo build supports strongSwan 6.0.x."
  command -v ss >/dev/null || die "Cannot check IKE sockets; install iproute2 first."
  ss_atom="=$cpv[eap,openssl,curl,strongswan_plugins_vici,-non-root]"
fi
# Only create a new, dedicated config file with explicit consent. Never
# append to or replace administrator-maintained USE configuration.
if ((enable_use)); then
  use_dir=/etc/portage/package.use
  [[ ! -e "$use_dir" || -d "$use_dir" ]] || die "package.use is a file; configure USE manually."
  mkdir -p "$use_dir"
  use_file="$use_dir/open40vpn-local"
  flags='dev-python/pyside gui network widgets dbus'
  if ((webengine)); then flags+=' webengine webchannel printsupport'; fi
  if portageq has_version / gnome-base/gnome-shell; then flags+=$'\nnet-vpn/open40vpn gnome'; fi
  if ((webengine)); then flags+=$'\nnet-vpn/open40vpn webengine'; fi
  if [[ -z $cpv ]]; then flags+=$'\nnet-vpn/strongswan eap openssl curl strongswan_plugins_vici -non-root'; fi
  if [[ -e $use_file || -L $use_file ]]; then
    # Upgrade leaves the previous explicit settings intact; require manual
    # changes rather than silently rewriting an administrator's file.
    [[ -f $use_file && ! -L $use_file ]] || die "Unexpected USE file."
    if ((webengine)); then
      grep -Eq '^net-vpn/open40vpn .*\bwebengine\b' "$use_file" || die "Enable webengine in $use_file manually before retrying."
    fi
    echo "Retaining existing $use_file."
  else
    (umask 022; set -o noclobber; printf '# Open40VPN installer: explicit USE consent\n%s\n' "$flags" > "$use_file")
    echo "Created $use_file; review it before changing shared dependencies."
  fi
fi
if ((webengine)) && ((!enable_use)); then
  echo "WebEngine requires manually configured USE flags or --enable-gentoo-use."
fi
# Never let this installer autounmask or alter global Portage settings.
# A fresh system may need these prerequisites. Existing compatible VPN
# packages are retained with --noreplace and exact strongSwan constraints.
deps=( emerge --ask="$ask" --verbose --quiet-build=y --getbinpkg --autounmask=n --oneshot --noreplace )
if [[ -n $cpv ]]; then
  deps+=(--exclude net-vpn/strongswan)
else
  deps+=("$ss_atom")
fi
"${deps[@]}" '>=net-vpn/openfortivpn-1.24.1' net-dialup/ppp sys-apps/iproute2 sys-process/procps
installed_ss="$(portageq best_version / net-vpn/strongswan)"
[[ -n $installed_ss && ( -z $cpv || $installed_ss == "$cpv" ) ]] || die "Native strongSwan did not remain at the selected version."
cpv=$installed_ss
ss_version="${cpv#net-vpn/strongswan-}"
[[ "$ss_version" =~ ^6\.0\.[0-9]+(-r[0-9]+)?$ ]] || die "This Gentoo build supports strongSwan 6.0.x."
ss_upstream="${ss_version%-r[0-9]*}"
vdb="/var/db/pkg/$cpv"
[[ "$(cat "$vdb/repository")" == gentoo ]] || die "Only official Gentoo strongSwan is supported."
mapfile -t libdirs < <(awk '$1=="sym" && $2 ~ /\/libcharon\.so\.0$/ {sub(/\/libcharon\.so\.0$/, "", $2); print $2}' "$vdb/CONTENTS" | sort -u)
mapfile -t plugin_dirs < <(awk '$1=="obj" && $2 ~ /\/libstrongswan-vici\.so$/ {sub(/\/libstrongswan-vici\.so$/, "", $2); print $2}' "$vdb/CONTENTS" | sort -u)
[[ ${#libdirs[@]} == 1 && ${#plugin_dirs[@]} == 1 ]] || die "Cannot identify the native strongSwan ABI."
libdir="${libdirs[0]}"
plugindir="${plugin_dirs[0]}"
case "$libdir:$plugindir" in
  /usr/lib64/ipsec:/usr/lib64/ipsec/plugins|/usr/lib/ipsec:/usr/lib/ipsec/plugins|/usr/lib64/strongswan:/usr/lib64/strongswan/plugins) ;;
  *) die "Unsupported native strongSwan library layout." ;;
esac
test -e "$libdir/libcharon.so.0" && test -e "$libdir/libstrongswan.so.0" || die "Native libraries are missing."
of="$(readlink -e -- "$(command -v openfortivpn)")"
case "$of" in /usr/bin/openfortivpn|/usr/sbin/openfortivpn) ;; *) die "Unsupported SSL backend path." ;; esac
of_cpv="$(portageq best_version / net-vpn/openfortivpn)"
test -x "$of"
awk -v path="$of" '$1=="obj" && $2==path {found=1} END {exit !found}' "/var/db/pkg/$of_cpv/CONTENTS" || die "SSL backend is not Portage-owned."
app_cpv="$(portageq best_version / net-vpn/open40vpn)"
if [[ -n $app_cpv ]]; then
  [[ "$(cat "/var/db/pkg/$app_cpv/repository")" == open40vpn-local ]] || die "Existing application belongs to another overlay."
fi
if [[ -e "$plugindir/libstrongswan-fvl-forticlient-vid.so" || -L "$plugindir/libstrongswan-fvl-forticlient-vid.so" ]]; then
  [[ -n $app_cpv ]] && grep -F "obj $plugindir/libstrongswan-fvl-forticlient-vid.so " "/var/db/pkg/$app_cpv/CONTENTS" >/dev/null || die "Foreign Open40VPN plugin."
fi
# Portage verifies official source against the Manifest and applies the
# distro patches. Refuse if the exact installed ebuild has disappeared.
ebuild_path="$repo/net-vpn/strongswan/${cpv#net-vpn/}.ebuild"
[[ -f "$ebuild_path" ]] || die "Exact installed strongSwan ebuild is unavailable; review native upgrade/rebuild manually."
ebuild "$ebuild_path" clean unpack prepare
tmpdir="$(portageq envvar PORTAGE_TMPDIR)"
mapfile -t sources < <(find "$tmpdir/portage/$cpv/work" -type d -path '*/src/libcharon')
[[ ${#sources[@]} == 1 ]] || die "Cannot locate the verified prepared strongSwan source."
# Own a dedicated, non-syncing local overlay; refuse unrelated collisions.
overlay=/var/db/repos/open40vpn-local
config=/etc/portage/repos.conf/open40vpn-local.conf
marker="$overlay/.open40vpn-managed"
[[ ! -e /etc/portage/repos.conf || -d /etc/portage/repos.conf ]] || die "repos.conf is a file; configure the local overlay manually."
if [[ -e $overlay || -L $overlay || -e $config || -L $config ]]; then
  [[ -d $overlay && ! -L $overlay && -f $marker && ! -L $marker && -f $config && ! -L $config ]] || die "Unmanaged overlay collision."
  [[ "$(cat "$marker")" == Open40VPN-local-v1 ]] || die "Unmanaged overlay."
  [[ "$(portageq get_repo_path / open40vpn-local)" == "$overlay" ]] || die "Unexpected overlay location."
else
  mkdir -p "$overlay"/{profiles,metadata,net-vpn/open40vpn} /etc/portage/repos.conf
  printf 'Open40VPN-local-v1\n' > "$marker"
  printf 'open40vpn-local\n' > "$overlay/profiles/repo_name"
  printf 'net-vpn\n' > "$overlay/profiles/categories"
  printf 'masters = gentoo\nauto-sync = no\nthin-manifests = true\n' > "$overlay/metadata/layout.conf"
  printf '[open40vpn-local]\nlocation = %s\nmasters = gentoo\nauto-sync = no\n' "$overlay" > "$config"
fi
staging="$(mktemp -d)"
trap 'rm -rf -- "$staging"' EXIT
target="$staging/open40vpn-$version"
mkdir "$target"
cp -a src pyproject.toml README.md LICENSE CHANGELOG.md packaging native scripts "$target/"
rm -f "$target/native/fvl-forticlient-vid/"*.so "$target/native/fvl-forticlient-vid/"*.o
cp -a "${sources[0]%/src/libcharon}/." "$target/strongswan-source"
# Archive owned by root, with no external symlink-following. Content-based
# filename lets repeated builds coexist and avoids overwriting distfiles.
tar -C "$staging" -czf "$staging/source.tar.gz" "open40vpn-$version"
digest="$(sha256sum "$staging/source.tar.gz" | cut -c1-16)"
distfile="open40vpn-$version-strongswan-$ss_version-$digest.tar.gz"
distdir="$(portageq envvar DISTDIR)"
mkdir -p "$distdir"
install -m 0644 "$staging/source.tar.gz" "$distdir/$distfile"
ebuild="$overlay/net-vpn/open40vpn/open40vpn-$version.ebuild"
sed -e "s|@DISTFILE@|$distfile|g" -e "s|@SS_VERSION@|$ss_version|g" \
    -e "s|@SS_UPSTREAM@|$ss_upstream|g" -e "s|@LIBDIR@|$libdir|g" \
    -e "s|@PLUGINDIR@|$plugindir|g" -e "s|@OPENFORTIVPN@|$of|g" \
    packaging/gentoo/open40vpn.ebuild.in > "$ebuild"
ebuild "$ebuild" manifest
atom="=net-vpn/open40vpn-$version::open40vpn-local"
ports="$(ss -Hlunp '( sport = :500 or sport = :4500 )')"
[[ -z $ports ]] || die "UDP 500/4500 are occupied; resolve the conflict manually."
emerge --pretend --verbose --autounmask=n --exclude net-vpn/strongswan "$atom"
emerge --ask="$ask" --verbose --quiet-build=y --getbinpkg --autounmask=n --exclude net-vpn/strongswan "$atom"
[[ "$(portageq best_version / net-vpn/open40vpn)" == "net-vpn/open40vpn-$version" ]] || die "Open40VPN was not installed."
[[ "$(portageq best_version / net-vpn/strongswan)" == "$cpv" ]] || die "Native strongSwan changed during installation."
if ((webengine)); then
  grep -qw webengine "/var/db/pkg/net-vpn/open40vpn-$version/USE" || die "Embedded WebEngine was not enabled."
fi
test -x /usr/bin/open40vpn && test -x /usr/libexec/open40vpn/vpn-helper
IPSEC_LIBDIR="$libdir" bash scripts/check-fvl-forticlient-vid-symbols.sh "$plugindir/libstrongswan-fvl-forticlient-vid.so"
if portageq has_version / gnome-base/gnome-shell; then
  echo "For GNOME tray support, enable the gnome USE flag if needed, log out/in, and run as your regular user:"
  echo "  gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com"
fi
echo "Native Gentoo package installed."
