#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
RELEASE_DIR="${ROOT_DIR}/release"
STAGE_DIR="$(mktemp -d /tmp/slab-light-release-XXXXXX)"
RELEASE_STAGE="${STAGE_DIR}/release"
trap 'rm -rf "$STAGE_DIR"' EXIT

VERSION="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["meta"]["version"])' "${ROOT_DIR}/design/tokens.json")"
SLUG="slab-light"
SCHEME="SlabLight"
LNF_ID="org.kde.slab-light"

mkdir -p "$RELEASE_STAGE"

normalize_permissions() {
  local tree="$1"
  chmod -R u=rwX,go=rX "$tree"
  find "$tree" -type d -exec chmod 0755 {} +
  find "$tree" -type f -name "*.sh" -exec chmod 0755 {} +
  find "$tree" -type f -name "*.py" -perm -u+x -exec chmod 0755 {} +
  find "$tree" -type f ! -name "*.sh" ! -name "*.py" -exec chmod 0644 {} +
}

pack_targz() {
  local archive_name="$1"
  local stage_subdir="$2"
  shift 2

  if [[ ! -e "${stage_subdir}/LICENSE" ]]; then
    cp -f "${ROOT_DIR}/LICENSE" "${stage_subdir}/LICENSE"
  fi
  if [[ ! -e "${stage_subdir}/LICENSES" ]]; then
    cp -a "${ROOT_DIR}/LICENSES" "${stage_subdir}/LICENSES"
  fi
  set -- "$@" LICENSE LICENSES

  if find "$stage_subdir" -type l | grep -q .; then
    echo "ERROR: Symlink detected in staging dir $stage_subdir" >&2
    exit 1
  fi
  if find "$stage_subdir" \( -name "__pycache__" -o -name ".DS_Store" -o -name "*.pyc" \) | grep -q .; then
    echo "ERROR: Unclean cache/meta artifact detected in $stage_subdir" >&2
    exit 1
  fi

  normalize_permissions "$stage_subdir"
  tar --sort=name --owner=0 --group=0 --numeric-owner -C "$stage_subdir" -czf "${RELEASE_STAGE}/${archive_name}" "$@"
  echo "Packaged: ${archive_name}"
}

mkdir -p "${STAGE_DIR}/cat121"
cp -a "${ROOT_DIR}/dist/plasma/look-and-feel/${LNF_ID}/." "${STAGE_DIR}/cat121/"
pack_targz "${SLUG}-cat121-global-theme.tar.gz" "${STAGE_DIR}/cat121" metadata.json contents

mkdir -p "${STAGE_DIR}/cat104"
cp -a "${ROOT_DIR}/dist/plasma/desktoptheme/${SLUG}" "${STAGE_DIR}/cat104/${SLUG}"
pack_targz "${SLUG}-cat104-plasma-style.tar.gz" "${STAGE_DIR}/cat104" "${SLUG}"

mkdir -p "${STAGE_DIR}/cat112"
cp -f "${ROOT_DIR}/dist/color-schemes/${SCHEME}.colors" "${STAGE_DIR}/cat112/${SCHEME}.colors"
pack_targz "${SLUG}-cat112-color-scheme.tar.gz" "${STAGE_DIR}/cat112" "${SCHEME}.colors"

mkdir -p "${STAGE_DIR}/cat114"
cp -a "${ROOT_DIR}/dist/aurorae/themes/${SLUG}" "${STAGE_DIR}/cat114/${SLUG}"
pack_targz "${SLUG}-cat114-aurorae.tar.gz" "${STAGE_DIR}/cat114" "${SLUG}"

DARK_SLUG="slab-dark"
DARK_SCHEME="SlabDark"
DARK_LNF_ID="org.kde.slab-dark"

mkdir -p "${STAGE_DIR}/cat121-dark"
cp -a "${ROOT_DIR}/dist/plasma/look-and-feel/${DARK_LNF_ID}" "${STAGE_DIR}/cat121-dark/${DARK_LNF_ID}"
pack_targz "${DARK_SLUG}-cat121-global-theme.tar.gz" "${STAGE_DIR}/cat121-dark" "${DARK_LNF_ID}"

mkdir -p "${STAGE_DIR}/cat104-dark"
cp -a "${ROOT_DIR}/dist/plasma/desktoptheme/${DARK_SLUG}" "${STAGE_DIR}/cat104-dark/${DARK_SLUG}"
pack_targz "${DARK_SLUG}-cat104-plasma-style.tar.gz" "${STAGE_DIR}/cat104-dark" "${DARK_SLUG}"

