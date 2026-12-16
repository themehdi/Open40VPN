#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build a host-specific amd64 .deb. Does not install, publish, or touch user config.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKAGE_NAME="open40vpn"
VERSION="2.5.5"
REVISION="1"
ARCH="amd64"
DEB_VERSION="${VERSION}-${REVISION}"
DEB_FILENAME="${PACKAGE_NAME}_${DEB_VERSION}_${ARCH}.deb"
APP_LIB="/usr/lib/${PACKAGE_NAME}"
VENV_DIR="${APP_LIB}/venv"
HELPER_PATH="/usr/libexec/${PACKAGE_NAME}/vpn-helper"
PACKAGE_OPENFORTIVPN_PATH="/usr/libexec/${PACKAGE_NAME}/openfortivpn"
OPENFORTIVPN_VERSION="1.24.1"
OPENFORTIVPN_SHA256="c40d33acd97b89c2e943bfd839c19b69e5a7a5997052e2fc9a595602745c0465"
OPENFORTIVPN_URL="https://github.com/adrienverge/openfortivpn/archive/refs/tags/v${OPENFORTIVPN_VERSION}.tar.gz"

DIST="${ROOT}/dist"
STAGING="${ROOT}/build/deb-staging"
FORMAT="${1:---deb}"
[[ "$FORMAT" == --deb || "$FORMAT" == --rpm-stage ]] || { echo "Unknown build format" >&2; exit 2; }
PLUGIN_DIR=/usr/lib/ipsec/plugins
if [[ "$FORMAT" == --rpm-stage ]]; then
  STAGING="${ROOT}/build/rpm-staging"
  PLUGIN_DIR=/usr/lib64/strongswan/plugins
fi

die() {
  echo "error: $*" >&2
  exit 1
}

fetch_openfortivpn_source() {
  local dest="$1"
  OPENFORTIVPN_URL="${OPENFORTIVPN_URL}" OPENFORTIVPN_SHA256="${OPENFORTIVPN_SHA256}" \
    "$SYSTEM_PYTHON" - "$dest" <<'PY'
import hashlib
import os
import sys
import urllib.request
from pathlib import Path

url = os.environ["OPENFORTIVPN_URL"]
expected = os.environ["OPENFORTIVPN_SHA256"]
dest = Path(sys.argv[1])
dest.parent.mkdir(parents=True, exist_ok=True)
if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest() == expected:
    print(f"using cached {dest}")
    raise SystemExit(0)
print(f"downloading {url}")
urllib.request.urlretrieve(url, dest)
digest = hashlib.sha256(dest.read_bytes()).hexdigest()
if digest != expected:
    dest.unlink(missing_ok=True)
    raise SystemExit(f"openfortivpn source SHA-256 mismatch: {digest}")
print(f"verified {digest}")
PY
}

build_package_openfortivpn() {
  local tarball="${ROOT}/build/openfortivpn-src/openfortivpn-${OPENFORTIVPN_VERSION}.tar.gz"
  local srcdir="${ROOT}/build/openfortivpn-${OPENFORTIVPN_VERSION}"
  fetch_openfortivpn_source "${tarball}"
  rm -rf "${srcdir}"
  mkdir -p "${srcdir}"
  tar -xzf "${tarball}" -C "${srcdir}" --strip-components=1
  (
    cd "${srcdir}"
    if [[ ! -f configure ]]; then
      ./autogen.sh
    fi
    ./configure --prefix=/usr
    make -j"$(nproc)"
  )
  install -m 0755 "${srcdir}/openfortivpn" "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}"
  strip --strip-unneeded "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}"
  chmod 0755 "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}"
  chmod u-s,g-s,o-w "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}"
  if [[ -f "${srcdir}/LICENSE" ]]; then
    install -m 0644 "${srcdir}/LICENSE" \
      "${STAGING}/usr/share/doc/${PACKAGE_NAME}/openfortivpn.LICENSE"
  fi
  "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}" --help 2>&1 | grep -q -- '--saml-login' \
    || die "packaged openfortivpn is missing --saml-login"
}

build_package_forticlient_vid() {
  local soname="libstrongswan-fvl-forticlient-vid.so"
  local built="${ROOT}/native/fvl-forticlient-vid/${soname}"
  "${ROOT}/scripts/build-fvl-forticlient-vid.sh" build
  [[ -f "${built}" ]] || die "FortiClient compatibility plugin was not built"
  install -d -m 0755 \
    "${STAGING}${PLUGIN_DIR}" \
    "${STAGING}/usr/libexec/${PACKAGE_NAME}/plugins"
  install -m 0644 "${built}" "${STAGING}${PLUGIN_DIR}/${soname}"
  install -m 0644 "${built}" "${STAGING}/usr/libexec/${PACKAGE_NAME}/plugins/${soname}"
  if [[ -e "${STAGING}/etc/strongswan.d/charon/fvl-forticlient-vid.conf" ]]; then
    die "refusing to ship a system charon plugin conf"
  fi
}

