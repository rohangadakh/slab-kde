#!/usr/bin/env bash
set -euo pipefail

if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
  echo "ERROR: Do not run uninstall.sh with sudo or as root." >&2
  exit 1
fi

VERSION="1.2.8"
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
DARK_BASELINE_DIR="${STATE_DIR}/slab-dark/backups/baseline"
CUSTOM_PREFIX=0
DRY_RUN=0
RESTORE_LATEST=0
RESTORE_BASELINE=0
LIST_BACKUPS=0
RESET_APPEARANCE=0
REMOVE_SDDM=0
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
Slab KDE (slab-light / slab-dark) v${VERSION} - Uninstaller

Usage:
  ./uninstall.sh [OPTIONS]

Running ./uninstall.sh removes all Slab files and legacy cursor themes, restores your
pre-Slab baseline backup (or cleans stale Slab config keys and resets to Breeze if no
backup exists), and restarts Plasma Shell so changes apply immediately.

Options:
  --prefix <dir>      Uninstall from custom XDG data prefix (default: ~/.local/share)
  --restore-latest    Restore the immutable pre-Slab baseline (or newest snapshot if absent; default behavior)
  --restore-baseline  Restore the immutable pre-Slab baseline snapshot only
  --list-backups      List available baseline and timestamped backup snapshots
  --reset-appearance  Explicitly reset appearance to Breeze when no backup exists
  --remove-sddm       Remove opt-in SDDM theme from /usr/share/sddm/themes (uses sudo)
  --dry-run           Print removals and restore actions without modifying files
  -h, --help          Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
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
    --restore-latest)
      RESTORE_LATEST=1
      shift
      ;;
    --restore-baseline)
      RESTORE_BASELINE=1
      shift
      ;;
    --list-backups)
      LIST_BACKUPS=1
      shift
      ;;
    --reset-appearance)
      RESET_APPEARANCE=1
      shift
      ;;
    --remove-sddm)
      REMOVE_SDDM=1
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

if [[ "$RESTORE_LATEST" -eq 1 && "$RESTORE_BASELINE" -eq 1 ]]; then
  echo "ERROR: --restore-latest and --restore-baseline are mutually exclusive." >&2
  usage >&2
  exit 2
fi

if [[ "$CUSTOM_PREFIX" -eq 1 ]]; then
  CONFIG_DIR="${PREFIX}/.config"
  STATE_DIR="${PREFIX}/.local/state"
  BACKUP_ROOT="${STATE_DIR}/slab-light/backups"
  BASELINE_DIR="${BACKUP_ROOT}/baseline"
  DARK_BASELINE_DIR="${STATE_DIR}/slab-dark/backups/baseline"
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

if [[ "$REMOVE_SDDM" -eq 1 && ( "$CUSTOM_PREFIX" -eq 1 || "$IS_SANDBOX_HOME" -eq 1 ) ]]; then
  echo "ERROR: --remove-sddm modifies system-wide /usr/share/sddm and /etc/sddm.conf.d and cannot be used with --prefix or a sandboxed HOME/XDG environment." >&2
  exit 2
fi

remove_target() {
  local target="$1"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] rm -rf $target"
  else
    rm -rf "$target"
  fi
}

ini_read() {
  local file="$1"
  local group="$2"
  local key="$3"
  [[ -f "$file" ]] || return 0
  python3 - "$file" "$group" "$key" <<'PY'
import configparser, sys
from pathlib import Path
p = Path(sys.argv[1])
group, key = sys.argv[2], sys.argv[3]
cfg = configparser.RawConfigParser(strict=False, interpolation=None)
cfg.optionxform = str
try:
    raw = p.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
    cfg.read_string("[__slab_root__]\n" + raw)
except Exception:
    sys.exit(0)
if cfg.has_option(group, key):
    print(cfg.get(group, key))
PY
}

restore_key() {
  local target="$1"
  local source="$2"
  local group="$3"
  local key="$4"
  local slab_value="$5"
  [[ -f "$target" ]] || return 0
  local current
  current="$(ini_read "$target" "$group" "$key")"
  [[ "$current" == "$slab_value" ]] || return 0
  local previous=""
  if [[ -f "$source" ]]; then
    previous="$(ini_read "$source" "$group" "$key")"
  fi
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] restore ${group}/${key} in ${target}"
    return 0
  fi
  if ! command -v kwriteconfig6 >/dev/null 2>&1; then
    echo "WARNING: kwriteconfig6 not found; cannot restore ${group}/${key} in ${target}" >&2
    return 0
  fi
  if [[ -n "$previous" ]]; then
    kwriteconfig6 --file "$target" --group "$group" --key "$key" "$previous"
  else
    kwriteconfig6 --file "$target" --group "$group" --key "$key" --delete
  fi
}

delete_key() {
  local target="$1"
  local group="$2"
  local key="$3"
  [[ -f "$target" ]] || return 0
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] delete ${group}/${key} in ${target}"
    return 0
  fi
  command -v kwriteconfig6 >/dev/null 2>&1 || return 0
  kwriteconfig6 --file "$target" --group "$group" --key "$key" --delete
}

if [[ "$LIST_BACKUPS" -eq 1 ]]; then
  python3 - "$BACKUP_ROOT" <<'PY'
import json, sys
from pathlib import Path
root = Path(sys.argv[1])
if not root.is_dir():
    print(f"No backups found under {root}")
    raise SystemExit(0)
for d in sorted(p for p in root.iterdir() if p.is_dir()):
    manifest = {}
    mp = d / "manifest.json"
    if mp.is_file():
        try:
            manifest = json.loads(mp.read_text(encoding="utf-8"))
        except Exception:
            manifest = {}
    origin = manifest.get("origin", "unknown")
    ts = manifest.get("timestamp", d.name)
    files = manifest.get("files", [])
    print(f"{d.name}\torigin={origin}\ttimestamp={ts}\tfiles={len(files)}")
PY
  exit 0
fi

