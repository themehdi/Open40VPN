#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Standalone distro-aware source installer for amd64. Never run the GUI or build as root.
set -euo pipefail
export LC_ALL=C
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
unset VIRTUAL_ENV PYTHONPATH PYTHONHOME
REPO=https://github.com/themehdi/Open40VPN.git
ALLOW_DISABLE=0
CHECK_IKE_ONLY=0
DEB=""
RPM=""
EXPERIMENTAL=0
ENABLE_ROCKY_REPOS=0
ENABLE_GENTOO_USE=0
GENTOO_WEBENGINE=0
GENTOO_YES=0
ENABLE_RESOLVED=0
REVISION=""
die() { printf "Error: %s\n" "$*" >&2; exit 1; }
usage() {
  cat <<'EOF'
Usage: bash open40vpn-install.sh [--source | --deb PATH | --rpm PATH] [--experimental]
       [--disable-idle-strongswan] [--enable-resolved] [--enable-rocky-repos]
       [--enable-gentoo-use] [--gentoo-webengine] [--yes]
       [--check-ike]
Build locally on Ubuntu 24.04, Debian 13, Fedora 44 and Rocky Linux 9/10 x86_64.
Ubuntu 26.04 LTS is supported; Gentoo amd64 glibc/systemd is experimental.
--source                    Build for the detected distribution (default).
--revision SHA              Build an exact Git commit instead of main.
--deb PATH                  Use a trusted matching Ubuntu 24.04 package only.
--rpm PATH                  Use a trusted matching Fedora/Rocky RPM instead of building.
--experimental              Allow experimental Gentoo builds.
--enable-rocky-repos        Explicitly enable CRB and install EPEL for Rocky Linux.
--enable-gentoo-use         Consent to scoped Portage USE settings for required dependencies.
--gentoo-webengine          Also enable optional embedded SAML browser on Gentoo.
--yes                       Accept Gentoo Portage install plans without interactive confirmation.
--enable-resolved           Consent to installing systemd-resolved if missing.
--disable-idle-strongswan   Consent to disable a verified empty, idle system daemon.
--check-ike                 Check/resolve UDP 500/4500 conflicts on Debian/Ubuntu without rebuilding or installing.
These DNS/service flags apply only to Debian-based targets. Fedora/Rocky/Gentoo leave system services unchanged.
Source builds use the user's cache filesystem; set OPEN40VPN_BUILD_DIR to an alternate absolute directory with sufficient space.
EOF
}
# BEGIN IKE SERVICE CHECK
ike_listeners() { sudo ss -Hlunp '( sport = :500 or sport = :4500 )'; }

idle_system_starter() {
  local sockets="$1" line pids pid status vici
  [[ -n $sockets ]] || return 1
  systemctl is-active --quiet strongswan-starter.service || return 1
  # Every observed socket must have an identified owner in this service.
  while IFS= read -r line; do
    pids="$(grep -oE 'pid=[0-9]+' <<<"$line" | cut -d= -f2 || true)"
    [[ -n $pids ]] || return 1
    for pid in $pids; do
      sudo grep -qE '/strongswan-starter\.service(/|$)' "/proc/$pid/cgroup" || return 1
    done
  done <<<"$sockets"
  status="$(sudo env LC_ALL=C ipsec statusall 2>&1)" || return 1
  grep -Eq '^Security Associations \(0 up, 0 connecting\):' <<<"$status" || return 1
  awk '/^Connections:/{seen=1; next} /^Security Associations/{end=1; exit} seen && NF{bad=1} END{exit !(seen && end && !bad)}' <<<"$status" || return 1
  # Also inspect VICI-managed connections/SAs, which may not appear in stroke
  # status. If either query cannot establish an empty daemon, leave it alone.
  vici="$(sudo env LC_ALL=C swanctl --list-conns 2>&1)" || return 1
  [[ -z $vici ]] || return 1
  vici="$(sudo env LC_ALL=C swanctl --list-sas 2>&1)" || return 1
  [[ -z $vici ]] || return 1
}

