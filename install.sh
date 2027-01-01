#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
  echo "ERROR: Do not run install.sh with sudo or as root. Slab Light installs strictly to your user directory by default." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DIST_DIR="${SCRIPT_DIR}/dist"
EXTRAS_DIR="${SCRIPT_DIR}/extras"
SCRIPTS_DIR="${SCRIPT_DIR}/scripts"

VERSION="1.2.9"
SLUG="slab-light"
SCHEME="SlabLight"
PROFILE_NAME="Slab Light.profile"
LNF_ID="org.kde.slab-light"
DARK_SLUG="slab-dark"
DARK_SCHEME="SlabDark"
DARK_PROFILE_NAME="Slab Dark.profile"
DARK_LNF_ID="org.kde.slab-dark"
DEFAULT_PREFIX="${XDG_DATA_HOME:-$HOME/.local/share}"
PREFIX="$DEFAULT_PREFIX"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}"
BACKUP_ROOT="${STATE_DIR}/slab-light/backups"
BASELINE_DIR="${BACKUP_ROOT}/baseline"
CUSTOM_PREFIX=0
DRY_RUN=0
APPLY=1
NO_APPLY=0
WITH_EXTRAS=0
NO_EXTRAS=0
WITH_GTK_CSS=0
WITH_SDDM=0
NO_SDDM_THEME=0
NO_LAYOUT=0
NO_FONTS=0
FONTS_OK=0
BUNDLED_FONTS_COPIED=0
RESET_LAYOUT=1
FORCE_LIVE_SESSION=0
THEME_MODE="light"
MODE_LIGHT=0
MODE_DARK=0
LAST_BACKUP_DIR=""
CLEANUP_TMP=()

cleanup_tmp() {
  local _t
  if [[ ${#CLEANUP_TMP[@]} -gt 0 ]]; then
    for _t in "${CLEANUP_TMP[@]}"; do
      [[ -n "$_t" ]] && rm -rf "$_t" 2>/dev/null || true
    done
  fi
}
trap cleanup_tmp EXIT

usage() {
  cat <<EOF
Slab KDE (slab-light / slab-dark) v${VERSION} - Neo-Brutalism KDE Plasma 6 Installer
Author: Rohan Gadakh | Zero-Sudo Safe User Install

Usage:
  ./install.sh [OPTIONS]

Running ./install.sh with no flags installs both Light and Dark assets, copies bundled
fonts and refreshes fc-cache, saves an immutable pre-Slab backup snapshot, applies the
selected theme with Breeze cursors, and cleanly rebuilds the primary-screen top bar and
floating centered dock.

Options:
  --light               Select and apply Slab Light (non-interactive default)
  --dark                Select and apply Slab Dark
  --prefix <dir>        Install under custom XDG data prefix (default: ~/.local/share)
  --no-apply            Copy files only without changing the active Plasma session
  --keep-layout         Keep existing Plasma panels untouched instead of rebuilding them
  --no-layout           Alias for --keep-layout
  --with-extras         Also install Kate syntax theme, Kitty config, and Alacritty config
  --no-extras           Skip Konsole profile, Fastfetch config, and terminal/editor extras
  --with-gtk-css        Opt-in: install GTK3/GTK4 Neo-Brutalist bordered CSS override (creates .bak backup)
  --no-sddm-theme       Default: skip system-wide SDDM login theme (100% zero-sudo user install)
  --with-sddm           Explicit opt-in: install SDDM login theme to /usr/share/sddm/themes (uses sudo)
  --no-fonts            Skip font availability checks and tips
  --force-live-session  Apply to the live D-Bus session even when HOME is redirected (sandbox guard override)
  --dry-run             Print planned backups, copies, and KDE commands without modifying files
  -h, --help            Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --light)
      MODE_LIGHT=1
      THEME_MODE="light"
      shift
      ;;
    --dark)
      MODE_DARK=1
      THEME_MODE="dark"
      shift
      ;;
    --prefix)
      if [[ $# -lt 2 || -z "${2:-}" || "${2}" == -* ]]; then
        echo "ERROR: --prefix requires a directory argument (got: ${2:-<missing>})" >&2
        usage >&2
        exit 2
      fi
      PREFIX="$2"
      CUSTOM_PREFIX=1
      shift 2
      ;;
    --apply)
      APPLY=1
      NO_APPLY=0
      shift
      ;;
    --no-apply)
      APPLY=0
      NO_APPLY=1
      shift
      ;;
    --with-extras)
      WITH_EXTRAS=1
      shift
      ;;
    --no-extras)
      NO_EXTRAS=1
      shift
      ;;
    --with-gtk-css)
      WITH_GTK_CSS=1
      shift
      ;;
    --no-sddm-theme)
      NO_SDDM_THEME=1
      shift
      ;;
    --with-sddm)
      WITH_SDDM=1
      shift
      ;;
    --keep-layout|--no-layout)
      NO_LAYOUT=1
      RESET_LAYOUT=0
      shift
      ;;
    --reset-layout)
      NO_LAYOUT=0
      RESET_LAYOUT=1
      shift
      ;;
    --no-fonts)
      NO_FONTS=1
      shift
      ;;
    --force-live-session)
      FORCE_LIVE_SESSION=1
      shift
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "ERROR: Unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ "$WITH_EXTRAS" -eq 1 && "$NO_EXTRAS" -eq 1 ]]; then
  echo "ERROR: --with-extras and --no-extras are mutually exclusive." >&2
  usage >&2
  exit 2
fi
if [[ "$WITH_SDDM" -eq 1 && "$NO_SDDM_THEME" -eq 1 ]]; then
  echo "ERROR: --with-sddm and --no-sddm-theme are mutually exclusive." >&2
  usage >&2
  exit 2
fi
if [[ "$MODE_LIGHT" -eq 1 && "$MODE_DARK" -eq 1 ]]; then
  echo "ERROR: --light and --dark are mutually exclusive." >&2
  usage >&2
  exit 2
fi
if [[ "$NO_SDDM_THEME" -eq 1 ]]; then
  WITH_SDDM=0
fi

if [[ "$CUSTOM_PREFIX" -eq 1 ]]; then
  CONFIG_DIR="${PREFIX}/.config"
fi
GTK_STATE_DIR="${STATE_DIR}"
if [[ "$CUSTOM_PREFIX" -eq 1 ]]; then
  GTK_STATE_DIR="${PREFIX}/.local/state"
fi

canonical_path() {
  local p="$1"
  if command -v readlink >/dev/null 2>&1; then
    readlink -f "$p" 2>/dev/null || printf '%s\n' "$p"
  elif command -v realpath >/dev/null 2>&1; then
    realpath "$p" 2>/dev/null || printf '%s\n' "$p"
  else
    printf '%s\n' "$p"
  fi
}

IS_SANDBOX_HOME=0
if [[ "$FORCE_LIVE_SESSION" -eq 0 ]]; then
  REAL_HOME="$(getent passwd "$(id -un)" 2>/dev/null | cut -d: -f6 || true)"
  if [[ -n "$REAL_HOME" ]]; then
    CANON_REAL_HOME="$(canonical_path "$REAL_HOME")"
    CANON_HOME="$(canonical_path "${HOME:-}")"
    if [[ "$CANON_HOME" != "$CANON_REAL_HOME" ]]; then
      IS_SANDBOX_HOME=1
    else
      _home_prefix="${CANON_REAL_HOME%/}"
      for _xdg_var in XDG_CONFIG_HOME XDG_DATA_HOME XDG_STATE_HOME XDG_CACHE_HOME; do
        _xdg_val="${!_xdg_var:-}"
        if [[ -n "$_xdg_val" ]]; then
          _canon_xdg="$(canonical_path "$_xdg_val")"
          case "$_canon_xdg" in
            "$CANON_REAL_HOME"|"${_home_prefix}/"*) ;;
            *) IS_SANDBOX_HOME=1; break ;;
          esac
        fi
      done
    fi
  fi
fi

if [[ "$WITH_SDDM" -eq 1 && ( "$CUSTOM_PREFIX" -eq 1 || "$IS_SANDBOX_HOME" -eq 1 ) ]]; then
  echo "ERROR: --with-sddm modifies system-wide /usr/share/sddm and /etc/sddm.conf.d and cannot be used with --prefix or a sandboxed HOME/XDG environment." >&2
  exit 2
fi