if [[ "$CUSTOM_PREFIX" -eq 0 && "$RESTORE_BASELINE" -eq 0 && "$RESTORE_LATEST" -eq 0 ]]; then
  RESTORE_LATEST=1
fi

restore_dir=""
restore_origin=""
if [[ "$RESTORE_BASELINE" -eq 1 ]]; then
  if [[ -f "${BASELINE_DIR}/manifest.json" ]]; then
    restore_dir="$BASELINE_DIR"
    restore_origin="immutable pre-Slab baseline"
  elif [[ -f "${DARK_BASELINE_DIR}/manifest.json" ]]; then
    restore_dir="$DARK_BASELINE_DIR"
    restore_origin="immutable pre-Slab Dark baseline"
  else
    echo "ERROR: no immutable baseline backup found at ${BASELINE_DIR}" >&2
    exit 1
  fi
elif [[ "$RESTORE_LATEST" -eq 1 ]]; then
  if [[ -f "${BASELINE_DIR}/manifest.json" ]]; then
    restore_dir="$BASELINE_DIR"
    restore_origin="immutable pre-Slab baseline (preferred over newer snapshots)"
  elif [[ -f "${DARK_BASELINE_DIR}/manifest.json" ]]; then
    restore_dir="$DARK_BASELINE_DIR"
    restore_origin="immutable pre-Slab Dark baseline (preferred over newer snapshots)"
  else
    restore_dir="$(python3 - "$BACKUP_ROOT" <<'PY'
import sys
from pathlib import Path
root = Path(sys.argv[1])
if root.is_dir():
    cands = sorted(
        (p for p in root.iterdir() if p.is_dir() and p.name != "baseline" and (p / "manifest.json").is_file()),
        key=lambda p: p.name,
    )
    if cands:
        print(str(cands[-1]))
PY
)"
    if [[ -n "$restore_dir" ]]; then
      restore_origin="latest timestamped snapshot"
    fi
  fi
fi

echo "Removing Slab KDE (${SLUG} / ${DARK_SLUG}) from ${PREFIX} ..."

if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]]; then
  QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
  if [[ -n "$QDBUS_BIN" ]] && "$QDBUS_BIN" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
    "$QDBUS_BIN" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
var targets = ["org.kde.slab.pager", "org.kde.slab.hub", "org.kde.slab.island", "org.kde.slab.deck"];
var ps = panels();
for (var i = 0; i < ps.length; i++) {
  var ws = ps[i].widgets();
  for (var j = ws.length - 1; j >= 0; j--) {
    if (targets.indexOf(ws[j].type) >= 0) {
      ws[j].remove();
    }
  }
}
' >/dev/null 2>&1 || echo "WARNING: could not remove Slab widgets from live panels." >&2
    "$QDBUS_BIN" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
var targets = ["org.kde.slab.widget.clock", "org.kde.slab.widget.weather", "org.kde.slab.widget.notes", "org.kde.slab.widget.media", "org.kde.slab.widget.timer", "org.kde.slab.widget.sticker", "org.kde.slab.widget.meters"];
var ds = desktops();
for (var i = 0; i < ds.length; i++) {
  var ws = ds[i].widgets();
  for (var j = ws.length - 1; j >= 0; j--) {
    if (targets.indexOf(ws[j].type) >= 0) {
      ws[j].remove();
    }
  }
}
' >/dev/null 2>&1 || echo "WARNING: could not remove Slab desktop widgets from desktop containments." >&2
  else
    echo "WARNING: no running Plasma session; skipping live panel widget cleanup." >&2
  fi
fi

remove_target "${PREFIX}/plasma/look-and-feel/${LNF_ID}"
remove_target "${PREFIX}/plasma/look-and-feel/${DARK_LNF_ID}"
remove_target "${PREFIX}/color-schemes/${SCHEME}.colors"
remove_target "${PREFIX}/color-schemes/${DARK_SCHEME}.colors"
remove_target "${PREFIX}/plasma/desktoptheme/${SLUG}"
remove_target "${PREFIX}/plasma/desktoptheme/${DARK_SLUG}"
remove_target "${PREFIX}/aurorae/themes/${SLUG}"
remove_target "${PREFIX}/aurorae/themes/${DARK_SLUG}"
remove_target "${PREFIX}/icons/slab-icons-light"
remove_target "${PREFIX}/icons/slab-icons-dark"
shopt -s nullglob
for _legacy_cur in "${PREFIX}/icons/slab-cursors-"*; do
  remove_target "$_legacy_cur"
done
if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
  for _legacy_cur in "${HOME}/.icons/slab-cursors-"*; do
    remove_target "$_legacy_cur"
  done
fi
shopt -u nullglob
remove_target "${PREFIX}/kwin/tabbox/${SLUG}"
remove_target "${PREFIX}/kwin/tabbox/${DARK_SLUG}"
remove_target "${PREFIX}/kwin/scripts/slab-krunner-pos"
remove_target "${PREFIX}/kwin/scripts/slab-window-gaps"
remove_target "${PREFIX}/konsole/${SCHEME}.colorscheme"
remove_target "${PREFIX}/konsole/${DARK_SCHEME}.colorscheme"
remove_target "${PREFIX}/konsole/${PROFILE_NAME}"
remove_target "${PREFIX}/konsole/${DARK_PROFILE_NAME}"
remove_target "${PREFIX}/konsole/${SCHEME}.profile"
remove_target "${PREFIX}/konsole/${DARK_SCHEME}.profile"
remove_target "${PREFIX}/wallpapers/${SCHEME}"
remove_target "${PREFIX}/wallpapers/${DARK_SCHEME}"
remove_target "${PREFIX}/wallpapers/${SLUG}"
remove_target "${PREFIX}/wallpapers/${DARK_SLUG}"
remove_target "${CONFIG_DIR}/Kvantum/${SCHEME}"
remove_target "${CONFIG_DIR}/Kvantum/${DARK_SCHEME}"
remove_target "${CONFIG_DIR}/fastfetch/${SLUG}.jsonc"
remove_target "${CONFIG_DIR}/fastfetch/${DARK_SLUG}.jsonc"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.island"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.deck"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.pager"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.hub"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.clock"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.weather"
if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
  remove_target "${HOME}/.local/share/plasma/plasmoids/org.kde.slab.widget.weather"
