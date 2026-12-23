# Release verification and trust

Prefer a matching release package to running a downloaded installer script. Open40VPN v2.7.6 publishes DEB/RPM assets and matching per-file SHA-256 checksum files on [GitHub Releases](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.6). The SHA-256 files are **not independently signed**; no Open40VPN GPG or Sigstore verification procedure is currently published for this release.

1. Check that the repository owner is `themehdi` and the repository is `Open40VPN`.
2. Open the desired [release](https://github.com/themehdi/Open40VPN/releases) and confirm the exact distro, architecture and version.
3. Download the package and its corresponding `.sha256` file into the same directory.
4. Use `sha256sum -c <package-name>.sha256` and proceed only if the check reports `OK`. The distribution guides contain exact examples.
5. Where available, compare the package hash with the SHA-256 digest displayed for the asset in the GitHub release metadata.

A checksum detects a mismatch against the expected file. It does not independently authenticate the publisher when the package and checksum are obtained from the same release. Do not install an asset you do not trust. Do not bypass distribution package dependency or signature checks.

If you need the source installer, download it separately, inspect the complete script and review the exact source revision it will build before executing it. See [source installation](source.md). Do not pipe remote code directly into a shell or run the installer as root.

An independent signed APT repository has not been established. Do not use the upstream project's APT signing key for Open40VPN. GPG- or Sigstore-signed release checksums and a documented verification process are a future release-security improvement, not a feature of current assets.
