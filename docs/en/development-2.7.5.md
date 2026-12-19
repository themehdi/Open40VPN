# Open40VPN v2.7.5 development features

This guide describes the development branch, not a published package. The stable
release remains v2.7.4 until the v2.7.5 release workflow is completed.

## Diagnostics

Select the connected profile and choose **Run diagnostics**. The Routing
inspector reads IPv4 and IPv6 routes on a candidate SSL VPN interface or in
IPsec routing table 220. The Split DNS inspector lists systemd-resolved DNS
servers, routing domains and default-route flags for the observed links.
`~.` routes all DNS names; `~example.org` routes matching names. A question
mark means a value could not be read. Neither check changes system settings.
The interface identification is heuristic, and table 220 may include other
software's routes; observed routes do not establish VPN ownership or prove
packet delivery.

For an optional connectivity/MTU test, enter a destination IPv4 or IPv6 address
and choose the total IP packet size in bytes. Running diagnostics sends one
ICMP echo request with fragmentation disabled and follows the current system
route. A successful echo confirms that size reached the destination, not the
maximum path MTU or encryption. No reply is inconclusive; ICMP may be blocked.
A local or remote packet-too-large report is displayed separately. Missing
ping/resolvectl/ip tools and unavailable commands are reported as not tested
or partial observations.

## XML updates

Import an IKEv2 SAML XML file from **Profiles → Import**. Matching names,
gateways, ports, IKE versions and authentication methods can be explicitly
updated, or separate copies can be imported. Expand **Show Details** to see
the settings changes before saving. Updated profiles retain their IDs, default
status, descriptions, username hints, certificate pins, locally configured
IKE fragment sizes and saved credentials. XML-protected PSKs are saved only for
new profiles; an existing profile's PSK is not replaced by a settings update.
Changed gateways or authentication modes receive a new profile. Existing
profiles cannot be updated during a VPN connection or pending reconnect.
Canceling the preview makes no changes.

## Connection status and traffic

The Connection page shows stages actually observed by the client (not assumed
IKE exchanges), the classified failure code and relevant troubleshooting
guidance. If the private strongSwan daemon reports recognizable negotiated IKE
and ESP suites, they appear while the tunnel is connected. Only validated
algorithm labels are sent through the existing helper status response; keys,
peer identities and raw SA output are not forwarded. Older helpers or
unrecognized suites may show no negotiated details.

The rolling 60-second graph displays RX (teal) and TX (orange), with peak
rates. Current counters can reset when a security association is replaced.
Missing or stale rate samples are not displayed as zero traffic. The graph
resets between sessions.

## Optional network recovery

In Settings, enable **Reconnect active VPN after resume or uplink change**.
Automatic reconnect must also be enabled for the active profile. The monitor
looks for Linux suspend time or a changed non-tunnel default route, waits for
the uplink to stabilize, and uses the normal reconnect workflow. It does not
bypass SAML or certificate approval, reconnect a manually disconnected
session, or run more than once per minute. A healthy VPN can be interrupted
by this opt-in action. Changes that leave the default-route signature
unchanged may not be detected; live testing is needed across desktops and
network transitions.

## History and organization

**Connection history** displays the last 100 completed attempts with profile
name, start, elapsed time, outcome and classified failure code. Persistence is
off by default. Opt in to keep history between application sessions, or clear
it from the dialog. No raw logs or credentials are stored in history.

On Profiles, search by profile name, gateway, description, VPN type or group.
Use each card's More menu to add/remove a favorite or set its group, then use
the group and favorites filters. Groups and favorites are local desktop
preferences keyed by profile ID; they do not modify the VPN profile schema
or credential stores and are not part of profile export/backup.

Review diagnostics before copying or sharing: network addresses, DNS domains
and profile names may be sensitive even when credentials are redacted.

## Desktop relaunch

Open40VPN permits one GUI per Linux user. If the app is hidden in the system
tray, opening it again restores the existing window without starting a second
VPN session or tray icon. Desktop autostart does not restore an existing
window. Exiting normally or a process crash releases the instance lock.
Window focus follows the desktop compositor's rules.

## Validation before stable release

- Exercise SSL and IKEv1/IKEv2 VPNs against a real FortiGate, including
  fragmentation, route MTU, Split DNS, and negotiated suites.
- Exercise sleep/resume, Wi-Fi changes, manual disconnect and certificate/SAML
  prompts with network recovery enabled and disabled.
- Verify XML additions, updates, cancel, saved secrets, retry and upgrades
  from v2.7.4.
- Complete CI and the distribution package build/install/upgrade matrix.
- Verify closing to the tray and relaunching from a file manager, application
  menu and terminal on the supported desktop distributions (X11/Wayland where
  available). Installed-launcher smoke tests cover the same single-instance
  behavior without a live desktop or VPN.
- Verify the published package set and SHA256 files; update the repository
  README download links only after the stable release is published.