# Use only the host distribution's interpreter and runtime library ABI.
. /etc/os-release
TARGET="${ID:-unknown}-${VERSION_ID:-unknown}"
case "$TARGET" in
  ubuntu-24.04) SYSTEM_PYTHON="/usr/bin/python3.12"; SSL_PACKAGE=libssl3; GLIB_PACKAGE=libglib2.0-0 ;;
  ubuntu-26.04) SYSTEM_PYTHON="/usr/bin/python3.14"; SSL_PACKAGE=libssl3t64; GLIB_PACKAGE=libglib2.0-0t64 ;;
  debian-13) SYSTEM_PYTHON="/usr/bin/python3.13"; SSL_PACKAGE=libssl3t64; GLIB_PACKAGE=libglib2.0-0t64 ;;
  rocky-9*|rocky-10*)
    [[ "$FORMAT" == --rpm-stage ]] || die "Use scripts/build-rpm.sh on Rocky Linux"
    SYSTEM_PYTHON=/usr/bin/python3.12
    ;;
  *) die "Unsupported build target: $TARGET" ;;
esac
if [[ "$FORMAT" == --rpm-stage ]]; then
  [[ "$TARGET" == rocky-9* || "$TARGET" == rocky-10* ]] || die "Rocky Linux required"
  [[ $(uname -m) == x86_64 ]] || die "x86_64 build required"
else
  [[ "$(dpkg --print-architecture)" == "$ARCH" ]] || die "amd64 build required"
fi
[[ -x "$SYSTEM_PYTHON" ]] || die "Missing distro Python: $SYSTEM_PYTHON"
PYTHON_MINOR="$("$SYSTEM_PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
echo "Building for $TARGET with Python $PYTHON_MINOR"

[[ "$(id -u)" -ne 0 ]] || die "do not run this build as root"
[[ -f "${ROOT}/pyproject.toml" ]] || die "run from the repository (missing pyproject.toml)"
if [[ "$FORMAT" == --deb ]]; then
  command -v dpkg-deb >/dev/null || die "dpkg-deb is required (install dpkg-dev)"
fi
command -v gcc >/dev/null || die "gcc is required to build openfortivpn"
command -v make >/dev/null || die "make is required to build openfortivpn"
command -v pkg-config >/dev/null || die "pkg-config is required to build openfortivpn"
command -v autoconf >/dev/null || die "autoconf is required to build openfortivpn"
command -v automake >/dev/null || die "automake is required to build openfortivpn"
command -v strip >/dev/null || die "strip is required to build openfortivpn"
pkg-config --exists libssl || die "libssl development files are required (install libssl-dev)"

rewrite_staging_prefix() {
  local file="$1"
  if grep -Fq "${STAGING}" "${file}"; then
    sed -i "s|${STAGING}||g" "${file}"
  fi
}

rm -rf "${STAGING}"
mkdir -p "${DIST}" \
  "${STAGING}${VENV_DIR}" \
  "${STAGING}/DEBIAN" \
  "${STAGING}/usr/bin" \
  "${STAGING}/usr/libexec/${PACKAGE_NAME}" \
  "${STAGING}/usr/share/applications" \
  "${STAGING}/usr/share/icons/hicolor/scalable/apps" \
  "${STAGING}/usr/share/polkit-1/actions" \
  "${STAGING}/usr/share/doc/${PACKAGE_NAME}"

# Distro interpreter only. PATH python3 may refer to this checkout's .venv, and
# that writes the development path into pyvenv.cfg's command= line.
env -u VIRTUAL_ENV "${SYSTEM_PYTHON}" -m venv "${STAGING}${VENV_DIR}"
VENV_PY="${STAGING}${VENV_DIR}/bin/python"
"${VENV_PY}" -m pip install --no-compile --no-deps "${ROOT}"
"${VENV_PY}" -m pip install --no-compile --only-binary=:all: -r "${ROOT}/packaging/requirements-bundle.txt"
"${VENV_PY}" -m pip check
"${VENV_PY}" -c "import keyring; import keyring.backends.SecretService; from PySide6 import QtWidgets" \
  || die "packaged venv is missing keyring Secret Service"
