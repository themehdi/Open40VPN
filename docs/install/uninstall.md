# Uninstall

**Supported package removal — Ubuntu 24.04 LTS, Ubuntu 26.04 LTS, Debian 13, Fedora 44, Rocky Linux 9/10, and Gentoo.**

Disconnect the VPN and completely exit Open40VPN, including the system tray. Download the removal script for the matching release. For v2.7.6, use:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/3a84200bfafc92b876d9c56f75b07faf6ab1b900/uninstall.sh -o open40vpn-uninstall.sh
```

Review [uninstall.sh at the release commit](https://github.com/themehdi/Open40VPN/blob/3a84200bfafc92b876d9c56f75b07faf6ab1b900/uninstall.sh) before running downloaded code with sudo access. If you installed another release, use its matching reviewed removal script. Once reviewed, run as your ordinary desktop user:

```bash
bash open40vpn-uninstall.sh
```

> [!NOTE]
> Release CI includes native removal checks on Fedora, Rocky Linux and Gentoo. Live desktop removal still requires validation. Keep a profile backup before removal or migration.

The uninstaller removes only Open40VPN (via dpkg on Ubuntu/Debian, RPM on Fedora/Rocky, and native Portage on Gentoo), including its packaged helper, launcher, native plugin and any package-owned AppArmor snippet. It removes the current user's Open40VPN autostart entry, but preserves VPN profiles, settings, saved credentials and exported backups. It refuses to proceed if Open40VPN is running or private VPN recovery state remains. A development helper installation must be handled separately.

Shared dependencies (strongSwan, systemd-resolved, Python and system libraries) are retained. The uninstaller does not change DNS, re-enable disabled VPN services or run APT autoremove. For a fully clean dependency and initial resolver test, use a fresh VM or snapshot.
