# Compatibility

| Platform or feature | Status |
| --- | --- |
| Ubuntu 24.04 LTS amd64 | Primary target |
| Debian 13 amd64 | Verified: release packages and desktop VPN testing |
| Ubuntu 26.04 LTS amd64 | Verified: native package builds and successful desktop VPN test |
| Fedora 44 x86_64 | Verified: native RPM; desktop XML import, IPsec and GNOME tray tested; automated RPM upgrade passed |
| Rocky Linux 9 x86_64 | Verified: native RPM, desktop IPsec, XML import and tray; automated RPM upgrade passed |
| Rocky Linux 10 x86_64 | Verified in CI: native RPM build, install, upgrade, component diagnostics and removal |
| Gentoo amd64 glibc/systemd | Experimental native Portage source installation; live VPN testing pending |
| Other Linux distributions | Not supported yet |
| SSL VPN and IPsec IKEv1/IKEv2 SAML | Existing backend |
| XML import and connection automation | Experimental |
| Embedded SAML browser | Experimental, IKEv2 SAML |
| Live VPN traffic dashboard | Experimental |
| IKEv2 session resumption | Research required |
| Windows and macOS | Not supported |

The v2.7.6 release build and automated validation passed for all seven Linux targets listed above. The v2.7.6 development authorization fix was also tested on Debian 13 with XRDP. Separate live desktop testing is still needed for Rocky Linux 10 and experimental Gentoo.

Compatibility depends on the firewall OS version, gateway configuration, identity provider policy and installed VPN components. The existing VPN backend has upstream live-test history, but our new enhancements have not completed integration testing.

See [known limitations](en/limitations.md) and [installation by distribution](install/README.md).
