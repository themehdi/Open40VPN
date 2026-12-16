# Experimental XML PSK import (test branch only)

No change to FortiGate configuration. Use a synthetic test PSK initially.

1. Run `open40vpn-encrypt-psk` in a regular terminal. Enter the PSK privately and leave the optional import password blank, or enter and confirm a strong import password.
2. Copy the resulting ENC40:v1 field into the existing FortiClient-style XML, replacing only the text of `ike_settings/auth_data/preshared_key` for that connection. Repeat for each connection; use the same import password for all protected entries in one XML file.
3. In Open40VPN Profiles > Import, select the XML. The client always offers an optional, masked import password field. Leave it blank for passwordless XML; supply the correct password if one was set. Passwordless fields are still encoded. Missing/wrong passwords or damaged ciphertext reject the whole import batch.
4. The imported PSKs are stored only in the desktop secure keyring; JSON profile exports remain secret-free. Legacy plaintext and proprietary Fortinet PSKs are ignored.

Passwordless mode is reversible obfuscation using a public derivation input, not confidentiality. Password mode uses scrypt and AES-256-GCM with random salts and nonces. Anyone with the correct password can decrypt the field. A user controlling their device or unlocked keyring may extract the PSK after import. This does not provide managed profile lockdown; encrypted backups may contain saved secrets. Never publish real XML containing corporate PSKs or import passwords.

Build artifacts on this branch are experimental, use version 2.5.4 for compatibility, and must not be distributed as the stable release. No GitHub Release assets are attached by the test workflow. The source installer can build an exact test commit using --revision SHA; disconnect and exit the app before reinstalling. Reinstall the official distribution-specific v2.5.4 package to return to stable.
