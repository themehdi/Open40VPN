# Open40VPN

**Release: v2.7.4 — [download packages](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.4).**

**New in v2.7.4:** Per-profile IKE fragmentation and fragment-size settings, optional IPsec route MTU, and XML import of supported fragmentation and MTU settings. Existing profiles retain automatic route MTU by default.

**Independent, open-source SSL VPN and IPsec remote access for Linux.**

We are developing a convenient desktop VPN client for corporate networks, BYOD and network professionals, with an emphasis on enterprise gateway interoperability, including compatible FortiGate gateways, modern authentication, connection automation and practical diagnostics.

> **Project origin:** Open40VPN is a modified version of [FortiGate VPN Linux GUI](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) by TimeWizard007, licensed under GPL-3.0-or-later. Open40VPN has been independently maintained since December 15, 2026. It is not an official release of the upstream project and is not affiliated with or endorsed by Fortinet. See [NOTICE](NOTICE) for upstream attribution and [CHANGELOG](CHANGELOG.md) for Open40VPN changes.

The application uses strongSwan for IPsec, openfortivpn for SSL VPN and a native PySide6 desktop interface. Open40VPN is an independent VPN client and does not provide endpoint-management integration. Users must comply with their organization's VPN access, authentication and applicable licensing requirements.

[Releases](https://github.com/themehdi/Open40VPN/releases) · [Issues](https://github.com/themehdi/Open40VPN/issues)

> **Development status:** Ubuntu 24.04/26.04, Debian 13, Fedora 44 and Rocky 9 have been tested on Linux desktops. Rocky 10 is CI-verified; Gentoo and selected new features remain experimental. Compatibility depends on gateway configuration and identity policy.

<p align="center">
  <img src="docs/screenshots/connection.webp" alt="Open40VPN v2.7.1 Connection page showing an example IPsec IKEv2 SAML/SSO profile" width="820" />
</p>

**Quick links:** [Install](#installation) · [**Uninstall**](#uninstall) · [Software updates](#software-updates) · [Build from source](#build-from-source) · [Releases](https://github.com/themehdi/Open40VPN/releases)

## Contents

- [Features](#features)
- [Screenshots](#screenshots)
- [Compatibility](#compatibility)
- [Installation](#installation)
  - [One-command source installation](#one-command-source-installation)
  - [Install the prebuilt `.deb` package](#install-the-prebuilt-deb-package)
  - [Install the Fedora RPM](#install-the-fedora-rpm)
  - [Rocky Linux 9 and 10 RPMs](#rocky-linux-9-and-10-rpms)
  - [Gentoo (experimental)](#gentoo-experimental)
- [Software updates](#software-updates)
- [Uninstall](#uninstall)
- [Build from source](#build-from-source)
- [Getting started](#getting-started)
  - [Import XML](#import-xml)
  - [IPsec transport settings](#ipsec-transport-settings)
  - [Connection automation](#connection-automation)
  - [System tray](#system-tray)
- [Embedded SAML browser](#embedded-saml-browser-experimental)
- [Live tunnel statistics](#live-tunnel-statistics)
- [Security](#security)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)
- [Documentation](#documentation)
- [Acknowledgments](#acknowledgments)
- [License](#license)
- [Trademarks and third-party references](#trademarks-and-third-party-references)

## Features

- SSL VPN with username/password or SAML/SSO.
- IPsec IKEv1 with PSK, XAuth, NAT-T and Mode Config.
- IPsec IKEv2 SAML/SSO via the system browser, with an optional experimental embedded browser.
- Negotiated IPsec split tunneling and split DNS; optional SSL split DNS using systemd-resolved.
- Configurable IKE/ESP proposals, DH groups, PFS and lifetimes.
- Per-profile IKE fragmentation, fragment size and optional IPsec route MTU.
- Persistent VPN profiles, default connection, JSON import/export and encrypted backup/restore.
- Experimental direct XML bulk import with preview, duplicate-name handling and password-protected PSK support.
- System tray quick-connect profile selection, reconnect and disconnect.
- Experimental per-profile auto-reconnect, bounded Always Up recovery and auto-connect at desktop login.
- Optional secure keyring storage of IPsec credentials.
- Network diagnostics, redacted logs and exportable support reports.
- In-app updates for packaged Ubuntu, Debian, Fedora 44 and Rocky Linux 9/10 installations, with package verification and explicit administrator authorization.

## Screenshots

Open40VPN v2.7.1 on Ubuntu 24.04 LTS with example VPN profiles. Click either screenshot to view it at full size.

| VPN profiles | Diagnostics |
| --- | --- |
| [![VPN profile management, XML import, and encrypted backup](docs/screenshots/profiles.webp)](docs/screenshots/profiles.webp) | [![System and VPN component diagnostics](docs/screenshots/diagnostics.webp)](docs/screenshots/diagnostics.webp) |
| Manage SSL and IPsec profiles, import XML, and create encrypted backups. | Inspect application, helper and VPN backend information for troubleshooting. |

## Compatibility

| Platform or feature | Status |
| --- | --- |
| Ubuntu 24.04 LTS amd64 | Primary target |
| Debian 13 amd64 | Verified: release packages and desktop VPN testing |
| Ubuntu 26.04 LTS amd64 | Verified: native package builds and successful desktop VPN test |
| Fedora 44 x86_64 | Verified: native RPM; desktop XML import, IPsec and GNOME tray tested; automated RPM upgrade passed |
| Rocky Linux 9 x86_64 | Verified: native RPM, desktop IPsec, XML import and tray; automated RPM upgrade passed |
| Rocky Linux 10 x86_64 | Verified in CI: native RPM build, install, upgrade, component diagnostics and removal |
| Gentoo amd64 glibc/systemd | Experimental native Portage source installation; live VPN testing pending |
| Other Linux distributions | Not supported yet |
| SSL VPN and IPsec IKEv1/IKEv2 SAML | Existing backend |
| XML import and connection automation | Experimental |
| Embedded SAML browser | Experimental, IKEv2 SAML |
| Live VPN traffic dashboard | Experimental |
| IKEv2 session resumption | Research required |
| Windows and macOS | Not supported |

Compatibility depends on the firewall OS version, gateway configuration, identity provider policy and installed VPN components. The existing VPN backend has upstream live-test history, but our new enhancements have not completed integration testing.

## Installation

### One-command source installation

**Recommended installation method — Ubuntu 24.04 LTS, Ubuntu 26.04 LTS, Debian 13, Fedora 44, Rocky Linux 9/10, and experimental Gentoo (x86_64).**

The source installer handles build and runtime dependencies, distribution-specific prerequisites, and VPN/DNS preflight checks automatically.

Run this command on Ubuntu, Debian and Fedora from a regular desktop terminal with curl installed:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && bash open40vpn-install.sh --enable-resolved --disable-idle-strongswan
```

Review [install.sh](install.sh) before executing downloaded code with sudo access.
The installer automatically detects the distribution, selects native Python and matching strongSwan source, uses APT, DNF or Portage as appropriate, builds and inspects a host-specific package, and installs the GUI, helper, and launcher. No manual compilation or virtual environment is required.

Ubuntu 24.04, Ubuntu 26.04 and Debian 13 are desktop-tested targets. Only Gentoo requires `--experimental`. Do not reuse a package across distributions.

On Ubuntu/Debian, the flags authorize installation of systemd-resolved where needed (which can change host DNS), and disabling an empty idle strongSwan starter service. Existing configured or active tunnels and unknown IKE listeners are not stopped. The installer refuses to replace an existing charon-systemd package and disallows APT removals; migrate existing system VPNs separately. It verifies DNS before building and attempts to restore the previous resolver configuration if the handoff fails. Restore a disabled starter service with `sudo systemctl enable --now strongswan-starter.service`.

On Fedora 44 the same command installs build/runtime dependencies through DNF and compiles the compatibility plugin against the exact installed strongSwan source RPM. No DNS configuration or system VPN service is modified; if existing IKE listeners are detected, installation stops. Fedora requires no experimental flag, and the Debian-specific DNS/service flags are ignored. For Fedora only, this shorter command is equivalent:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && bash open40vpn-install.sh
```

**Rocky Linux 9/10:** CRB and EPEL are required. Explicitly authorize enabling these repositories:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && bash open40vpn-install.sh --enable-rocky-repos
```

**Gentoo (experimental):** Use an amd64 glibc systemd desktop profile with an up-to-date official Portage tree and sudo. Portage will show its dependency plans for confirmation. The flag authorizes creating a dedicated USE settings file; no existing strongSwan USE settings are changed automatically.

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && bash open40vpn-install.sh --experimental --enable-gentoo-use
```

Optional embedded SAML requires `--gentoo-webengine` on a first installation; external browser is the default. See [Gentoo notes](packaging/gentoo/README.md) for constraints, upgrades and optional GNOME tray setup.

Existing Open40VPN profiles are retained during upgrades. Launch `open40vpn` or use the desktop menu. For interactive consent, omit `--enable-resolved` and `--disable-idle-strongswan`.

To skip compilation with an existing trusted package matching your distribution, use
`bash open40vpn-install.sh --deb /path/to/open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb` (Ubuntu 24.04 example).
The DEB and RPM packaged builds include Qt WebEngine for optional embedded SAML. Gentoo uses an optional Portage USE flag. The system browser remains the default. For an unbundled development environment, install the full PySide6 package with `python -m pip install -e '.[embedded]'`.

### Install the prebuilt `.deb` package

Open40VPN v2.7.4 provides separate amd64 packages for Ubuntu 24.04 LTS, Debian 13, and Ubuntu 26.04 LTS. No local compilation is needed. Download the package for your exact distribution from the [release page](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.4); do not install a package built for another distribution.

Before installing or upgrading, disconnect and exit any VPN client. Do not remove shared strongSwan dependencies. If you already run a configured system VPN, review the [strongSwan and DNS prerequisites](#build-from-source) first or use the source installer for its preflight checks.

#### Ubuntu 24.04 LTS

```bash
wget -O open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb && \
  wget -O open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb.sha256 https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb.sha256 && \
  sha256sum -c open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb.sha256 && \
  sudo apt-get --no-remove install ./open40vpn_2.7.4-1_ubuntu-24.04_amd64.deb
```

#### Debian 13 (Trixie)

```bash
wget -O open40vpn_2.7.4-1_debian-13_amd64.deb https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn_2.7.4-1_debian-13_amd64.deb && \
  wget -O open40vpn_2.7.4-1_debian-13_amd64.deb.sha256 https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn_2.7.4-1_debian-13_amd64.deb.sha256 && \
  sha256sum -c open40vpn_2.7.4-1_debian-13_amd64.deb.sha256 && \
  sudo apt-get --no-remove install ./open40vpn_2.7.4-1_debian-13_amd64.deb
```

#### Ubuntu 26.04 LTS

```bash
wget -O open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb && \
  wget -O open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb.sha256 https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb.sha256 && \
  sha256sum -c open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb.sha256 && \
  sudo apt-get --no-remove install ./open40vpn_2.7.4-1_ubuntu-26.04_amd64.deb
```

The checksum must pass before APT runs. Ubuntu 26.04 has passed desktop VPN testing. A successful package build is not a guarantee of compatibility with every VPN gateway or authentication policy.

After installation, launch the application from your desktop menu or run:

```bash
open40vpn
```

For an existing Open40VPN installation, use the same commands to upgrade, or, on Ubuntu, Debian, Fedora and Rocky Linux packaged installations, select **About → Software Updates → Stable releases** in the GUI. Disconnect and quit the app before upgrading. See [Releases](https://github.com/themehdi/Open40VPN/releases/latest) for newer packages.

### Install the Fedora RPM

**Fedora 44 Workstation (x86_64)**

Download the native RPM and matching checksum from the [v2.7.4 release](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.4):

```bash
wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn-2.7.4-1.fc44.x86_64.rpm && \
  wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn-2.7.4-1.fc44.x86_64.rpm.sha256 && \
  sha256sum -c open40vpn-2.7.4-1.fc44.x86_64.rpm.sha256 && \
  sudo dnf install ./open40vpn-2.7.4-1.fc44.x86_64.rpm
```

DNF installs required runtime dependencies, including the GNOME AppIndicator extension when GNOME Shell is installed and weak dependencies are enabled. No compiler or manual Python setup is needed for a prebuilt RPM. You can also use `bash open40vpn-install.sh --rpm /path/to/open40vpn-2.7.4-1.fc44.x86_64.rpm` for additional safety checks.

The RPM requires the exact strongSwan version used during its build. If the dependency is not satisfiable, use the one-command source installer to build for your installed version. Do not force installation, downgrade strongSwan or disable SELinux. For GNOME tray support, log out and back in after installing the extension, then enable it with:

```bash
gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com
```

Restart Open40VPN and select **Settings → Close button behavior → Minimize to system tray**. Open the app with `open40vpn`. For upgrades from v2.7.1 onward, use About → Check for updates → Download & Install Update after disconnecting. Older RPMs need one manual upgrade. See [Fedora packaging notes](packaging/rpm/README.md).

## Uninstall

**One-command uninstall — Ubuntu 24.04 LTS, Ubuntu 26.04 LTS, Debian 13, Fedora 44, Rocky Linux 9/10, and Gentoo.**


Disconnect the VPN and completely exit Open40VPN, including the system tray. Then run as your normal desktop user:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/uninstall.sh -o open40vpn-uninstall.sh && bash open40vpn-uninstall.sh
```

Review [uninstall.sh](uninstall.sh) before running downloaded code with sudo access.

> [!NOTE]
> The uninstaller requires live validation. Open40VPN profiles and saved credentials are designed to be preserved.

The uninstaller removes only Open40VPN (via dpkg on Ubuntu/Debian, RPM on Fedora/Rocky, and native Portage on Gentoo), including its packaged helper, launcher, native plugin and any package-owned AppArmor snippet. It removes the current user's Open40VPN autostart entry, but preserves VPN profiles, settings, saved credentials and exported backups. It refuses to proceed if Open40VPN is running or private VPN recovery state remains. A development helper installation must be handled separately.

Shared dependencies (strongSwan, systemd-resolved, Python and system libraries) are retained. The uninstaller does not change DNS, re-enable disabled VPN services or run APT autoremove. For a fully clean dependency and initial resolver test, use a fresh VM or snapshot.

## Rocky Linux 9 and 10 RPMs

Rocky 9.9 was verified in a desktop VM; Rocky 10 is verified through automated build, installation, upgrade, component detection and removal tests. Install or upgrade using the matching prebuilt RPM and its checksum from the [release page](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.4). Disconnect and completely exit Open40VPN first. CRB and EPEL repositories are required; the installer flag explicitly permits enabling them.

**Rocky Linux 9:**

```bash
wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn-2.7.4-1.el9.x86_64.rpm && \
  wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn-2.7.4-1.el9.x86_64.rpm.sha256 && \
  sha256sum -c open40vpn-2.7.4-1.el9.x86_64.rpm.sha256 && \
  curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && \
  bash open40vpn-install.sh --enable-rocky-repos --rpm ./open40vpn-2.7.4-1.el9.x86_64.rpm
```

**Rocky Linux 10:**

```bash
wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn-2.7.4-1.el10.x86_64.rpm && \
  wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.4/open40vpn-2.7.4-1.el10.x86_64.rpm.sha256 && \
  sha256sum -c open40vpn-2.7.4-1.el10.x86_64.rpm.sha256 && \
  curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/main/install.sh -o open40vpn-install.sh && \
  bash open40vpn-install.sh --enable-rocky-repos --rpm ./open40vpn-2.7.4-1.el10.x86_64.rpm
```

No local compilation is needed for these prebuilt RPMs. Once v2.7.1 is installed, use the in-app updater for future compatible stable releases.

For prerequisites, exact strongSwan ABI handling, GNOME tray and in-app upgrades, see [Rocky RPM instructions](packaging/rpm/ROCKY.md).

## Gentoo (experimental)

Gentoo uses a locally generated Portage ebuild and native system packages, not a prebuilt RPM or DEB. See the one-command installer above and [Gentoo Portage instructions](packaging/gentoo/README.md). The initial target is amd64 glibc/systemd; OpenRC and musl are not supported. Live desktop VPN and embedded-browser tests are pending.

## Build from source

For developers who prefer to build manually rather than use the one-command installer. Build on the target distribution itself (x86_64). Ubuntu 26.04 is a verified target.

**Fedora 44:** See [Fedora RPM build instructions](packaging/rpm/README.md). The APT commands below are only for Ubuntu and Debian.

#### 1. Install the distribution's Python and Qt prerequisites

**Ubuntu 24.04 LTS — Python 3.12**

```bash
sudo apt update
sudo apt-get --no-remove install python3.12 python3.12-venv libglib2.0-0
```

**Ubuntu 26.04 LTS — Python 3.14**

```bash
sudo apt update
sudo apt-get --no-remove install python3 python3-venv libglib2.0-0t64
```

**Debian 13 (Trixie) — Python 3.13**

```bash
sudo apt update
sudo apt-get --no-remove install python3 python3-venv libglib2.0-0t64
```

#### 2. Install shared build and runtime prerequisites

On all three distributions:

```bash
sudo apt-get -o DPkg::Lock::Timeout=300 --no-remove install \
  ca-certificates git build-essential binutils dpkg-dev pkg-config \
  autoconf automake libssl-dev gzip xz-utils iproute2 apparmor \
  xdg-utils gnome-keyring pkexec ppp libxcb-cursor0 libegl1 libgl1 \
  libdbus-1-3 libfontconfig1 libxkbcommon0 libxkbcommon-x11-0 \
  libxcb1 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 \
  libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 libxcb-xkb1 \
  libxcb-xfixes0 libx11-6 libxext6 libxrender1
```

Before installing strongSwan dependencies, check whether the host already uses `charon-systemd`. Standalone `strongswan-charon` may conflict with it. Do not replace an existing system VPN deployment without reviewing and explicitly migrating it.

```bash
sudo apt-get -o DPkg::Lock::Timeout=300 --no-remove install \
  strongswan-charon strongswan strongswan-swanctl \
  libcharon-extra-plugins libcharon-extauth-plugins
```

The native build uses the matching distribution strongSwan libraries and source headers. Ubuntu 24.04 uses the 5.9.13 build path; Debian 13 and Ubuntu 26.04 use authenticated matching distribution source packages in the supported 6.0.x family. The build stops if the library version is incompatible.

#### 3. Clone, test and build (all distributions)

Run as your ordinary user, not root:

```bash
git clone https://github.com/themehdi/Open40VPN.git
cd Open40VPN
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
ruff check src tests
python -m pytest
deactivate
./scripts/build-deb.sh
```

The development extra includes full PySide6, including the optional embedded SAML browser. The packaged application includes matching PySide6 Essentials and Addons wheels, including Qt WebEngine. The build script selects the native distribution interpreter automatically. Compiler, dependency or test failures should be investigated before deploying the resulting package.

#### 4. Inspect and install the locally built package

For this development version:

```bash
python3 scripts/check-version-consistency.py --deb dist/open40vpn_2.7.4-1_amd64.deb
bash scripts/inspect-deb.sh dist/open40vpn_2.7.4-1_amd64.deb
```

VPN DNS management requires a working `systemd-resolved` service. If it is not active, review the host's DNS setup before installing or activating it; doing so can change `/etc/resolv.conf`. The one-command installer provides DNS checks and a rollback attempt on failure. For a manual installation, ensure DNS is operational first.

```bash
resolvectl status
getent hosts github.com
sudo apt-get -o DPkg::Lock::Timeout=300 --no-remove install ./dist/open40vpn_2.7.4-1_amd64.deb
```

Use the actual generated filename if building another version. Never transfer the package to a different distribution.

Check for existing IKE listeners before using IPsec:

```bash
sudo ss -lunp '( sport = :500 or sport = :4500 )'
sudo ipsec statusall
```

If the newly installed `strongswan-starter.service` owns the ports, only disable it after verifying there are no configured connections or active security associations and confirming that it is not needed by another application. Never stop an unknown or active VPN daemon.

Launch from a regular local desktop session:

```bash
open40vpn
```

For development GUI testing, run `python -m open40vpn` inside the virtual environment. The matching installed privileged helper and polkit policy are required for live VPN connectivity. Never run the GUI as root.

See [development instructions](docs/en/development.md) and [packaging instructions](packaging/README.md) for additional details. An independent signed APT channel has not been established.

## Software updates

Stable release assets use `open40vpn_<version>-1_<distribution>_amd64.deb`, where the distribution is `ubuntu-24.04`, `debian-13`, or `ubuntu-26.04`. Each package is built against the corresponding distro's Python and strongSwan ABI. The unsuffixed legacy package, where available, is Ubuntu 24.04 only. Ubuntu 26.04 has passed desktop VPN testing.


On Ubuntu, Debian, Fedora 44 and Rocky Linux 9/10 packaged installations, in About, select **Stable releases** or **Development (main)**, click **Check for updates**, then **Download & Install Update** when available. The packaged desktop app closes after confirmation and launches a separate terminal for administrator authorization and progress. It refuses active VPN state and upgrades in place without deleting profiles. Development builds compile the exact detected Git commit; stable updates require a matching distribution package and GitHub SHA-256 digest. No binary is installed from a different distribution. Source checkout and APT-managed installations continue to use their own update procedures.

**Fedora and Rocky Linux:** v2.7.1 adds in-app upgrades using DNF. The updater checks the exact RPM distribution, architecture, package identity, GitHub SHA-256 digest and installed strongSwan version before installation. It does not change the native VPN backend to fit a mismatched RPM. The terminal requests administrator authorization and the app restarts after a successful upgrade. Older RPM installations must manually install v2.7.1 once to gain this feature. Gentoo continues to use the native source installer for upgrades.

**How to update:**

1. Disconnect the VPN.
2. Open **About**, select **Stable releases**, and click **Check for updates**.
3. Click **Download & Install Update** if a newer matching package is available.
4. Confirm the update and authorize installation in the terminal. Open40VPN relaunches after successful installation.

**Example: upgrading a DEB installation from v2.6.0 to v2.7.1.**

<p align="center">
  <a href="docs/screenshots/software-update.webp"><img src="docs/screenshots/software-update.webp" alt="About page showing v2.6.0 installed, v2.7.1 available, and the enabled Download &amp; Install Update button" width="880" /></a>
</p>

[View the update confirmation dialog](docs/screenshots/update-confirmation.webp). Both screenshots can be opened at full resolution.

| Platform | Packaged in-app update |
| --- | --- |
| Ubuntu 24.04 / 26.04 and Debian 13 | APT / DEB |
| Fedora 44 | DNF / RPM (v2.7.1 or newer) |
| Rocky Linux 9 / 10 | DNF / RPM (v2.7.1 or newer) |
| Gentoo | Manual native Portage upgrade |

The Fedora and Rocky CI jobs passed real DNF upgrade transactions using a synthetic prior-version package and verified preservation of native strongSwan and user profiles. Live desktop testing of the new RPM update workflow remains pending. Automatic checking only notifies; it never installs without confirmation. Source previews are not stable binary releases.

## Getting started

This application uses its own configuration, credential, and package namespace. Install on a clean test system or remove a conflicting VPN client first. Import a supported XML configuration or create a profile and enter credentials separately. Do not assume that backups from other applications are compatible. Do not publish real VPN configuration or authentication logs.

The new package uses a separate configuration directory and keyring namespace. Export existing profiles and backups before switching. Legacy profile exports and backup payloads can be read; saved keyring credentials may need to be entered again.

Open **Profiles → New profile**, select the VPN type, enter the settings supplied by your network administrator and save. Select **Connect** and complete any required SAML/MFA sign-in. Enter the IPsec PSK separately, optionally saving it in the secure desktop keyring.

### Import XML

Open40VPN v2.7.4 supports standard VPN XML and Open40VPN password-protected PSK fields. Both import modes were manually tested before this release; the new transport fields require live VPN validation.

For the original XML format and supported VPN configuration fields, see the external XML reference in [Trademarks and third-party references](#trademarks-and-third-party-references). Open40VPN supports only the subset of VPN settings described below.

1. Obtain an authorized, readable XML configuration exported from your organization’s VPN client or management platform, or supplied by your network administrator.
2. Open **Profiles → Import** and select the XML file.
3. Review the profile count, gateways and number of protected PSKs in the preview.
4. Confirm import. Existing profiles are not overwritten.
5. If protected PSKs are detected, enter the administrator-provided import password. An incorrect password or cancellation prevents the entire batch from being imported.
6. Enter any missing PSKs separately, review settings and test connectivity. IKE uses UDP 500 (NAT-T UDP 4500); SAML uses its separately configured TCP port. For profiles imported before 2.4.0, correct the IKE port to 500 without changing the SAML port.

Standard VPN XML imports supported settings only; plaintext and vendor-encrypted PSKs are ignored. Open40VPN protected PSK fields use AES-256-GCM authenticated encryption with Argon2id password-based key derivation, individual random salts and nonces. Successfully decrypted PSKs are saved in the system credential store, not in profile JSON. Ordinary profile exports exclude credentials.

Only PSK fields are protected; the remaining XML is readable and editable. Anyone possessing the protected XML and its password can decrypt the PSKs independently. Use a strong, unique import password and distribute it separately from the XML. The import password is not an access-control or device-binding mechanism.

The experimental importer targets IKEv2 SAML/SSO with PSK, UDP and Mode Config. It maps supported fields such as gateway, local ID, SAML port, proposals, DH/PFS groups and lifetimes. Input is limited to 8 MiB and 200 IPsec connections; DTDs and entity declarations are rejected. Unsupported IPsec configurations reject the batch before saving.

Fully encrypted exports, SSL/IKEv1 XML import, other passwords, tokens, scripts, certificate exceptions, client-side routing/DNS overrides, session resumption and EMS policies are not supported. Standard and protected XML imports have been manually tested; broader compatibility and release validation remain pending.

### IPsec transport settings

In the IPsec profile editor, open **Transport** to configure IKE fragmentation, IKE fragment size (bytes), and IPsec route MTU. Fragmentation is enabled by default, with a fragment size of 1280 bytes. Both custom sizes accept integers from 576 to 9000 bytes. Automatic route MTU leaves the kernel route MTU unset. A custom MTU applies only to routes installed by Open40VPN's private strongSwan daemon; it does not change physical interface MTU.

XML import reads the global IPsec `mtu_size` and per-connection `enable_ike_fragmentation` fields when present. The imported MTU is a route setting, not an IKE fragment size. Test custom settings against your VPN gateway before deploying them.

### Connection automation

Select a profile on the Connection page and open **Connection automation**.

| Recovery policy | Behavior |
| --- | --- |
| Use global setting | Follow the global auto-reconnect preference |
| Off | Disable automatic recovery |
| Reconnect on tunnel loss | Recover after unexpected disconnection |
| Always Up (bounded recovery) | Also retry selected transient recovery failures within the retry limit |

IPsec recovery requires saved credentials. Manual Disconnect and Quit stop recovery. SAML, MFA and certificate approval remain required when applicable. Always Up is not an enforced enterprise policy or kill switch.

To enable login connectivity, select **Connect this profile at desktop login** and enable application autostart in Settings. Only one profile can be selected. If autostart was enabled before this change, toggle it off and on to refresh the launcher. Interactive authentication may still be required.

### System tray

On supported desktops, choose **Connect to profile** from the tray menu to select a VPN directly. Disconnect, reconnect and quit are also available. Quick connect does not replace an active tunnel.

## Embedded SAML browser (experimental)

For an IKEv2 SAML profile, open **Connection automation** and enable **Use embedded
SAML browser**. The default remains the system browser. This is the existing
external-browser bootstrap flow hosted in a private Qt WebEngine window.
It requires Qt WebEngine in the Python
environment; the Debian bundle includes it starting with 2.5.2.
For development environments, install the optional embedded or dev extra. TLS errors are
rejected; downloads, file selection and new windows are disabled. Only the
registered loopback callback may use plain HTTP. Closing the window cancels
the current sign-in. If your provider requires a system browser, disable the
option and reconnect; never bypass its authentication policy.

## Live tunnel statistics

The Connection page shows elapsed connection time, received/transmitted bytes and
sampled KiB/s rates every two seconds. IPsec uses the private strongSwan daemon;
SSL uses the observed PPP interface verified against its assigned IPv4 address.
Unavailable counters are not shown as zero. IPsec counters represent active SAs,
not guaranteed lifetime totals; rates restart when counters decrease after rekeying.
A matching updated helper is required. No network-wide traffic is collected.
This feature is experimental and needs live Linux VPN validation.

## Security

The GUI stays unprivileged. A polkit-authorized helper handles privileged networking using strongSwan and openfortivpn.

- Saved IPsec secrets use Secret Service with no plaintext fallback.
- Profile JSON and ordinary profile exports exclude credentials.
- Certificate verification is not silently disabled.
- Encrypted backups may contain saved IPsec secrets; protect backup files and passphrases.
- Application-owned IPsec uses an isolated charon/VICI instance and does not stop unrelated IKE services automatically.
- Diagnostic reports are designed to redact secrets; inspect them before sharing.

See [security documentation](docs/en/security.md) and [security reporting](SECURITY.md). The new enhancements have not undergone an independent security audit.

## Troubleshooting

Use **Diagnostics → Run diagnostics** and the Logs page to investigate connection failures. If UDP/500 or UDP/4500 is occupied by another IKE daemon, application IPsec cannot start. For SSL SAML, verify that the effective openfortivpn binary supports `--saml-login`. SSL split DNS requires systemd-resolved and a compatible helper.

When reporting an issue, include the Linux distribution, build version, VPN type, firewall OS version if known, and a sanitized diagnostic report. Never publish real credentials, tokens or confidential network configurations.

## Roadmap

- Complete testing of XML import, tray quick connect and connection automation.
- Validate live tunnel counters and rates on SSL VPN and IPsec, including rekeying.
- Validate optional embedded SAML authentication and Entra ID Conditional Access compatibility.
- Investigate firewall-compatible IKEv2 session resumption.
- Improve network-change recovery, sleep recovery, diagnostics and Linux distribution coverage.
- Continue validating automated distribution-specific package builds and the release/update channel.

## Documentation

- [English documentation](docs/en/)
- [Polish documentation](docs/pl/)
- [Backup and restore](docs/en/backup.md)
- [Known limitations](docs/en/limitations.md)
- [Packaging](packaging/README.md)
- [Contributing](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)

Historical version references in inherited documentation describe upstream development. This renamed build requires fresh validation.

## Acknowledgments

Special thanks to [TimeWizard007](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) for creating the original project, and to the [strongSwan project](https://www.strongswan.org/) and [openfortivpn contributors](https://github.com/adrienverge/openfortivpn) for their open-source VPN engines.

## License

[GNU General Public License v3.0 or later](LICENSE). See [NOTICE](NOTICE) for copyright, project origin and third-party references.

## Trademarks and third-party references

Open40VPN is an independent, community-developed open-source project. It is not affiliated with, sponsored, endorsed, certified or supported by Fortinet, Inc., and is not an official replacement for its endpoint-management products.

Fortinet®, FortiGate®, FortiClient® and FortiOS® are trademarks of Fortinet, Inc. References to these products and to FortiClient Enterprise Management Server (EMS) are for identification, documentation and interoperability purposes only. No affiliation or authorization is implied. All other third-party trademarks belong to their respective owners.

The [FortiClient 7.4.3 XML Reference Guide](https://docs.fortinet.com/document/forticlient/7.4.3/xml-reference-guide/387580/introduction) and its [PDF edition](https://fortinetweb.s3.amazonaws.com/docs.fortinet.com/v2/attachments/df6871be-fdc9-11ef-b13a-ca4255feedd9/FortiClient_7.4.3_XML_Reference.pdf) are published by Fortinet, Inc. and remain subject to their respective copyright and terms. These external links are provided for technical reference; the Open40VPN license does not apply to Fortinet documentation or proprietary software.

See [Fortinet's trademark guidelines](https://www.fortinet.com/corporate/about-us/contact-us/fortinet-trademark-guidelines) for further information. Compatibility is not a certification or guarantee, and users remain responsible for complying with applicable license terms and organizational security policies.
