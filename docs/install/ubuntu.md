# Ubuntu 24.04 and 26.04 LTS

Open40VPN v2.7.6 provides separate amd64 packages for Ubuntu 24.04 LTS and Ubuntu 26.04 LTS. No local compilation is needed. Download the package for your exact distribution from the [release page](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6); do not install a package built for another distribution.

Before installing or upgrading, disconnect and exit any VPN client. Do not remove shared strongSwan dependencies. If you already run a configured system VPN, review the [shared strongSwan and DNS prerequisites](README.md#before-installation) first or use the [source installer](source.md) for its preflight checks. Ensure DNS is working and systemd-resolved is active before installing. Do not replace an existing charon-systemd configuration.

## Ubuntu 24.04 LTS

```bash
wget -O open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb && \
  wget -O open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb.sha256 https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb.sha256 && \
  sha256sum -c open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb.sha256 && \
  sudo apt-get --no-remove install ./open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb
```

## Ubuntu 26.04 LTS

```bash
wget -O open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb && \
  wget -O open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb.sha256 https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb.sha256 && \
  sha256sum -c open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb.sha256 && \
  sudo apt-get --no-remove install ./open40vpn_2.7.6-1_ubuntu-26.04_amd64.deb
```

The checksum must pass before APT runs. Ubuntu 26.04 has passed desktop VPN testing. A successful package build is not a guarantee of compatibility with every VPN gateway or authentication policy.

If UDP 500/4500 are occupied after installation, use the [v2.7.6 IKE-port recovery check](source.md#recover-from-an-ike-port-conflict-v276-and-newer) without rebuilding or reinstalling. Only disable an idle system strongSwan service after confirming you do not need it. Never stop an active VPN or an unknown listener.

After installation, launch the application from your desktop menu or run:

```bash
open40vpn
```

For an existing Open40VPN installation, use the same commands to upgrade, or, on Ubuntu, Debian, Fedora and Rocky Linux packaged installations, select **About → Software Updates → Stable releases** in the GUI. Disconnect and quit the app before upgrading. See [Releases](https://github.com/themehdi/Open40VPN/releases/latest) for newer packages.

Read the [release verification guide](verification.md), [source installation](source.md) and [software updates](updates.md) for additional options.
