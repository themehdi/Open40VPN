# Installation

Install the prebuilt package for your exact distribution where available. Download both the package and its matching `.sha256` file from the [v2.7.6 release](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6), then [verify the checksum](verification.md) before installing. Release checksums are not independently signed. Do not install an RPM or DEB from a different distribution.

| Distribution | Architecture | Installation guide | Validation |
| --- | --- | --- | --- |
| Ubuntu 24.04 / 26.04 LTS | amd64 | [Ubuntu](ubuntu.md) | Desktop tested |
| Debian 13 | amd64 | [Debian](debian.md) | Desktop tested |
| Fedora 44 | x86_64 | [Fedora](fedora.md) | Desktop tested |
| Rocky Linux 9 / 10 | x86_64 | [Rocky Linux](rocky.md) | 9 desktop tested; 10 CI verified |
| Gentoo glibc/systemd | amd64 | [Gentoo](gentoo.md) | Experimental native install/uninstall passed CI; live VPN testing pending |

The [v2.7.6 release workflow](https://github.com/themehdi/Open40VPN/actions/runs/51198854215) passed for every target above. Desktop-tested labels refer to existing platform VPN validation, not a live test of every v2.7.6 package.

## Before installation

- Disconnect and fully exit the VPN client, including the system tray, before upgrading.
- Review any existing VPN or DNS services. Do not stop an active or unrelated VPN daemon, replace an existing system VPN configuration or remove shared strongSwan dependencies. For manual DEB installation, review the [network prerequisites](build-from-source.md#2-install-shared-build-and-runtime-prerequisites) and [DNS and IKE checks](build-from-source.md#4-inspect-and-install-the-locally-built-package).
- The private IPsec daemon needs UDP 500/4500 free. Before using IPsec, check for listeners and existing tunnels: `sudo ss -lunp '( sport = :500 or sport = :4500 )'` and `sudo ipsec statusall`. A working systemd-resolved service is required for VPN DNS management. Check the host's resolver setup before enabling or modifying it.
- Export profiles and encrypted backups if migrating from another VPN client; Open40VPN uses its own configuration and keyring namespace.
- On Ubuntu/Debian, v2.7.6 and newer provide a [standalone IKE-conflict check](source.md#recover-from-an-ike-port-conflict-v276-and-newer) that does not require a package rebuild.
- Run the app as your regular desktop user, not root.

Use the [source installer](source.md) when no matching package is available or a native strongSwan ABI mismatch requires a local build. It performs extra platform, DNS and VPN-service preflight checks. Developers can also [build manually](build-from-source.md).

After installation, launch from the desktop menu or run `open40vpn`. See [user guide](../user-guide.md), [updates](updates.md) and [uninstall](uninstall.md).