if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
  if [[ "${KDE_SESSION_VERSION:-}" == "5" ]]; then
    echo "ERROR: Slab KDE requires KDE Plasma 6.2+ (Qt 6.7+). Detected Plasma 5 or missing Plasma 6 tools - aborting safely without modifying your system." >&2
    exit 1
  fi
  if [[ "$DRY_RUN" -eq 0 ]] && ! command -v kwriteconfig6 >/dev/null 2>&1 && ! command -v kpackagetool6 >/dev/null 2>&1; then
    if command -v kwriteconfig5 >/dev/null 2>&1 || command -v plasmashell >/dev/null 2>&1; then
      echo "ERROR: Slab KDE requires KDE Plasma 6.2+ (Qt 6.7+). Detected Plasma 5 or missing Plasma 6 tools - aborting safely without modifying your system." >&2
      exit 1
    fi
  fi
fi

run_cmd() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

run_quiet() {
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] $*"
  else
    "$@" >/dev/null 2>&1 || true
  fi
}

copy_tree() {
  local src="$1"
  local dst="$2"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] install tree: $src -> $dst"
    return 0
  fi
  rm -rf "$dst"
  mkdir -p "$(dirname "$dst")"
  cp -a "$src" "$dst"
}

copy_file() {
  local src="$1"
  local dst="$2"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] install file: $src -> $dst"
    return 0
  fi
  mkdir -p "$(dirname "$dst")"
  cp -f "$src" "$dst"
}

remove_path() {
  local target="$1"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] rm -rf $target"
    return 0
  fi
  rm -rf "$target" 2>/dev/null || true
}

