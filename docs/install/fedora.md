# Fedora 44

**Fedora 44 Workstation (x86_64)**

Review the [common prerequisites](README.md#before-installation) and [release verification guide](verification.md). Download the native RPM and matching checksum from the [v2.7.5 release](https://github.com/themehdi/Open40VPN/releases/tag/v2.7.5):

```bash
wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.5/open40vpn-2.7.5-1.fc44.x86_64.rpm && \
  wget https://github.com/themehdi/Open40VPN/releases/download/v2.7.5/open40vpn-2.7.5-1.fc44.x86_64.rpm.sha256 && \
  sha256sum -c open40vpn-2.7.5-1.fc44.x86_64.rpm.sha256 && \
  sudo dnf install ./open40vpn-2.7.5-1.fc44.x86_64.rpm
```

DNF installs required runtime dependencies, including the GNOME AppIndicator extension when GNOME Shell is installed and weak dependencies are enabled. No compiler or manual Python setup is needed for a prebuilt RPM. You can also use `bash open40vpn-install.sh --rpm /path/to/open40vpn-2.7.5-1.fc44.x86_64.rpm` for additional safety checks.

The RPM requires the exact strongSwan version used during its build. If the dependency is not satisfiable, use the one-command source installer to build for your installed version. Do not force installation, downgrade strongSwan or disable SELinux. For GNOME tray support, log out and back in after installing the extension, then enable it with:

```bash
gnome-extensions enable appindicatorsupport@rgcjonas.gmail.com
```

Restart Open40VPN and select **Settings → Close button behavior → Minimize to system tray**. Open the app with `open40vpn`. For upgrades from v2.7.1 onward, use About → Check for updates → Download & Install Update after disconnecting. Older RPMs need one manual upgrade. See [Fedora packaging notes](../../packaging/rpm/README.md).

See [source installation](source.md), [updates](updates.md) and [uninstall](uninstall.md).
