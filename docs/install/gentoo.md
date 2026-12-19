# Gentoo (experimental)

Gentoo uses a locally generated Portage ebuild and native system packages, not a prebuilt RPM or DEB. The initial target is amd64 glibc/systemd; OpenRC and musl are not supported. Live desktop VPN and embedded-browser tests are pending.

Use an amd64 glibc systemd desktop profile with an up-to-date official Portage tree and sudo. Portage shows its proposed dependencies for confirmation. Review the [source installer](source.md#gentoo-experimental) and the [native Portage instructions](../../packaging/gentoo/README.md) before installation. There is no prebuilt DEB/RPM for Gentoo.

See [uninstall](uninstall.md), [updates](updates.md) and [compatibility](../compatibility.md).