fi
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.notes"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.media"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.timer"
remove_target "${PREFIX}/plasma/plasmoids/org.kde.slab.widget.sticker"
remove_target "${PREFIX}/slab-light/scripts/slab_stickers.py"
if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
  remove_target "${PREFIX}/slab-light/sticker-venv"
  remove_target "${XDG_CACHE_HOME:-$HOME/.cache}/slab-light/models/u2netp.onnx"
fi
for _slab_user_file in scratch_note.txt tasks.json events.json hub_config.json; do
  if [[ -f "${PREFIX}/slab-light/${_slab_user_file}" ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] preserve ${PREFIX}/slab-light/${_slab_user_file} to ${STATE_DIR}/slab-light/${_slab_user_file}"
    else
      mkdir -p "${STATE_DIR}/slab-light"
      cp -a "${PREFIX}/slab-light/${_slab_user_file}" "${STATE_DIR}/slab-light/${_slab_user_file}"
    fi
  fi
done
remove_target "${PREFIX}/fonts/${SLUG}"
remove_target "${PREFIX}/org.kde.syntax-highlighting/themes/${SLUG}.theme"
remove_target "${PREFIX}/org.kde.syntax-highlighting/themes/${DARK_SLUG}.theme"
remove_target "${PREFIX}/slab-light"
remove_target "${STATE_DIR}/slab-light/theme_mode.json"
remove_target "${CONFIG_DIR}/kitty/themes/${SLUG}.conf"
remove_target "${CONFIG_DIR}/kitty/themes/${DARK_SLUG}.conf"
remove_target "${CONFIG_DIR}/alacritty/themes/${SLUG}.toml"
remove_target "${CONFIG_DIR}/alacritty/themes/${DARK_SLUG}.toml"

for gtk_ver in gtk-3.0 gtk-4.0; do
  gtk_dir="${CONFIG_DIR}/${gtk_ver}"
  remove_target "${gtk_dir}/${SLUG}-override.css"
  remove_target "${gtk_dir}/${DARK_SLUG}-override.css"
  gtk_css="${gtk_dir}/gtk.css"
  if [[ -L "$gtk_css" ]]; then
    echo "WARNING: $gtk_css is a symlink; skipping GTK CSS cleanup to protect externally managed dotfiles." >&2
    continue
  fi
  if [[ -f "$gtk_css" ]]; then
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[dry-run] strip SLAB OVERRIDE block and legacy raw Slab CSS from $gtk_css"
    else
      python3 -c '
from pathlib import Path
import re, sys
p = Path(sys.argv[1])
txt = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", p.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n"))
cleaned = re.sub(
    r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/.*?/\* END SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/[ \t]*\r?\n?",
    "",
    txt,
    flags=re.S,
)
if (
    "@define-color headerbar_bg_color #FFE066;" in cleaned
    and ".sidebar, placessidebar {" in cleaned
    and "entry:focus, searchentry:focus {" in cleaned
):
    start = cleaned.find("@define-color window_bg_color ")
    if start >= 0:
        end_m = re.search(r"scrollbar slider:hover\s*\{[^}]*\}[ \t]*\r?\n?", cleaned[start:], flags=re.S)
        if end_m is not None:
            cleaned = cleaned[:start] + cleaned[start + end_m.end() :]
colors_re = re.compile(
    r"""^[ \t]*@import\s+(?:url\(\s*(['\''"]?)colors\.css\1\s*\)|(['\''"])colors\.css\2)\s*;[ \t]*$""",
    re.M,
)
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
    p.write_text(out + "\n", encoding="utf-8", newline="\n")
else:
    p.unlink()
' "$gtk_css"
    fi
  fi
  gtk_baks=()
  _gtk_bak_list="${STATE_DIR}/slab-light/gtk_backups.list"
  if [[ -f "$_gtk_bak_list" ]]; then
    while IFS= read -r _recorded_bak; do
      [[ -n "$_recorded_bak" ]] || continue
      if [[ "$_recorded_bak" == "${gtk_css}.bak."* && -f "$_recorded_bak" ]]; then
        gtk_baks+=("$_recorded_bak")
      fi
    done < "$_gtk_bak_list"
  fi
  if [[ ${#gtk_baks[@]} -gt 0 ]]; then
    baseline_gtk="${BASELINE_DIR}/${gtk_ver}/gtk.css"
    if [[ -f "$baseline_gtk" ]]; then
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "[dry-run] restore $gtk_css from $baseline_gtk"
      else
        cp -a "$baseline_gtk" "$gtk_css"
      fi
    else
      oldest_bak="$(printf '%s\n' "${gtk_baks[@]}" | sort | head -n 1)"
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "[dry-run] restore $gtk_css from $oldest_bak"
      else
        cp -a "$oldest_bak" "$gtk_css"
      fi
    fi
    for gtk_bak in "${gtk_baks[@]}"; do
      remove_target "$gtk_bak"
    done
  fi
done
if [[ -f "${STATE_DIR}/slab-light/gtk_backups.list" ]]; then
  remove_target "${STATE_DIR}/slab-light/gtk_backups.list"
fi

if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]]; then
  CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}"
  remove_target "${CACHE_DIR}/plasma_theme_${SLUG}"*
  remove_target "${CACHE_DIR}/plasma_theme_${DARK_SLUG}"*
fi

