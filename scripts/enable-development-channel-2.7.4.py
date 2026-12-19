#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""One-time, reversible update-channel fix for the exact v2.7.4 DEB/RPM build.

Run as administrator only on a test machine after disconnecting and quitting
Open40VPN. This edits two package-owned Python source files, not VPN settings,
credentials, the native backend, or release metadata. Installing a later
package replaces the files normally. The published v2.7.4 packages are unchanged.
"""

import argparse
import hashlib
import os
import shutil
import stat
import tempfile
from pathlib import Path

PACKAGE_ROOT = Path("/usr/lib/open40vpn/venv/lib")
PATCHES = (
    (
        "updates/checker.py",
        "3d0bae6ecb21c1559ebad10909ac0c26d4576298b91da5fa461f54919afca6c6",
        "e9a7e4323dac7a589c01fa0ca772a2af90da85ce82d46ce5dbbbc57468ff318f",
        b"/commits/main",
        b"/commits/development",
    ),
    (
        "gui/about_page.py",
        "8e3fe2a68b80121e8c73b05792413d89a695e67d7616d42b91f5bb8444640204",
        "0fae7e721e0f996208c37bf830f527ce15d2df4116451bd9caa90b5d5824fc23",
        b'"Development (main)", "development"',
        b'"Development", "development"',
    ),
)
INIT_SHA256 = "d912c96286a71fd7a6f01965c011331b72a2a2471715d57a5fd09e82ea973304"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def prepare_patch(data, patch, *, undo=False):
    name, before, after, old, new = patch
    if undo:
        before, after, old, new = after, before, new, old
    if digest(data) == after:
        return data
    if digest(data) != before or data.count(old) != 1:
        raise RuntimeError(f"{name} does not match the expected v2.7.4 source.")
    result = data.replace(old, new, 1)
    if digest(result) != after:
        raise RuntimeError(f"{name}: unexpected patch result.")
    return result


def ensure_root_owned(path):
    # Only touch regular files in the fixed, root-owned system package tree.
    for part in (path, *path.parents):
        info = part.lstat()
        if part.is_symlink() or info.st_uid != 0 or info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
            raise RuntimeError(f"Unsafe package path: {part}")
    if not path.is_file():
        raise RuntimeError(f"Not a regular package file: {path}")


def atomic_replace(path, data):
    # Preserve the original permission bits and metadata, including Linux
    # extended attributes (where supported), before replacing the source.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        name = Path(temporary.name)
        try:
            temporary.write(data)
            temporary.flush()
            os.fsync(temporary.fileno())
            shutil.copystat(path, name, follow_symlinks=False)
            os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--undo", action="store_true", help="Restore the original v2.7.4 files.")
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error("Run with sudo after quitting Open40VPN.")
    packages = list(PACKAGE_ROOT.glob("python*/site-packages/open40vpn"))
    if len(packages) != 1:
        raise RuntimeError("Expected exactly one packaged Open40VPN installation.")
    package = packages[0]
    init = package / "__init__.py"
    ensure_root_owned(init)
    if digest(init.read_bytes()) != INIT_SHA256:
        raise RuntimeError("This migration is only for the original v2.7.4 package.")
    changes = []
    # Validate both files before modifying either one.
    for patch in PATCHES:
        path = package / patch[0]
        ensure_root_owned(path)
        original = path.read_bytes()
        updated = prepare_patch(original, patch, undo=args.undo)
        if original != updated:
            changes.append((path, updated))
    for path, updated in changes:
        atomic_replace(path, updated)
    if args.undo:
        print("Original v2.7.4 development (main) checker restored.")
    else:
        print("Development now checks the development branch. Reopen Open40VPN.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError) as exc:
        raise SystemExit(f"Migration stopped: {exc}") from exc
