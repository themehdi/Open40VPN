# Software updates

The latest stable release is [Open40VPN v2.7.6](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6). The [installation guides](README.md) provide the matching DEB/RPM downloads and the native Gentoo source installation or upgrade command.

Stable release assets use `open40vpn_<version>-1_<distribution>_amd64.deb`, where the distribution is `ubuntu-24.04`, `debian-13`, or `ubuntu-26.04`. Each package is built against the corresponding distro's Python and strongSwan ABI. The unsuffixed legacy package, where available, is Ubuntu 24.04 only. Ubuntu 26.04 has passed desktop VPN testing.

On Ubuntu, Debian, Fedora 44 and Rocky Linux 9/10 packaged installations, in About, select **Stable releases** or **Development**, click **Check for updates**, then **Download & Install Update** when available. The packaged desktop app closes after confirmation and launches a separate terminal for administrator authorization and progress. It refuses active VPN state and upgrades in place without deleting profiles. Starting with v2.7.5, Development reads the dedicated `development` branch and compiles the exact detected Git commit; it does not check main. Stable updates require a matching distribution package and GitHub SHA-256 digest. No binary is installed from a different distribution. Source checkout and APT-managed installations continue to use their own update procedures.

**Fedora and Rocky Linux:** v2.7.1 adds in-app upgrades using DNF. The updater checks the exact RPM distribution, architecture, package identity, GitHub SHA-256 digest and installed strongSwan version before installation. It does not change the native VPN backend to fit a mismatched RPM. The terminal requests administrator authorization and the app restarts after a successful upgrade. Older RPM installations need a manual upgrade to a supported packaged release, such as v2.7.6, to gain this feature. Gentoo continues to use the [native source installer](gentoo.md#install-or-upgrade-v276) for upgrades.

**How to update:**

1. Disconnect the VPN.
2. Open **About**, select **Stable releases**, and click **Check for updates**.
3. Click **Download & Install Update** if a newer matching package is available.
4. Confirm the update and authorize installation in the terminal. Open40VPN relaunches after successful installation.

**Example: upgrading a DEB installation from v2.6.0 to v2.7.1.**

<p align="center">
  <a href="../screenshots/software-update.webp"><img src="../screenshots/software-update.webp" alt="About page showing v2.6.0 installed, v2.7.1 available, and the enabled Download &amp; Install Update button" width="880" /></a>
</p>

[View the update confirmation dialog](../screenshots/update-confirmation.webp). Both screenshots can be opened at full resolution.

| Platform | Packaged in-app update |
| --- | --- |
| Ubuntu 24.04 / 26.04 and Debian 13 | APT / DEB |
| Fedora 44 | DNF / RPM (v2.7.1 or newer) |
| Rocky Linux 9 / 10 | DNF / RPM (v2.7.1 or newer) |
| Gentoo | Manual native Portage upgrade |

The Fedora and Rocky CI jobs passed real DNF upgrade transactions using a synthetic prior-version package and verified preservation of native strongSwan and user profiles. Live desktop testing of the new RPM update workflow remains pending. Automatic checking only notifies; it never installs without confirmation. Source previews are not stable binary releases.

See [release verification](verification.md) for the difference between checksums and independent signatures.
