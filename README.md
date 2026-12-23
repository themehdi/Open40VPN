# Open40VPN

**Independent, open-source SSL VPN and IPsec remote access for Linux.**

Open40VPN is a native desktop VPN client for compatible enterprise gateways, including FortiGate. It uses strongSwan for IPsec, openfortivpn for SSL VPN and a PySide6 interface. It does not provide endpoint-management integration.

> **Project origin:** Based on [FortiGate VPN Linux GUI](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) by TimeWizard007, independently maintained since December 15, 2026 under GPL-3.0-or-later. Open40VPN is not affiliated with or endorsed by Fortinet. See [NOTICE](NOTICE).

**Release: v2.7.6** · [Download packages](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6) · [Changelog](CHANGELOG.md) · [Report an issue](https://github.com/themehdi/Open40VPN/issues)

<p align="center">
  <img src="docs/screenshots/connection.webp" alt="Open40VPN v2.7.1 Connection page showing an example IPsec IKEv2 SAML/SSO profile" width="820" />
</p>

## Features

- SSL VPN and IPsec IKEv1/IKEv2, including SAML/SSO and MFA.
- Split tunneling, split DNS and configurable IPsec transport settings.
- VPN profiles, experimental XML import, encrypted backups and optional secure credential storage.
- System tray, connection history, profile groups and favorites, network diagnostics and a live bandwidth graph.
- Experimental connection automation and in-app updates for supported packages.

**New in v2.7.6:** Administrator authorization for remote and inactive desktop sessions (including XRDP), improved privileged-helper diagnostics, and safer recovery from idle strongSwan IKE-port conflicts. See the [changelog](CHANGELOG.md).

## Installation

**Recommended:** Download the matching DEB or RPM and its SHA-256 checksum from the [release page](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6). Read the [installation guide](docs/install/README.md) first, especially if you already run a system VPN.

| Distribution (64-bit) | Package | Installation guide |
| --- | --- | --- |
| Ubuntu 24.04 LTS | [DEB](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb) · [SHA-256](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb.sha256) | [Instructions](docs/install/ubuntu.md) |
| Ubuntu 26.04 LTS | [DEB](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb) · [SHA-256](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb.sha256) | [Instructions](docs/install/ubuntu.md) |
| Debian 13 | [DEB](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_debian-13_amd64.deb) · [SHA-256](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_debian-13_amd64.deb.sha256) | [Instructions](docs/install/debian.md) |
| Fedora 44 | [RPM](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.fc44.x86_64.rpm) · [SHA-256](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.fc44.x86_64.rpm.sha256) | [Instructions](docs/install/fedora.md) |
| Rocky Linux 9 | [RPM](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el9.x86_64.rpm) · [SHA-256](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el9.x86_64.rpm.sha256) | [Instructions](docs/install/rocky.md) |
| Rocky Linux 10 | [RPM](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el10.x86_64.rpm) · [SHA-256](https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el10.x86_64.rpm.sha256) | [Instructions](docs/install/rocky.md) |
| Gentoo (amd64 glibc/systemd, experimental) | Native source build | [Instructions](docs/install/gentoo.md) |

All six distribution-specific binary builds and the experimental Gentoo native install/uninstall test passed the [v2.7.6 release workflow](https://github.com/themehdi/Open40VPN/actions/runs/51198854215). Gentoo still requires live desktop VPN validation.

After downloading both files to the same directory, for example on **Ubuntu 24.04 LTS (amd64)**:

```bash
sha256sum -c open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb.sha256 && sudo apt-get --no-remove install ./open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb
```

Release checksums are published but are not independently signed. Confirm the checksum before installation; see [release verification](docs/install/verification.md). Do not run the GUI as root.

Rocky Linux 10 is CI-verified; compatibility with individual VPN gateways and identity policies requires live testing. For Ubuntu/Debian IKE-port conflicts, see the [v2.7.6 recovery command](docs/install/source.md#recover-from-an-ike-port-conflict-v276-and-newer).

## Documentation

[Browse all documentation](docs/README.md).

- [Installation by distribution](docs/install/README.md) · [Source installation](docs/install/source.md) · [Manual build](docs/install/build-from-source.md)
- [Updates](docs/install/updates.md) · [Uninstall](docs/install/uninstall.md)
- [User guide and screenshots](docs/user-guide.md) · [Compatibility and limitations](docs/compatibility.md)
- [Security and troubleshooting](docs/security.md) · [Developer documentation](docs/en/README.md) · [Polish documentation](docs/pl/README.md)

## License and project

[GPL-3.0-or-later](LICENSE) · [Attribution and third-party notices](NOTICE) · [Project information and roadmap](docs/project.md)

Special thanks to TimeWizard007, strongSwan and openfortivpn contributors.
