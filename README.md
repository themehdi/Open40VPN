# Open40VPN

**Independent, open-source SSL VPN and IPsec remote access for Linux.**

Open40VPN is a native desktop VPN client for compatible enterprise gateways, including FortiGate. It uses strongSwan for IPsec, openfortivpn for SSL VPN and a PySide6 interface. It does not provide endpoint-management integration.

> **Project origin:** Based on [FortiGate VPN Linux GUI](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) by TimeWizard007, independently maintained since December 15, 2026 under GPL-3.0-or-later. Open40VPN is not affiliated with or endorsed by Fortinet. See [NOTICE](NOTICE).

**Release: v2.7.5** · [Download packages](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.5) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/themehdi/Open40VPN/issues)

<p align="center">
  <img src="docs/screenshots/connection.webp" alt="Open40VPN v2.7.1 Connection page showing an example IPsec IKEv2 SAML/SSO profile" width="820" />
</p>

## Features

- SSL VPN and IPsec IKEv1/IKEv2, including SAML/SSO and MFA.
- Split tunneling, split DNS and configurable IPsec transport settings.
- VPN profiles, experimental XML import, encrypted backups and optional secure credential storage.
- System tray, connection history, profile groups and favorites, network diagnostics and a live bandwidth graph.
- Experimental connection automation and in-app updates for supported packages.

## Installation

**Recommended:** Download the matching DEB or RPM and its SHA-256 checksum from the [release page](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.5). Read the [installation guide](docs/install/README.md) first, especially if you already run a system VPN.

After downloading both files to the same directory, for example on **Ubuntu 24.04 LTS (amd64)**:

```bash
sha256sum -c open40vpn_2.7.5-1_ubuntu-24.04_amd64.deb.sha256 && sudo apt-get --no-remove install ./open40vpn_2.7.5-1_ubuntu-24.04_amd64.deb
```

Release checksums are published but are not independently signed. Confirm the checksum before installation; see [release verification](docs/install/verification.md). Do not run the GUI as root.

**Supported:** Ubuntu 24.04 / 26.04, Debian 13, Fedora 44, Rocky Linux 9 / 10 (Rocky 10 CI-verified). Gentoo amd64 glibc/systemd is experimental. Compatibility depends on gateway configuration and identity policy.

## Documentation

[Browse all documentation](docs/README.md).

- [Installation by distribution](docs/install/README.md) · [Source installation](docs/install/source.md) · [Manual build](docs/install/build-from-source.md)
- [Updates](docs/install/updates.md) · [Uninstall](docs/install/uninstall.md)
- [User guide and screenshots](docs/user-guide.md) · [Compatibility and limitations](docs/compatibility.md)
- [Security and troubleshooting](docs/security.md) · [Developer documentation](docs/en/README.md) · [Polish documentation](docs/pl/README.md)

## License and project

[GPL-3.0-or-later](LICENSE) · [Attribution and third-party notices](NOTICE) · [Project information and roadmap](docs/project.md)

Special thanks to TimeWizard007, strongSwan and openfortivpn contributors.
