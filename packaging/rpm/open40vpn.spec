# SPDX-License-Identifier: GPL-3.0-or-later
%global debug_package %{nil}
# The private venv contains already-built upstream wheels; don't rewrite their
# shebangs, bytecode, or ELF binaries using distro brp scripts.
%global __os_install_post %{nil}
Name: open40vpn
Version: %{app_version}
Release: 0.2.rpmtest%{?dist}
Summary: Experimental Fedora desktop VPN client (branch build)
License: GPL-3.0-or-later
URL: https://github.com/themehdi/Open40VPN
ExclusiveArch: x86_64
# Wheel-private libraries should not become globally exported RPM provides.
# Runtime dependencies are explicitly declared, including exact native ABI.
AutoReqProv: no
Requires: python(abi) = %{python_minor}
Requires: strongswan = %{ss_evr}
Requires: polkit, ppp, iproute, xdg-utils, openssl-libs, systemd-resolved, glib2
Requires: libgcc, libstdc++, glibc, dbus-libs, fontconfig, libxkbcommon, libxkbcommon-x11
Requires: libxcb, xcb-util-cursor, xcb-util-image, xcb-util-keysyms, xcb-util-renderutil, xcb-util-wm
Requires: libX11, libX11-xcb, libXext, libXrender, libXcomposite, libXdamage, libXfixes, libXrandr, libXScrnSaver, libXtst, libxshmfence, libxkbfile
Requires: libglvnd-egl, libglvnd-glx, mesa-libgbm, libdrm, alsa-lib, at-spi2-core, cups-libs, nspr, nss, pango, pulseaudio-libs
Requires: gnome-keyring
# GNOME does not expose a system tray by default. Install tray support on GNOME only.
Recommends: (gnome-shell-extension-appindicator if gnome-shell)

%description
Development-only Fedora 44 RPM of Open40VPN. Not an official Fortinet client.
The package contains a private Python environment and openfortivpn binary.
Uses Fedora's strongSwan with the application-owned compatibility plugin.

%prep
%build
%install
mkdir -p %{buildroot}
cp -a %{payload_dir}/. %{buildroot}/

%pre
. /etc/os-release
if [ "$ID-$VERSION_ID" != "fedora-44" ]; then
    echo "This RPM was built specifically for Fedora 44." >&2
    exit 1
fi

%files
/usr/bin/open40vpn
/usr/lib/open40vpn
/usr/libexec/open40vpn
/usr/lib64/strongswan/plugins/libstrongswan-fvl-forticlient-vid.so
/usr/share/applications/open40vpn.desktop
/usr/share/icons/hicolor/scalable/apps/open40vpn.svg
/usr/share/polkit-1/actions/com.open40vpn.policy
%dir /usr/share/doc/open40vpn
/usr/share/doc/open40vpn/*
