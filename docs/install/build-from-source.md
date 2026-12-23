# Manual build from source

For developers who prefer to build manually rather than use the one-command installer. Build on the target distribution itself (x86_64). Ubuntu 26.04 is a verified target.

**Fedora 44:** See [Fedora RPM build instructions](../../packaging/rpm/README.md). **Rocky Linux:** See [Rocky RPM build instructions](../../packaging/rpm/ROCKY.md). **Gentoo:** See [native Portage instructions](../../packaging/gentoo/README.md). The APT commands below are only for Ubuntu and Debian.

## 1. Install the distribution's Python and Qt prerequisites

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

## 2. Install shared build and runtime prerequisites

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

## 3. Clone, test and build (Ubuntu and Debian)

Run as your ordinary user, not root:

```bash
git clone https://github.com/themehdi/Open40VPN.git
cd Open40VPN
git checkout --detach 3a84200bfafc92b876d9c56f75b07faf6ab1b900
```

Review the checked-out source and build scripts. After review, continue:

```bash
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

## 4. Inspect and install the locally built package

For this release:

```bash
python3 scripts/check-version-consistency.py --deb dist/open40vpn_2.7.6-1_amd64.deb
bash scripts/inspect-deb.sh dist/open40vpn_2.7.6-1_amd64.deb
```

VPN DNS management requires a working `systemd-resolved` service. If it is not active, review the host's DNS setup before installing or activating it; doing so can change `/etc/resolv.conf`. The one-command installer provides DNS checks and a rollback attempt on failure. For a manual installation, ensure DNS is operational first.

```bash
resolvectl status
getent hosts github.com
sudo apt-get -o DPkg::Lock::Timeout=300 --no-remove install ./dist/open40vpn_2.7.6-1_amd64.deb
```

Use the actual generated filename if building another version. Never transfer the package to a different distribution.

Check for existing IKE listeners before using IPsec:

```bash
sudo ss -lunp '( sport = :500 or sport = :4500 )'
sudo ipsec statusall
```

For v2.7.6, run `bash install.sh --check-ike` from the reviewed checkout to check and safely resolve a conflict without rebuilding. The installer verifies socket ownership, loaded VPN configurations and active/connecting tunnels before offering to disable an idle system starter. Only consent if you do not need that service. Never stop an unknown or active VPN daemon.

Launch as your regular desktop user. XRDP and other non-local or inactive sessions may require explicit administrator authorization through polkit:

```bash
open40vpn
```

For development GUI testing, run `python -m open40vpn` inside the virtual environment. The matching installed privileged helper and polkit policy are required for live VPN connectivity. Never run the GUI as root.

See [development instructions](../en/development.md) and [packaging instructions](../../packaging/README.md) for additional details. An independent signed APT channel has not been established.

For the current development branch, review and check out its exact commit instead of the release commit. Never install a locally built package from an unreviewed revision.