WAS_SLAB_ACTIVE=0
if [[ "$(ini_read "${CONFIG_DIR}/plasmarc" "Theme" "name")" == "$SLUG" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/plasmarc" "Theme" "name")" == "$DARK_SLUG" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/kdeglobals" "KDE" "LookAndFeelPackage")" == "$LNF_ID" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/kdeglobals" "KDE" "LookAndFeelPackage")" == "$DARK_LNF_ID" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/kdeglobals" "General" "ColorScheme")" == "$SCHEME" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/kdeglobals" "General" "ColorScheme")" == "$DARK_SCHEME" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/kwinrc" "org.kde.kdecoration2" "theme")" == "__aurorae__svg__${SLUG}" ]] \
  || [[ "$(ini_read "${CONFIG_DIR}/kwinrc" "org.kde.kdecoration2" "theme")" == "__aurorae__svg__${DARK_SLUG}" ]]; then
  WAS_SLAB_ACTIVE=1
fi

if [[ -n "$restore_dir" ]]; then
  echo "Restoring ${restore_origin} from ${restore_dir} ..."
  RESTORE_LIST="$(python3 - "$restore_dir" <<'PY'
import json, sys
from pathlib import Path
d = Path(sys.argv[1])
manifest = {}
mp = d / "manifest.json"
if mp.is_file():
    try:
        manifest = json.loads(mp.read_text(encoding="utf-8"))
    except Exception:
        manifest = {}
files = manifest.get("files") or []
if not files:
    files = [
        "kdeglobals", "kwinrc", "kglobalshortcutsrc", "plasmarc", "plasmashellrc",
        "plasma-org.kde.plasma.desktop-appletsrc", "ksplashrc", "kscreenlockerrc",
        "Kvantum/kvantum.kvconfig", "konsolerc", "fastfetch/config.jsonc",
        "kcminputrc", "krunnerrc", "plasmanotifyrc", "plasmaparc",
        "gtk-3.0/gtk.css", "gtk-4.0/gtk.css",
    ]
print("\n".join(files))
PY
)"
  while IFS= read -r rel; do
    [[ -n "$rel" ]] || continue
    src="${restore_dir%/}/${rel}"
    if [[ -f "$src" ]]; then
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "[dry-run] restore ${src} -> ${CONFIG_DIR}/${rel}"
      else
        mkdir -p "$(dirname "${CONFIG_DIR}/${rel}")"
        cp -a "$src" "${CONFIG_DIR}/${rel}"
      fi
    fi
  done <<< "$RESTORE_LIST"
elif [[ "$RESTORE_LATEST" -eq 1 ]]; then
  if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then
    if [[ "$RESET_APPEARANCE" -eq 1 ]]; then
      echo "No backup snapshot found; --reset-appearance requested, resetting appearance and layout to Breeze..."
      if [[ "$DRY_RUN" -eq 1 ]]; then
        echo "[dry-run] kwriteconfig6 reset ColorScheme/Theme/LookAndFeelPackage/KSplash/kwinrc decoration to Breeze"
        echo "[dry-run] plasma-apply-lookandfeel -a org.kde.breeze.desktop --resetLayout"
      elif [[ "$IS_SANDBOX_HOME" -eq 0 ]]; then
        command -v plasma-apply-colorscheme >/dev/null 2>&1 && plasma-apply-colorscheme BreezeLight >/dev/null 2>&1 || true
        command -v plasma-apply-desktoptheme >/dev/null 2>&1 && plasma-apply-desktoptheme default >/dev/null 2>&1 || true
        command -v kwriteconfig6 >/dev/null 2>&1 && kwriteconfig6 --file "${CONFIG_DIR}/kdeglobals" --group KDE --key LookAndFeelPackage org.kde.breeze.desktop || true
        command -v kwriteconfig6 >/dev/null 2>&1 && kwriteconfig6 --file "${CONFIG_DIR}/ksplashrc" --group KSplash --key Theme org.kde.breeze.desktop || true
        command -v kwriteconfig6 >/dev/null 2>&1 && kwriteconfig6 --file "${CONFIG_DIR}/kwinrc" --group org.kde.kdecoration2 --key library org.kde.breeze || true
        command -v kwriteconfig6 >/dev/null 2>&1 && kwriteconfig6 --file "${CONFIG_DIR}/kwinrc" --group org.kde.kdecoration2 --key theme Breeze || true
        command -v plasma-apply-lookandfeel >/dev/null 2>&1 && plasma-apply-lookandfeel -a org.kde.breeze.desktop --resetLayout >/dev/null 2>&1 || true
      fi
    else
      echo "INFO: No backup snapshot found; leaving active appearance and panel layout unchanged to avoid destructive resets."
      echo "INFO: Re-run with ./uninstall.sh --reset-appearance if you want to reset ColorScheme, Plasma Theme, LookAndFeel, KSplash, window decoration, and panel layout to Breeze."
    fi
  fi
fi

konsolerc="${CONFIG_DIR}/konsolerc"
baseline_konsolerc="${restore_dir:-$BASELINE_DIR}/konsolerc"
if [[ -f "${BASELINE_DIR}/konsolerc" ]]; then
  baseline_konsolerc="${BASELINE_DIR}/konsolerc"
fi
cur_konsole_profile="$(ini_read "$konsolerc" "Desktop Entry" "DefaultProfile")"
IS_SLAB_KONSOLE=0
if [[ "$cur_konsole_profile" == "${PROFILE_NAME}" || "$cur_konsole_profile" == "${DARK_PROFILE_NAME}" || "$cur_konsole_profile" == "${SCHEME}.profile" || "$cur_konsole_profile" == "${DARK_SCHEME}.profile" ]]; then
  IS_SLAB_KONSOLE=1
  restore_key "$konsolerc" "$baseline_konsolerc" "Desktop Entry" "DefaultProfile" "${PROFILE_NAME}"
  restore_key "$konsolerc" "$baseline_konsolerc" "Desktop Entry" "DefaultProfile" "${DARK_PROFILE_NAME}"
  restore_key "$konsolerc" "$baseline_konsolerc" "Desktop Entry" "DefaultProfile" "${SCHEME}.profile"
  restore_key "$konsolerc" "$baseline_konsolerc" "Desktop Entry" "DefaultProfile" "${DARK_SCHEME}.profile"
