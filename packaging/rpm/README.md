# Rocky Linux RPM (experimental)

Targets Rocky Linux 9 and 10 x86_64. Build on the exact target major version.
Use a fresh desktop test VM or snapshot, not a production VPN host.
No stable RPM release or live FortiGate/SELinux validation is claimed yet.

## Build and install

Run as a regular user with sudo:

```bash
git clone https://github.com/themehdi/Open40VPN.git
cd Open40VPN
git switch rocky-rpm
bash scripts/rocky-build-deps.sh
bash scripts/build-rpm.sh
```

The prerequisite script enables CRB and installs EPEL, then installs native
Python 3.12, strongSwan and build/runtime dependencies. Review it before use.
The native plugin is compiled against the exact installed EPEL strongSwan
source RPM and the resulting package requires that matching RPM version.
If the exact signed source is no longer available, the build stops.

For example, on Rocky Linux 9, after a successful build:

```bash
cd dist
sha256sum -c open40vpn-2.5.5-1.el9.x86_64.rpm.sha256
sudo dnf install ./open40vpn-2.5.5-1.el9.x86_64.rpm
```

Use the generated filename for your Rocky major version and release.
Do not force-install an incompatible RPM or disable SELinux.
Check the resolver (required for VPN DNS) and IKE ports before connecting:

```bash
resolvectl status
getent hosts github.com
sudo ss -lunp '( sport = :500 or sport = :4500 )'
open40vpn
```

If systemd-resolved is inactive, review the host's DNS setup and activate it
with NetworkManager integration only after backing up the existing resolver
configuration. The RPM does not enable, disable or reconfigure system VPN
services or DNS. Existing IKE listeners must be resolved with their owner,
never stopped automatically.

## Removal

Disconnect and fully quit Open40VPN, then run:

```bash
sudo rpm -e open40vpn
```

If you enabled desktop autostart, remove the Open40VPN autostart entry in
your desktop settings. The RPM does not delete user VPN profiles or saved
credentials, remove shared packages or change system resolver settings.

## Limitations and test checklist

- The build targets x86_64 only. Rocky Linux 8 is not supported.
- RPMs are experimental and not signed for distribution yet; use CI artifacts
  only for evaluation, or build from reviewed source.
- GUI automatic installation/update is disabled for RPM builds. Rebuild for
  the target Rocky release and installed strongSwan version.
- CI builds, checksums, installs, tests imports and removes the RPM in Rocky
  containers. It cannot validate desktop authentication, network namespaces,
  SELinux enforcement, secret storage, routing or live SSL/IPsec connections.
- Validate on Rocky desktop VMs with SELinux enforcing: SSL/SAML and IKEv1/
  IKEv2/SAML, system/embedded browser, split routes/DNS, keyring, disconnect,
  recovery, upgrade and uninstall. Retain original system VPN services.