preflight() {
  local missing=()
  local req
  local required=(
    "${DIST_DIR}/plasma/look-and-feel/${LNF_ID}"
    "${DIST_DIR}/plasma/look-and-feel/${DARK_LNF_ID}"
    "${DIST_DIR}/plasma/desktoptheme/${SLUG}"
    "${DIST_DIR}/plasma/desktoptheme/${DARK_SLUG}"
    "${DIST_DIR}/aurorae/themes/${SLUG}"
    "${DIST_DIR}/aurorae/themes/${DARK_SLUG}"
    "${DIST_DIR}/icons/slab-icons-light"
    "${DIST_DIR}/icons/slab-icons-dark"
    "${DIST_DIR}/kwin/tabbox/${SLUG}"
    "${DIST_DIR}/kwin/tabbox/${DARK_SLUG}"
    "${DIST_DIR}/kwin/scripts/slab-krunner-pos"
    "${DIST_DIR}/kwin/scripts/slab-window-gaps"
    "${DIST_DIR}/color-schemes/${SCHEME}.colors"
    "${DIST_DIR}/color-schemes/${DARK_SCHEME}.colors"
    "${DIST_DIR}/konsole/${SCHEME}.colorscheme"
    "${DIST_DIR}/konsole/${DARK_SCHEME}.colorscheme"
    "${DIST_DIR}/wallpapers/${SCHEME}"
    "${DIST_DIR}/wallpapers/${DARK_SCHEME}"
    "${DIST_DIR}/Kvantum/${SCHEME}"
    "${DIST_DIR}/Kvantum/${DARK_SCHEME}"
    "${DIST_DIR}/plasmoids/org.kde.slab.island"
    "${DIST_DIR}/plasmoids/org.kde.slab.deck"
    "${DIST_DIR}/plasmoids/org.kde.slab.pager"
    "${DIST_DIR}/plasmoids/org.kde.slab.hub"
    "${DIST_DIR}/plasmoids/org.kde.slab.widget.clock"
    "${DIST_DIR}/plasmoids/org.kde.slab.widget.notes"
    "${DIST_DIR}/plasmoids/org.kde.slab.widget.media"
    "${DIST_DIR}/plasmoids/org.kde.slab.widget.timer"
  )
  if [[ "$NO_EXTRAS" -eq 0 ]]; then
    required+=("${EXTRAS_DIR}/konsole/${PROFILE_NAME}" "${EXTRAS_DIR}/fastfetch/${SLUG}.jsonc" "${EXTRAS_DIR}/konsole/${DARK_PROFILE_NAME}" "${EXTRAS_DIR}/fastfetch/${DARK_SLUG}.jsonc")
  fi
  if [[ "$WITH_EXTRAS" -eq 1 ]]; then
    required+=("${EXTRAS_DIR}/kate/${SLUG}.theme" "${EXTRAS_DIR}/kitty/${SLUG}.conf" "${EXTRAS_DIR}/alacritty/${SLUG}.toml" "${EXTRAS_DIR}/kate/${DARK_SLUG}.theme" "${EXTRAS_DIR}/kitty/${DARK_SLUG}.conf" "${EXTRAS_DIR}/alacritty/${DARK_SLUG}.toml")
  fi
  if [[ "$WITH_GTK_CSS" -eq 1 ]]; then
    required+=("${EXTRAS_DIR}/gtk/${SLUG}-override.css" "${EXTRAS_DIR}/gtk/${DARK_SLUG}-override.css")
  fi
  if [[ "$APPLY" -eq 1 && "$NO_LAYOUT" -eq 0 ]]; then
    required+=("${SCRIPTS_DIR}/setup_slab_layout.sh")
  fi
  if [[ "$WITH_SDDM" -eq 1 ]]; then
    required+=("${DIST_DIR}/sddm/${SLUG}" "${DIST_DIR}/sddm/${DARK_SLUG}")
  fi
  for req in "${required[@]}"; do
    if [[ ! -e "$req" ]]; then
      missing+=("$req")
    fi
  done
  if [[ ${#missing[@]} -gt 0 ]]; then
    echo "ERROR: Slab Light source tree is incomplete; nothing was installed." >&2
    echo "       Run python3 scripts/build_all.py first, then retry." >&2
    for req in "${missing[@]}"; do
      echo "  missing: $req" >&2
    done
    exit 1
  fi
}

check_fonts() {
  if [[ "$NO_FONTS" -eq 1 ]]; then
    return 0
  fi
  if ! command -v fc-list >/dev/null 2>&1; then
    return 0
  fi
  local fc_families
  fc_families="$(fc-list : family 2>/dev/null || true)"
  local missing=()
  local fam
  for fam in "Plus Jakarta Sans" "JetBrains Mono"; do
    if ! grep -qiF "$fam" <<< "$fc_families"; then
      missing+=("$fam")
    fi
  done
  if [[ ${#missing[@]} -gt 0 ]]; then
    FONTS_OK=0
    echo "Font check: missing fonts used by ${ACTIVE_LABEL}: ${missing[*]}"
    echo "  Bundled shared fonts live in ${PREFIX}/fonts/${SLUG}; run fc-cache -f ${PREFIX}/fonts if they are not detected."
    echo "  Tip (Fedora): sudo dnf install jetbrains-mono-fonts"
    echo "  Tip (Arch):   sudo pacman -S ttf-jetbrains-mono"
    echo "  Tip (Ubuntu): sudo apt install fonts-jetbrains-mono"
  else
    FONTS_OK=1
    echo "Font check: Plus Jakarta Sans and JetBrains Mono detected."
  fi
}

backup_into() {
  local target="$1"
  local origin="$2"
  local ts="$3"
  local backed_list=()
  local rel src dst
  mkdir -p "$target"
  for rel in "${BACKUP_FILES[@]}"; do
    src="${CONFIG_DIR}/${rel}"
    if [[ -f "$src" ]]; then
      dst="${target}/${rel}"
      mkdir -p "$(dirname "$dst")"
      cp -a "$src" "$dst"
      backed_list+=("$rel")
    fi
  done
  python3 - "$target" "$ts" "$origin" "$VERSION" "${backed_list[@]}" <<'PY'
import json, sys
from pathlib import Path

bdir = Path(sys.argv[1])
ts = sys.argv[2]
origin = sys.argv[3]
version = sys.argv[4]
items = sys.argv[5:]
payload = {
    "timestamp": ts,
    "version": version,
    "origin": origin,
    "files": items,
}
(bdir / "manifest.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
PY
}

create_backup() {
  local ts backup_dir origin
  ts="$(date +%Y%m%d-%H%M%S)"
  backup_dir="${BACKUP_ROOT}/${ts}"
  local n=0
  while [[ -e "$backup_dir" ]]; do
    n=$((n + 1))
    backup_dir="${BACKUP_ROOT}/${ts}-${n}"
  done
  origin="reinstall"
  if [[ ! -f "${BASELINE_DIR}/manifest.json" ]]; then
    origin="pre-slab"
  fi
  if [[ "$DRY_RUN" -eq 1 ]]; then
    LAST_BACKUP_DIR="$backup_dir"
    echo "[dry-run] create ${origin} backup snapshot at ${backup_dir}/ with manifest.json"
    if [[ ! -f "${BASELINE_DIR}/manifest.json" ]]; then
      echo "[dry-run] write immutable pre-Slab baseline at ${BASELINE_DIR}/ (once only)"
    fi
    return 0
  fi
  if [[ ! -f "${BASELINE_DIR}/manifest.json" ]]; then
    backup_into "$BASELINE_DIR" "pre-slab" "$ts"
  fi
  backup_into "$backup_dir" "$origin" "$ts"
  LAST_BACKUP_DIR="$backup_dir"
  echo "Saved ${origin} config backup snapshot to ${backup_dir}"
  if [[ -f "${BASELINE_DIR}/manifest.json" ]]; then
    echo "Immutable pre-Slab baseline: ${BASELINE_DIR}"
  fi
}

BACKUP_FILES=(
  "kdeglobals"
  "kwinrc"
  "kglobalshortcutsrc"
  "plasmarc"
  "plasmashellrc"
  "plasma-org.kde.plasma.desktop-appletsrc"
  "ksplashrc"
  "kscreenlockerrc"
  "Kvantum/kvantum.kvconfig"
  "konsolerc"
  "fastfetch/config.jsonc"
  "kcminputrc"
  "krunnerrc"
  "plasmanotifyrc"
  "plasmaparc"
  "gtk-3.0/gtk.css"
  "gtk-4.0/gtk.css"
)

preflight

if [[ "$MODE_LIGHT" -eq 0 && "$MODE_DARK" -eq 0 && "$APPLY" -eq 1 && "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && -t 0 ]]; then
  echo "Select Slab KDE variant to apply:"
  echo "  1) Slab Light (Warm Risograph Paper, default)"
  echo "  2) Slab Dark (Warm Obsidian)"
  printf "Choice [1/2]: "
  read -r _slab_choice || _slab_choice=""
  if [[ "${_slab_choice}" == "2" || "${_slab_choice,,}" == "dark" ]]; then
    THEME_MODE="dark"
  else
    THEME_MODE="light"
  fi
fi

if [[ "$THEME_MODE" == "dark" ]]; then
  ACTIVE_SLUG="$DARK_SLUG"
  ACTIVE_SCHEME="$DARK_SCHEME"
  ACTIVE_PROFILE="$DARK_PROFILE_NAME"
  ACTIVE_LNF="$DARK_LNF_ID"
  ACTIVE_ICONS="slab-icons-dark"
  ACTIVE_CURSOR="breeze_cursors"
  ACTIVE_LABEL="Slab Dark"
  ACTIVE_WALL_DEFAULT="slab-dark-editorial-4k.png"
else
  ACTIVE_SLUG="$SLUG"
  ACTIVE_SCHEME="$SCHEME"
  ACTIVE_PROFILE="$PROFILE_NAME"
  ACTIVE_LNF="$LNF_ID"
  ACTIVE_ICONS="slab-icons-light"
  ACTIVE_CURSOR="Breeze_Light"
  ACTIVE_LABEL="Slab Light"
  ACTIVE_WALL_DEFAULT="slab-light-editorial-4k.png"
fi

echo "Installing ${ACTIVE_LABEL} (${ACTIVE_SLUG}) v${VERSION} to ${PREFIX} ..."

if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
  create_backup
fi

copy_tree "${DIST_DIR}/plasma/look-and-feel/${LNF_ID}" "${PREFIX}/plasma/look-and-feel/${LNF_ID}"
if [[ -d "${DIST_DIR}/plasma/look-and-feel/${DARK_LNF_ID}" ]]; then
  copy_tree "${DIST_DIR}/plasma/look-and-feel/${DARK_LNF_ID}" "${PREFIX}/plasma/look-and-feel/${DARK_LNF_ID}"
fi
copy_file "${DIST_DIR}/color-schemes/${SCHEME}.colors" "${PREFIX}/color-schemes/${SCHEME}.colors"
if [[ -f "${DIST_DIR}/color-schemes/${DARK_SCHEME}.colors" ]]; then
  copy_file "${DIST_DIR}/color-schemes/${DARK_SCHEME}.colors" "${PREFIX}/color-schemes/${DARK_SCHEME}.colors"
fi
copy_tree "${DIST_DIR}/plasma/desktoptheme/${SLUG}" "${PREFIX}/plasma/desktoptheme/${SLUG}"
if [[ -d "${DIST_DIR}/plasma/desktoptheme/${DARK_SLUG}" ]]; then
  copy_tree "${DIST_DIR}/plasma/desktoptheme/${DARK_SLUG}" "${PREFIX}/plasma/desktoptheme/${DARK_SLUG}"
fi
copy_tree "${DIST_DIR}/aurorae/themes/${SLUG}" "${PREFIX}/aurorae/themes/${SLUG}"
if [[ -d "${DIST_DIR}/aurorae/themes/${DARK_SLUG}" ]]; then
  copy_tree "${DIST_DIR}/aurorae/themes/${DARK_SLUG}" "${PREFIX}/aurorae/themes/${DARK_SLUG}"
fi
copy_tree "${DIST_DIR}/icons/slab-icons-light" "${PREFIX}/icons/slab-icons-light"
if [[ -d "${DIST_DIR}/icons/slab-icons-dark" ]]; then
  copy_tree "${DIST_DIR}/icons/slab-icons-dark" "${PREFIX}/icons/slab-icons-dark"
fi
copy_tree "${DIST_DIR}/kwin/tabbox/${SLUG}" "${PREFIX}/kwin/tabbox/${SLUG}"
if [[ -d "${DIST_DIR}/kwin/tabbox/${DARK_SLUG}" ]]; then
  copy_tree "${DIST_DIR}/kwin/tabbox/${DARK_SLUG}" "${PREFIX}/kwin/tabbox/${DARK_SLUG}"
fi
copy_tree "${DIST_DIR}/kwin/scripts/slab-krunner-pos" "${PREFIX}/kwin/scripts/slab-krunner-pos"
copy_tree "${DIST_DIR}/kwin/scripts/slab-window-gaps" "${PREFIX}/kwin/scripts/slab-window-gaps"
copy_file "${DIST_DIR}/konsole/${SCHEME}.colorscheme" "${PREFIX}/konsole/${SCHEME}.colorscheme"
if [[ -f "${DIST_DIR}/konsole/${DARK_SCHEME}.colorscheme" ]]; then
  copy_file "${DIST_DIR}/konsole/${DARK_SCHEME}.colorscheme" "${PREFIX}/konsole/${DARK_SCHEME}.colorscheme"
fi
copy_tree "${DIST_DIR}/wallpapers/${SCHEME}" "${PREFIX}/wallpapers/${SCHEME}"
if [[ -d "${DIST_DIR}/wallpapers/${DARK_SCHEME}" ]]; then
  copy_tree "${DIST_DIR}/wallpapers/${DARK_SCHEME}" "${PREFIX}/wallpapers/${DARK_SCHEME}"
fi
remove_path "${PREFIX}/wallpapers/${DARK_SLUG}"
copy_tree "${DIST_DIR}/Kvantum/${SCHEME}" "${CONFIG_DIR}/Kvantum/${SCHEME}"
if [[ -d "${DIST_DIR}/Kvantum/${DARK_SCHEME}" ]]; then
  copy_tree "${DIST_DIR}/Kvantum/${DARK_SCHEME}" "${CONFIG_DIR}/Kvantum/${DARK_SCHEME}"
fi
if [[ -f "${SCRIPTS_DIR}/slab_theme_mode.py" ]]; then
  copy_file "${SCRIPTS_DIR}/slab_theme_mode.py" "${PREFIX}/slab-light/scripts/slab_theme_mode.py"
fi
if [[ -f "${EXTRAS_DIR}/gtk/${DARK_SLUG}-override.css" ]]; then
  copy_file "${EXTRAS_DIR}/gtk/${DARK_SLUG}-override.css" "${PREFIX}/slab-light/gtk/${DARK_SLUG}-override.css"
fi
if [[ -f "${EXTRAS_DIR}/gtk/${SLUG}-override.css" ]]; then
  copy_file "${EXTRAS_DIR}/gtk/${SLUG}-override.css" "${PREFIX}/slab-light/gtk/${SLUG}-override.css"
fi
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.island" "${PREFIX}/plasma/plasmoids/org.kde.slab.island"
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.deck" "${PREFIX}/plasma/plasmoids/org.kde.slab.deck"
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.pager" "${PREFIX}/plasma/plasmoids/org.kde.slab.pager"
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.hub" "${PREFIX}/plasma/plasmoids/org.kde.slab.hub"
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.widget.clock" "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.clock"
remove_path "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.weather"
if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
  remove_path "${HOME}/.local/share/plasma/plasmoids/org.kde.slab.widget.weather"
fi
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.widget.notes" "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.notes"
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.widget.media" "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.media"
copy_tree "${DIST_DIR}/plasmoids/org.kde.slab.widget.timer" "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.timer"
remove_path "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.sticker"
if [[ -f "${SCRIPTS_DIR}/slab_widgets_mgr.py" ]]; then
  copy_file "${SCRIPTS_DIR}/slab_widgets_mgr.py" "${PREFIX}/slab-light/scripts/slab_widgets_mgr.py"
fi
remove_path "${PREFIX}/slab-light/sticker-venv"
if [[ -f "${SCRIPTS_DIR}/slab_timer_state.py" ]]; then
  copy_file "${SCRIPTS_DIR}/slab_timer_state.py" "${PREFIX}/slab-light/scripts/slab_timer_state.py"
fi

if [[ -d "${DIST_DIR}/fonts" ]]; then
  copy_tree "${DIST_DIR}/fonts" "${PREFIX}/fonts/${SLUG}"
  for _ofl in OFL-JetBrainsMono.txt OFL-PlusJakartaSans.txt; do
    if [[ -f "${SCRIPT_DIR}/LICENSES/${_ofl}" ]]; then
      copy_file "${SCRIPT_DIR}/LICENSES/${_ofl}" "${PREFIX}/fonts/${SLUG}/${_ofl}"
    fi
  done
  BUNDLED_FONTS_COPIED=1
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] chmod dirs 0755 files 0644 on ${PREFIX}/fonts/${SLUG}"
  else
    find "${PREFIX}/fonts/${SLUG}" -type d -exec chmod 0755 {} +
    find "${PREFIX}/fonts/${SLUG}" -type f -exec chmod 0644 {} +
  fi
  if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]] && command -v fc-cache >/dev/null 2>&1; then
    run_cmd fc-cache -f "${PREFIX}/fonts" || true
  fi
fi

if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]]; then
  check_fonts
fi

install_konsole_profile() {
  local legacy_name="$1"
  local profile_name="$2"
  local src="${EXTRAS_DIR}/konsole/${profile_name}"
  local dst="${PREFIX}/konsole/${profile_name}"
  local legacy="${PREFIX}/konsole/${legacy_name}"
  if [[ -f "$legacy" && ! -f "$dst" ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] migrate legacy Konsole profile: $legacy -> $dst (ensure Parent=FALLBACK/)"
    else
      mkdir -p "$(dirname "$dst")"
      mv -f "$legacy" "$dst"
      python3 - "$dst" <<'PY'
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
if any(re.match(r"^Parent\s*=", ln.strip()) for ln in lines):
    raise SystemExit(0)
out = []
inserted = False
in_general = False
for ln in lines:
    st = ln.strip()
    if st.startswith("[") and st.endswith("]"):
        if in_general and not inserted:
            out.append("Parent=FALLBACK/")
            inserted = True
        in_general = (st == "[General]")
        out.append(ln)
        continue
    out.append(ln)
    if in_general and not inserted and re.match(r"^Name\s*=", st):
        out.append("Parent=FALLBACK/")
        inserted = True
if in_general and not inserted:
    out.append("Parent=FALLBACK/")
    inserted = True
if not inserted:
    if out and out[-1].strip():
        out.append("")
    out.append("[General]")
    out.append("Parent=FALLBACK/")
p.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
PY
    fi
  elif [[ -f "$legacy" && -f "$dst" ]]; then
    if ! grep -qE '^[[:space:]]*Command[[:space:]]*=' "$legacy" 2>/dev/null; then
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "[dry-run] remove legacy Konsole profile without custom Command=: $legacy"
      else
        rm -f "$legacy"
      fi
    fi
  elif [[ ! -f "$dst" && -f "$src" ]]; then
    copy_file "$src" "$dst"
  fi
}

if [[ "$NO_EXTRAS" -eq 0 ]]; then
  install_konsole_profile "${SCHEME}.profile" "${PROFILE_NAME}"
  install_konsole_profile "${DARK_SCHEME}.profile" "${DARK_PROFILE_NAME}"
  if [[ -f "${EXTRAS_DIR}/fastfetch/${DARK_SLUG}.jsonc" ]]; then
    copy_file "${EXTRAS_DIR}/fastfetch/${DARK_SLUG}.jsonc" "${CONFIG_DIR}/fastfetch/${DARK_SLUG}.jsonc"
  fi
  copy_file "${EXTRAS_DIR}/fastfetch/${SLUG}.jsonc" "${CONFIG_DIR}/fastfetch/${SLUG}.jsonc"
  if [[ "$WITH_EXTRAS" -eq 1 ]]; then
    copy_file "${EXTRAS_DIR}/kate/${SLUG}.theme" "${PREFIX}/org.kde.syntax-highlighting/themes/${SLUG}.theme"
    copy_file "${EXTRAS_DIR}/kate/${DARK_SLUG}.theme" "${PREFIX}/org.kde.syntax-highlighting/themes/${DARK_SLUG}.theme"
    copy_file "${EXTRAS_DIR}/kitty/${SLUG}.conf" "${CONFIG_DIR}/kitty/themes/${SLUG}.conf"
    copy_file "${EXTRAS_DIR}/kitty/${DARK_SLUG}.conf" "${CONFIG_DIR}/kitty/themes/${DARK_SLUG}.conf"
    copy_file "${EXTRAS_DIR}/alacritty/${SLUG}.toml" "${CONFIG_DIR}/alacritty/themes/${SLUG}.toml"
    copy_file "${EXTRAS_DIR}/alacritty/${DARK_SLUG}.toml" "${CONFIG_DIR}/alacritty/themes/${DARK_SLUG}.toml"
  fi
fi

ts_gtk="$(date +%Y%m%d%H%M%S)"
if [[ "$APPLY" -eq 1 || "$CUSTOM_PREFIX" -eq 1 ]]; then
for gtk_ver in gtk-3.0 gtk-4.0; do
  gtk_dir="${CONFIG_DIR}/${gtk_ver}"
  light_override_dst="${gtk_dir}/${SLUG}-override.css"
  dark_override_dst="${gtk_dir}/${DARK_SLUG}-override.css"
  gtk_css="${gtk_dir}/gtk.css"
  if [[ -L "$gtk_css" ]]; then
    echo "WARNING: $gtk_css is a symlink; skipping GTK CSS modification to protect externally managed dotfiles." >&2
    continue
  fi
  gtk_state="$(python3 - "$gtk_css" <<'PY'
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
if not p.is_file():
    print("none")
    raise SystemExit(0)
txt = p.read_text(encoding="utf-8", errors="ignore")
has_marker = bool(re.search(r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/", txt))
is_raw = (
    "@define-color headerbar_bg_color #FFE066;" in txt
    and ".sidebar, placessidebar {" in txt
    and "entry:focus, searchentry:focus {" in txt
)
if has_marker:
    print("marker")
elif is_raw:
    print("raw")
else:
    print("plain")
PY
)"
  if [[ "$WITH_GTK_CSS" -eq 1 || "$gtk_state" == "marker" ]]; then
    copy_file "${EXTRAS_DIR}/gtk/${SLUG}-override.css" "$light_override_dst"
    copy_file "${EXTRAS_DIR}/gtk/${DARK_SLUG}-override.css" "$dark_override_dst"
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] backup (if non-Slab present) and upsert ${ACTIVE_SLUG}-override.css block in $gtk_css"
    else
      mkdir -p "$gtk_dir"
      if [[ "$WITH_GTK_CSS" -eq 1 && "$gtk_state" == "plain" && -f "$gtk_css" ]]; then
        _gtk_bak="${gtk_css}.bak.${ts_gtk}"
        cp -a "$gtk_css" "$_gtk_bak"
        mkdir -p "${GTK_STATE_DIR}/slab-light"
        printf '%s\n' "$_gtk_bak" >> "${GTK_STATE_DIR}/slab-light/gtk_backups.list"
      fi
      python3 - "$gtk_css" "$ACTIVE_SLUG" "${gtk_dir}/colors.css" <<'PY'
import os
import re
import sys
import tempfile
from pathlib import Path

css_path = Path(sys.argv[1])
active_slug = sys.argv[2]
colors_css = Path(sys.argv[3])
if os.path.islink(css_path):
    print(f"WARNING: {css_path} is a symlink; skipping write.", file=sys.stderr)
    raise SystemExit(0)
orig_mode = css_path.stat().st_mode & 0o777 if css_path.is_file() else 0o644
content = css_path.read_text(encoding="utf-8", errors="ignore") if css_path.is_file() else ""
marker_re = re.compile(
    r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/.*?/\* END SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/[ \t]*\r?\n?",
    re.S,
)
colors_re = re.compile(
    r"""^[ \t]*@import\s+(?:url\(\s*(['"]?)colors\.css\1\s*\)|(['"])colors\.css\2)\s*;[ \t]*$""",
    re.M,
)
raw_end_re = re.compile(r"scrollbar slider:hover\s*\{[^}]*\}[ \t]*\r?\n?", re.S)
normalized = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", content.replace("\r\n", "\n"))
cleaned = marker_re.sub("", normalized)
if (
    "@define-color headerbar_bg_color #FFE066;" in cleaned
    and ".sidebar, placessidebar {" in cleaned
    and "entry:focus, searchentry:focus {" in cleaned
):
    start = cleaned.find("@define-color window_bg_color ")
    if start >= 0:
        end_m = raw_end_re.search(cleaned, start)
        if end_m is not None:
            cleaned = cleaned[:start] + cleaned[end_m.end() :]
colors_line = ""
cm = colors_re.search(cleaned)
if cm is not None:
    colors_line = cm.group(0).strip()
    cleaned = colors_re.sub("", cleaned)
elif colors_css.is_file():
    colors_line = "@import 'colors.css';"
block = "\n".join(
    [
        "/* BEGIN SLAB OVERRIDE */",
        f'@import url("{active_slug}-override.css");',
        "/* END SLAB OVERRIDE */",
    ]
)
user_imports = []
body_lines = []
in_header = True
for line in cleaned.splitlines():
    st = line.strip()
    if in_header and not st:
        continue
    if in_header and st.startswith("@import "):
        user_imports.append(st)
        continue
    in_header = False
    body_lines.append(line)
while body_lines and not body_lines[-1].strip():
    body_lines.pop()
parts = []
if colors_line:
    parts.append(colors_line)
parts.append(block)
parts.extend(user_imports)
out = "\n".join(parts)
if body_lines:
    out += "\n\n" + "\n".join(body_lines)
tmp_fd, tmp_name = tempfile.mkstemp(prefix=".gtk.css.", dir=str(css_path.parent))
try:
    with os.fdopen(tmp_fd, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out + "\n")
    os.chmod(tmp_name, orig_mode)
    os.replace(tmp_name, css_path)
except Exception:
    try:
        os.unlink(tmp_name)
    except OSError:
        pass
    raise
PY
    fi
  elif [[ "$gtk_state" == "raw" ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] strip legacy raw Slab CSS from $gtk_css (preserving @import 'colors.css'; and user CSS)"
    else
      python3 - "$gtk_css" <<'PY'
import os
import re
import sys
import tempfile
from pathlib import Path

css_path = Path(sys.argv[1])
if os.path.islink(css_path):
    print(f"WARNING: {css_path} is a symlink; skipping write.", file=sys.stderr)
    raise SystemExit(0)
orig_mode = css_path.stat().st_mode & 0o777 if css_path.is_file() else 0o644
content = css_path.read_text(encoding="utf-8", errors="ignore")
raw_end_re = re.compile(r"scrollbar slider:hover\s*\{[^}]*\}[ \t]*\r?\n?", re.S)
colors_re = re.compile(
    r"""^[ \t]*@import\s+(?:url\(\s*(['"]?)colors\.css\1\s*\)|(['"])colors\.css\2)\s*;[ \t]*$""",
    re.M,
)
cleaned = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", content.replace("\r\n", "\n"))
if (
    "@define-color headerbar_bg_color #FFE066;" in cleaned
    and ".sidebar, placessidebar {" in cleaned
    and "entry:focus, searchentry:focus {" in cleaned
):
    start = cleaned.find("@define-color window_bg_color ")
    if start >= 0:
        end_m = raw_end_re.search(cleaned, start)
        if end_m is not None:
            cleaned = cleaned[:start] + cleaned[end_m.end() :]
colors_line = ""
cm = colors_re.search(cleaned)
if cm is not None:
    colors_line = cm.group(0).strip()
    cleaned = colors_re.sub("", cleaned)
user_imports = []
body_lines = []
in_header = True
for line in cleaned.splitlines():
    st = line.strip()
    if in_header and not st:
        continue
    if in_header and st.startswith("@import "):
        user_imports.append(st)
        continue
    in_header = False
    body_lines.append(line)
while body_lines and not body_lines[-1].strip():
    body_lines.pop()
parts = []
if colors_line:
    parts.append(colors_line)
parts.extend(user_imports)
out = "\n".join(parts)
if body_lines:
    out = (out + "\n\n" if out else "") + "\n".join(body_lines)
if out.strip():
    tmp_fd, tmp_name = tempfile.mkstemp(prefix=".gtk.css.", dir=str(css_path.parent))
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out + "\n")
        os.chmod(tmp_name, orig_mode)
        os.replace(tmp_name, css_path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
else:
    css_path.unlink()
PY
    fi
  fi
done
elif [[ "$WITH_GTK_CSS" -eq 1 ]]; then
  echo "INFO: --no-apply set; skipping live GTK CSS override edits."
fi

if [[ "$APPLY" -eq 1 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]]; then
  CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] rm -rf ${CACHE_DIR}/plasma_theme_${SLUG}* ${CACHE_DIR}/plasma_theme_${DARK_SLUG}* ${CACHE_DIR}/plasma-svgelements*"
  else
    rm -rf "${CACHE_DIR}/plasma_theme_${SLUG}"* "${CACHE_DIR}/plasma_theme_${DARK_SLUG}"* "${CACHE_DIR}/plasma-svgelements"* 2>/dev/null || true
  fi
fi

if [[ "$APPLY" -eq 1 && "$IS_SANDBOX_HOME" -eq 1 ]]; then
  echo "WARNING: Detected sandboxed HOME; skipping live D-Bus session apply to protect host desktop."
  APPLY=0
fi

if [[ "$APPLY" -eq 1 ]]; then
  if [[ "$CUSTOM_PREFIX" -eq 1 ]]; then
    echo "WARNING: Detected sandboxed HOME; skipping live D-Bus session apply to protect host desktop."
  else
    echo "Applying ${ACTIVE_LABEL} to current KDE Plasma 6 session..."
    if command -v kpackagetool6 >/dev/null 2>&1; then
      for pid in org.kde.slab.island org.kde.slab.deck org.kde.slab.pager org.kde.slab.hub org.kde.slab.widget.clock org.kde.slab.widget.notes org.kde.slab.widget.media org.kde.slab.widget.timer; do
        if [[ "$DRY_RUN" -eq 1 ]]; then
          echo "[dry-run] kpackagetool6 -t Plasma/Applet -u ${DIST_DIR}/plasmoids/${pid}"
        else
          kpackagetool6 -t Plasma/Applet -u "${DIST_DIR}/plasmoids/${pid}" >/dev/null 2>&1 \
            || kpackagetool6 -t Plasma/Applet -i "${DIST_DIR}/plasmoids/${pid}" >/dev/null 2>&1 \
            || echo "WARNING: kpackagetool6 could not register ${pid}" >&2
        fi
      done
    fi
    command -v gtk-update-icon-cache >/dev/null 2>&1 && run_cmd gtk-update-icon-cache -f -t "${PREFIX}/icons/slab-icons-light" || true
    command -v gtk-update-icon-cache >/dev/null 2>&1 && run_cmd gtk-update-icon-cache -f -t "${PREFIX}/icons/slab-icons-dark" || true
    command -v plasma-apply-colorscheme >/dev/null 2>&1 && run_cmd plasma-apply-colorscheme "${ACTIVE_SCHEME}" || true
    command -v plasma-apply-desktoptheme >/dev/null 2>&1 && run_cmd plasma-apply-desktoptheme "${ACTIVE_SLUG}" || true
    CURRENT_SLAB_WALL="$(python3 - "${CONFIG_DIR}/plasma-org.kde.plasma.desktop-appletsrc" "${PREFIX}/wallpapers/${ACTIVE_SCHEME}" <<'PY'
import configparser
import sys
from pathlib import Path
from urllib.parse import unquote
cfg_path = Path(sys.argv[1])
root = Path(sys.argv[2]).resolve()
if cfg_path.is_file():
    cfg = configparser.RawConfigParser(strict=False, interpolation=None)
    cfg.optionxform = str
    try:
        raw = cfg_path.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
        cfg.read_string("[__slab_root__]\n" + raw)
    except (configparser.Error, OSError) as exc:
        print(f"WARNING: Could not parse {cfg_path}: {exc}", file=sys.stderr)
        sys.exit(0)
    for section in cfg.sections():
        normalized = section if section.endswith("]") else section + "]"
        if not normalized.endswith("[Wallpaper][org.kde.image][General]"):
            continue
        image = (cfg.get(section, "Image", fallback="") or "").strip()
        if image.startswith("file://"):
            raw = image[7:]
            if raw.startswith("localhost/"):
                raw = raw[9:]
            image = unquote(raw)
        if not image:
            continue
        try:
            resolved = Path(image).resolve()
        except OSError:
            continue
        if resolved.parent == root and resolved.is_file():
            print(str(resolved))
            break
PY
)"
    if command -v plasma-apply-wallpaperimage >/dev/null 2>&1; then
      if [[ -n "${CURRENT_SLAB_WALL}" ]]; then
        run_cmd plasma-apply-wallpaperimage "${CURRENT_SLAB_WALL}" || true
      else
        run_cmd plasma-apply-wallpaperimage "${PREFIX}/wallpapers/${ACTIVE_SCHEME}/${ACTIVE_WALL_DEFAULT}" || true
      fi
    fi
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage "${ACTIVE_LNF}" || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file ksplashrc --group KSplash --key Theme "${ACTIVE_LNF}" || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file ksplashrc --group KSplash --key Engine KSplashQML || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kdeglobals --group Icons --key Theme "${ACTIVE_ICONS}" || true
    if [[ "$NO_FONTS" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]] && [[ "$FONTS_OK" -eq 1 || "$BUNDLED_FONTS_COPIED" -eq 1 ]]; then
      if command -v kwriteconfig6 >/dev/null 2>&1; then
        UI_FONT="Plus Jakarta Sans"
        MONO_FONT="JetBrains Mono"
        if [[ -f "${SCRIPT_DIR}/design/tokens.json" ]] && command -v python3 >/dev/null 2>&1; then
          UI_FONT="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["typography"]["ui_font"])' "${SCRIPT_DIR}/design/tokens.json" 2>/dev/null || echo "Plus Jakarta Sans")"
          MONO_FONT="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["typography"]["mono_font"])' "${SCRIPT_DIR}/design/tokens.json" 2>/dev/null || echo "JetBrains Mono")"
        fi
        run_cmd kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group General --key font "${UI_FONT},10,-1,5,400,0,0,0,0,0" || true
        run_cmd kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group General --key menuFont "${UI_FONT},10,-1,5,400,0,0,0,0,0" || true
        run_cmd kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group General --key toolBarFont "${UI_FONT},10,-1,5,400,0,0,0,0,0" || true
        run_cmd kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group General --key smallestReadableFont "${UI_FONT},8,-1,5,400,0,0,0,0,0" || true
        run_cmd kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group General --key fixed "${MONO_FONT},10,-1,5,400,0,0,0,0,0" || true
        run_cmd kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group WM --key activeFont "${UI_FONT},10,-1,5,600,0,0,0,0,0" || true
      fi
    fi
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kcminputrc --group Mouse --key cursorTheme "${ACTIVE_CURSOR}" || true
    command -v plasma-apply-cursortheme >/dev/null 2>&1 && run_cmd plasma-apply-cursortheme "${ACTIVE_CURSOR}" || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kwinrc --group TabBox --key LayoutName "${ACTIVE_SLUG}" || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kwinrc --group Plugins --key slab-krunner-posEnabled true || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kwinrc --group Plugins --key slab-window-gapsEnabled true || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file plasmanotifyrc --group Notifications --key PopupPosition TopRight || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file plasmanotifyrc --group Notifications --key ShowPopupTimeout false || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file plasmanotifyrc --group Notifications --key PopupTimeout 5000 || true
    command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file plasmanotifyrc --group Notifications --key LowPriorityPopups false || true
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] write ${STATE_DIR}/slab-light/theme_mode.json -> {\"mode\": \"${THEME_MODE}\"}"
    else
      mkdir -p "${STATE_DIR}/slab-light"
      printf '{"mode": "%s"}\n' "${THEME_MODE}" > "${STATE_DIR}/slab-light/theme_mode.json"
    fi

    if [[ "$NO_EXTRAS" -eq 0 ]] && command -v kwriteconfig6 >/dev/null 2>&1; then
      run_cmd kwriteconfig6 --file konsolerc --group "Desktop Entry" --key DefaultProfile "${ACTIVE_PROFILE}" || true
      run_cmd kwriteconfig6 --file konsolerc --group TabBar --key TabBarPosition Top || true
      run_cmd kwriteconfig6 --file konsolerc --group TabBar --key TabBarVisibility ShowTabBarWhenNeeded || true
      run_cmd kwriteconfig6 --file konsolerc --group TabBar --key ExpandTabWidth false || true
      run_cmd kwriteconfig6 --file konsolerc --group TabBar --key CloseTabButton OnEachTab || true
      if command -v kreadconfig6 >/dev/null 2>&1; then
        _kon_ui_cs="$(kreadconfig6 --file konsolerc --group UiSettings --key ColorScheme 2>/dev/null || true)"
        if [[ "$_kon_ui_cs" == "$SCHEME" || "$_kon_ui_cs" == "$DARK_SCHEME" ]]; then
          run_cmd kwriteconfig6 --file konsolerc --group UiSettings --key ColorScheme --delete || true
        fi
      fi
    fi

    AURORAE_LIB=""
    for _pdir in /usr/lib64/qt6/plugins/org.kde.kdecoration3 /usr/lib/*/qt6/plugins/org.kde.kdecoration3 /usr/lib/qt6/plugins/org.kde.kdecoration3 /usr/lib64/qt6/plugins/org.kde.kdecoration2 /usr/lib/*/qt6/plugins/org.kde.kdecoration2 /usr/lib/qt6/plugins/org.kde.kdecoration2; do
      if [[ -f "${_pdir}/org.kde.kwin.aurorae.v2.so" ]]; then
        AURORAE_LIB="org.kde.kwin.aurorae.v2"
        break
      fi
    done
    if [[ -z "$AURORAE_LIB" ]]; then
      for _pdir in /usr/lib64/qt6/plugins/org.kde.kdecoration3 /usr/lib/*/qt6/plugins/org.kde.kdecoration3 /usr/lib/qt6/plugins/org.kde.kdecoration3 /usr/lib64/qt6/plugins/org.kde.kdecoration2 /usr/lib/*/qt6/plugins/org.kde.kdecoration2 /usr/lib/qt6/plugins/org.kde.kdecoration2; do
        if [[ -f "${_pdir}/org.kde.kwin.aurorae.so" ]]; then
          AURORAE_LIB="org.kde.kwin.aurorae"
          break
        fi
      done
    fi
    if [[ -z "$AURORAE_LIB" ]]; then
      AURORAE_LIB="org.kde.kwin.aurorae.v2"
    fi
    if command -v kwriteconfig6 >/dev/null 2>&1; then
      run_cmd kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"
      run_cmd kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__${ACTIVE_SLUG}"
    fi
    AURORAE_APPLY_BIN="$(command -v plasma-apply-aurorae || true)"
    if [[ -z "$AURORAE_APPLY_BIN" ]]; then
      for _acand in /usr/libexec/plasma-apply-aurorae /usr/lib64/libexec/plasma-apply-aurorae /usr/lib/*/libexec/plasma-apply-aurorae /usr/lib/plasma-apply-aurorae; do
        if [[ -x "$_acand" ]]; then
          AURORAE_APPLY_BIN="$_acand"
          break
        fi
      done
    fi
    if [[ -n "$AURORAE_APPLY_BIN" ]]; then
      run_cmd "$AURORAE_APPLY_BIN" "__aurorae__svg__${ACTIVE_SLUG}" || true
      if command -v kwriteconfig6 >/dev/null 2>&1; then
        run_cmd kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"
        run_cmd kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "__aurorae__svg__${ACTIVE_SLUG}"
      fi
    fi

    if command -v kvantummanager >/dev/null 2>&1; then
      run_cmd kvantummanager --set "${ACTIVE_SCHEME}" || true
      command -v kwriteconfig6 >/dev/null 2>&1 && run_cmd kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum || true
    fi

    if [[ "$NO_LAYOUT" -eq 0 && -f "${SCRIPTS_DIR}/setup_slab_layout.sh" ]]; then
      echo "Rebuilding primary-screen panels (backup snapshot: ${LAST_BACKUP_DIR:-${BASELINE_DIR}})..."
      if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
        command -v kbuildsycoca6 >/dev/null 2>&1 && kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
        _slu_list="$(systemctl --user list-units 'app-plasmashell@*.service' --no-legend --plain 2>/dev/null | awk '{print $1}' || true)"
        while IFS= read -r _slu; do
          [[ -n "$_slu" ]] || continue
          systemctl --user restart "$_slu" >/dev/null 2>&1 || true
        done <<< "$_slu_list"
        systemctl --user restart plasma-plasmashell.service >/dev/null 2>&1 || true
        _qdbus_wait="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
        if [[ -n "$_qdbus_wait" ]]; then
          for _wi in $(seq 1 30); do
            "$_qdbus_wait" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1 && break
            sleep 0.5
          done
          sleep 2
        fi
      fi
      if [[ "$RESET_LAYOUT" -eq 1 ]]; then
        run_cmd bash "${SCRIPTS_DIR}/setup_slab_layout.sh" --reset-layout "--${THEME_MODE}"
      else
        run_cmd bash "${SCRIPTS_DIR}/setup_slab_layout.sh" "--${THEME_MODE}"
      fi
    fi

    if command -v kwriteconfig6 >/dev/null 2>&1; then
      run_cmd kwriteconfig6 --file kwinrc --group Plugins --key slidingpopupsEnabled true
      run_cmd kwriteconfig6 --file kwinrc --group Plugins --key fadingpopupsEnabled --delete
      run_cmd kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideInTime 220
      run_cmd kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideOutTime 160
    fi

    if command -v qdbus6 >/dev/null 2>&1; then
      run_quiet qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups
      run_quiet qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect slidingpopups
      run_quiet qdbus6 org.kde.KWin /KWin org.kde.KWin.reconfigure
    elif command -v qdbus-qt6 >/dev/null 2>&1; then
      run_quiet qdbus-qt6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups
      run_quiet qdbus-qt6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect slidingpopups
      run_quiet qdbus-qt6 org.kde.KWin /KWin org.kde.KWin.reconfigure
    elif command -v qdbus >/dev/null 2>&1; then
      run_quiet qdbus org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups
      run_quiet qdbus org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect slidingpopups
      run_quiet qdbus org.kde.KWin /KWin org.kde.KWin.reconfigure
    fi
  fi
fi

install_sddm_theme_atomic() {
  local src="$1"
  local name="$2"
  local dst="/usr/share/sddm/themes/${name}"
  local stage old_dir
  stage="$(sudo mktemp -d "/usr/share/sddm/themes/.${name}.staging.XXXXXX")"
  old_dir=""
  if ! sudo cp -r --no-preserve=mode,ownership "${src}/." "$stage/"; then
    sudo rm -rf "$stage"
    return 1
  fi
  if ! sudo chown -R root:root "$stage" \
    || ! sudo find "$stage" -type d -exec chmod 0755 {} + \
    || ! sudo find "$stage" -type f -exec chmod 0644 {} +; then
    sudo rm -rf "$stage"
    return 1
  fi
  if sudo test -e "$dst" || sudo test -L "$dst"; then
    old_dir="/usr/share/sddm/themes/.${name}.old.$$.$(date +%s)"
    sudo mv "$dst" "$old_dir"
  fi
  if ! sudo mv "$stage" "$dst"; then
    if [[ -n "$old_dir" ]] && sudo test -e "$old_dir"; then
      sudo mv "$old_dir" "$dst" || true
    fi
    sudo rm -rf "$stage"
    return 1
  fi
  if [[ -n "$old_dir" ]]; then
    sudo rm -rf "$old_dir"
  fi
}

if [[ "$WITH_SDDM" -eq 1 ]]; then
  echo "Installing opt-in SDDM login theme..."
  PLASMALOGIN_ACTIVE=0
  if command -v systemctl >/dev/null 2>&1; then
    if systemctl is-active --quiet plasmalogin.service 2>/dev/null || systemctl is-enabled --quiet plasmalogin.service 2>/dev/null; then
      PLASMALOGIN_ACTIVE=1
    fi
  fi
  SDDM_BIN="$(command -v sddm || true)"
  if [[ -z "$SDDM_BIN" ]]; then
    for _scand in /usr/bin/sddm /usr/sbin/sddm; do
      if [[ -x "$_scand" ]]; then
        SDDM_BIN="$_scand"
        break
      fi
    done
  fi
  if [[ "$PLASMALOGIN_ACTIVE" -eq 0 && -z "$SDDM_BIN" ]] && command -v plasmalogin >/dev/null 2>&1; then
    PLASMALOGIN_ACTIVE=1
  fi
  SDDM_QT6=0
  if [[ "$PLASMALOGIN_ACTIVE" -eq 0 ]]; then
    if command -v sddm-greeter-qt6 >/dev/null 2>&1; then
      SDDM_QT6=1
    elif [[ -n "$SDDM_BIN" ]]; then
      if "$SDDM_BIN" --version 2>/dev/null | grep -qiE 'qt[[:space:]]*6|qt6'; then
        SDDM_QT6=1
      elif ldd "$SDDM_BIN" 2>/dev/null | grep -q 'Qt6'; then
        SDDM_QT6=1
      fi
    fi
  fi
  SDDM_TARGET_RO="$(python3 -c 'import os; p="/usr/share/sddm/themes" if os.path.exists("/usr/share/sddm/themes") else "/usr"; print(1 if (os.statvfs(p).f_flag & os.ST_RDONLY) else 0)' 2>/dev/null || echo 0)"
  if [[ "$SDDM_TARGET_RO" -eq 1 ]]; then
    echo "WARNING: /usr is mounted read-only (immutable distro such as Kinoite/Bazzite/SteamOS); skipping system-wide SDDM theme install." >&2
  elif [[ "$PLASMALOGIN_ACTIVE" -eq 1 ]]; then
    echo "INFO: Plasma Login Manager (plasmalogin) is active/enabled; skipping SDDM theme install." >&2
  elif [[ -z "$SDDM_BIN" ]]; then
    echo "WARNING: SDDM is not installed (GDM/LightDM?); skipping SDDM theme install." >&2
  elif [[ "$SDDM_QT6" -ne 1 ]]; then
    echo "WARNING: SDDM appears to be Qt5-only; skipping SDDM theme install to avoid breaking login." >&2
  elif [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] sudo install -d -m 0755 /usr/share/sddm/themes /etc/sddm.conf.d"
    echo "[dry-run] backup and remove legacy /etc/sddm.conf.d/10-slab.conf if present"
    echo "[dry-run] backup and remove legacy /etc/sddm.conf.d/slab-light.conf if present"
    echo "[dry-run] atomically stage and swap ${DIST_DIR}/sddm/${SLUG} -> /usr/share/sddm/themes/${SLUG} (root:root 0755/0644)"
    echo "[dry-run] atomically stage and swap ${DIST_DIR}/sddm/${DARK_SLUG} -> /usr/share/sddm/themes/${DARK_SLUG} (root:root 0755/0644)"
    echo "[dry-run] if /etc/sddm.conf.d/kde_settings.conf exists: backup to kde_settings.conf.bak.* and update [Theme] Current=${ACTIVE_SLUG} in place; else write /etc/sddm.conf.d/zz-slab.conf with mode 0644"
    echo "[dry-run] check /etc/sddm.conf and later /etc/sddm.conf.d/*.conf for overriding Current= or InputMethod="
  else
    SDDM_TS="$(date +%Y%m%d%H%M%S)"
    sudo install -d -m 0755 /usr/share/sddm/themes /etc/sddm.conf.d
    if sudo test -f /etc/sddm.conf.d/10-slab.conf; then
      SDDM_BAK="/etc/sddm.conf.d/10-slab.conf.bak.${SDDM_TS}"
      sudo cp -p /etc/sddm.conf.d/10-slab.conf "$SDDM_BAK"
      sudo chmod 0644 "$SDDM_BAK"
      sudo rm -f /etc/sddm.conf.d/10-slab.conf
      echo "Backed up and removed legacy SDDM config to $SDDM_BAK"
    fi
    if sudo test -f /etc/sddm.conf.d/slab-light.conf; then
      SDDM_LEGACY_BAK="/etc/sddm.conf.d/slab-light.conf.bak.${SDDM_TS}"
      sudo cp -p /etc/sddm.conf.d/slab-light.conf "$SDDM_LEGACY_BAK"
      sudo chmod 0644 "$SDDM_LEGACY_BAK"
      sudo rm -f /etc/sddm.conf.d/slab-light.conf
      echo "Backed up and removed legacy SDDM config to $SDDM_LEGACY_BAK"
    fi
    install_sddm_theme_atomic "${DIST_DIR}/sddm/${SLUG}" "${SLUG}"
    if [[ -d "${DIST_DIR}/sddm/${DARK_SLUG}" ]]; then
      install_sddm_theme_atomic "${DIST_DIR}/sddm/${DARK_SLUG}" "${DARK_SLUG}"
    fi
    SDDM_ACTIVE_CONF=""
    if sudo test -f /etc/sddm.conf.d/kde_settings.conf; then
      SDDM_KDE_BAK="/etc/sddm.conf.d/kde_settings.conf.bak.${SDDM_TS}"
      sudo cp -p /etc/sddm.conf.d/kde_settings.conf "$SDDM_KDE_BAK"
      sudo chmod 0644 "$SDDM_KDE_BAK"
      echo "Backed up existing SDDM config to $SDDM_KDE_BAK"
      SDDM_CONF_SRC="$(mktemp)"
      SDDM_CONF_TMP="$(mktemp)"
      CLEANUP_TMP+=("$SDDM_CONF_SRC" "$SDDM_CONF_TMP")
      sudo cat /etc/sddm.conf.d/kde_settings.conf > "$SDDM_CONF_SRC"
      python3 - "$SDDM_CONF_SRC" "$SDDM_CONF_TMP" "${ACTIVE_SLUG}" <<'PY'
import re
import sys
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
slug = sys.argv[3]
lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
out = []
in_theme = False
saw_theme = False
wrote_current = False

for line in lines:
    stripped = line.strip()
    if stripped.startswith("[") and stripped.endswith("]"):
        if in_theme and not wrote_current:
            out.append(f"Current={slug}")
            wrote_current = True
        in_theme = (stripped == "[Theme]")
        if in_theme:
            saw_theme = True
        out.append(line)
        continue
    if in_theme and re.match(r"^Current\s*=", stripped):
        if not wrote_current:
            out.append(f"Current={slug}")
            wrote_current = True
        continue
    out.append(line)

if in_theme and not wrote_current:
    out.append(f"Current={slug}")
    wrote_current = True
elif not saw_theme:
    if out and out[-1].strip():
        out.append("")
    out.append("[Theme]")
    out.append(f"Current={slug}")

dst.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")
PY
      sudo install -m 0644 "$SDDM_CONF_TMP" /etc/sddm.conf.d/kde_settings.conf
      rm -f "$SDDM_CONF_SRC" "$SDDM_CONF_TMP"
      SDDM_ACTIVE_CONF="/etc/sddm.conf.d/kde_settings.conf"
    else
      if sudo test -f /etc/sddm.conf.d/zz-slab.conf; then
        SDDM_ZZ_BAK="/etc/sddm.conf.d/zz-slab.conf.bak.${SDDM_TS}"
        sudo cp -p /etc/sddm.conf.d/zz-slab.conf "$SDDM_ZZ_BAK"
        sudo chmod 0644 "$SDDM_ZZ_BAK"
        echo "Backed up existing SDDM config to $SDDM_ZZ_BAK"
      fi
      SDDM_CONF_TMP="$(mktemp)"
      CLEANUP_TMP+=("$SDDM_CONF_TMP")
      printf "[Theme]\nCurrent=%s\n" "${ACTIVE_SLUG}" > "$SDDM_CONF_TMP"
      sudo install -m 0644 "$SDDM_CONF_TMP" /etc/sddm.conf.d/zz-slab.conf
      rm -f "$SDDM_CONF_TMP"
      SDDM_ACTIVE_CONF="/etc/sddm.conf.d/zz-slab.conf"
    fi
    SDDM_ACTIVE_NAME="$(basename "$SDDM_ACTIVE_CONF")"
    for _sc in /etc/sddm.conf /etc/sddm.conf.d/*.conf; do
      [[ -f "$_sc" ]] || continue
      if [[ "$_sc" == "/etc/sddm.conf" ]]; then
        if grep -qE '^[[:space:]]*(Current|InputMethod)[[:space:]]*=' "$_sc" 2>/dev/null; then
          echo "WARNING: $_sc contains Current= or InputMethod= entries that may affect SDDM behavior." >&2
        fi
        continue
      fi
      _sc_name="$(basename "$_sc")"
      if [[ "$_sc_name" != "$SDDM_ACTIVE_NAME" ]] && [[ "$(printf '%s\n%s\n' "$SDDM_ACTIVE_NAME" "$_sc_name" | LC_ALL=C sort | head -n 1)" == "$SDDM_ACTIVE_NAME" ]]; then
        if grep -qE '^[[:space:]]*(Current|InputMethod)[[:space:]]*=' "$_sc" 2>/dev/null; then
          echo "WARNING: $_sc sorts after ${SDDM_ACTIVE_CONF} and contains overriding Current= or InputMethod= entries." >&2
        fi
      fi
    done
    echo "SDDM theme installed with root:root 0755/0644 permissions."
  fi
fi

if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]]; then
  LAYERSHELL_OK=0
  for _lsdir in /usr/lib64/qt6/qml/org/kde/layershell /usr/lib/*/qt6/qml/org/kde/layershell /usr/lib/qt6/qml/org/kde/layershell; do
    if [[ -d "$_lsdir" ]]; then
      LAYERSHELL_OK=1
      break
    fi
  done
  if [[ "$LAYERSHELL_OK" -eq 0 ]]; then
    echo "WARNING: org.kde.layershell QML module not found. Slab Hub requires LayerShell; on Debian/Ubuntu install qml6-module-org-kde-layershell." >&2
  fi
fi

if [[ "$APPLY" -eq 1 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  _slu_list="$(systemctl --user list-units 'app-plasmashell@*.service' --no-legend --plain 2>/dev/null | awk '{print $1}' || true)"
  while IFS= read -r _slu; do
    [[ -n "$_slu" ]] || continue
    systemctl --user restart "$_slu" >/dev/null 2>&1 || true
  done <<< "$_slu_list"
  systemctl --user restart plasma-plasmashell.service >/dev/null 2>&1 || true
fi

if [[ "$APPLY" -eq 1 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]] && command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
fi

cat <<EOF

${ACTIVE_LABEL} (${ACTIVE_SLUG}) v${VERSION} installation complete!
Backup:
  - Baseline snapshot: ${BASELINE_DIR}
  - Latest snapshot:   ${LAST_BACKUP_DIR:-none}
Extras:
  - Fastfetch: fastfetch --config ${CONFIG_DIR}/fastfetch/${ACTIVE_SLUG}.jsonc
  - Konsole:   Select profile "${ACTIVE_LABEL}" (${PREFIX}/konsole/${ACTIVE_PROFILE})
  - Chrome:    chrome://extensions -> Developer Mode -> Load unpacked -> extras/chrome-${ACTIVE_SLUG}
Notes:
  - Plasma Shell restarts automatically to apply panels and theme caches.
  - Reopen open apps or log out and back in if updated fonts do not appear immediately.
Optional flags:
  - Keep existing panels: ./install.sh --keep-layout
  - Copy files only:      ./install.sh --no-apply
  - Switch variant:       ./install.sh --dark  (or ./install.sh --light)
EOF