fi
if [[ "$IS_SLAB_KONSOLE" -eq 1 || ( -n "$restore_dir" && -f "$baseline_konsolerc" ) ]]; then
  restore_key "$konsolerc" "$baseline_konsolerc" "TabBar" "TabBarPosition" "Top"
  restore_key "$konsolerc" "$baseline_konsolerc" "TabBar" "TabBarVisibility" "ShowTabBarWhenNeeded"
  restore_key "$konsolerc" "$baseline_konsolerc" "TabBar" "ExpandTabWidth" "false"
  restore_key "$konsolerc" "$baseline_konsolerc" "TabBar" "CloseTabButton" "OnEachTab"
fi
restore_key "$konsolerc" "$baseline_konsolerc" "UiSettings" "ColorScheme" "$SCHEME"
restore_key "$konsolerc" "$baseline_konsolerc" "UiSettings" "ColorScheme" "$DARK_SCHEME"

plasmanotifyrc="${CONFIG_DIR}/plasmanotifyrc"
baseline_plasmanotifyrc="${restore_dir:-$BASELINE_DIR}/plasmanotifyrc"
if [[ -n "$restore_dir" && -f "$baseline_plasmanotifyrc" ]]; then
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "PopupPosition" "TopRight"
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "ShowPopupTimeout" "false"
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "PopupTimeout" "5000"
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "LowPriorityPopups" "false"
elif [[ "$WAS_SLAB_ACTIVE" -eq 1 ]] \
  && [[ "$(ini_read "$plasmanotifyrc" "Notifications" "PopupPosition")" == "TopRight" ]] \
  && [[ "$(ini_read "$plasmanotifyrc" "Notifications" "ShowPopupTimeout")" == "false" ]] \
  && [[ "$(ini_read "$plasmanotifyrc" "Notifications" "PopupTimeout")" == "5000" ]] \
  && [[ "$(ini_read "$plasmanotifyrc" "Notifications" "LowPriorityPopups")" == "false" ]]; then
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "PopupPosition" "TopRight"
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "ShowPopupTimeout" "false"
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "PopupTimeout" "5000"
  restore_key "$plasmanotifyrc" "$baseline_plasmanotifyrc" "Notifications" "LowPriorityPopups" "false"
fi

kdeglobals="${CONFIG_DIR}/kdeglobals"
baseline_kdeglobals="${restore_dir:-$BASELINE_DIR}/kdeglobals"
restore_key "$kdeglobals" "$baseline_kdeglobals" "KDE" "LookAndFeelPackage" "$LNF_ID"
restore_key "$kdeglobals" "$baseline_kdeglobals" "KDE" "LookAndFeelPackage" "$DARK_LNF_ID"
restore_key "$kdeglobals" "$baseline_kdeglobals" "Icons" "Theme" "slab-icons-light"
restore_key "$kdeglobals" "$baseline_kdeglobals" "Icons" "Theme" "slab-icons-dark"
restore_key "$kdeglobals" "$baseline_kdeglobals" "KDE" "widgetStyle" "kvantum"
restore_key "$kdeglobals" "$baseline_kdeglobals" "General" "ColorScheme" "$SCHEME"
restore_key "$kdeglobals" "$baseline_kdeglobals" "General" "ColorScheme" "$DARK_SCHEME"
if [[ -z "$restore_dir" && -f "$kdeglobals" ]]; then
  for _font_spec in "General:font" "General:fixed" "General:menuFont" "General:toolBarFont" "General:smallestReadableFont" "WM:activeFont"; do
    _fgroup="${_font_spec%%:*}"
    _fkey="${_font_spec#*:}"
    _fval="$(ini_read "$kdeglobals" "$_fgroup" "$_fkey")"
    if [[ "$_fval" == "Plus Jakarta Sans"* || "$_fval" == "JetBrains Mono"* ]]; then
      delete_key "$kdeglobals" "$_fgroup" "$_fkey"
    fi
  done
fi
cur_cursor="$(ini_read "${CONFIG_DIR}/kcminputrc" "Mouse" "cursorTheme")"
if [[ "$cur_cursor" == slab-cursors-* ]]; then
  base_cursor="$(ini_read "${restore_dir:-$BASELINE_DIR}/kcminputrc" "Mouse" "cursorTheme")"
  if [[ -n "$base_cursor" && "$base_cursor" != slab-cursors-* ]]; then
    restore_key "${CONFIG_DIR}/kcminputrc" "${restore_dir:-$BASELINE_DIR}/kcminputrc" "Mouse" "cursorTheme" "$cur_cursor"
  elif [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] reset Mouse/cursorTheme in ${CONFIG_DIR}/kcminputrc from ${cur_cursor} to breeze_cursors"
  elif command -v kwriteconfig6 >/dev/null 2>&1; then
    kwriteconfig6 --file "${CONFIG_DIR}/kcminputrc" --group Mouse --key cursorTheme breeze_cursors
  fi
  if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]] && command -v plasma-apply-cursortheme >/dev/null 2>&1; then
    plasma-apply-cursortheme "${base_cursor:-breeze_cursors}" >/dev/null 2>&1 || true
  fi
fi
appletsrc="${CONFIG_DIR}/plasma-org.kde.plasma.desktop-appletsrc"
if [[ -f "$appletsrc" ]]; then
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] clean SlabLight/SlabDark wallpaper paths and removed Slab widget entries from ${appletsrc}"
  else
    APPLETS_CLEANED="$(python3 - "$appletsrc" <<'PY'
import re, sys
from pathlib import Path

cfg_path = Path(sys.argv[1])
text = cfg_path.read_text(encoding="utf-8", errors="replace")
blocks = []
cur_head = None
cur_lines = []
for line in text.splitlines():
    if line.startswith("[") and line.endswith("]"):
        if cur_head is not None or cur_lines:
            blocks.append((cur_head, cur_lines))
        cur_head = line
        cur_lines = []
    else:
        cur_lines.append(line)
if cur_head is not None or cur_lines:
    blocks.append((cur_head, cur_lines))

