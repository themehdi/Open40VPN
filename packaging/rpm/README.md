# Fedora RPM development (not released)

Branch: feature/rpm-fedora. Initial target: Fedora 44 x86_64. This prototype
keeps the existing 2.5.5 application version and uses a non-release RPM revision
(0.3.rpmtest.fc44). It must not be merged or published until testing succeeds.

The development Actions workflow installs build dependencies in a Fedora 44
container, compiles the native compatibility plugin against the exact installed
strongSwan SRPM (trusted Fedora signature required), builds the private GUI
environment and bundled openfortivpn, builds an RPM and smoke-tests installation,
imports and removal. Artifacts are for testing only; the release workflow is untouched.

## Manual build on a Fedora 44 test VM

Install the same dependencies listed in .github/workflows/rpm-development.yml,
then as the normal desktop user run:

    bash scripts/build-rpm.sh

Review the output and package checksum before use. On a clean test VM only,
install the resulting RPM using `sudo dnf install ./dist/<package>.rpm`.
Do not enable or disable existing system VPN daemons or modify SELinux settings.
If UDP ports 500/4500 are occupied, investigate instead of stopping an active VPN.
After disconnecting and quitting the app, uninstall using `sudo rpm -e open40vpn`;
the package does not delete user profiles.

## GNOME system tray support

The RPM recommends `gnome-shell-extension-appindicator` when GNOME Shell is
installed. DNF installs recommended dependencies by default; the extension
is not needed on other desktop environments with native tray support.
After installation, log out and back in, then enable it as the desktop user:

    gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com

Restart Open40VPN and select **Settings → Close button behavior → Minimize to
system tray**. If the extension was not installed (weak dependencies disabled),
install it with `sudo dnf install gnome-shell-extension-appindicator` first.
The RPM does not change user extension preferences automatically.

The About page and diagnostic export now use the native RPM database and read
the installed helper's version and wire protocol without privilege escalation.
The Fedora CI smoke test verifies these labels against the installed package,
including swanctl, strongSwan, the bundled openfortivpn, Python and Qt.

Current limitations: RPM-only build and experimental CI; existing one-line APT
installer/uninstaller and GUI updater are not yet RPM-aware. Initial desktop testing confirmed XML import, VPN connectivity and GNOME tray
behavior after enabling the extension. Broader live tunnel and SELinux policy
validation remains pending. Test both full and split tunnel,
DNS restoration, IKEv2 SAML/MFA, SSL and reconnect on a clean Fedora desktop.
Never disable SELinux to make the application work. Rocky/Alma/RHEL and openSUSE
remain future targets. Build packages separately per Fedora version and rebuild
after strongSwan updates.
