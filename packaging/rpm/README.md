# Fedora RPM development (not released)

Branch: feature/rpm-fedora. Initial target: Fedora 44 x86_64. This prototype
keeps the existing 2.5.5 application version and uses a non-release RPM revision
(0.1.rpmtest.fc44). It must not be merged or published until testing succeeds.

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

Current limitations: RPM-only build and experimental CI; existing one-line APT
installer/uninstaller and GUI updater are not yet RPM-aware. No live tunnel test
or SELinux policy validation has been completed. Test both full and split tunnel,
DNS restoration, IKEv2 SAML/MFA, SSL and reconnect on a clean Fedora desktop.
Never disable SELinux to make the application work. Rocky/Alma/RHEL and openSUSE
remain future targets. Build packages separately per Fedora version and rebuild
after strongSwan updates.
