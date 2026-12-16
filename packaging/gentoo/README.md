# Experimental Gentoo Linux native package

Initial target: Gentoo amd64 with a glibc desktop systemd profile. OpenRC
and musl are not supported yet. The preflight passed; the first full
Portage package build and install/unmerge workflow is under validation.

The CI workflow downloads the official Gentoo desktop stage3 and Portage
snapshot directly and verifies their signatures using pinned Gentoo signing
keys before importing the disposable container. No Docker Hub account is
required.
It prepares strongSwan source using Portage's Manifest verification and
distro patches, generates an isolated local overlay, and compiles the native
compatibility plugin against the installed exact strongSwan version.
The ebuild uses Portage-managed PySide, Python, cryptography and keyring,
rather than a bundled wheel environment. Openfortivpn is the native package,
accessed via the package-owned private symlink. The root helper uses the
selected system Python interpreter in isolated mode.

The first package requires the strongSwan EAP, OpenSSL, curl and VICI USE
flags and root-capable private charon (`-non-root`). It does not start,
disable or configure system VPN services. A pre-existing strongSwan instance
with different USE flags needs explicit review before installing. Never
replace or rebuild an existing production IPsec service automatically.

The ebuild has optional `gnome` and `webengine` USE flags. GNOME enables the
native AppIndicator extension; it still requires per-user activation:

    gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com

Embedded SAML requires the WebEngine flag; the initial CI tests basic
GUI and external-browser support dependencies. Live SAML VPN and embedded
WebEngine functionality still need testing.

The scripts in this directory and the Gentoo CI scripts are development
fixtures, not user installation commands. They modify a disposable
CI container and must not be run on a production system. A standalone
install/uninstall path with explicit USE and repository consent, ABI
upgrade/rebuild handling and safe removal guards is planned after CI
validation. Do not install a Fedora/Rocky RPM or Ubuntu/Debian DEB on Gentoo.

References:
- https://github.com/gentoo/gentoo-docker-images
- https://packages.gentoo.org/packages/net-vpn/strongswan
- https://packages.gentoo.org/packages/net-vpn/openfortivpn
- https://packages.gentoo.org/packages/dev-python/pyside
- https://packages.gentoo.org/packages/gnome-extra/gnome-shell-extension-appindicator