check_ike_ports() {
  local ports answer
  if ! ports="$(ike_listeners)"; then
    echo "Unable to verify UDP 500/4500 availability. No VPN service was changed." >&2
    return 1
  fi
  if [[ -z $ports ]]; then
    echo "IKE UDP 500/4500 are available."
    return 0
  fi

  printf 'IKE UDP 500/4500 are occupied:\n%s\n' "$ports"
  if idle_system_starter "$ports"; then
    echo "The system strongSwan starter is running with no loaded connections or active/connecting tunnels."
    echo "Open40VPN uses its own private IPsec daemon and cannot share these ports."
    echo "Recommended if you only use Open40VPN: disable the unused system service now and at boot."
    if ((!ALLOW_DISABLE)) && [[ -t 0 ]]; then
      echo "Type y to release the ports. Enter or N keeps the service running and IPsec blocked."
      read -r -p "Disable the idle strongSwan starter service? [y/N] " answer || answer=""
      case "$answer" in y|Y|yes|YES|Yes) ALLOW_DISABLE=1 ;; esac
    fi
    if ((ALLOW_DISABLE)); then
      # Recheck socket ownership AND VPN state after the prompt, immediately
      # before stopping the service. Never assume the original state persists.
      if ports="$(ike_listeners)" && idle_system_starter "$ports"; then
        if sudo systemctl disable --now strongswan-starter.service; then
          echo "Idle strongSwan starter disabled. Open40VPN will use its private daemon."
          echo "To restore it later, disconnect Open40VPN first, then run:"
          echo "  sudo systemctl enable --now strongswan-starter.service"
        else
          echo "Could not disable the idle strongSwan starter; check its status." >&2
        fi
      else
        echo "IKE ownership or VPN state changed; leaving all services running."
      fi
    else
      echo "StrongSwan was left running (no consent to disable it)."
    fi
  else
    echo "Existing VPN configuration, active tunnels, unknown listeners, or unverifiable service state detected."
    echo "No VPN service will be stopped automatically."
  fi

  if ! ports="$(ike_listeners)"; then
    echo "Unable to verify UDP 500/4500 after the service check." >&2
    return 1
  fi
  if [[ -z $ports ]]; then
    echo "IKE UDP 500/4500 are available."
    return 0
  fi
  printf 'IPsec is not ready: UDP 500/4500 are still occupied:\n%s\n' "$ports" >&2
  if ((!CHECK_IKE_ONLY)); then
    echo "Open40VPN and its helper have been installed. No rebuild or reinstall is needed." >&2
  fi
  echo "Resolve the conflict with the service owner, then rerun this installer with --check-ike." >&2
  echo "If it confirms an idle starter, answer y (or explicitly use --check-ike --disable-idle-strongswan)." >&2
  echo "Do not stop a configured or active VPN service. SSL VPN is not blocked by this IKE-port conflict." >&2
  return 2
}
# END IKE SERVICE CHECK

