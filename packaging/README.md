# Packaging

Host-specific amd64 packaging for live-tested Ubuntu 24.04 LTS, Ubuntu 26.04 LTS and Debian 13. Fedora and Rocky RPMs and experimental Gentoo Portage packaging have their own guides. See the [current installation guides](../docs/install/README.md) and [compatibility matrix](../docs/compatibility.md).

The GUI is never installed setuid and never launched with pkexec. The
privileged helper remains `/usr/libexec/open40vpn/vpn-helper`
and polkit action `com.open40vpn.manage-vpn`. That action uses
`allow_active=yes` with `allow_inactive=auth_admin` and `allow_any=auth_admin`
in v2.7.6: an active local desktop user can start the helper without an
administrator password; remote and inactive sessions require explicit administrator
authentication through polkit (no cached authorization). The helper still runs as
root and performs privileged networking. Package
install and upgrade still require administrator privileges. Open40VPN
**2.7.6** uses helper **0.9.1** (`protocol_version` remains 1) including
IKEv2 SAML/SSO, opt-in SSL Split DNS (`ssl_resolved_dns`), and the
application-owned FortiClient Vendor ID plugin used only by the private
IKEv2 SSO charon. The inherited VPN backend and new features require integration validation. `sudo ./scripts/install-dev-helper.sh`
installs unreleased helper changes for live development.

## Build

From a clean checkout:

```bash
./scripts/build-deb.sh
```

The script writes `dist/open40vpn_2.7.6-1_amd64.deb` (host-specific, do not redistribute across distributions) and prints
its path and SHA-256. It does not install the package, publish anything, or
modify user configuration. Tag workflow `.github/workflows/release.yml` runs
this same script. Do not duplicate packaging logic in YAML.

Build-time tools for the bundled openfortivpn: `gcc`, `make`, `pkg-config`,
`autoconf`, `automake`, `libssl-dev`. The script downloads the upstream
**1.24.1** source tarball, verifies SHA-256, and compiles it. It does not
vendor a prebuilt binary. The FortiClient compatibility plugin is compiled
against fetched strongSwan **5.9.13** headers and linked to distro
libcharon/libstrongswan.

Ubuntu 24.04 does not ship `python3-pyside6`. The package therefore installs a
**package-owned** private Python environment under
`/usr/lib/open40vpn/venv` with PySide6 Essentials and Addons (including Qt WebEngine) and the Secret Service
`keyring` stack from PyPI wheels. That environment is root-owned after
install and is not a user venv. A clean `.deb` install does not require
`pip install`.

## Install

```bash
sudo apt-get --no-remove install ./dist/open40vpn_2.7.6-1_amd64.deb
```

An independent signed APT repository has not been established. Direct `.deb`
installation is available after a successful local build. See [`apt/README.md`](apt/README.md) and
[`docs/en/distribution.md`](../docs/en/distribution.md).

Launch:

```bash
open40vpn
```

or use the GNOME application menu. Do not run the GUI as root.

## Installed layout

```text
/usr/bin/open40vpn
/usr/lib/open40vpn/venv/
/usr/libexec/open40vpn/vpn-helper
/usr/libexec/open40vpn/openfortivpn
/usr/libexec/open40vpn/plugins/libstrongswan-fvl-gateway-vid.so
/usr/lib/ipsec/plugins/libstrongswan-fvl-gateway-vid.so
/usr/share/applications/open40vpn.desktop
/usr/share/icons/hicolor/scalable/apps/open40vpn.svg
/usr/share/polkit-1/actions/com.open40vpn.policy
/usr/share/open40vpn/apparmor/usr.sbin.swanctl.local
```

The helper is not setuid. Privilege escalation stays on the existing
polkit/pkexec path. The helper shebang uses the package-owned interpreter so
it can import `open40vpn` without a Git checkout.

The Ubuntu package **Depends** on distro strongSwan packages (`strongswan`,
`strongswan-charon`, `strongswan-swanctl`, `libcharon-extra-plugins`,
`libcharon-extauth-plugins`). They are not bundled. `/etc/strongswan.conf`
is not modified. Install, upgrade, and removal **do not** stop or disable
`strongswan-starter`. The separate v2.7.6 [source installer](../docs/install/source.md#recover-from-an-ike-port-conflict-v276-and-newer) can offer to disable a verified idle starter only with explicit consent. The uniquely named plugin `.so` is not given a
`/etc/strongswan.d/charon/` snippet, so system charon does not load it.
Optional IPsec PSK and XAuth password storage uses the packaged Python
`keyring` Secret Service interface. There is no plaintext fallback in
`profiles.json`. GNOME Keyring is one compatible provider; any Secret
Service implementation is accepted.

`postinst` appends a minimal AppArmor local snippet so distro `swanctl` may
read `/run/charon.fvl.conf` and connect to `/run/charon.fvl.vici`. It does
not grant `/run/charon.vici`. `postrm` removes that snippet only on purge.

## User data

Profiles stay in:

```text
${XDG_CONFIG_HOME:-$HOME/.config}/open40vpn/
```

`apt remove` and `apt purge` do not delete home-directory profiles. There are
no maintainer scripts that walk user homes.

## What this package does not install

- No sudoers rules
- No setuid `openfortivpn` (the package-owned copy is mode 0755)
- No replacement of `/usr/bin/openfortivpn`
- No bundled strongSwan
- No world-writable helper directories
- No systemd VPN service
- No polkit JavaScript `.rules` file and no sudoers `NOPASSWD`
- No automatic stop or disable of `strongswan-starter`
- No `/etc/strongswan.d/charon/fvl-gateway-vid.conf`

## Uninstall

Use the [one-command uninstaller](../uninstall.sh) after disconnecting and quitting the application. It purges only the packaged application and retains shared dependencies and user data. See the [uninstall guide](../docs/install/uninstall.md) for the command and safety notes.