"${VENV_PY}" -c "from PySide6 import QtWebEngineCore, QtWebEngineWidgets" \
  || die "packaged venv is missing usable Qt WebEngine libraries"
WEBENGINE_PROCESS="${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/PySide6/Qt/libexec/QtWebEngineProcess"
[[ -x "$WEBENGINE_PROCESS" ]] || die "Qt WebEngine subprocess missing"
webengine_links="$(ldd "$WEBENGINE_PROCESS")" || die "cannot inspect Qt WebEngine subprocess"
if grep -q 'not found' <<<"$webengine_links"; then
  printf '%s\n' "$webengine_links" >&2
  die "Qt WebEngine subprocess has missing shared libraries"
fi

rm -f \
  "${STAGING}${VENV_DIR}/bin/pip" \
  "${STAGING}${VENV_DIR}/bin/pip3" \
  "${STAGING}${VENV_DIR}/bin/pip${PYTHON_MINOR}" \
  "${STAGING}${VENV_DIR}/bin/wheel" \
  "${STAGING}${VENV_DIR}/bin/open40vpn-helper" \
  "${STAGING}${VENV_DIR}/bin/open40vpn-gui" \
  "${STAGING}${VENV_DIR}/bin/activate" \
  "${STAGING}${VENV_DIR}/bin/activate.csh" \
  "${STAGING}${VENV_DIR}/bin/activate.fish" \
  "${STAGING}${VENV_DIR}/bin/Activate.ps1"
find "${STAGING}${VENV_DIR}/bin" -name 'pyside6-*' -delete
rm -rf \
  "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/pip" \
  "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/setuptools" \
  "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/pkg_resources" \
  "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/wheel"
find "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages" -maxdepth 1 -type d \( \
    -name 'pip-*' -o -name 'setuptools-*' -o -name 'wheel-*' \
  \) -exec rm -rf {} +
find "${STAGING}${VENV_DIR}" -name 'direct_url.json' -delete
find "${STAGING}${VENV_DIR}" -path '*.dist-info/RECORD' -delete
find "${STAGING}${VENV_DIR}" -type d -name 'tests' -path '*/site-packages/*' -exec rm -rf {} +
rm -rf "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/PySide6/scripts"
"${VENV_PY}" -m compileall -q "${STAGING}${VENV_DIR}/lib/python${PYTHON_MINOR}/site-packages/open40vpn"

while IFS= read -r -d '' file; do
  rewrite_staging_prefix "${file}"
done < <(find "${STAGING}${VENV_DIR}/bin" -type f -print0)
if [[ -f "${STAGING}${VENV_DIR}/pyvenv.cfg" ]]; then
  rewrite_staging_prefix "${STAGING}${VENV_DIR}/pyvenv.cfg"
fi

cat > "${STAGING}/usr/bin/${PACKAGE_NAME}" <<EOF
#!/bin/sh
exec ${VENV_DIR}/bin/python -m open40vpn "\$@"
EOF
chmod 0755 "${STAGING}/usr/bin/${PACKAGE_NAME}"

build_package_openfortivpn
build_package_forticlient_vid

{
  echo "#!${VENV_DIR}/bin/python"
  tail -n +2 "${ROOT}/packaging/libexec/vpn-helper"
} > "${STAGING}${HELPER_PATH}"
chmod 0755 "${STAGING}${HELPER_PATH}"
if [[ "$FORMAT" == --deb ]]; then
  install -m 0644 "${ROOT}/packaging/libexec/update.py" "${STAGING}/usr/libexec/${PACKAGE_NAME}/update.py"
fi

install -m 0644 "${ROOT}/packaging/polkit/com.open40vpn.policy" \
  "${STAGING}/usr/share/polkit-1/actions/com.open40vpn.policy"
if [[ "$FORMAT" == --deb ]]; then
  install -d -m 0755 "${STAGING}/usr/share/open40vpn/apparmor"
  install -m 0644 "${ROOT}/packaging/apparmor/usr.sbin.swanctl.local" \
    "${STAGING}/usr/share/open40vpn/apparmor/usr.sbin.swanctl.local"
fi
install -m 0644 "${ROOT}/packaging/desktop/open40vpn.desktop" \
  "${STAGING}/usr/share/applications/open40vpn.desktop"
install -m 0644 "${ROOT}/src/open40vpn/resources/icons/open40vpn.svg" \
  "${STAGING}/usr/share/icons/hicolor/scalable/apps/open40vpn.svg"
install -m 0644 "${ROOT}/packaging/debian/changelog" \
  "${STAGING}/usr/share/doc/${PACKAGE_NAME}/changelog.Debian"
