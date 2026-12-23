# Fedora 44 RPM

Open40VPN v2.7.6 supports Fedora 44 x86_64 with native RPM packaging.
The release workflow builds the RPM alongside Ubuntu and Debian packages.
It verifies the matching signed Fedora strongSwan SRPM, bundled Qt/Python
environment, openfortivpn, native plugin, package installation, About and
Diagnostics, and safe removal.

## Install and upgrade

Use the [prebuilt RPM](../../docs/install/fedora.md) by default, or the distro-aware [source installer](../../docs/install/source.md#fedora-44). On Fedora the source
installer installs DNF build dependencies and builds against the exact installed
strongSwan version. It does not modify DNS or disable existing VPN services.
Disconnect and fully exit Open40VPN before upgrading or removing it.

## Manual build on Fedora 44

Clone the repository. As an ordinary desktop user with sudo access:

    bash scripts/fedora-build-deps.sh
    bash scripts/build-rpm.sh
    (cd dist && sha256sum -c open40vpn-2.7.6-1.fc44.x86_64.rpm.sha256)
    bash install.sh --rpm dist/open40vpn-2.7.6-1.fc44.x86_64.rpm

For the exact generated filename, see the build output. Do not disable SELinux
or stop existing system VPN daemons. Review any conflicts on UDP 500/4500.
Use the [uninstaller](../../docs/install/uninstall.md) to safely remove the app
without removing shared dependencies, profiles or credentials.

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

In-app RPM updates are supported from v2.7.1 using verified matching RPMs and DNF. Earlier versions need a manual upgrade to a current supported RPM release; the updater refuses native strongSwan ABI mismatches. Fedora desktop testing confirmed XML import, IPsec connectivity
and GNOME tray behavior after enabling the extension. Broader live testing of
SSL, split and full tunnel DNS restoration, reconnect and SELinux policies
remains ongoing. Rocky Linux 9 and 10 use separate RPMs; see [Rocky RPM support](ROCKY.md). AlmaLinux, RHEL and openSUSE are not included.
Build separately for each Fedora version and rebuild after strongSwan updates.
