# Open40VPN APT repository (not active)

The independent APT repository is not published or trusted yet. The APT publishing job is disabled deliberately. Before enabling it:

1. Build and test an Open40VPN Debian release on Ubuntu 24.04 amd64.
2. Configure GitHub Pages to use GitHub Actions.
3. Generate a new project-specific signing key outside the checkout. Store the private key only in the repository's protected `APT_SIGNING_KEY` secret and the optional passphrase in `APT_SIGNING_PASSPHRASE`.
4. Verify the public fingerprint, signed metadata, artifact provenance and install/update behavior. Remove the deliberate `false &&` guard in the APT publish workflow only after review.

The expected future URL is `https://themehdi.github.io/Open40VPN/apt`. Do not configure clients until it is verified. The historical upstream public key in `tests/fixtures/` is a test fixture only, not a trusted Open40VPN signing key.

Local generation: `python3 scripts/apt_repo.py --repo-root /tmp/open40vpn-apt --deb dist/open40vpn_1.6.2-1_amd64.deb`. The file must exist. Production signing must use the independent key. Never commit a private key or bypass APT signature checks.
