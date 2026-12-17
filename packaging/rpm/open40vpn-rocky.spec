# Bundle private wheels without modifying their ELF binaries or advertising them as system libraries.
%global debug_package %{nil}
%global __os_install_post %{nil}
%global __requires_exclude_from ^/usr/lib/open40vpn/venv/.*$
%global __provides_exclude_from ^/usr/lib/open40vpn/venv/.*$
Name: open40vpn
Version: %{app_version}
Release: 1.el%{rocky_major}
Summary: Native Linux desktop GUI client for FortiGate SSL VPN and IPsec
License: GPL-3.0-or-later
URL: https://github.com/themehdi/Open40VPN
Source0: open40vpn-stage.tar.gz
ExclusiveArch: x86_64
Requires: python3.12, strongswan = %{strongswan_evr}
Requires: polkit, ppp, iproute, procps-ng, xdg-utils, gnome-keyring, systemd-resolved
Requires: openssl-libs, glib2, dbus-libs, fontconfig, mesa-libEGL, mesa-libGL, mesa-libgbm
Requires: libxcb, xcb-util-cursor, xcb-util-image, xcb-util-keysyms, xcb-util-renderutil, xcb-util-wm
Requires: libxkbcommon, libxkbcommon-x11, libX11, libX11-xcb, libXext, libXrender
Requires: alsa-lib, atk, at-spi2-atk, at-spi2-core, cups-libs, libdrm, nspr, nss, pango
Requires: pulseaudio-libs, libXcomposite, libXdamage, libXfixes, libXrandr, libXScrnSaver
Requires: libXtst, libxkbfile, libxshmfence, libstdc++, libgcc
Requires: sudo, /usr/bin/dnf
Requires: (ptyxis or gnome-terminal or konsole or xterm)
Requires: (gnome-shell-extension-appindicator if gnome-shell)
%description
Independent desktop VPN client with a private privileged helper, SSL VPN
using bundled openfortivpn and IPsec using the distro strongSwan.
Native Rocky Linux package; Rocky 9 desktop and Rocky 9/10 CI verified.

%prep
%build
%install
mkdir -p %{buildroot}
tar -xzf %{SOURCE0} -C %{buildroot}

%pre
. /etc/os-release
case "$ID:$VERSION_ID" in
    rocky:%{rocky_major}|rocky:%{rocky_major}.*) ;;
    *)
    echo "This package requires Rocky Linux %{rocky_major}." >&2
    exit 1 ;;
esac
# Do not overwrite an unrelated plugin.
plugin=/usr/lib64/strongswan/plugins/libstrongswan-fvl-forticlient-vid.so
if [ -e "$plugin" ] || [ -L "$plugin" ]; then
    [ "$(rpm -qf --qf '%%{NAME}' "$plugin" 2>/dev/null)" = open40vpn ] || exit 1
fi
# Refuse to replace the private helper/plugin if the GUI, helper or
# recovery state is still active. Recheck at the actual RPM transaction.
pattern='^([^[:space:]]*/)?(open40vpn|open40vpn-gui|open40vpn-helper)([[:space:]]|$)|^([^[:space:]]*/)?python([0-9]+(\.[0-9]+)*)?[[:space:]]+(-[A-Za-z]+[[:space:]]+)*(-m[[:space:]]+open40vpn(\.helper\.main|\.app)?([[:space:]]|$)|([^[:space:]]*/)?(open40vpn|open40vpn-gui|open40vpn-helper)([[:space:]]|$)|/usr/libexec/open40vpn/vpn-helper([[:space:]]|$))|^/usr/libexec/open40vpn/(vpn-helper|openfortivpn)([[:space:]]|$)|^([^[:space:]]*/)?pkexec[[:space:]]+/usr/libexec/open40vpn/vpn-helper([[:space:]]|$)'
rc=0
/usr/bin/pgrep -f "$pattern" >/dev/null || rc=$?
if [ "$rc" != 1 ]; then
    echo "Disconnect and quit Open40VPN first (or process check failed)." >&2
    exit 1
fi
for path in /run/charon.fvl.* /run/openfortivpn.fvl.* /etc/swanctl/open40vpn /usr/lib/open40vpn/dev-src /usr/libexec/open40vpn/vpn-helper.released; do
    if [ -e "$path" ] || [ -L "$path" ]; then
        echo "Private VPN or development state remains; recover/disconnect first." >&2
        exit 1
    fi
done

%preun
if [ "$1" = 0 ]; then
    if /usr/bin/pgrep -f '^.*python[0-9.]* +(-m +open40vpn|/usr/libexec/open40vpn/vpn-helper)( |$)' >/dev/null; then
        echo "Disconnect and quit Open40VPN first." >&2
        exit 1
    fi
    for path in /run/charon.fvl.* /run/openfortivpn.fvl.* /etc/swanctl/open40vpn; do
        if [ -e "$path" ] || [ -L "$path" ]; then
            echo "Private VPN state remains; recover/disconnect first." >&2
            exit 1
        fi
    done
fi

%files
%defattr(-,root,root,-)
/usr/bin/open40vpn
/usr/lib/open40vpn/
/usr/libexec/open40vpn/
/usr/lib64/strongswan/plugins/libstrongswan-fvl-forticlient-vid.so
/usr/share/applications/open40vpn.desktop
/usr/share/icons/hicolor/scalable/apps/open40vpn.svg
/usr/share/polkit-1/actions/com.open40vpn.policy
/usr/share/doc/open40vpn/
