# Gentoo (experimental)

Gentoo uses a locally generated Portage ebuild and native system packages, not a prebuilt RPM or DEB. The initial target is amd64 glibc/systemd; OpenRC and musl are not supported. The v2.7.6 native build, installation and removal tests passed CI. Live desktop VPN and embedded-browser tests are pending.

Use an amd64 glibc systemd desktop profile with an up-to-date official Portage tree and sudo. Portage shows its proposed dependencies for confirmation. Review the [source installer](source.md#gentoo-experimental) and the [native Portage instructions](../../packaging/gentoo/README.md) before installation. There is no prebuilt DEB/RPM for Gentoo.

## Install or upgrade v2.7.6

Download the installer pinned to the published release and review [the script](https://github.com/themehdi/Open40VPN/blob/3a84200bfafc92b876d9c56f75b07faf6ab1b900/install.sh) and [source revision](https://github.com/themehdi/Open40VPN/tree/3a84200bfafc92b876d9c56f75b07faf6ab1b900) before executing it:

```bash
curl -fsSL https://raw.githubusercontent.com/themehdi/Open40VPN/3a84200bfafc92b876d9c56f75b07faf6ab1b900/install.sh -o open40vpn-install.sh
```

After review, run as your regular desktop user. The flags allow the experimental native build and package-specific USE configuration:

```bash
bash open40vpn-install.sh --revision 3a84200bfafc92b876d9c56f75b07faf6ab1b900 --experimental --enable-gentoo-use
```

Disconnect and fully exit Open40VPN before upgrading. The installer preserves profiles and saved credentials; review Portage's dependency plan before accepting it. For optional embedded SAML browser support, see the [Gentoo source installation notes](source.md#gentoo-experimental).

See [uninstall](uninstall.md), [updates](updates.md) and [compatibility](../compatibility.md).
