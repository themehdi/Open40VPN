# User guide

## Features

- SSL VPN with username/password or SAML/SSO.
- IPsec IKEv1 with PSK, XAuth, NAT-T and Mode Config.
- IPsec IKEv2 SAML/SSO via the system browser, with an optional experimental embedded browser.
- Negotiated IPsec split tunneling and split DNS; optional SSL split DNS using systemd-resolved.
- Configurable IKE/ESP proposals, DH groups, PFS and lifetimes.
- Per-profile IKE fragmentation, fragment size and optional IPsec route MTU.
- Persistent VPN profiles, default connection, JSON import/export and encrypted backup/restore.
- Experimental direct XML bulk import with preview, duplicate-name handling and password-protected PSK support.
- System tray quick-connect profile selection, reconnect and disconnect.
- Experimental per-profile auto-reconnect, bounded Always Up recovery and auto-connect at desktop login.
- Optional secure keyring storage of IPsec credentials.
- Network diagnostics, redacted logs and exportable support reports.
- Routing and Split DNS inspection, traffic graph, connection history, profile groups and favorites, and single-instance relaunch. See the [v2.7.5 feature guide](en/development-2.7.5.md).
- In-app updates for packaged Ubuntu, Debian, Fedora 44 and Rocky Linux 9/10 installations, with package verification and explicit administrator authorization.

## Screenshots

Open40VPN v2.7.1 on Ubuntu 24.04 LTS with example VPN profiles. Click either screenshot to view it at full size.

| VPN profiles | Diagnostics |
| --- | --- |
| [![VPN profile management, XML import, and encrypted backup](screenshots/profiles.webp)](screenshots/profiles.webp) | [![System and VPN component diagnostics](screenshots/diagnostics.webp)](screenshots/diagnostics.webp) |
| Manage SSL and IPsec profiles, import XML, and create encrypted backups. | Inspect application, helper and VPN backend information for troubleshooting. |

## Getting started

This application uses its own configuration, credential, and package namespace. Install on a clean test system or remove a conflicting VPN client first. Import a supported XML configuration or create a profile and enter credentials separately. Do not assume that backups from other applications are compatible. Do not publish real VPN configuration or authentication logs.

The new package uses a separate configuration directory and keyring namespace. Export existing profiles and backups before switching. Legacy profile exports and backup payloads can be read; saved keyring credentials may need to be entered again.

Open **Profiles → New profile**, select the VPN type, enter the settings supplied by your network administrator and save. Select **Connect** and complete any required SAML/MFA sign-in. Enter the IPsec PSK separately, optionally saving it in the secure desktop keyring.

### Import XML

Open40VPN v2.7.4 supports standard VPN XML and Open40VPN password-protected PSK fields. Both import modes were manually tested before this release; the new transport fields require live VPN validation.