slab_wall_tokens = (
    "slab-light-studio-4k.png",
    "slab-light-editorial-4k.png",
    "slab-dark-studio-4k.png",
    "slab-dark-editorial-4k.png",
    "/wallpapers/SlabLight",
    "/wallpapers/SlabDark",
    "/wallpapers/slab-light",
    "/wallpapers/slab-dark",
)

removed_applet_prefixes = set()
removed_applet_ids = {}
for head, lines in blocks:
    if not head:
        continue
    m = re.match(r"^(\[Containments\]\[(\d+)\]\[Applets\]\[(\d+)\])$", head)
    if m and any(l.strip().startswith("plugin=org.kde.slab.") for l in lines):
        removed_applet_prefixes.add(m.group(1))
        removed_applet_ids.setdefault(m.group(2), set()).add(m.group(3))

changed = False
out_blocks = []
for head, lines in blocks:
    if head and any(head == p or head.startswith(p[:-1] + "][") for p in removed_applet_prefixes):
        changed = True
        continue
    if head:
        m_ord = re.match(r"^\[Containments\]\[(\d+)\]\[General\]$", head)
        if m_ord and m_ord.group(1) in removed_applet_ids:
            drop = removed_applet_ids[m_ord.group(1)]
            new_lines = []
            for l in lines:
                if l.startswith("AppletOrder="):
                    items = [x for x in l.split("=", 1)[1].split(";") if x and x not in drop]
                    nl = "AppletOrder=" + ";".join(items)
                    if nl != l:
                        changed = True
                    new_lines.append(nl)
                else:
                    new_lines.append(l)
            lines = new_lines
        if head.endswith("[Wallpaper][org.kde.image][General]"):
            new_lines = []
            for l in lines:
                if l.startswith(("Image=", "PreviewImage=")) and any(tok in l for tok in slab_wall_tokens):
                    changed = True
                    continue
                new_lines.append(l)
            lines = new_lines
    out_blocks.append((head, lines))

if changed:
    rendered = []
    for head, lines in out_blocks:
        if head is not None:
            rendered.append(head)
        rendered.extend(lines)
    cfg_path.write_text("\n".join(rendered).rstrip() + "\n", encoding="utf-8", newline="\n")
print("1" if changed else "0")
PY
)"
    if [[ "$APPLETS_CLEANED" == "1" && -z "$restore_dir" && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]]; then
      command -v plasma-apply-lookandfeel >/dev/null 2>&1 && plasma-apply-lookandfeel -a org.kde.breeze.desktop --resetLayout >/dev/null 2>&1 || true
    fi
  fi
fi
restore_key "${CONFIG_DIR}/plasmarc" "${restore_dir:-$BASELINE_DIR}/plasmarc" "Theme" "name" "$SLUG"
restore_key "${CONFIG_DIR}/plasmarc" "${restore_dir:-$BASELINE_DIR}/plasmarc" "Theme" "name" "$DARK_SLUG"
restore_key "${CONFIG_DIR}/kwinrc" "${restore_dir:-$BASELINE_DIR}/kwinrc" "TabBox" "LayoutName" "$SLUG"
restore_key "${CONFIG_DIR}/kwinrc" "${restore_dir:-$BASELINE_DIR}/kwinrc" "TabBox" "LayoutName" "$DARK_SLUG"
cur_deco_theme="$(ini_read "${CONFIG_DIR}/kwinrc" "org.kde.kdecoration2" "theme")"
if [[ "$cur_deco_theme" == "__aurorae__svg__${SLUG}" || "$cur_deco_theme" == "__aurorae__svg__${DARK_SLUG}" ]]; then
  restore_key "${CONFIG_DIR}/kwinrc" "${restore_dir:-$BASELINE_DIR}/kwinrc" "org.kde.kdecoration2" "theme" "__aurorae__svg__${SLUG}"
  restore_key "${CONFIG_DIR}/kwinrc" "${restore_dir:-$BASELINE_DIR}/kwinrc" "org.kde.kdecoration2" "theme" "__aurorae__svg__${DARK_SLUG}"
  restore_key "${CONFIG_DIR}/kwinrc" "${restore_dir:-$BASELINE_DIR}/kwinrc" "org.kde.kdecoration2" "library" "org.kde.kwin.aurorae.v2"
  restore_key "${CONFIG_DIR}/kwinrc" "${restore_dir:-$BASELINE_DIR}/kwinrc" "org.kde.kdecoration2" "library" "org.kde.kwin.aurorae"
fi
restore_key "${CONFIG_DIR}/ksplashrc" "${restore_dir:-$BASELINE_DIR}/ksplashrc" "KSplash" "Theme" "$LNF_ID"
restore_key "${CONFIG_DIR}/ksplashrc" "${restore_dir:-$BASELINE_DIR}/ksplashrc" "KSplash" "Theme" "$DARK_LNF_ID"
restore_key "${CONFIG_DIR}/ksplashrc" "${restore_dir:-$BASELINE_DIR}/ksplashrc" "KSplash" "Engine" "KSplashQML"
restore_key "${CONFIG_DIR}/kscreenlockerrc" "${restore_dir:-$BASELINE_DIR}/kscreenlockerrc" "Daemon" "Theme" "$LNF_ID"
restore_key "${CONFIG_DIR}/kscreenlockerrc" "${restore_dir:-$BASELINE_DIR}/kscreenlockerrc" "Daemon" "Theme" "$DARK_LNF_ID"
if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]]; then
  GTK_TOUCHED="$(python3 - "${CONFIG_DIR}" "${BASELINE_DIR}" <<'PY'
