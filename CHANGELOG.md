# Changelog

## Project origin

Open40VPN is an independently maintained modification of [FortiGate VPN Linux GUI](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) by TimeWizard007. The first Open40VPN source release was [v2.5.0 on 2026-12-15](https://github.com/themehdi/Open40VPN/commit/46ce16e550ff0fb44a3250a55203f7b094812b9b). The upstream reference is [v1.6.2](https://github.com/TimeWizard007/fortigate-vpn-linux-gui/commit/4b08e369959437373c2930493f94ba38241228e7); the exact imported revision is not established by the independent Git history. See [NOTICE](NOTICE) for attribution and the [upstream changelog](https://github.com/TimeWizard007/fortigate-vpn-linux-gui/blob/4b08e369959437373c2930493f94ba38241228e7/CHANGELOG.md) for earlier upstream releases. All release entries below are Open40VPN releases.

## Development (v2.7.6, unreleased)

- Add an opt-in, experimental system OpenConnect SSL VPN backend for username/password
  authentication with DTLS preference and automatic TLS fallback.
- Show the live SSL VPN data transport in Connection details; preserve existing
  openfortivpn SSL SAML and IPsec profiles.
- Require a compatible system OpenConnect and vpnc-script, normal CA trust, and
  fresh connect-time credentials. Live gateway and distribution validation pending.

## [2.7.6] - 2026-12-22

- Request administrator authentication for XRDP and other non-local or inactive sessions while preserving the existing active local desktop policy.
- Wait for the authorized helper's live version, wire protocol and required capabilities before sending a VPN request or credentials.
- Distinguish denied, cancelled and failed helper starts; report bounded, redacted pre-authorization error details and exit status.
- Show the logind authorization-session classification and guidance for remote desktop polkit agents in Diagnostics.
- Explain idle system strongSwan port conflicts during Debian/Ubuntu installation, obtain explicit consent before disabling the service, and allow recovery without rebuilding. Recheck socket ownership and both stroke and VICI VPN state before any service change.

## [2.7.5] - 2026-12-19

- Add read-only routing and per-link Split DNS inspection for the active VPN profile.
- Preview XML profile additions and opt-in updates without replacing existing saved credentials.
- Show observed connection stages and actionable diagnostic guidance for classified failures.
- Display negotiated IKE and ESP suites from the private strongSwan daemon when available.
- Add an opt-in single-packet connectivity and MTU probe for an explicit destination IP.
- Add opt-in active VPN reconnection after resume or stable default-uplink changes.
- Show a rolling 60-second RX/TX bandwidth graph, peak rates and readable counter units.
- Add bounded connection history, with optional local persistence and a clear-history control.
- Organize profiles with local groups, favorites, and searchable filters.
- Restore the existing window on relaunch instead of starting a second GUI and tray icon; keep active VPN connections intact.
- Keep Development updates on the dedicated development branch, separate from stable releases and main.
- Build development updates in a configurable user-owned workspace instead of quota-limited /tmp, without duplicating pip wheel caches. Identify the specific recovery path blocking an update without deleting VPN state.
- Clarify upstream origin and copyright, add modification notices, and include attribution in future packages and the About page.
- Use independent product descriptions in package and desktop metadata.
- Shorten the README, move installation and usage details into dedicated documentation, and recommend checksum-verified release packages. Distinguish checksums from independent signatures; source installers are downloaded and reviewed before execution.

## [2.7.4] - 2026-12-18

- Add per-profile IKE fragmentation and fragment-size controls, preserving existing defaults.
- Support optional IPsec route MTU and import the global IPsec MTU and per-profile fragmentation flag from VPN XML.
- Preserve automatic route MTU for existing profiles; apply custom MTU only to routes installed by the private strongSwan daemon.

## [2.7.3] - 2026-12-17

- Fix an extra terminal window appearing during in-app software updates on Fedora desktops using Ptyxis.
- Keep update authorization and progress in a single terminal.
- Verify upgrades from v2.7.2 and preserve existing profiles and the native VPN backend.
- Fix native Gentoo package ownership verification during upgrades using the EAPI 8 package query helper.

## [2.7.2] - 2026-12-17

- Maintenance update for the Linux desktop client and native IPsec compatibility component.
- Refine the XML profile import interface and update installation documentation.
- Extend package upgrade checks, including preservation of existing profiles and the native VPN backend.
- Verify distribution-specific builds and installation checks for Ubuntu, Debian, Fedora, Rocky Linux and experimental Gentoo.

## [2.7.1] - 2026-12-16

- Enable Download & Install Update in Fedora 44 and Rocky Linux 9/10 RPM installations.
- Select and verify the exact distro RPM and GitHub SHA-256 digest; reject downgrades, mismatched ABI and active/recovery VPN state.
- Support native GNOME/KDE terminal launchers and authorization via DNF.
- Preserve native strongSwan, user profiles and credentials during in-place updates.
- Test real DNF upgrade transactions in disposable Fedora and Rocky CI containers.
- Existing RPM installations older than 2.7.1 need one manual upgrade to obtain the new updater.

## [2.7.0] - 2026-12-16

- Add native Rocky Linux 9 and 10 RPMs with conditional GNOME AppIndicator dependencies.
- Add experimental Gentoo amd64 glibc/systemd Portage source installation and package-only removal.
- Detect Portage packages, helper and native VPN components in About and Diagnostics.
- Keep native strongSwan ABI checks and preserve user profiles during upgrades and removal.
- Ubuntu 26.04 LTS verified on a desktop VM and no longer requires the experimental installation flag.
- Rocky 9 verified on a desktop VM; Rocky 10 verified in CI. Gentoo CI validation is not live VPN validation.

## [2.6.0] - 2026-12-16

- Add native Fedora 44 x86_64 RPM packages and one-command source installation and removal.
- Detect RPM installation, helper version/protocol, strongSwan and swanctl in About and Diagnostics.
- Include conditional GNOME AppIndicator tray support through RPM dependencies.
- Build and verify Fedora RPMs alongside the existing Ubuntu and Debian release packages.
- Preserve existing profiles and credentials during package upgrades and removal.

## [2.5.5] - 2026-12-15

- Add password-protected XML PSK import using AES-256-GCM and Argon2id.
- Store imported PSKs in the system credential store.
- Reject protected imports on incorrect password or cancellation.
- Preserve standard FortiClient XML import without credentials.

## [2.5.4] - 2026-12-15

- Correct the release workflow regression test for the three-distribution build matrix.
- Supersede v2.5.3, which had no published binary packages.

## [2.5.3] - 2026-12-15

- Display the project maintainer as Mehdi in About and package metadata.
- Synchronize version information for the 2.5.3 build.

## [2.5.2] - 2026-12-15

- Bundle matching Qt WebEngine libraries for optional embedded IKEv2 SAML authentication.
- Disable embedded sign-in when WebEngine cannot load; retain the system browser as default.
- Verify WebEngine imports and subprocess dependencies during package builds.
- Correct stale version assertions in the test suite.

## [2.5.1] - 2026-12-15

- Detect the bundled SSL VPN engine on clean installations without a system PATH entry.
- Fix CI formatting and add a regression test for bundled engine discovery.

## [2.5.0] - 2026-12-15

- Initial Open40VPN source release with independent project branding.
- Linux SSL VPN and IPsec backends, source installer, uninstaller, and updater.
- Ubuntu 24.04 and Debian 13 are validation targets; Ubuntu 26.04 is experimental.
- The renamed build requires fresh integration and live VPN testing.