while (($#)); do
  case "$1" in
    --source) DEB=""; RPM=""; shift ;;
    --revision) (($# >= 2)) || die "Missing revision"; REVISION="$2"; shift 2 ;;
    --experimental) EXPERIMENTAL=1; shift ;;
    --enable-gentoo-use) ENABLE_GENTOO_USE=1; shift ;;
    --gentoo-webengine) GENTOO_WEBENGINE=1; shift ;;
    --yes) GENTOO_YES=1; shift ;;
    --enable-rocky-repos) ENABLE_ROCKY_REPOS=1; shift ;;
    --enable-resolved) ENABLE_RESOLVED=1; shift ;;
    --deb) (($# >= 2)) || die "Missing package path"; DEB="$(realpath "$2")"; shift 2 ;;
    --rpm) (($# >= 2)) || die "Missing package path"; RPM="$(realpath "$2")"; shift 2 ;;
    --disable-idle-strongswan) ALLOW_DISABLE=1; shift ;;
    --check-ike) CHECK_IKE_ONLY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "Unknown option: $1" ;;
  esac
done
[[ -z $REVISION || $REVISION =~ ^[0-9a-f]{40}$ ]] || die "Invalid revision."
[[ $EUID -ne 0 ]] || die "Run as your ordinary desktop user, not sudo."
. /etc/os-release
TARGET="${ID:-unknown}-${VERSION_ID:-unknown}"
case "$TARGET" in
  ubuntu-24.04) PYTHON_PACKAGE=python3.12 ;;
  debian-13)
    PYTHON_PACKAGE=python3
    [[ -z $DEB ]] || die "Prebuilt Debian packages are restricted to Ubuntu 24.04."
    ;;
  ubuntu-26.04)
    PYTHON_PACKAGE=python3
    [[ -z $DEB ]] || die "Prebuilt Debian packages are restricted to Ubuntu 24.04."
    ;;
  fedora-44)
    [[ -z $DEB ]] || die "Use --rpm for Fedora 44."
    RPM_RELEASE=1.fc44
    SYSTEM_PYTHON=/usr/bin/python3
    ;;
  rocky-9|rocky-9.*|rocky-10|rocky-10.*)
    [[ -z $DEB ]] || die "Use --rpm for Rocky Linux."
    RPM_RELEASE="1.el${VERSION_ID%%.*}"
    SYSTEM_PYTHON=/usr/bin/python3.12
    ;;

  gentoo-*)
    ((EXPERIMENTAL)) || die "Gentoo is experimental: rerun with --experimental."
    [[ -z $DEB && -z $RPM ]] || die "Gentoo requires a native Portage source build."
    command -v emerge >/dev/null && command -v portageq >/dev/null || die "Portage is required."
    getconf GNU_LIBC_VERSION >/dev/null 2>&1 || die "Gentoo requires glibc."
    ;;
  *) die "Unsupported distribution: $TARGET. Supported targets: Ubuntu 24.04/26.04, Debian 13, Fedora 44, Rocky 9/10, and experimental Gentoo." ;;
esac
echo "Detected target: $TARGET"
if [[ -n ${RPM_RELEASE:-} || $ID == gentoo ]]; then
  [[ $(uname -m) == x86_64 ]] || die "x86_64 is required."
else
  [[ -z $RPM ]] || die "--rpm requires Fedora 44 or Rocky Linux 9/10."
  [[ $(dpkg --print-architecture) == amd64 ]] || die "amd64 is required."
fi
command -v sudo >/dev/null || die "sudo is required."
if [[ -n $DEB && ! -f $DEB ]]; then die "Package not found: $DEB"; fi
if [[ -n $RPM && ! -f $RPM ]]; then die "Package not found: $RPM"; fi
[[ -z $RPM || -z $REVISION ]] || die "--revision applies to source builds."
if pgrep -f "python[^ ]* -m open40vpn|/usr/libexec/open40vpn/vpn-helper" >/dev/null; then
  die "Disconnect and close Open40VPN before installing."
fi
sudo -v
if ((CHECK_IKE_ONLY)); then
  [[ -z ${RPM_RELEASE:-} && $ID != gentoo ]] || die "--check-ike is supported on Debian/Ubuntu only."
  [[ -z $DEB && -z $RPM && -z $REVISION ]] || die "--check-ike does not install or build packages."
  check_ike_ports
  exit 0
