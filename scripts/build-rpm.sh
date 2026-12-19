#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Build a host-specific Fedora or Rocky Linux x86_64 RPM. Does not install, publish, or touch user config.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACKAGE_NAME="open40vpn"
APP_LIB="/usr/lib/${PACKAGE_NAME}"
VENV_DIR="${APP_LIB}/venv"
HELPER_PATH="/usr/libexec/${PACKAGE_NAME}/vpn-helper"
PACKAGE_OPENFORTIVPN_PATH="/usr/libexec/${PACKAGE_NAME}/openfortivpn"
OPENFORTIVPN_VERSION="1.24.1"
OPENFORTIVPN_SHA256="c40d33acd97b89c2e943bfd839c19b69e5a7a5997052e2fc9a595602745c0465"
OPENFORTIVPN_URL="https://github.com/adrienverge/openfortivpn/archive/refs/tags/v${OPENFORTIVPN_VERSION}.tar.gz"

DIST="${ROOT}/dist"
STAGING="${ROOT}/build/rpm-staging"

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

build_package_gateway_vid() {
  local soname="libstrongswan-fvl-gateway-vid.so"
  local built="${ROOT}/native/fvl-gateway-vid/${soname}"
  local srpm expected source_dir
  if [[ "$ID" == rocky ]]; then
    source_dir="$(bash "$ROOT/scripts/fetch-rpm-strongswan.sh")"
  else
    expected="$(rpm -q --qf '%{SOURCERPM}' strongswan)"
    [[ "$expected" == strongswan-*.src.rpm ]] || die "Cannot determine matching strongSwan SRPM"
    local top="${ROOT}/build/fedora-strongswan"
    rm -rf "$top"
    mkdir -p "$top"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
    (cd "$top" && dnf download --source "$(rpm -q --qf '%{NAME}-%{VERSION}-%{RELEASE}' strongswan)")
    srpm="$top/$expected"
    [[ -f "$srpm" ]] || die "Exact installed strongSwan source RPM unavailable"
    local sig
    sig="$(rpmkeys --checksig --verbose "$srpm")" || die "Source RPM signature check failed"
    grep -Eiq 'signature.*: OK' <<<"$sig" || die "Source RPM lacks a trusted signature"
    rpm -i --define "_topdir $top" "$srpm"
    rpmbuild -bp --nodeps --define "_topdir $top" "$top/SPECS/strongswan.spec"
    source_dir="$(find "$top/BUILD" -type d -path '*/src/libcharon' -print -quit)"
    [[ -n "$source_dir" ]] || die "Patched strongSwan source was not prepared"
    source_dir="${source_dir%/src/libcharon}"
  fi
  local libs='-L/usr/lib64/strongswan -l:libcharon.so.0 -l:libstrongswan.so.0'
  if [[ "$ID" == rocky ]]; then
    libs='-L/usr/lib64/strongswan -Wl,-rpath,/usr/lib64/strongswan -l:libcharon.so.0 -l:libstrongswan.so.0'
  fi
  make -C "${ROOT}/native/fvl-gateway-vid" clean
  make -C "${ROOT}/native/fvl-gateway-vid" SS_SRC="$source_dir" \
    STRONGSWAN_VERSION="$(rpm -q --qf '%{VERSION}' strongswan)" \
    IPSEC_LIBDIR=/usr/lib64/strongswan \
    LIBS="$libs"
  install -d "${STAGING}/usr/lib64/strongswan/plugins" "${STAGING}/usr/libexec/open40vpn/plugins"
  install -m 0644 "$built" "${STAGING}/usr/lib64/strongswan/plugins/$soname"
  install -m 0644 "$built" "${STAGING}/usr/libexec/open40vpn/plugins/$soname"
  IPSEC_LIBDIR=/usr/lib64/strongswan bash "${ROOT}/scripts/check-fvl-gateway-vid-symbols.sh" "$built"
}

. /etc/os-release
case "${ID:-}-${VERSION_ID:-}" in
  fedora-44)
    SYSTEM_PYTHON=/usr/bin/python3
    ;;
  rocky-9|rocky-9.*|rocky-10|rocky-10.*)
    SYSTEM_PYTHON=/usr/bin/python3.12
    ROCKY_MAJOR="${VERSION_ID%%.*}"
    ;;
  *) die "RPM build targets Fedora 44 or Rocky Linux 9/10 only" ;;
