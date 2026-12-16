# Gentoo Linux development (not installable yet)

The first experimental target is Gentoo amd64 with glibc and a desktop
systemd profile. This aligns with Open40VPN's current systemd-resolved DNS
integration. OpenRC and musl need separate validation.

The Gentoo preflight workflow uses the official Gentoo stage3 desktop image
and Portage snapshot. It installs native strongSwan and openfortivpn, resolves
the GUI dependency graph, builds the application's native compatibility
plugin against the exact Portage-prepared and patched source, and verifies its
runtime symbols. No system VPN daemon is started.

Official package names:
- net-vpn/strongswan (EAP, OpenSSL and VICI support)
- net-vpn/openfortivpn
- dev-python/pyside
- dev-python/cryptography and dev-python/keyring
- net-dialup/ppp, sys-auth/polkit, sys-apps/iproute2, x11-misc/xdg-utils

The workflow is an initial compatibility gate, **not** a distributable
Open40VPN package. Once it passes, the next step is a native Portage overlay
with an ebuild, native package diagnostics, helper/desktop/polkit integration,
install/upgrade/uninstall tests and then a graphical VM live VPN test.
Do not install a Fedora or Rocky RPM, or an Ubuntu/Debian DEB, on Gentoo.
Do not change a production Gentoo profile or USE flags to run this CI script.

References:
- https://github.com/gentoo/gentoo-docker-images
- https://packages.gentoo.org/packages/net-vpn/strongswan
- https://packages.gentoo.org/packages/net-vpn/openfortivpn
- https://packages.gentoo.org/packages/dev-python/pyside