gzip -9n -f "${STAGING}/usr/share/doc/${PACKAGE_NAME}/changelog.Debian"
install -m 0644 "${ROOT}/packaging/debian/copyright" \
  "${STAGING}/usr/share/doc/${PACKAGE_NAME}/copyright"
install -m 0644 "${ROOT}/LICENSE" \
  "${STAGING}/usr/share/doc/${PACKAGE_NAME}/LICENSE"

if [[ "$FORMAT" == --deb ]]; then
  install -m 0755 "${ROOT}/packaging/debian/postinst" "${STAGING}/DEBIAN/postinst"
  install -m 0755 "${ROOT}/packaging/debian/postrm" "${STAGING}/DEBIAN/postrm"
fi

if find "${STAGING}" \( \
    -name '.git' -o -name '.venv' -o -name 'profiles.json' -o \
    -name '*.pem' -o -name '*.key' -o -name '.env' -o \
    -name 'fvl-forticlient-vid.conf' \
  \) -print -quit | grep -q .; then
  die "staging directory contains forbidden files"
fi

if grep -RIn --binary-files=without-match \
    '/home/mwi/Development/open40vpn' \
    "${STAGING}/usr/bin" \
    "${STAGING}/usr/libexec" \
    "${STAGING}${VENV_DIR}/bin" \
    "${STAGING}${VENV_DIR}/pyvenv.cfg"; then
  die "staging still contains the development checkout path"
fi

if [[ "$FORMAT" == --rpm-stage ]]; then
  rm -rf "${STAGING}/DEBIAN"
  find "${STAGING}" -type d -exec chmod 0755 {} +
  find "${STAGING}" -type f -exec chmod u+rw,go+r,go-w,u-s,g-s {} +
  exit 0
fi

INSTALLED_SIZE="$(python3 - "${STAGING}" <<'PY'
import sys
from pathlib import Path

root = Path(sys.argv[1])
total = 0
for path in root.rglob("*"):
    if not path.is_file():
        continue
    if "DEBIAN" in path.parts:
        continue
    total += path.stat().st_size
print((total + 1023) // 1024)
PY
)"
if [[ -z "${INSTALLED_SIZE}" || "${INSTALLED_SIZE}" -lt 10000 ]]; then
  die "installed size looks wrong: ${INSTALLED_SIZE:-empty}"
fi
awk -v size="${INSTALLED_SIZE}" -v target="$TARGET" -v py="python$PYTHON_MINOR" \
    -v ssl="$SSL_PACKAGE" -v glib="$GLIB_PACKAGE" '
  /^Architecture:/ { print; print "Installed-Size: " size; print "X-Open40VPN-Target: " target; next }
  /^Depends:/ {
    sub(/python3\.12,/, py ",")
    sub(/libssl3,/, ssl ",")
    sub(/libglib2\.0-0,/, glib ",")
    if (target != "ubuntu-24.04") $0 = $0 ", systemd-resolved"
  }
  { print }
' "${ROOT}/packaging/debian/control" > "${STAGING}/DEBIAN/control"
# Reject accidental cross-distro installation, even via direct apt/dpkg.
cat > "${STAGING}/DEBIAN/preinst" <<EOF
#!/bin/sh
set -e
. /etc/os-release
if [ "\${ID:-unknown}-\${VERSION_ID:-unknown}" != "$TARGET" ]; then
  echo "This Open40VPN package was built for $TARGET." >&2
  exit 1
fi
EOF
chmod 0755 "${STAGING}/DEBIAN/preinst"
chmod 0644 "${STAGING}/DEBIAN/control"

find "${STAGING}" -type d -exec chmod 0755 {} +
find "${STAGING}" -type f -exec chmod u+rw,go+r,go-w {} +
chmod 0755 \
  "${STAGING}/usr/bin/${PACKAGE_NAME}" \
  "${STAGING}${HELPER_PATH}" \
  "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}" \
  "${STAGING}/DEBIAN/postinst" \
  "${STAGING}/DEBIAN/postrm"
find "${STAGING}${VENV_DIR}/bin" -type f -exec chmod 0755 {} +
chmod u-s,g-s,o-w "${STAGING}${HELPER_PATH}" "${STAGING}${PACKAGE_OPENFORTIVPN_PATH}"
chmod o-w "${STAGING}/usr/share/polkit-1/actions/com.open40vpn.policy"

OUT="${DIST}/${DEB_FILENAME}"
rm -f "${OUT}"
dpkg-deb --root-owner-group -Zxz --build "${STAGING}" "${OUT}"

echo "${OUT}"
sha256sum "${OUT}"
dpkg-deb -I "${OUT}"