mkdir -p "${STAGE_DIR}/cat112-dark"
cp -f "${ROOT_DIR}/dist/color-schemes/${DARK_SCHEME}.colors" "${STAGE_DIR}/cat112-dark/${DARK_SCHEME}.colors"
pack_targz "${DARK_SLUG}-cat112-color-scheme.tar.gz" "${STAGE_DIR}/cat112-dark" "${DARK_SCHEME}.colors"

mkdir -p "${STAGE_DIR}/cat114-dark"
cp -a "${ROOT_DIR}/dist/aurorae/themes/${DARK_SLUG}" "${STAGE_DIR}/cat114-dark/${DARK_SLUG}"
pack_targz "${DARK_SLUG}-cat114-aurorae.tar.gz" "${STAGE_DIR}/cat114-dark" "${DARK_SLUG}"

mkdir -p "${STAGE_DIR}/sddm-dark"
cp -a "${ROOT_DIR}/dist/sddm/${DARK_SLUG}" "${STAGE_DIR}/sddm-dark/${DARK_SLUG}"
pack_targz "${DARK_SLUG}-sddm-theme.tar.gz" "${STAGE_DIR}/sddm-dark" "${DARK_SLUG}"

mkdir -p "${STAGE_DIR}/sddm"
cp -a "${ROOT_DIR}/dist/sddm/${SLUG}" "${STAGE_DIR}/sddm/${SLUG}"
pack_targz "${SLUG}-sddm-theme.tar.gz" "${STAGE_DIR}/sddm" "${SLUG}"

EXTRAS_STAGE="${STAGE_DIR}/extras/${SLUG}-extras"
mkdir -p "${EXTRAS_STAGE}"
cp -a "${ROOT_DIR}/extras/." "${EXTRAS_STAGE}/"
mkdir -p "${EXTRAS_STAGE}/konsole"
cp -f "${ROOT_DIR}/dist/konsole/${SCHEME}.colorscheme" "${EXTRAS_STAGE}/konsole/${SCHEME}.colorscheme"
pack_targz "${SLUG}-extras-bundle.tar.gz" "${STAGE_DIR}/extras" "${SLUG}-extras"

BUNDLE_ROOT="${SLUG}-v${VERSION}"
mkdir -p "${STAGE_DIR}/complete/${BUNDLE_ROOT}/scripts"
cp -a "${ROOT_DIR}/dist" "${STAGE_DIR}/complete/${BUNDLE_ROOT}/dist"
cp -a "${ROOT_DIR}/extras" "${STAGE_DIR}/complete/${BUNDLE_ROOT}/extras"
cp -a "${ROOT_DIR}/LICENSES" "${STAGE_DIR}/complete/${BUNDLE_ROOT}/LICENSES"
cp -f "${ROOT_DIR}/LICENSE" "${STAGE_DIR}/complete/${BUNDLE_ROOT}/LICENSE"
cp -f "${ROOT_DIR}/scripts/setup_slab_layout.sh" "${STAGE_DIR}/complete/${BUNDLE_ROOT}/scripts/setup_slab_layout.sh"
for docfile in install.sh uninstall.sh README.md CHANGELOG.md STORE_LISTING.md LAUNCH_CHECKLIST.md; do
  if [[ -f "${ROOT_DIR}/${docfile}" ]]; then
    cp -f "${ROOT_DIR}/${docfile}" "${STAGE_DIR}/complete/${BUNDLE_ROOT}/${docfile}"
  fi
done
pack_targz "${SLUG}-v${VERSION}-complete.tar.gz" "${STAGE_DIR}/complete" "${BUNDLE_ROOT}"

for arc in "${RELEASE_STAGE}"/*.tar.gz; do
  if tar -tvzf "$arc" | grep -qE '^.{5}w|^.{8}w'; then
    echo "ERROR: Group/world-writable entry found in $arc" >&2
    exit 1
  fi
  if tar -tvzf "$arc" | grep -qE "^l|__pycache__|\.DS_Store"; then
    echo "ERROR: Forbidden entry in $arc" >&2
    exit 1
  fi
done

(
  cd "$RELEASE_STAGE"
  sha256sum *.tar.gz > SHA256SUMS.txt
)

mkdir -p "$RELEASE_DIR"
rm -f "${RELEASE_DIR}"/*.tar.gz "${RELEASE_DIR}"/*.zip "${RELEASE_DIR}"/*.plasmoid "${RELEASE_DIR}/SHA256SUMS.txt"
mv "${RELEASE_STAGE}"/* "$RELEASE_DIR"/
chmod 0644 "${RELEASE_DIR}"/*.tar.gz "${RELEASE_DIR}/SHA256SUMS.txt"

echo "All release archives and SHA256SUMS.txt verified in ${RELEASE_DIR}/"
