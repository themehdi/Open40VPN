# Experimental Gentoo Linux native Portage package

Initial target: Gentoo amd64 with a glibc desktop systemd profile. OpenRC
and musl are not supported yet. The native package build, component
detection and unmerge passed CI; live desktop connection testing is pending.

## Install or upgrade

From a regular desktop user with sudo access, a working resolver and a
current official Gentoo Portage repository:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && bash open40vpn-install.sh --experimental --enable-gentoo-use
```

Review downloaded code and Portage's proposed dependency changes before
confirming. The installer checks for active IKE listeners and private
VPN recovery state, then creates a dedicated non-syncing overlay
(`/var/db/repos/open40vpn-local`) and package-specific USE file
(`/etc/portage/package.use/open40vpn-local`). It does not modify the official
repository, global USE flags, system services, or DNS. The explicit
`--enable-gentoo-use` flag permits creating that USE file; omit it if you
prefer configuring the needed flags yourself. If `package.use` or
`repos.conf` is a single file rather than a directory, configure the relevant
entries manually. Portage may build Qt/PySide from source and take time.

The package requires official strongSwan 6.0.x with
`eap openssl curl strongswan_plugins_vici -non-root`. An existing strongSwan
installation with incompatible flags, or whose exact ebuild is no longer
available, is rejected; review your system VPN before changing it. The
installer uses Portage's Manifest verification and distro patches to build
the plugin against the **exact installed strongSwan CPV**. The resulting
ebuild has an exact strongSwan dependency to avoid ABI mismatch.
For a native strongSwan version change, disconnect, uninstall Open40VPN,
review and upgrade strongSwan manually, then install Open40VPN again. Do
not force dependency changes or bypass the ABI check.

Portage owns Python, PySide, cryptography, keyring, and openfortivpn.
The helper uses the selected native Python in isolated mode. The external
browser is the default; experimental embedded SAML requires the
`--gentoo-webengine` option on first installation. For an existing USE file,
manually review and enable `webengine webchannel printsupport` on
`dev-python/pyside` and `webengine` on `net-vpn/open40vpn` before rebuilding.
GNOME tray support is optional (`gnome` USE flag); on first install the
installer enables that flag if GNOME Shell is already installed and saves
the new USE file. After installation, log out/in and enable the extension
as the ordinary desktop user:

```bash
gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com
```

Ensure systemd-resolved is active before connecting. No host DNS or VPN
service is started, stopped, or configured by the installer. Use
`open40vpn` to launch the app as a normal user.

## Uninstall

Disconnect and fully quit Open40VPN, then:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/uninstall.sh -o open40vpn-uninstall.sh && bash open40vpn-uninstall.sh
```

Removes only the Portage-owned Open40VPN package and the current user's
autostart entry. Profiles, settings, credentials, dependencies and
resolver settings are retained; the generated local overlay, USE file
and cached source archive remain for review or future reinstalls.
No automatic depclean is performed.

## CI

The Gentoo workflow verifies official signed desktop stage3 and Portage
snapshot downloads using pinned Gentoo signing fingerprints, then tests
installation, the exact native strongSwan plugin ABI, the installed About
and Diagnostics pages, helper identity, safe uninstallation and profile
preservation in a disposable container. Optional GNOME and embedded
WebEngine and live VPN connections require desktop testing.

References:
- https://github.com/gentoo/gentoo-docker-images
- https://packages.gentoo.org/packages/net-vpn/strongswan
- https://packages.gentoo.org/packages/net-vpn/openfortivpn
- https://packages.gentoo.org/packages/dev-python/pyside
- https://packages.gentoo.org/packages/gnome-extra/gnome-shell-extension-appindicator
