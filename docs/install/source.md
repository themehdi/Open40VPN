# Source installation

**Alternative source installation — Ubuntu 24.04 LTS, Ubuntu 26.04 LTS, Debian 13, Fedora 44, Rocky Linux 9/10, and experimental Gentoo (x86_64).**

The source installer handles build and runtime dependencies, distribution-specific prerequisites, and VPN/DNS preflight checks automatically.

Use a regular desktop terminal with curl installed. Download the installer separately at the v2.7.6 source commit. Review the complete [installer at the release commit](https://github.com/themehdi/Open40VPN/blob/3a84200bfafc92b876d9c56f75b07faf6ab1b900/install.sh) and the [referenced source revision](https://github.com/themehdi/Open40VPN/tree/3a84200bfafc92b876d9c56f75b07faf6ab1b900) before running it. Without `--revision`, the installer builds the current `main` branch; the examples below pin the release commit.

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/3a84200bfafc92b876d9c56f75b07faf6ab1b900/install.sh -o open40vpn-install.sh
```

The source installer automatically detects the distribution, selects native Python and matching strongSwan sources, uses APT, DNF or Portage, builds and inspects a host-specific package, and installs the GUI, helper, and launcher. No manual compilation or virtual environment is required. Run as an ordinary desktop user; the installer requests administrator authorization as needed. Do not reuse a package across distributions.

## Ubuntu and Debian

After reviewing the script and source, prefer interactive prompts for DNS and system VPN-service changes:

```bash
bash open40vpn-install.sh --revision 3a84200bfafc92b876d9c56f75b07faf6ab1b900
```

For unattended approval of the two specific DNS/service changes, only if you have reviewed their effects, use:

```bash
bash open40vpn-install.sh --revision 3a84200bfafc92b876d9c56f75b07faf6ab1b900 --enable-resolved --disable-idle-strongswan
```

Ubuntu 24.04, Ubuntu 26.04 and Debian 13 are desktop-tested targets. Only Gentoo requires `--experimental`.

On Ubuntu/Debian, the flags authorize installation of systemd-resolved where needed (which can change host DNS), and disabling an empty idle strongSwan starter service. Existing configured or active tunnels and unknown IKE listeners are not stopped. The installer refuses to replace an existing charon-systemd package and disallows APT removals; migrate existing system VPNs separately. It verifies DNS before building and attempts to restore the previous resolver configuration if the handoff fails. If you previously disabled the starter service and need to restore it, disconnect Open40VPN and restore the service with `sudo systemctl enable --now strongswan-starter.service`.

### Recover from an IKE-port conflict (v2.7.6 and newer)

If the installer verifies that the system strongSwan starter has no loaded VPN configurations or active/connecting tunnels, it explains the conflict and recommends disabling that unused service. Enter `y` only if you do not need the system daemon; Enter or `N` leaves it running. Open40VPN uses its own private IPsec daemon, so it cannot start IPsec while UDP 500/4500 are occupied. If the installer reports that the application is installed but IPsec is blocked (exit status 2), you do not need to build or install the package again.

Disconnect and quit Open40VPN. If you have not already downloaded the v2.7.6 installer, use the pinned download command at the top of this page. Review the script, then run:

```bash
bash open40vpn-install.sh --check-ike
```

This mode checks the ports without installing packages or changing DNS. It only offers to disable the starter if ownership and empty VPN state are verified, and rechecks those conditions after consent. Configured/active VPNs, unknown owners and inspection failures require manual review. The same mode works after a direct DEB installation. Use the source installer from the release of v2.7.6 or later; older scripts do not recognize this option.

## Fedora 44

On Fedora 44 the source installer installs build/runtime dependencies through DNF and compiles the compatibility plugin against the exact installed strongSwan source RPM. No DNS configuration or system VPN service is modified; if existing IKE listeners are detected, installation stops. Fedora requires no experimental flag, and the Debian-specific DNS/service flags are ignored. The Fedora command is:

```bash
bash open40vpn-install.sh --revision 3a84200bfafc92b876d9c56f75b07faf6ab1b900
```

## Rocky Linux 9/10

CRB and EPEL are required. Explicitly authorize enabling these repositories:

```bash
bash open40vpn-install.sh --revision 3a84200bfafc92b876d9c56f75b07faf6ab1b900 --enable-rocky-repos
```

## Gentoo (experimental)

Use an amd64 glibc systemd desktop profile with an up-to-date official Portage tree and sudo. Portage will show its dependency plans for confirmation. The flag authorizes creating a dedicated USE settings file; no existing strongSwan USE settings are changed automatically.

```bash
bash open40vpn-install.sh --revision 3a84200bfafc92b876d9c56f75b07faf6ab1b900 --experimental --enable-gentoo-use
```

Optional embedded SAML requires `--gentoo-webengine` on a first installation; external browser is the default. See [Gentoo notes](../../packaging/gentoo/README.md) for constraints, upgrades and optional GNOME tray setup.

Existing Open40VPN profiles are retained during upgrades. Launch `open40vpn` or use the desktop menu. For interactive consent, omit `--enable-resolved` and `--disable-idle-strongswan`.

To skip compilation with an existing trusted Ubuntu 24.04 package, use
`bash open40vpn-install.sh --deb /path/to/open40vpn_2.7.6-1_ubuntu-24.04_amd64.deb` (Ubuntu 24.04 only; for Debian 13 and Ubuntu 26.04 follow their direct DEB guides).
The DEB and RPM packaged builds include Qt WebEngine for optional embedded SAML. Gentoo uses an optional Portage USE flag. The system browser remains the default. For an unbundled development environment, install the full PySide6 package with `python -m pip install -e '.[embedded]'`.

For a manually reviewed build, see [manual build](build-from-source.md). For package downloads and checksums, see [installation](README.md).
