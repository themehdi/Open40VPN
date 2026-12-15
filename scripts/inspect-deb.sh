#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Fail closed if a built .deb contains credentials, research binaries, or private keys.
set -euo pipefail

DEB="${1:-}"
die() { echo "error: $*" >&2; exit 1; }

[[ -n "${DEB}" && -f "${DEB}" ]] || die "usage: $0 package.deb"
command -v dpkg-deb >/dev/null || die "dpkg-deb is required"

LIST="$(dpkg-deb -c "${DEB}")"
INFO="$(dpkg-deb -I "${DEB}")"

echo "${INFO}"
echo "${LIST}" | awk '{print $6}' | sed 's|^\./||' | sort

forbidden_names='(\.research-binaries|license-info\.raw|profiles\.json|\.pem$|\.key$|id_rsa|id_ed25519|FortiClient\.exe|forticlientsslvpn|/opt/FortiClient|\.har$|\.pcap|\.cap$|github.token|APT_SIGNING_KEY)'
if echo "${LIST}" | grep -Ei "${forbidden_names}"; then
  die "package contains a forbidden path"
fi

if echo "${INFO}${LIST}" | grep -Ei 'BEGIN (PGP|RSA|OPENSSH) PRIVATE KEY'; then
  die "package metadata lists private-key material"
fi

python3 - "${DEB}" <<'PY'
import re
import subprocess
import sys
import tarfile

deb = sys.argv[1]

# Match actual serialized credentials, not parser constants, documentation,
# token-prefix strings or source code that references forbidden filenames.
patterns = (
    re.compile(
        rb"(?m)^-----BEGIN (?:PGP PRIVATE KEY BLOCK|(?:RSA |DSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY)-----\r?$"
    ),
    re.compile(rb"(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{30,}(?![A-Za-z0-9_])"),
    re.compile(rb"(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{50,}(?![A-Za-z0-9_])"),
)
listing = subprocess.check_output(["dpkg-deb", "-c", deb], text=True)
lower_names = listing.lower()
for token in ("tokenid=", "fct uid", "svpn cookie", "samlresponse"):
    if token in lower_names:
        raise SystemExit(f"package listing looks like it contains {token}")
def scan(archive):
    for member in archive:
        name = member.name.lower()
        if any(part in name for part in ("profiles.json", "license-info.raw", ".research-binaries")):
            raise SystemExit(f"forbidden member {member.name}")
        if not member.isfile():
            continue
        # Scan every regular file, including third-party dependencies, in
        # bounded chunks. Preserve overlap for patterns crossing boundaries.
        extracted = archive.extractfile(member)
        if extracted is None:
            continue
        tail = b""
        while chunk := extracted.read(1024 * 1024):
            blob = tail + chunk
            if any(pattern.search(blob) for pattern in patterns):
                raise SystemExit(f"{member.name} contains forbidden credential material")
            tail = blob[-512:]
for option in ("--fsys-tarfile", "--ctrl-tarfile"):
    with subprocess.Popen(["dpkg-deb", option, deb], stdout=subprocess.PIPE) as proc:
        try:
            with tarfile.open(fileobj=proc.stdout, mode="r|*") as archive:
                scan(archive)
        except BaseException:
            proc.kill()
            raise
        # Drain remaining tar padding before checking the producer.
        proc.stdout.read()
        if proc.wait():
            raise SystemExit(f"dpkg-deb {option} failed")
print("package inspection passed")
PY