import configparser, os, sys, tempfile
from pathlib import Path
config_home = Path(sys.argv[1])
baseline_dir = Path(sys.argv[2])
touched = False
for ver in ("gtk-3.0", "gtk-4.0"):
    ini_path = config_home / ver / "settings.ini"
    if not ini_path.is_file():
        continue
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    try:
        parser.read(ini_path, encoding="utf-8")
    except Exception:
        continue
    if parser.has_section("Settings"):
        cur_icon = parser.get("Settings", "gtk-icon-theme-name", fallback="")
        if cur_icon in ("slab-icons-light", "slab-icons-dark"):
            touched = True
            base_ini = baseline_dir / ver / "settings.ini"
            base_parser = configparser.ConfigParser(interpolation=None, strict=False)
            base_parser.optionxform = str
            if base_ini.is_file():
                try:
                    base_parser.read(base_ini, encoding="utf-8")
                except Exception:
                    pass
            base_icon = base_parser.get("Settings", "gtk-icon-theme-name", fallback="breeze") if base_parser.has_section("Settings") else "breeze"
            base_theme = base_parser.get("Settings", "gtk-theme-name", fallback="Breeze") if base_parser.has_section("Settings") else "Breeze"
            base_prefer = base_parser.get("Settings", "gtk-application-prefer-dark-theme", fallback="false") if base_parser.has_section("Settings") else "false"
            if base_icon in ("slab-icons-light", "slab-icons-dark", ""):
                base_icon = "breeze"
            parser.set("Settings", "gtk-application-prefer-dark-theme", base_prefer)
            parser.set("Settings", "gtk-icon-theme-name", base_icon)
            if parser.has_option("Settings", "gtk-theme-name") and parser.get("Settings", "gtk-theme-name", fallback="").lower().startswith("slab"):
                parser.set("Settings", "gtk-theme-name", base_theme)
            fd, tmp_name = tempfile.mkstemp(prefix=".settings.", suffix=".tmp", dir=str(ini_path.parent))
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                parser.write(handle)
            os.replace(tmp_name, ini_path)
print("1" if touched else "0")
PY
)"
  if command -v gsettings >/dev/null 2>&1; then
    cur_gs_icon="$(gsettings get org.gnome.desktop.interface icon-theme 2>/dev/null | tr -d "'" || true)"
    if [[ "$GTK_TOUCHED" == "1" || "$cur_gs_icon" == "slab-icons-light" || "$cur_gs_icon" == "slab-icons-dark" ]]; then
      gsettings set org.gnome.desktop.interface color-scheme 'default' >/dev/null 2>&1 || true
      gsettings set org.gnome.desktop.interface icon-theme 'breeze' >/dev/null 2>&1 || true
      gsettings set org.gnome.desktop.interface gtk-theme 'Breeze' >/dev/null 2>&1 || true
    fi
  fi
fi
delete_key "${CONFIG_DIR}/kwinrc" "Plugins" "slab-window-gapsEnabled"
delete_key "${CONFIG_DIR}/kwinrc" "Plugins" "slab-krunner-posEnabled"

BUSCTL_BIN="$(command -v busctl || true)"
if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && -n "${BUSCTL_BIN}" ]]; then
  minimize_key="$("${BUSCTL_BIN}" --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel shortcut as 4 kwin "MinimizeAll" KWin "Minimize all windows" 2>/dev/null | awk '$1=="ai" { for (i=3;i<=NF;i++) if ($i ~ /^[0-9]+$/ && $i+0>0) { print $i; exit } }' || true)"
  if [[ -n "${minimize_key}" && "${minimize_key}" != "ai" ]]; then
    "${BUSCTL_BIN}" --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel setShortcut asaiu 4 kwin "Show Desktop" KWin "Peek at Desktop" 1 "${minimize_key}" 4 >/dev/null 2>&1 || true
    "${BUSCTL_BIN}" --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel setShortcut asaiu 4 kwin "MinimizeAll" KWin "Minimize all windows" 0 4 >/dev/null 2>&1 || true
  fi
fi
if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]] && command -v kwriteconfig6 >/dev/null 2>&1; then
  if [[ "$(ini_read "${CONFIG_DIR}/kglobalshortcutsrc" kwin MinimizeAll)" == Meta+D,* ]]; then
    kwriteconfig6 --file "${CONFIG_DIR}/kglobalshortcutsrc" --group kwin --key MinimizeAll "none,none,Minimize all windows"
    kwriteconfig6 --file "${CONFIG_DIR}/kglobalshortcutsrc" --group kwin --key "Show Desktop" "Meta+D,Meta+D,Peek at Desktop"
  fi
fi
delete_key "${CONFIG_DIR}/kwinrc" "Plugins" "minimizeallEnabled"

if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]]; then
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] restore stock kwinrc popup transition effects"
  else
    if command -v kwriteconfig6 >/dev/null 2>&1; then
      kwriteconfig6 --file kwinrc --group Plugins --key slidingpopupsEnabled true >/dev/null 2>&1 || true
      kwriteconfig6 --file kwinrc --group Plugins --key fadingpopupsEnabled true >/dev/null 2>&1 || true
      kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideInTime --delete >/dev/null 2>&1 || true
      kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideOutTime --delete >/dev/null 2>&1 || true
    fi
    QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
    if [[ -n "${QDBUS_BIN}" ]]; then
      "${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect fadingpopups >/dev/null 2>&1 || true
      "${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups >/dev/null 2>&1 || true
      "${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
    fi
  fi
fi

