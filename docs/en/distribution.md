# Installation and updates

For the [v2.7.6 stable release](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6), the current user-facing instructions are maintained in [Installation](../install/README.md). Choose the package matching your distribution, verify its SHA-256 checksum, and review the host VPN/DNS prerequisites.

- [Release verification and trust](../install/verification.md)
- [Source installer](../install/source.md) and [manual build](../install/build-from-source.md)
- [Software updates](../install/updates.md) and [uninstallation](../install/uninstall.md)
- [Packaging technical details](../../packaging/README.md)

The independent signed APT publishing channel is not established. Do not use the upstream package repository or trust its key for Open40VPN. See [APT packaging](../../packaging/apt/README.md).

Profiles and keyring identifiers use the Open40VPN namespace. Existing installations are not silently migrated. Export profiles/backups before switching; review imported settings and re-enter credentials where needed. Removing the package does not delete user data.
