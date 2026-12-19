# Security and troubleshooting

The GUI stays unprivileged. A polkit-authorized helper handles privileged networking using strongSwan and openfortivpn.

- Saved IPsec secrets use Secret Service with no plaintext fallback.
- Profile JSON and ordinary profile exports exclude credentials.
- Certificate verification is not silently disabled.
- Encrypted backups may contain saved IPsec secrets; protect backup files and passphrases.
- Application-owned IPsec uses an isolated charon/VICI instance and does not stop unrelated IKE services automatically.
- Diagnostic reports are designed to redact secrets; inspect them before sharing.

See [security documentation](en/security.md) and [security reporting](../SECURITY.md). The new enhancements have not undergone an independent security audit.

## Troubleshooting

Use **Diagnostics → Run diagnostics** and the Logs page to investigate connection failures. If UDP/500 or UDP/4500 is occupied by another IKE daemon, application IPsec cannot start. For SSL SAML, verify that the effective openfortivpn binary supports `--saml-login`. SSL split DNS requires systemd-resolved and a compatible helper.

When reporting an issue, include the Linux distribution, build version, VPN type, firewall OS version if known, and a sanitized diagnostic report. Never publish real credentials, tokens or confidential network configurations.

For installation trust, see [release verification](install/verification.md).
