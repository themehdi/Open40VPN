# Rocky Linux 9 and 10 RPMs

Rocky 9.9 was verified in a desktop VM; Rocky 10 is verified through automated build, installation, upgrade, component detection and removal tests. Install or upgrade using the matching prebuilt RPM and its checksum from the [release page](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6). Review the [common prerequisites](README.md#before-installation) and [release verification guide](verification.md). Disconnect and completely exit Open40VPN first. CRB and EPEL repositories are required; the installer flag explicitly permits enabling them.

**Rocky Linux 9:**

```bash
wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el9.x86_64.rpm && \
  wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el9.x86_64.rpm.sha256 && \
  sha256sum -c open40vpn-2.7.6-1.el9.x86_64.rpm.sha256
```

Proceed only if the checksum reports `OK`. Download the release installer separately and review its contents:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/3a84200bfafc92b876d9c56f75b07faf6ab1b900/install.sh -o open40vpn-install.sh
```

After reviewing the script, run it as your regular user to perform preflight checks and authorize CRB/EPEL setup:

```bash
bash open40vpn-install.sh --enable-rocky-repos --rpm ./open40vpn-2.7.6-1.el9.x86_64.rpm
```

**Rocky Linux 10:**

```bash
wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el10.x86_64.rpm && \
  wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.6/open40vpn-2.7.6-1.el10.x86_64.rpm.sha256 && \
  sha256sum -c open40vpn-2.7.6-1.el10.x86_64.rpm.sha256
```

Proceed only if the checksum reports `OK`. Download the release installer separately and review its contents:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/3a84200bfafc92b876d9c56f75b07faf6ab1b900/install.sh -o open40vpn-install.sh
```

After reviewing the script, run it as your regular user to perform preflight checks and authorize CRB/EPEL setup:

```bash
bash open40vpn-install.sh --enable-rocky-repos --rpm ./open40vpn-2.7.6-1.el10.x86_64.rpm
```

No local compilation is needed for these prebuilt RPMs. Versions v2.7.1 and newer can use the in-app updater for future compatible stable releases.

For prerequisites, exact strongSwan ABI handling, GNOME tray and in-app upgrades, see [Rocky RPM instructions](../../packaging/rpm/ROCKY.md).

See [source installation](source.md), [software updates](updates.md) and [uninstall](uninstall.md).
