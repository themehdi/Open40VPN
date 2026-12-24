# Project information

**New in v2.7.6:** Remote desktop (including XRDP) administrator authorization, live privileged-helper verification and clearer startup error reporting, plus safe idle strongSwan port-conflict recovery on Debian/Ubuntu. See the [release notes](../CHANGELOG.md) and [installation guides](install/README.md).

**Introduced in v2.7.5:** Routing and Split DNS inspection, negotiated IPsec suites, bandwidth graph, connection history, profile groups and favorites, optional network recovery, single-instance desktop relaunch and a dedicated development update channel. See [the v2.7.5 feature guide](en/development-2.7.5.md).

**Independent, open-source SSL VPN and IPsec remote access for Linux.**

We are developing a convenient desktop VPN client for corporate networks, BYOD and network professionals, with an emphasis on enterprise gateway interoperability, including compatible FortiGate gateways, modern authentication, connection automation and practical diagnostics.

> **Project origin:** Open40VPN is a modified version of [FortiGate VPN Linux GUI](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) by TimeWizard007, licensed under GPL-3.0-or-later. Open40VPN has been independently maintained since December 15, 2026. It is not an official release of the upstream project and is not affiliated with or endorsed by Fortinet. See [NOTICE](../NOTICE) for upstream attribution and [CHANGELOG](../CHANGELOG.md) for Open40VPN changes.

The application uses strongSwan for IPsec, openfortivpn for SSL VPN and a native PySide6 desktop interface. Open40VPN is an independent VPN client and does not provide endpoint-management integration. Users must comply with their organization's VPN access, authentication and applicable licensing requirements.

[Releases](https://github.com/themehdi/Open40VPN/releases) · [Issues](https://github.com/themehdi/Open40VPN/issues)

## Roadmap

- Complete testing of XML import, tray quick connect and connection automation.
- Validate live tunnel counters and rates on SSL VPN and IPsec, including rekeying.
- Validate optional embedded SAML authentication and Entra ID Conditional Access compatibility.
- Investigate firewall-compatible IKEv2 session resumption.
- Investigate and implement DTLS transport for SSL VPN where supported by the gateway and VPN backend, with a per-profile preference, automatic TLS fallback and transport diagnostics.
- Improve network-change recovery, sleep recovery, diagnostics and Linux distribution coverage.
- Continue validating automated distribution-specific package builds and the release/update channel.
- Add independently signed release checksums and a documented GPG or Sigstore verification procedure.

## Documentation

- [English documentation](en/)
- [Polish documentation](pl/)
- [Backup and restore](en/backup.md)
- [Known limitations](en/limitations.md)
- [Packaging](../packaging/README.md)
- [Contributing](../CONTRIBUTING.md)
- [Changelog](../CHANGELOG.md)

Historical version references in inherited documentation describe upstream development. This renamed build requires fresh validation.

## Acknowledgments

Special thanks to [TimeWizard007](https://github.com/TimeWizard007/fortigate-vpn-linux-gui) for creating the original project, and to the [strongSwan project](https://www.strongswan.org/) and [openfortivpn contributors](https://github.com/adrienverge/openfortivpn) for their open-source VPN engines.

## License

[GNU General Public License v3.0 or later](../LICENSE). See [NOTICE](../NOTICE) for copyright, project origin and third-party references.

## Trademarks and third-party references

Open40VPN is an independent, community-developed open-source project. It is not affiliated with, sponsored, endorsed, certified or supported by Fortinet, Inc., and is not an official replacement for its endpoint-management products.

Fortinet®, FortiGate®, FortiClient® and FortiOS® are trademarks of Fortinet, Inc. References to these products and to FortiClient Enterprise Management Server (EMS) are for identification, documentation and interoperability purposes only. No affiliation or authorization is implied. All other third-party trademarks belong to their respective owners.

The [FortiClient 7.4.3 XML Reference Guide](https://docs.fortinet.com/document/forticlient/7.4.3/xml-reference-guide/387580/introduction) and its [PDF edition](https://fortinetweb.s3.amazonaws.com/docs.fortinet.com/v2/attachments/df6871be-fdc9-11ef-b13a-ca4255feedd9/FortiClient_7.4.3_XML_Reference.pdf) are published by Fortinet, Inc. and remain subject to their respective copyright and terms. These external links are provided for technical reference; the Open40VPN license does not apply to Fortinet documentation or proprietary software.

See [Fortinet's trademark guidelines](https://www.fortinet.com/corporate/about-us/contact-us/fortinet-trademark-guidelines) for further information. Compatibility is not a certification or guarantee, and users remain responsible for complying with applicable license terms and organizational security policies.