esac
[[ "$(uname -m)" == x86_64 && "$EUID" -ne 0 ]] || die "Build as a non-root x86_64 user"
PYTHON_MINOR="$("$SYSTEM_PYTHON" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
VERSION="$("$SYSTEM_PYTHON" -c 'import sys, tomllib; print(tomllib.load(open(sys.argv[1], "rb"))["project"]["version"])' "$ROOT/pyproject.toml")"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || die "Unexpected project version"
STRONGSWAN_EVR="$(rpm -q --qf '%{EPOCHNUM}:%{VERSION}-%{RELEASE}' strongswan)"
for cmd in rpmbuild rpmkeys gcc make pkg-config autoconf automake strip dnf; do
  command -v "$cmd" >/dev/null || die "Missing build tool: $cmd"
done
pkg-config --exists libssl || die "Install openssl-devel"
rewrite_staging_prefix() {
  local file="$1"
  if grep -Fq "${STAGING}" "${file}"; then
    sed -i "s|${STAGING}||g" "${file}"
  fi
}

rm -rf "${STAGING}"
mkdir -p "${DIST}" \
  "${STAGING}${VENV_DIR}" \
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
"${VENV_PY}" -m pip install --no-cache-dir --no-compile --no-deps "${ROOT}"
"${VENV_PY}" -m pip install --no-cache-dir --no-compile --only-binary=:all: -r "${ROOT}/packaging/requirements-bundle.txt"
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
build_package_gateway_vid

{
  echo "#!${VENV_DIR}/bin/python"
  tail -n +2 "${ROOT}/packaging/libexec/vpn-helper"
} > "${STAGING}${HELPER_PATH}"
chmod 0755 "${STAGING}${HELPER_PATH}"
install -m 0644 "${ROOT}/packaging/libexec/update.py" "${STAGING}/usr/libexec/${PACKAGE_NAME}/update.py"

install -m 0644 "${ROOT}/packaging/polkit/com.open40vpn.policy" \
  "${STAGING}/usr/share/polkit-1/actions/com.open40vpn.policy"
install -m 0644 "${ROOT}/packaging/desktop/open40vpn.desktop" \
  "${STAGING}/usr/share/applications/open40vpn.desktop"
install -m 0644 "${ROOT}/src/open40vpn/resources/icons/open40vpn.svg" \
  "${STAGING}/usr/share/icons/hicolor/scalable/apps/open40vpn.svg"
install -m 0644 "${ROOT}/LICENSE" \
  "${STAGING}/usr/share/doc/${PACKAGE_NAME}/LICENSE"
install -m 0644 "${ROOT}/NOTICE" \
  "${STAGING}/usr/share/doc/${PACKAGE_NAME}/NOTICE"

if find "${STAGING}" \( \
    -name '.git' -o -name '.venv' -o -name 'profiles.json' -o \
    -name '*.pem' -o -name '*.key' -o -name '.env' -o \
    -name 'fvl-gateway-vid.conf' \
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

# Build only private application payload. No maintainer scripts, no service changes.
find "$STAGING" -type d -exec chmod 0755 {} +
find "$STAGING" -type f -exec chmod u+rw,go+r,go-w,u-s,g-s {} +
# Include the packaged unprivileged native updater in every RPM.
top="$ROOT/build/rpmbuild"
mkdir -p "$top"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
if [[ "$ID" == rocky ]]; then
  # Build a Rocky-major-specific release RPM.
  tar -C "$STAGING" -czf "$top/SOURCES/open40vpn-stage.tar.gz" usr
  rpmbuild -bb "$ROOT/packaging/rpm/open40vpn-rocky.spec" \
    --define "_topdir $top" --define "app_version $VERSION" \
    --define "rocky_major $ROCKY_MAJOR" --define "strongswan_evr $(rpm -q --qf '%{EVR}' strongswan)"
  out="$top/RPMS/x86_64/open40vpn-$VERSION-1.el$ROCKY_MAJOR.x86_64.rpm"
else
  rpmbuild -bb "$ROOT/packaging/rpm/open40vpn.spec" \
    --define "_topdir $top" --define "app_version $VERSION" \
    --define "payload_dir $STAGING" --define "ss_evr $STRONGSWAN_EVR" \
    --define "python_minor $PYTHON_MINOR"
  out="$top/RPMS/x86_64/open40vpn-$VERSION-1.fc44.x86_64.rpm"
fi
[[ "$(rpm -q --qf '%{EPOCHNUM}:%{VERSION}-%{RELEASE}' strongswan)" == "$STRONGSWAN_EVR" ]] || die "strongSwan changed during build"
[[ -f "$out" ]] || die "Expected RPM not produced"
install -m 0644 "$out" "$DIST/"
rpm -qpl "$out"
rpm -qpR "$out"
(cd "$DIST" && sha256sum "$(basename "$out")" > "$(basename "$out").sha256")
echo "$DIST/$(basename "$out")"