fi
# A bundled Qt build expands well beyond its downloaded wheel size. On
# desktops /tmp may be quota-limited or a small tmpfs. Prefer persistent
# user-owned storage, and keep pip's temporary files on that same filesystem.
WORK_BASE="${OPEN40VPN_BUILD_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/open40vpn-builds}"
[[ "$WORK_BASE" == /* ]] || die "OPEN40VPN_BUILD_DIR must be an absolute path."
mkdir -p -m 0700 -- "$WORK_BASE" || die "Cannot create build directory: $WORK_BASE"
WORK="$(mktemp -d "$WORK_BASE/open40vpn-install.XXXXXXXX")" || die "Cannot allocate build workspace in $WORK_BASE. Check disk quota and free space."
chmod 0755 "$WORK"
INSTALL_COMPLETE=0
cleanup() {
  rc=$?
  if ((rc == 0 || (rc == 2 && INSTALL_COMPLETE))); then rm -rf -- "$WORK"; else
    printf "Installation stopped. Build files retained at %s\n" "$WORK" >&2
  fi
}
trap cleanup EXIT
mkdir -m 0700 -- "$WORK/tmp"
export TMPDIR="$WORK/tmp"
printf "Build workspace: %s\n" "$WORK"
df -h -- "$WORK" || true
checkout_source() {
  if [[ -n $REVISION ]]; then
    git init -q "$WORK/source"
    git -C "$WORK/source" fetch --depth 1 "$REPO" "$REVISION"
    git -C "$WORK/source" checkout --detach FETCH_HEAD
    [[ "$(git -C "$WORK/source" rev-parse HEAD)" == "$REVISION" ]] || die "Revision mismatch."
  else
    git clone --depth 1 --branch main "$REPO" "$WORK/source"
  fi
  cd "$WORK/source"
  echo "Source revision: $(git rev-parse HEAD)"
}

if [[ -n ${RPM_RELEASE:-} || $ID == gentoo ]]; then
  # RPM and Gentoo installers never change system resolver configuration or stop VPN daemons.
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
    die "Open40VPN is running (PID(s): $(tr '\n' ' ' <<<"$pids")). Disconnect and quit it on every desktop before installing."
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
    die "Development helper artifacts detected. Review the development helper restoration procedure before installing the package."
  fi
  if [[ "$ID" == gentoo ]]; then
    ask=y
    ((GENTOO_YES == 0)) || ask=n
    # Git may not be present on a minimal desktop stage3.
    if ! command -v git >/dev/null; then
      sudo emerge --oneshot --ask="$ask" --autounmask=n dev-vcs/git
    fi
    checkout_source
    sudo bash scripts/install-gentoo.sh "$ENABLE_GENTOO_USE" "$GENTOO_WEBENGINE" "$ask"
    /usr/libexec/open40vpn/vpn-helper --version
    if ! systemctl is-active --quiet systemd-resolved; then
      echo "Note: systemd-resolved is not active. Review your resolver before connecting." >&2
    fi
    echo "Launch open40vpn as your regular desktop user. Profiles and credentials are preserved."
    exit 0
  fi
  plugin=/usr/lib64/strongswan/plugins/libstrongswan-fvl-gateway-vid.so
  if [[ -e $plugin || -L $plugin ]]; then
    [[ "$(rpm -qf --qf '%{NAME}' "$plugin" 2>/dev/null)" == open40vpn ]] ||
      die "A different installation owns the native VPN plugin."
  fi
  if command -v ss >/dev/null; then
    ports="$(sudo ss -Hlunp '( sport = :500 or sport = :4500 )')"
    [[ -z $ports ]] || die "UDP 500/4500 are occupied. Review existing VPN services before installing."
  elif rpm -q strongswan >/dev/null 2>&1; then
    die "Cannot check existing IKE sockets; install iproute first."
  fi
  rocky_repos() {
    local repos
    repos="$(dnf -q repolist --enabled)"
    if ! grep -Eq '^crb[[:space:]]' <<<"$repos" ||
       ! grep -Eq '^epel[[:space:]]' <<<"$repos"; then
      ((ENABLE_ROCKY_REPOS)) ||
        die "Rocky requires CRB and EPEL. Review and rerun with --enable-rocky-repos."
      sudo dnf -y install dnf-plugins-core
      sudo dnf config-manager --set-enabled crb
      sudo dnf -y install epel-release
    fi
  }
  if [[ -z $RPM ]]; then
    echo "[1/3] Installing $TARGET build prerequisites"
    if [[ $ID == rocky ]]; then rocky_repos; fi
    sudo dnf -y install ca-certificates git
    checkout_source
    if [[ "$ID" == rocky ]]; then
      bash scripts/rocky-build-deps.sh
    else
      bash scripts/fedora-build-deps.sh
    fi
    echo "[2/3] Building $TARGET RPM against native strongSwan"
    bash scripts/build-rpm.sh
    version="$("$SYSTEM_PYTHON" scripts/check-version-consistency.py | awk '$1=="application"{print $2}')"
    RPM="$PWD/dist/open40vpn-$version-$RPM_RELEASE.x86_64.rpm"
  else
    echo "Using trusted local RPM: $RPM"
    version="$(rpm -qp --qf '%{VERSION}' "$RPM")"
  fi
  [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "Invalid package version."
  expected="open40vpn-$version-$RPM_RELEASE.x86_64.rpm"
  [[ "$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}.rpm' "$RPM")" == "$expected" ]] ||
    die "Not an Open40VPN RPM matching $TARGET and x86_64."
  if [[ -f "$RPM.sha256" ]]; then
    digest="$(sha256sum "$RPM" | cut -d ' ' -f1)"
    [[ "$digest" == "$(awk 'NR==1{print $1}' "$RPM.sha256")" ]] || die "RPM checksum mismatch."
  fi
  # Do not change the installed native ABI to fit a prebuilt package.
  if rpm -q strongswan >/dev/null 2>&1; then
    ss_evr="$(rpm -q --qf '%{EPOCHNUM}:%{VERSION}-%{RELEASE}' strongswan)"
    rpm -qpR "$RPM" | grep -Fx -e "strongswan = $ss_evr" -e "strongswan = ${ss_evr#0:}" >/dev/null ||
      die "RPM needs a different strongSwan version. Build locally with --source."
  fi
  if [[ $ID == rocky ]]; then rocky_repos; fi
  echo "[3/3] Installing $TARGET RPM and runtime dependencies"
  sudo dnf -y install "$RPM"
  rpm -q open40vpn
  /usr/libexec/open40vpn/vpn-helper --version
  if ! systemctl is-active --quiet systemd-resolved; then
    echo "Note: systemd-resolved is not active. Review your resolver before connecting." >&2
  fi
  if [[ "$ID" == rocky ]] && rpm -q gnome-shell >/dev/null 2>&1; then
    echo "GNOME system tray: log out and back in after first installing the extension."
    echo "As your regular desktop user (without sudo), run:"
    echo "  gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com"
    echo "Restart Open40VPN, then select Settings > Close button behavior > Minimize to system tray."
  fi
  echo "Launch open40vpn as your regular desktop user."
  echo "Existing profiles and credentials are preserved."
  exit 0
fi

apt=(sudo apt-get -o DPkg::Lock::Timeout=300 -o Acquire::Retries=3 -o Acquire::http::No-Cache=true -o Acquire::https::No-Cache=true)
# Do not let APT replace an existing system VPN daemon implicitly.
if [[ "$(dpkg-query -W -f='${db:Status-Status}' charon-systemd 2>/dev/null || true)" == installed ]]; then
  die "charon-systemd is installed. Standalone strongswan-charon is required. Review and explicitly migrate the existing daemon before retrying; no packages were changed."
fi
# Do not overwrite a native plugin owned by a different Debian package.
plugin=/usr/lib/ipsec/plugins/libstrongswan-fvl-gateway-vid.so
if [[ -e $plugin ]]; then
  owner="$(dpkg-query -S "$plugin" 2>/dev/null || true)"
  [[ $owner == "open40vpn: $plugin" || $owner == "open40vpn:amd64: $plugin" ]] ||
    die "A different installation owns the native VPN plugin. Remove or migrate it before retrying."
fi
echo "[1/5] Refreshing APT and installing prerequisites"
"${apt[@]}" -o APT::Update::Error-Mode=any update
"${apt[@]}" --no-remove install -y ca-certificates git python3 iproute2 apparmor xdg-utils gnome-keyring
checkout_source
echo "[2/5] Preparing Debian package"
if [[ -z $DEB ]]; then
  "${apt[@]}" --no-remove install -y build-essential binutils dpkg-dev pkg-config autoconf automake \
    libssl-dev "$PYTHON_PACKAGE" "$PYTHON_PACKAGE-venv" gzip xz-utils \
    strongswan-charon strongswan strongswan-swanctl libcharon-extra-plugins libcharon-extauth-plugins \
    libasound2t64 libatk1.0-0t64 libatk-bridge2.0-0t64 libatspi2.0-0t64 libcups2t64 libdrm2 libgbm1 \
    libnspr4 libnss3 libpango-1.0-0 libpulse0 libx11-xcb1 libxcomposite1 libxdamage1 \
    libxfixes3 libxkbfile1 libxrandr2 libxshmfence1 libxss1 libxtst6
  dns_ready() {
    timeout 8 resolvectl status >/dev/null 2>&1 &&
      timeout 12 getent ahosts pypi.org >/dev/null &&
      timeout 12 getent ahosts github.com >/dev/null
  }
  wait_dns() {
    local attempt
    for attempt in 1 2 3; do
      if dns_ready; then return 0; fi
      sleep 2
    done
    return 1
  }
  if ! systemctl is-active --quiet systemd-resolved; then
    if ((!ENABLE_RESOLVED)) && [[ -t 0 ]]; then
      echo "VPN DNS requires systemd-resolved. Installing it may change the host resolver."
      read -r -p "Install and start systemd-resolved? [y/N] " answer || answer=""
      case "$answer" in y|Y|yes|YES|Yes) ENABLE_RESOLVED=1 ;; esac
    fi
    ((ENABLE_RESOLVED)) || die "systemd-resolved is not active. Review DNS configuration or rerun with --enable-resolved."
    timeout 12 getent ahosts github.com >/dev/null || die "Existing DNS is not working."
    mkdir -m 0700 "$WORK/dns-before"
    sudo cp -a -- /etc/resolv.conf "$WORK/dns-before/resolv.conf"
    sudo cp -L -- /etc/resolv.conf "$WORK/dns-before/resolv.conf.contents"
    was_enabled="$(systemctl is-enabled systemd-resolved 2>/dev/null || true)"
    restore_dns() {
      sudo systemctl stop systemd-resolved || true
      if [[ $was_enabled != enabled && $was_enabled != enabled-runtime ]]; then
        sudo systemctl disable systemd-resolved || true
      fi
      sudo cp -a --remove-destination -- "$WORK/dns-before/resolv.conf" /etc/resolv.conf
      if command -v nmcli >/dev/null && systemctl is-active --quiet NetworkManager; then
        sudo nmcli general reload dns-full || true
      fi
      if ! timeout 12 getent ahosts github.com >/dev/null; then
        echo "Previous DNS path restored but lookup failed. Original resolver contents retained in $WORK/dns-before." >&2
      fi
    }
    if ! "${apt[@]}" --no-remove install -y systemd-resolved ||
       ! sudo systemctl enable --now systemd-resolved ||
       ! sudo systemctl restart systemd-resolved; then
      restore_dns
      die "Could not install/start systemd-resolved; check DNS and the resolver journal."
    fi
    if command -v nmcli >/dev/null && systemctl is-active --quiet NetworkManager; then
      sudo nmcli general reload dns-full || true
      if ! dns_ready; then
        dev="$(ip -4 route show default | awk 'NR==1 {for(i=1;i<NF;i++) if($i=="dev"){print $(i+1);exit}}')"
        if [[ -n $dev ]]; then sudo nmcli device reapply "$dev" || true; fi
      fi
    fi
    if ! wait_dns; then
      restore_dns
      die "DNS handoff failed; check resolvectl and journalctl -u systemd-resolved."
    fi
  else
    wait_dns || die "systemd-resolved or DNS is not responsive; inspect the resolver before retrying."
  fi
  echo "systemd-resolved and build DNS verified."
  [[ -x /usr/lib/ipsec/charon ]] || die "Standalone charon is missing."
  bash scripts/build-deb.sh
  versions="$(python3 scripts/check-version-consistency.py)"
  version="$(awk '$1=="debian"{print $2}' <<<"$versions")"
  DEB="$PWD/dist/open40vpn_${version}_amd64.deb"
fi
python3 scripts/check-version-consistency.py --deb "$DEB"
[[ "$(dpkg-deb -f "$DEB" X-Open40VPN-Target)" == "$TARGET" ]] || die "Package target does not match $TARGET."
bash scripts/inspect-deb.sh "$DEB" > "$WORK/package-inspection.log"
echo "[3/5] Installing application, helper and desktop launcher"
"${apt[@]}" --no-remove install --reinstall -y "$DEB"
[[ -x /usr/lib/ipsec/charon ]] || die "Standalone charon is missing."
if [[ -f /etc/apparmor.d/usr.sbin.swanctl ]]; then
  sudo apparmor_parser -r /etc/apparmor.d/usr.sbin.swanctl
fi
/usr/libexec/open40vpn/vpn-helper --version
INSTALL_COMPLETE=1
echo "[4/5] Checking IKE port availability"
check_ike_ports
echo "[5/5] Installation complete"
echo "Launch from the application menu or run: open40vpn"
echo "Run the GUI as your regular desktop user, not with sudo. Remote sessions may request administrator authorization."
echo "Existing user VPN profiles and credentials are not removed."