For the original XML format and supported VPN configuration fields, see the external XML reference in [Trademarks and third-party references](project.md#trademarks-and-third-party-references). Open40VPN supports only the subset of VPN settings described below.

1. Obtain an authorized, readable XML configuration exported from your organization’s VPN client or management platform, or supplied by your network administrator.
2. Open **Profiles → Import** and select the XML file.
3. Review the profile count, gateways and number of protected PSKs in the preview.
4. Confirm import. Existing profiles are not overwritten.
5. If protected PSKs are detected, enter the administrator-provided import password. An incorrect password or cancellation prevents the entire batch from being imported.
6. Enter any missing PSKs separately, review settings and test connectivity. IKE uses UDP 500 (NAT-T UDP 4500); SAML uses its separately configured TCP port. For profiles imported before 2.4.0, correct the IKE port to 500 without changing the SAML port.

Standard VPN XML imports supported settings only; plaintext and vendor-encrypted PSKs are ignored. Open40VPN protected PSK fields use AES-256-GCM authenticated encryption with Argon2id password-based key derivation, individual random salts and nonces. Successfully decrypted PSKs are saved in the system credential store, not in profile JSON. Ordinary profile exports exclude credentials.

Only PSK fields are protected; the remaining XML is readable and editable. Anyone possessing the protected XML and its password can decrypt the PSKs independently. Use a strong, unique import password and distribute it separately from the XML. The import password is not an access-control or device-binding mechanism.

The experimental importer targets IKEv2 SAML/SSO with PSK, UDP and Mode Config. It maps supported fields such as gateway, local ID, SAML port, proposals, DH/PFS groups and lifetimes. Input is limited to 8 MiB and 200 IPsec connections; DTDs and entity declarations are rejected. Unsupported IPsec configurations reject the batch before saving.

Fully encrypted exports, SSL/IKEv1 XML import, other passwords, tokens, scripts, certificate exceptions, client-side routing/DNS overrides, session resumption and EMS policies are not supported. Standard and protected XML imports have been manually tested; broader compatibility and release validation remain pending.

### IPsec transport settings

In the IPsec profile editor, open **Transport** to configure IKE fragmentation, IKE fragment size (bytes), and IPsec route MTU. Fragmentation is enabled by default, with a fragment size of 1280 bytes. Both custom sizes accept integers from 576 to 9000 bytes. Automatic route MTU leaves the kernel route MTU unset. A custom MTU applies only to routes installed by Open40VPN's private strongSwan daemon; it does not change physical interface MTU.

XML import reads the global IPsec `mtu_size` and per-connection `enable_ike_fragmentation` fields when present. The imported MTU is a route setting, not an IKE fragment size. Test custom settings against your VPN gateway before deploying them.

### Connection automation

Select a profile on the Connection page and open **Connection automation**.

| Recovery policy | Behavior |
| --- | --- |
| Use global setting | Follow the global auto-reconnect preference |
| Off | Disable automatic recovery |
| Reconnect on tunnel loss | Recover after unexpected disconnection |
| Always Up (bounded recovery) | Also retry selected transient recovery failures within the retry limit |

IPsec recovery requires saved credentials. Manual Disconnect and Quit stop recovery. SAML, MFA and certificate approval remain required when applicable. Always Up is not an enforced enterprise policy or kill switch.

To enable login connectivity, select **Connect this profile at desktop login** and enable application autostart in Settings. Only one profile can be selected. If autostart was enabled before this change, toggle it off and on to refresh the launcher. Interactive authentication may still be required.

### System tray

On supported desktops, choose **Connect to profile** from the tray menu to select a VPN directly. Disconnect, reconnect and quit are also available. Quick connect does not replace an active tunnel.

## Embedded SAML browser (experimental)

For an IKEv2 SAML profile, open **Connection automation** and enable **Use embedded
SAML browser**. The default remains the system browser. This is the existing
external-browser bootstrap flow hosted in a private Qt WebEngine window.
It requires Qt WebEngine in the Python
environment; the Debian bundle includes it starting with 2.5.2.
For development environments, install the optional embedded or dev extra. TLS errors are
rejected; downloads, file selection and new windows are disabled. Only the
registered loopback callback may use plain HTTP. Closing the window cancels
the current sign-in. If your provider requires a system browser, disable the
option and reconnect; never bypass its authentication policy.

## Live tunnel statistics

The Connection page shows elapsed connection time, received/transmitted bytes and
sampled KiB/s rates every two seconds. IPsec uses the private strongSwan daemon;
SSL uses the observed PPP interface verified against its assigned IPv4 address.
Unavailable counters are not shown as zero. IPsec counters represent active SAs,
not guaranteed lifetime totals; rates restart when counters decrease after rekeying.
A matching updated helper is required. No network-wide traffic is collected.
This feature is experimental and needs live Linux VPN validation.

See [backup and restore](en/backup.md), [compatibility and limitations](compatibility.md), [security and troubleshooting](security.md) and [software updates](install/updates.md).
