# SSL VPN DTLS (experimental, development v2.7.6)

Open40VPN can optionally use the distribution's OpenConnect client for Fortinet
SSL VPN. OpenConnect attempts DTLS over UDP and automatically uses TLS over TCP
if DTLS is unavailable. Existing SSL profiles still use openfortivpn by default;
IPsec still uses strongSwan.

## Requirements and setup

1. Install a distribution-provided OpenConnect package with Fortinet protocol
   support and its standard vpnc-script dependency. On Debian/Ubuntu:
   `sudo apt install openconnect vpnc-scripts`. Other distributions should use
   their native packages. The OpenConnect binary and script must be installed
   in approved, root-owned system locations.
2. In Profiles, create or edit an SSL VPN profile using **Username / Password**.
3. Select **Prefer DTLS (OpenConnect, experimental)**. The gateway must permit
   this authentication mode and present a certificate trusted by the system CA
   store. Turn off Open40VPN's SSL Split DNS overlay for this profile. An existing
   openfortivpn certificate pin must be reset intentionally before switching;
   the two engines do not use interchangeable certificate fingerprints.
4. Connect and enter your username and password. The password is sent only over
   the authorized helper's private IPC and the OpenConnect child's stdin, never
   saved to the profile, logs, arguments, or backups. OpenConnect owns the
   tunnel, routes, and DNS via the distribution's vpnc-script.
5. In Connection details, **SSL VPN transport** displays **DTLS (UDP)** when
   OpenConnect reports the active DTLS data channel, or **TLS (TCP)** when it
   reports the TLS data channel. The value is refreshed with the owned client's
   live status reports; an unavailable or stale report is shown as **Not reported**.

## Limits

- SSL SAML/SSO, interactive MFA challenges, client certificate authentication,
  existing openfortivpn SHA-256 pins, and the application-owned Split DNS overlay
  are not supported by this experimental OpenConnect path. Use the existing
  openfortivpn backend for compatible profiles and never change an organization's
  required authentication method to use DTLS.
- This option does not install OpenConnect automatically and does not silently
  switch authentication engines. OpenConnect handles in-session reconnection;
  disconnect and connect again to provide fresh credentials if the session exits.
- DTLS requires a compatible gateway and UDP reachability. TLS is still used for
  authentication and is the fallback transport for the data tunnel.
- Automated tests simulate negotiation, status, failure, and cleanup. Live gateway,
  DNS/route restoration, and distribution-specific package testing are still needed.

OpenConnect documentation: [Fortinet protocol](https://www.infradead.org/openconnect/fortinet.html),
[command manual](https://manpages.debian.org/trixie/openconnect/openconnect.8.en.html).
