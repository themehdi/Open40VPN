# Installation and updates

Open40VPN is an independent development project based on existing GPL VPN software. Ubuntu 24.04 LTS amd64 is the intended primary target; the renamed build and new features require validation.

## Build and install

Follow the [main README](../../README.md) and [packaging instructions](../../packaging/README.md). Build the Debian package with `./scripts/build-deb.sh`, then install the actual generated `.deb` with `sudo apt install ./dist/<filename>.deb`. Do not run the GUI as root. Launch it with `open40vpn`.

Check [our releases](https://github.com/themehdi/Open40VPN/releases) for independently built packages. No release or signed APT service is assumed to exist until verified.

## Updates and trust

The GUI checks the Open40VPN GitHub Releases API over HTTPS and never installs updates itself. Install packages manually from verified releases. APT publishing is disabled pending independent signing, GitHub Pages configuration, and verification. Do not use the upstream package repository or trust its key for this project. See [APT packaging](../../packaging/apt/README.md).

## Local data

Profiles and keyring identifiers use the new application namespace. Existing installations are not silently migrated. Export profiles/backups before switching; review imported settings and re-enter credentials where needed. Removing the package does not delete user data.