if [[ "$REMOVE_SDDM" -eq 1 ]]; then
  SDDM_TARGET_RO="$(python3 -c 'import os; p="/usr/share/sddm/themes" if os.path.exists("/usr/share/sddm/themes") else "/usr"; print(1 if (os.statvfs(p).f_flag & os.ST_RDONLY) else 0)' 2>/dev/null || echo 0)"
  if [[ "$SDDM_TARGET_RO" -eq 1 ]]; then
    echo "WARNING: /usr is mounted read-only (immutable distro such as Kinoite/Bazzite/SteamOS); skipping SDDM theme removal." >&2
  elif [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[dry-run] sudo rm -rf /usr/share/sddm/themes/${SLUG} /usr/share/sddm/themes/${DARK_SLUG} /etc/sddm.conf.d/zz-slab.conf /etc/sddm.conf.d/10-slab.conf /etc/sddm.conf.d/slab-light.conf"
    echo "[dry-run] if /etc/sddm.conf.d/kde_settings.conf has [Theme] Current=${SLUG} or ${DARK_SLUG}: restore previous non-Slab Current= from newest kde_settings.conf.bak.* or remove Current="
    echo "[dry-run] preserve any existing /etc/sddm.conf.d/{zz-slab,10-slab,slab-light,kde_settings}.conf.bak.* backups and report newest path"
  else
    sudo rm -rf "/usr/share/sddm/themes/${SLUG}" "/usr/share/sddm/themes/${DARK_SLUG}" "/etc/sddm.conf.d/zz-slab.conf" "/etc/sddm.conf.d/10-slab.conf" "/etc/sddm.conf.d/slab-light.conf"
    if sudo test -f /etc/sddm.conf.d/kde_settings.conf; then
      SDDM_KDE_CUR="$(mktemp)"
      SDDM_KDE_OUT="$(mktemp)"
      SDDM_KDE_BAK_DIR="$(mktemp -d)"
      CLEANUP_TMP+=("$SDDM_KDE_CUR" "$SDDM_KDE_OUT" "$SDDM_KDE_BAK_DIR")
      sudo cat /etc/sddm.conf.d/kde_settings.conf > "$SDDM_KDE_CUR"
      BAK_IDX=0
      while IFS= read -r _bak_file; do
        [[ -n "$_bak_file" ]] || continue
        sudo cat "$_bak_file" > "${SDDM_KDE_BAK_DIR}/${BAK_IDX}.conf"
        BAK_IDX=$((BAK_IDX + 1))
      done < <(sudo python3 - <<'PY' 2>/dev/null || true
from pathlib import Path
d = Path("/etc/sddm.conf.d")
if d.is_dir():
    files = []
    for p in d.iterdir():
        try:
            if p.is_file() and p.name.startswith("kde_settings.conf.bak."):
                files.append((p.stat().st_mtime, str(p)))
        except OSError:
            pass
    files.sort(key=lambda item: item[0], reverse=True)
    for _, path in files:
        print(path)
PY
)
      SDDM_KDE_CHANGED="$(python3 - "$SDDM_KDE_CUR" "$SDDM_KDE_OUT" "$SDDM_KDE_BAK_DIR" "$SLUG" "$DARK_SLUG" <<'PY'
import re
import sys
from pathlib import Path

cur_path = Path(sys.argv[1])
out_path = Path(sys.argv[2])
bak_dir = Path(sys.argv[3])
slab_slugs = {sys.argv[4], sys.argv[5]}

def read_theme_current(path: Path) -> str:
    in_theme = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        st = line.strip()
        if st.startswith("[") and st.endswith("]"):
            in_theme = (st == "[Theme]")
            continue
        if in_theme and re.match(r"^Current\s*=", st):
            return st.split("=", 1)[1].strip()
    return ""

cur_val = read_theme_current(cur_path)
if cur_val not in slab_slugs:
    print("0")
    raise SystemExit(0)

restore_val = ""
if bak_dir.is_dir():
    for bak_path in sorted(bak_dir.glob("*.conf"), key=lambda p: int(p.stem)):
        cand = read_theme_current(bak_path)
        if cand and cand not in slab_slugs:
            restore_val = cand
            break

lines = cur_path.read_text(encoding="utf-8", errors="replace").splitlines()
out = []
in_theme = False
replaced = False
for line in lines:
    st = line.strip()
    if st.startswith("[") and st.endswith("]"):
        in_theme = (st == "[Theme]")
        out.append(line)
        continue
    if in_theme and re.match(r"^Current\s*=", st):
        if restore_val and not replaced:
            out.append(f"Current={restore_val}")
            replaced = True
        continue
    out.append(line)

out_path.write_text("\n".join(out) + ("\n" if out else ""), encoding="utf-8", newline="\n")
print("1")
PY
)"
      if [[ "$SDDM_KDE_CHANGED" == "1" ]]; then
        sudo install -m 0644 "$SDDM_KDE_OUT" /etc/sddm.conf.d/kde_settings.conf
      fi
      rm -rf "$SDDM_KDE_CUR" "$SDDM_KDE_OUT" "$SDDM_KDE_BAK_DIR"
    fi
    NEWEST_SDDM_BAK="$(sudo python3 - <<'PY' 2>/dev/null || true
from pathlib import Path
d = Path("/etc/sddm.conf.d")
prefixes = ("zz-slab.conf.bak.", "10-slab.conf.bak.", "slab-light.conf.bak.", "kde_settings.conf.bak.")
if d.is_dir():
    files = []
    for p in d.iterdir():
        try:
            if p.is_file() and p.name.startswith(prefixes):
                files.append((p.stat().st_mtime, str(p)))
        except OSError:
            pass
    if files:
        files.sort(key=lambda item: item[0], reverse=True)
        print(files[0][1])
PY
)"
    if [[ -n "$NEWEST_SDDM_BAK" ]]; then
      echo "Note: previous SDDM backup preserved at ${NEWEST_SDDM_BAK}"
    fi
  fi
fi

if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]]; then
  if command -v fc-cache >/dev/null 2>&1; then
    fc-cache -f >/dev/null 2>&1 || true
  fi
  CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}"
  rm -rf "${CACHE_DIR}/icon-cache.kcache" "${CACHE_DIR}"/plasma_theme_*.kcache "${CACHE_DIR}"/ksycoca6* 2>/dev/null || true
  if command -v kbuildsycoca6 >/dev/null 2>&1; then
    kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
  fi
fi

if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]] && command -v systemctl >/dev/null 2>&1; then
  _slu_list="$(systemctl --user list-units 'app-plasmashell@*.service' --no-legend --plain 2>/dev/null | awk '{print $1}' || true)"
  while IFS= read -r _slu; do
    [[ -n "$_slu" ]] || continue
    systemctl --user restart "$_slu" >/dev/null 2>&1 || true
  done <<< "$_slu_list"
  systemctl --user restart plasma-plasmashell.service >/dev/null 2>&1 || true
fi

echo "Slab KDE (${SLUG} / ${DARK_SLUG}) uninstalled cleanly."
