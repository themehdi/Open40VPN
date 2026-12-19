# Rocky Linux 9 and 10 x86_64 RPMs

The Rocky RPM path is separate from published Fedora assets. Builds use
Python 3.12, a private Qt environment, bundled openfortivpn and the exact
installed EPEL strongSwan ABI. The source RPM signature must be trusted,
and the plugin is built using the distro-patched source.
v2.7.4 includes matching release RPMs for Rocky Linux 9 and 10. Rocky 9 is desktop-verified; Rocky 10 is CI-verified.

## Build on a test VM

A Rocky Linux graphical desktop is required for live GUI and VPN tests.
Open40VPN needs CRB and EPEL repositories; explicitly enable them after
reviewing your distribution and organizational policy.

As an ordinary user with sudo access, from a checkout of the release source:

    bash scripts/rocky-enable-repos.sh
    bash scripts/rocky-build-deps.sh
    bash scripts/build-rpm.sh

CI tests Rocky 9 and 10 separately. See the [Rocky Linux installation guide](../../docs/install/rocky.md) for the package download, checksum verification and review steps. Download the RPM and its checksum for
your exact major release from the v2.7.4 release assets. Verify the checksum,
then disconnect and fully exit Open40VPN before running:

    bash install.sh --enable-rocky-repos --rpm /path/to/open40vpn-2.7.4-1.el9.x86_64.rpm

The corresponding Rocky 10 filename uses .el10. The installer will not
stop system VPN daemons or modify resolver configuration. It refuses
active IKE sockets, mismatched strongSwan package ABI, foreign plugins,
and stale private VPN state. Keep SELinux enabled. Ensure your resolver
is working and systemd-resolved is active before live VPN testing.

For a one-command source build from the approved repository revision, use
the standalone installer with --revision for that exact commit and the
--enable-rocky-repos flag. This installs prerequisites
and compiles against the installed native libraries.

GNOME tray support requires the AppIndicator extension to be installed and
enabled for the desktop user. The Rocky RPM requires the compatible EPEL
`gnome-shell-extension-appindicator` package if GNOME Shell is installed,
even when DNF weak dependencies are disabled. Non-GNOME desktops do not
require it. Do not install a Fedora extension RPM on Rocky.

After first installing the extension, log out and log back in. Enable it
as your regular GNOME desktop user (no sudo):

    gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com

Restart Open40VPN and select **Settings → Close button behavior → Minimize
to system tray**. The installer prints this guidance; it does not change
user GNOME extension settings or enable globally disabled extensions.
The desktop tray and close-button behavior have been validated on a
Rocky 9.9 VM. Rocky 10 is verified through CI; a live desktop test remains outstanding.

For removal, follow the [uninstall guide](../../docs/install/uninstall.md) after disconnecting and quitting:

    bash uninstall.sh

Removes Open40VPN only; saved profiles, credentials, and shared dependencies
are preserved. Existing EPEL/CRB configuration is not modified during removal.
From v2.7.1, About → Check for updates → Download & Install Update upgrades the matching RPM through DNF. Earlier RPM versions require one manual upgrade.

Validate XML import, IKEv2 SAML and IPsec connectivity, SSL VPN, reconnect,
split DNS, route restoration, tray behavior, and SELinux audit messages
on your Rocky Workstation, especially when using a different gateway configuration.
