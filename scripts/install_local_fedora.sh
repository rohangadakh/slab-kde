#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
WITH_GTK_CSS=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --with-gtk-css)
      WITH_GTK_CSS=1
      shift
      ;;
    -h|--help)
      echo "Usage: $(basename "$0") [--with-gtk-css]"
      exit 0
      ;;
    *)
      echo "ERROR: Unknown option: $1" >&2
      exit 2
      ;;
  esac
done
if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
  echo "ERROR: Run as your normal KDE user account, never with sudo/root." >&2
  exit 1
fi
CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
STATE_HOME="${XDG_STATE_HOME:-${HOME}/.local/state}"
CACHE_HOME="${XDG_CACHE_HOME:-${HOME}/.cache}"
QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || true)"

if [[ -z "${QDBUS_BIN}" ]]; then
  echo "ERROR: qdbus6 or qdbus-qt6 not found." >&2
  exit 1
fi

BACKUP_DIR="${ROOT_DIR}/.backup/original_kde_config"
if [[ ! -d "${BACKUP_DIR}" ]]; then
  mkdir -p "${BACKUP_DIR}"
  for cfg in kdeglobals plasmarc kwinrc kglobalshortcutsrc plasmashellrc plasma-org.kde.plasma.desktop-appletsrc; do
    if [[ -f "${CONFIG_HOME}/${cfg}" ]]; then
      cp "${CONFIG_HOME}/${cfg}" "${BACKUP_DIR}/${cfg}"
    fi
  done
  if [[ -f "${CONFIG_HOME}/Kvantum/kvantum.kvconfig" ]]; then
    cp "${CONFIG_HOME}/Kvantum/kvantum.kvconfig" "${BACKUP_DIR}/kvantum.kvconfig"
  fi
fi
if [[ -f "${CONFIG_HOME}/kcminputrc" && ! -f "${BACKUP_DIR}/kcminputrc" ]]; then
  cp "${CONFIG_HOME}/kcminputrc" "${BACKUP_DIR}/kcminputrc"
fi
if [[ -f "${CONFIG_HOME}/plasmanotifyrc" && ! -f "${BACKUP_DIR}/plasmanotifyrc" ]]; then
  cp "${CONFIG_HOME}/plasmanotifyrc" "${BACKUP_DIR}/plasmanotifyrc"
fi
for gver in gtk-3.0 gtk-4.0; do
  if [[ -f "${CONFIG_HOME}/${gver}/gtk.css" && ! -f "${BACKUP_DIR}/${gver}-gtk.css" ]]; then
    python3 - "${CONFIG_HOME}/${gver}/gtk.css" "${BACKUP_DIR}/${gver}-gtk.css" <<'PY'
import re
import sys
from pathlib import Path

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
txt = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", src.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n"))
cleaned = re.sub(
    r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/.*?/\* END SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/[ \t]*\r?\n?",
    "",
    txt,
    flags=re.S,
)
cleaned = re.sub(
    r"""^[ \t]*@import\s+(?:url\(\s*(['"]?)slab-(?:light|dark)-override\.css\1\s*\)|(['"])slab-(?:light|dark)-override\.css\2)\s*;[ \t]*\r?\n?""",
    "",
    cleaned,
    flags=re.M,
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
if cleaned.strip():
    dst.write_text(cleaned.strip() + "\n", encoding="utf-8", newline="\n")
PY
  fi
done
if [[ ! -f "${BACKUP_DIR}/fonts.conf" && ! -f "${BACKUP_DIR}/fonts.conf.absent" ]]; then
  if [[ -f "${CONFIG_HOME}/fontconfig/fonts.conf" ]]; then
    cp "${CONFIG_HOME}/fontconfig/fonts.conf" "${BACKUP_DIR}/fonts.conf"
  else
    touch "${BACKUP_DIR}/fonts.conf.absent"
  fi
fi

if [[ ! -f "${BACKUP_DIR}/ksplashrc" && ! -f "${BACKUP_DIR}/ksplashrc.absent" ]]; then
  if [[ -f "${CONFIG_HOME}/ksplashrc" ]]; then
    cp "${CONFIG_HOME}/ksplashrc" "${BACKUP_DIR}/ksplashrc"
  else
    touch "${BACKUP_DIR}/ksplashrc.absent"
  fi
fi
if [[ ! -f "${BACKUP_DIR}/kscreenlockerrc" && ! -f "${BACKUP_DIR}/kscreenlockerrc.absent" ]]; then
  if [[ -f "${CONFIG_HOME}/kscreenlockerrc" ]]; then
    cp "${CONFIG_HOME}/kscreenlockerrc" "${BACKUP_DIR}/kscreenlockerrc"
  else
    touch "${BACKUP_DIR}/kscreenlockerrc.absent"
  fi
fi
if [[ ! -f "${BACKUP_DIR}/konsolerc" && ! -f "${BACKUP_DIR}/konsolerc.absent" ]]; then
  if [[ -f "${CONFIG_HOME}/konsolerc" ]]; then
    cp "${CONFIG_HOME}/konsolerc" "${BACKUP_DIR}/konsolerc"
  else
    touch "${BACKUP_DIR}/konsolerc.absent"
  fi
fi

mkdir -p \
  "${DATA_HOME}/plasma/desktoptheme" \
  "${DATA_HOME}/plasma/look-and-feel" \
  "${DATA_HOME}/color-schemes" \
  "${DATA_HOME}/aurorae/themes" \
  "${DATA_HOME}/icons" \
  "${DATA_HOME}/kwin/tabbox" \
  "${DATA_HOME}/kwin/scripts" \
  "${DATA_HOME}/wallpapers" \
  "${DATA_HOME}/konsole" \
  "${DATA_HOME}/org.kde.syntax-highlighting/themes" \
  "${DATA_HOME}/fonts/slab-light" \
  "${CONFIG_HOME}/fastfetch" \
  "${CONFIG_HOME}/fontconfig" \
  "${CONFIG_HOME}/Kvantum" \
  "${CONFIG_HOME}/gtk-3.0" \
  "${CONFIG_HOME}/gtk-4.0" \
  "${DATA_HOME}/slab-light/scripts" \
  "${DATA_HOME}/slab-light/gtk"

if [[ -d "${ROOT_DIR}/dist/fonts" ]]; then
  rm -rf "${DATA_HOME}/fonts/slab-light"
  cp -R "${ROOT_DIR}/dist/fonts" "${DATA_HOME}/fonts/slab-light"
  if command -v fc-cache >/dev/null 2>&1; then
    fc-cache -f "${DATA_HOME}/fonts" || true
  fi
fi

if [[ ! -f "${CONFIG_HOME}/fontconfig/fonts.conf" ]]; then
  cat > "${CONFIG_HOME}/fontconfig/fonts.conf" <<'EOF'
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <match target="font">
    <edit name="antialias" mode="assign"><bool>true</bool></edit>
    <edit name="hinting" mode="assign"><bool>true</bool></edit>
    <edit name="hintstyle" mode="assign"><const>hintslight</const></edit>
    <edit name="rgba" mode="assign"><const>rgb</const></edit>
    <edit name="lcdfilter" mode="assign"><const>lcddefault</const></edit>
    <edit name="autohint" mode="assign"><bool>false</bool></edit>
    <edit name="embeddedbitmap" mode="assign"><bool>false</bool></edit>
  </match>
</fontconfig>
EOF
else
  echo "fontconfig: preserving existing ${CONFIG_HOME}/fontconfig/fonts.conf"
fi

rm -rf "${DATA_HOME}/plasma/desktoptheme/slab-light"
cp -R "${ROOT_DIR}/dist/plasma/desktoptheme/slab-light" "${DATA_HOME}/plasma/desktoptheme/slab-light"

rm -rf "${DATA_HOME}/plasma/desktoptheme/slab-dark"
if [[ -d "${ROOT_DIR}/dist/plasma/desktoptheme/slab-dark" ]]; then
  cp -R "${ROOT_DIR}/dist/plasma/desktoptheme/slab-dark" "${DATA_HOME}/plasma/desktoptheme/slab-dark"
fi

rm -rf "${DATA_HOME}/plasma/look-and-feel/org.kde.slab-light"
cp -R "${ROOT_DIR}/dist/plasma/look-and-feel/org.kde.slab-light" "${DATA_HOME}/plasma/look-and-feel/org.kde.slab-light"

rm -rf "${DATA_HOME}/plasma/look-and-feel/org.kde.slab-dark"
if [[ -d "${ROOT_DIR}/dist/plasma/look-and-feel/org.kde.slab-dark" ]]; then
  cp -R "${ROOT_DIR}/dist/plasma/look-and-feel/org.kde.slab-dark" "${DATA_HOME}/plasma/look-and-feel/org.kde.slab-dark"
fi

cp "${ROOT_DIR}/dist/color-schemes/SlabLight.colors" "${DATA_HOME}/color-schemes/SlabLight.colors"
if [[ -f "${ROOT_DIR}/dist/color-schemes/SlabDark.colors" ]]; then
  cp "${ROOT_DIR}/dist/color-schemes/SlabDark.colors" "${DATA_HOME}/color-schemes/SlabDark.colors"
fi

rm -rf "${DATA_HOME}/aurorae/themes/slab-light"
cp -R "${ROOT_DIR}/dist/aurorae/themes/slab-light" "${DATA_HOME}/aurorae/themes/slab-light"

rm -rf "${DATA_HOME}/aurorae/themes/slab-dark"
if [[ -d "${ROOT_DIR}/dist/aurorae/themes/slab-dark" ]]; then
  cp -R "${ROOT_DIR}/dist/aurorae/themes/slab-dark" "${DATA_HOME}/aurorae/themes/slab-dark"
fi

rm -rf "${DATA_HOME}/icons/slab-icons-light"
cp -R "${ROOT_DIR}/dist/icons/slab-icons-light" "${DATA_HOME}/icons/slab-icons-light"
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "${DATA_HOME}/icons/slab-icons-light" || true
fi

rm -rf "${DATA_HOME}/icons/slab-icons-dark"
if [[ -d "${ROOT_DIR}/dist/icons/slab-icons-dark" ]]; then
  cp -R "${ROOT_DIR}/dist/icons/slab-icons-dark" "${DATA_HOME}/icons/slab-icons-dark"
  if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t "${DATA_HOME}/icons/slab-icons-dark" || true
  fi
fi

rm -rf "${DATA_HOME}/kwin/tabbox/slab-light"
cp -R "${ROOT_DIR}/dist/kwin/tabbox/slab-light" "${DATA_HOME}/kwin/tabbox/slab-light"

rm -rf "${DATA_HOME}/kwin/scripts/slab-krunner-pos"
cp -R "${ROOT_DIR}/dist/kwin/scripts/slab-krunner-pos" "${DATA_HOME}/kwin/scripts/slab-krunner-pos"

rm -rf "${DATA_HOME}/kwin/scripts/slab-window-gaps"
cp -R "${ROOT_DIR}/dist/kwin/scripts/slab-window-gaps" "${DATA_HOME}/kwin/scripts/slab-window-gaps"

rm -rf "${CONFIG_HOME}/Kvantum/SlabLight"
cp -R "${ROOT_DIR}/dist/Kvantum/SlabLight" "${CONFIG_HOME}/Kvantum/SlabLight"
if [[ -d "${ROOT_DIR}/dist/Kvantum/SlabDark" ]]; then
  rm -rf "${CONFIG_HOME}/Kvantum/SlabDark"
  cp -R "${ROOT_DIR}/dist/Kvantum/SlabDark" "${CONFIG_HOME}/Kvantum/SlabDark"
fi

rm -rf "${DATA_HOME}/wallpapers/SlabLight"
cp -R "${ROOT_DIR}/dist/wallpapers/SlabLight" "${DATA_HOME}/wallpapers/SlabLight"
if [[ -d "${ROOT_DIR}/dist/wallpapers/SlabDark" ]]; then
  rm -rf "${DATA_HOME}/wallpapers/SlabDark"
  cp -R "${ROOT_DIR}/dist/wallpapers/SlabDark" "${DATA_HOME}/wallpapers/SlabDark"
fi
rm -rf "${DATA_HOME}/wallpapers/slab-dark"

cp "${ROOT_DIR}/dist/konsole/SlabLight.colorscheme" "${DATA_HOME}/konsole/SlabLight.colorscheme"
if [[ -f "${ROOT_DIR}/dist/konsole/SlabDark.colorscheme" ]]; then
  cp "${ROOT_DIR}/dist/konsole/SlabDark.colorscheme" "${DATA_HOME}/konsole/SlabDark.colorscheme"
fi
if [[ -f "${ROOT_DIR}/extras/konsole/Slab Light.profile" ]]; then
  cp "${ROOT_DIR}/extras/konsole/Slab Light.profile" "${DATA_HOME}/konsole/Slab Light.profile"
  kwriteconfig6 --file konsolerc --group "Desktop Entry" --key DefaultProfile "Slab Light.profile"
  kwriteconfig6 --file konsolerc --group TabBar --key TabBarPosition Top
  kwriteconfig6 --file konsolerc --group TabBar --key TabBarVisibility ShowTabBarWhenNeeded
  kwriteconfig6 --file konsolerc --group TabBar --key ExpandTabWidth false
  kwriteconfig6 --file konsolerc --group TabBar --key CloseTabButton OnEachTab
  if command -v kreadconfig6 >/dev/null 2>&1; then
    _kon_ui_cs="$(kreadconfig6 --file konsolerc --group UiSettings --key ColorScheme 2>/dev/null || true)"
    if [[ "$_kon_ui_cs" == "SlabLight" || "$_kon_ui_cs" == "SlabDark" ]]; then
      kwriteconfig6 --file konsolerc --group UiSettings --key ColorScheme --delete || true
    fi
  fi
fi
if [[ -f "${ROOT_DIR}/extras/konsole/Slab Dark.profile" ]]; then
  cp "${ROOT_DIR}/extras/konsole/Slab Dark.profile" "${DATA_HOME}/konsole/Slab Dark.profile"
fi
if [[ -f "${ROOT_DIR}/extras/fastfetch/slab-dark.jsonc" ]]; then
  cp "${ROOT_DIR}/extras/fastfetch/slab-dark.jsonc" "${CONFIG_HOME}/fastfetch/slab-dark.jsonc"
fi
if [[ -f "${ROOT_DIR}/extras/fastfetch/slab-light.jsonc" ]]; then
  if [[ -f "${CONFIG_HOME}/fastfetch/slab-light.jsonc" && ! -f "${CONFIG_HOME}/fastfetch/slab-light.jsonc.bak" ]]; then
    cp "${CONFIG_HOME}/fastfetch/slab-light.jsonc" "${CONFIG_HOME}/fastfetch/slab-light.jsonc.bak"
  fi
  cp "${ROOT_DIR}/extras/fastfetch/slab-light.jsonc" "${CONFIG_HOME}/fastfetch/slab-light.jsonc"
fi
if [[ -f "${ROOT_DIR}/extras/kate/slab-light.theme" ]]; then
  cp "${ROOT_DIR}/extras/kate/slab-light.theme" "${DATA_HOME}/org.kde.syntax-highlighting/themes/slab-light.theme"
fi
if [[ -f "${ROOT_DIR}/extras/kate/slab-dark.theme" ]]; then
  cp "${ROOT_DIR}/extras/kate/slab-dark.theme" "${DATA_HOME}/org.kde.syntax-highlighting/themes/slab-dark.theme"
fi
if [[ -f "${ROOT_DIR}/scripts/slab_theme_mode.py" ]]; then
  cp "${ROOT_DIR}/scripts/slab_theme_mode.py" "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py"
  chmod 0755 "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py"
fi
if [[ -f "${ROOT_DIR}/extras/gtk/slab-dark-override.css" ]]; then
  cp "${ROOT_DIR}/extras/gtk/slab-dark-override.css" "${DATA_HOME}/slab-light/gtk/slab-dark-override.css"
fi
if [[ -f "${ROOT_DIR}/extras/gtk/slab-light-override.css" ]]; then
  cp "${ROOT_DIR}/extras/gtk/slab-light-override.css" "${DATA_HOME}/slab-light/gtk/slab-light-override.css"
fi
ACTIVE_GTK_MODE="light"
if [[ -f "${STATE_HOME}/slab-light/theme_mode.json" && -f "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py" ]]; then
  _cur_gtk_mode="$(python3 "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py" get 2>/dev/null || echo light)"
  if [[ "${_cur_gtk_mode}" == *"dark"* ]]; then
    ACTIVE_GTK_MODE="dark"
  fi
fi
for gver in gtk-3.0 gtk-4.0; do
  gdir="${CONFIG_HOME}/${gver}"
  gcss="${gdir}/gtk.css"
  should_link_gtk=0
  if [[ "$WITH_GTK_CSS" -eq 1 ]]; then
    should_link_gtk=1
  elif [[ -f "$gcss" ]] && grep -Eq '/\* BEGIN SLAB( (LIGHT|DARK))? OVERRIDE \*/|@define-color headerbar_bg_color #FFE066;' "$gcss"; then
    should_link_gtk=1
  fi
  if [[ "$should_link_gtk" -eq 1 ]]; then
    mkdir -p "$gdir"
    if [[ -f "${ROOT_DIR}/extras/gtk/slab-light-override.css" ]]; then
      cp "${ROOT_DIR}/extras/gtk/slab-light-override.css" "${gdir}/slab-light-override.css"
    fi
    if [[ -f "${ROOT_DIR}/extras/gtk/slab-dark-override.css" ]]; then
      cp "${ROOT_DIR}/extras/gtk/slab-dark-override.css" "${gdir}/slab-dark-override.css"
    fi
    python3 - "$gcss" "$ACTIVE_GTK_MODE" "${gdir}/colors.css" <<'PY'
import os
import re
import sys
import tempfile
from pathlib import Path

css_path = Path(sys.argv[1])
mode = sys.argv[2]
colors_css = Path(sys.argv[3])
slug = "slab-dark" if mode == "dark" else "slab-light"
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
        f'@import url("{slug}-override.css");',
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
fd, tmp_name = tempfile.mkstemp(prefix=".gtk.css.", suffix=".tmp", dir=str(css_path.parent))
try:
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(out + "\n")
    os.replace(tmp_name, css_path)
except Exception:
    try:
        os.unlink(tmp_name)
    except OSError:
        pass
    raise
PY
  fi
done

kpackagetool6 -t Plasma/Applet -u "${ROOT_DIR}/dist/plasmoids/org.kde.slab.island" >/dev/null 2>&1 \
  || kpackagetool6 -t Plasma/Applet -i "${ROOT_DIR}/dist/plasmoids/org.kde.slab.island"

kpackagetool6 -t Plasma/Applet -u "${ROOT_DIR}/dist/plasmoids/org.kde.slab.deck" >/dev/null 2>&1 \
  || kpackagetool6 -t Plasma/Applet -i "${ROOT_DIR}/dist/plasmoids/org.kde.slab.deck"

kpackagetool6 -t Plasma/Applet -u "${ROOT_DIR}/dist/plasmoids/org.kde.slab.pager" >/dev/null 2>&1 \
  || kpackagetool6 -t Plasma/Applet -i "${ROOT_DIR}/dist/plasmoids/org.kde.slab.pager"

kpackagetool6 -t Plasma/Applet -u "${ROOT_DIR}/dist/plasmoids/org.kde.slab.hub" >/dev/null 2>&1 \
  || kpackagetool6 -t Plasma/Applet -i "${ROOT_DIR}/dist/plasmoids/org.kde.slab.hub"

rm -rf "${DATA_HOME}/plasma/plasmoids/org.kde.slab.widget.meters"
rm -rf "${DATA_HOME}/plasma/plasmoids/org.kde.slab.widget.weather"
if command -v qdbus6 >/dev/null 2>&1; then
  qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'var ds=desktops(); for (var i=0;i<ds.length;i++) { var ws=ds[i].widgets(); for (var j=ws.length-1;j>=0;j--) { if (ws[j].type === "org.kde.slab.widget.weather") ws[j].remove(); } }' >/dev/null 2>&1 || true
elif command -v qdbus-qt6 >/dev/null 2>&1; then
  qdbus-qt6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript 'var ds=desktops(); for (var i=0;i<ds.length;i++) { var ws=ds[i].widgets(); for (var j=ws.length-1;j>=0;j--) { if (ws[j].type === "org.kde.slab.widget.weather") ws[j].remove(); } }' >/dev/null 2>&1 || true
fi
rm -rf "${DATA_HOME}/plasma/plasmoids/org.kde.slab.widget.sticker" "${DATA_HOME}/slab-light/sticker-venv" 2>/dev/null || true
rm -f "${DATA_HOME}/slab-light/scripts/slab_stickers.py" "${CACHE_HOME}/slab-light/models/u2netp.onnx" 2>/dev/null || true
for _slab_widget in clock notes media timer; do
  _slab_widget_dir="${ROOT_DIR}/dist/plasmoids/org.kde.slab.widget.${_slab_widget}"
  if [[ -d "${_slab_widget_dir}" ]]; then
    kpackagetool6 -t Plasma/Applet -u "${_slab_widget_dir}" >/dev/null 2>&1 \
      || kpackagetool6 -t Plasma/Applet -i "${_slab_widget_dir}"
  fi
done

if [[ -f "${ROOT_DIR}/scripts/slab_widgets_mgr.py" ]]; then
  cp "${ROOT_DIR}/scripts/slab_widgets_mgr.py" "${DATA_HOME}/slab-light/scripts/slab_widgets_mgr.py"
  chmod 0755 "${DATA_HOME}/slab-light/scripts/slab_widgets_mgr.py"
fi
if [[ -f "${ROOT_DIR}/scripts/slab_timer_state.py" ]]; then
  cp "${ROOT_DIR}/scripts/slab_timer_state.py" "${DATA_HOME}/slab-light/scripts/slab_timer_state.py"
  chmod 0755 "${DATA_HOME}/slab-light/scripts/slab_timer_state.py"
fi

python3 - <<'PY'
import os
from pathlib import Path

config_home = Path(os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config"))
cfg = config_home / "kdeglobals"
if cfg.is_file():
    out = []
    skip = False
    for line in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            sec = s[1:-1]
            skip = sec.startswith("ColorEffects:") or sec.startswith("Colors:") or sec == "WM"
        if not skip:
            out.append(line)
    cfg.write_text("\n".join(out).rstrip() + "\n", encoding="utf-8")
PY
plasma-apply-colorscheme BreezeLight >/dev/null 2>&1 || true
plasma-apply-colorscheme SlabLight || true
plasma-apply-desktoptheme slab-light
CURRENT_SLAB_WALL="$(python3 - "${CONFIG_HOME}/plasma-org.kde.plasma.desktop-appletsrc" "${DATA_HOME}/wallpapers/SlabLight" <<'PY'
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
            image = unquote(image[7:])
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
apply_slab_wallpaper() {
  if [[ -n "${CURRENT_SLAB_WALL}" ]]; then
    plasma-apply-wallpaperimage "${CURRENT_SLAB_WALL}" || true
  else
    plasma-apply-wallpaperimage "${DATA_HOME}/wallpapers/SlabLight/slab-light-editorial-4k.png" || true
  fi
}
apply_slab_wallpaper

UI_FONT="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["typography"]["ui_font"])' "${ROOT_DIR}/design/tokens.json")"
MONO_FONT="$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1], encoding="utf-8"))["typography"]["mono_font"])' "${ROOT_DIR}/design/tokens.json")"

kwriteconfig6 --file kdeglobals --group General --key XftAntialias true
kwriteconfig6 --file kdeglobals --group General --key XftHintStyle hintslight
kwriteconfig6 --file kdeglobals --group General --key XftSubPixel rgb
kwriteconfig6 --file kdeglobals --group General --key font "${UI_FONT},10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key menuFont "${UI_FONT},10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key toolBarFont "${UI_FONT},10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key smallestReadableFont "${UI_FONT},8,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key fixed "${MONO_FONT},10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group WM --key activeFont "${UI_FONT},10,-1,5,600,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group KDE --key AnimationDurationFactor 1

kwriteconfig6 --file kdeglobals --group Icons --key Theme slab-icons-light
kwriteconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage org.kde.slab-light
kwriteconfig6 --file ksplashrc --group KSplash --key Theme org.kde.slab-light
kwriteconfig6 --file ksplashrc --group KSplash --key Engine KSplashQML
kwriteconfig6 --file kcminputrc --group Mouse --key cursorTheme Breeze_Light
if command -v plasma-apply-cursortheme >/dev/null 2>&1; then
  plasma-apply-cursortheme Breeze_Light || true
fi
kwriteconfig6 --file kwinrc --group KDE --key AnimationDurationFactor --delete
kwriteconfig6 --file kwinrc --group Plugins --key slidingpopupsEnabled true
kwriteconfig6 --file kwinrc --group Plugins --key fadingpopupsEnabled --delete
kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideInTime 220
kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideOutTime 160
"${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups >/dev/null 2>&1 || true
"${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect slidingpopups >/dev/null 2>&1 || true
"${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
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
  "$AURORAE_APPLY_BIN" __aurorae__svg__slab-light || true
else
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
    AURORAE_LIB="org.kde.kwin.aurorae"
  fi
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__slab-light
fi
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto false
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize VeryLarge
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft M
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight IAX
kwriteconfig6 --file kwinrc --group TabBox --key LayoutName slab-light
kwriteconfig6 --file kwinrc --group Plugins --key slab-krunner-posEnabled true
kwriteconfig6 --file kwinrc --group Plugins --key slab-window-gapsEnabled true
kwriteconfig6 --file krunnerrc --group General --key FreeFloating true
kwriteconfig6 --file krunnerrc --group General --key RetainPriorSearch false
kquitapp6 krunner >/dev/null 2>&1 || killall krunner >/dev/null 2>&1 || true
kwriteconfig6 --file plasmanotifyrc --group Notifications --key PopupPosition TopRight
kwriteconfig6 --file plasmanotifyrc --group Notifications --key ShowPopupTimeout false
kwriteconfig6 --file plasmanotifyrc --group Notifications --key PopupTimeout 5000
kwriteconfig6 --file plasmanotifyrc --group Notifications --key LowPriorityPopups false
"${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.reconfigure >/dev/null 2>&1 || true
"${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.reloadConfiguration >/dev/null 2>&1 || true
kwriteconfig6 --file plasmaparc --group General --key VolumeOsd false
kwriteconfig6 --file plasmaparc --group General --key MuteOsd false
kwriteconfig6 --file plasmarc --group OSD --key Enabled true
"${QDBUS_BIN}" org.kde.kded6 /kded unloadModule audioshortcutsservice >/dev/null 2>&1 || true
sleep 0.2
"${QDBUS_BIN}" org.kde.kded6 /kded loadModule audioshortcutsservice >/dev/null 2>&1 || true

if command -v kvantummanager >/dev/null 2>&1; then
  echo "kvantummanager: detected at $(command -v kvantummanager)"
  kvantummanager --set SlabLight
  kwriteconfig6 --file kdeglobals --group KDE --key widgetStyle kvantum
else
  echo "kvantummanager: NOT installed; keeping default Qt widget style with Slab colors"
fi

if "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
  bash "${SCRIPT_DIR}/setup_slab_layout.sh"
fi

rm -f "${CACHE_HOME}"/plasma* "${CACHE_HOME}/plasma-svgelements"* "${CACHE_HOME}/icon-cache.kcache" "${CACHE_HOME}"/ksycoca6* 2>/dev/null || true
if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
fi
kwriteconfig6 --file kwinrc --group Plugins --key slab-window-gapsEnabled false
"${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
sleep 0.25
kwriteconfig6 --file kwinrc --group Plugins --key slab-window-gapsEnabled true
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
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__slab-light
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
  if ! "$AURORAE_APPLY_BIN" __aurorae__svg__slab-light; then
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__slab-light
  fi
fi
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__slab-light
"${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure || true

apply_minimize_all_shortcut() {
  if [[ ! -d /usr/share/kwin/scripts/minimizeall ]]; then
    echo "KWin MinimizeAll script not found; leaving Meta+D on Show Desktop." >&2
    return 0
  fi
  kwriteconfig6 --file kwinrc --group Plugins --key minimizeallEnabled true
  "${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure >/dev/null 2>&1 || true
  sleep 0.6
  local busctl_bin
  busctl_bin="$(command -v busctl || true)"
  if [[ -z "${busctl_bin}" ]]; then
    echo "busctl not found; Meta+D MinimizeAll will apply at next login." >&2
    return 0
  fi
  kwriteconfig6 --file kglobalshortcutsrc --group kwin --key MinimizeAll "Meta+D,none,Minimize all windows"
  kwriteconfig6 --file kglobalshortcutsrc --group kwin --key "Show Desktop" "none,Meta+D,Peek at Desktop"
  "${busctl_bin}" --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel setShortcut asaiu 4 kwin "MinimizeAll" KWin "Minimize all windows" 1 268435524 4 >/dev/null 2>&1 || true
  "${busctl_bin}" --user call org.kde.kglobalaccel /kglobalaccel org.kde.KGlobalAccel setShortcut asaiu 4 kwin "Show Desktop" KWin "Peek at Desktop" 0 4 >/dev/null 2>&1 || true
}

apply_minimize_all_shortcut

PLASMASHELL_STOPPED=0
restart_plasmashell_on_exit() {
  if [[ "$PLASMASHELL_STOPPED" -eq 1 ]]; then
    systemctl --user start plasma-plasmashell.service >/dev/null 2>&1 || true
    PLASMASHELL_STOPPED=0
  fi
}
trap restart_plasmashell_on_exit EXIT
systemctl --user stop plasma-plasmashell.service || true
PLASMASHELL_STOPPED=1
bash "${SCRIPT_DIR}/setup_slab_layout.sh" --sanitize-appletsrc
systemctl --user start plasma-plasmashell.service
PLASMASHELL_STOPPED=0
trap - EXIT

for _ in $(seq 1 40); do
  if "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done

sleep 3
bash "${SCRIPT_DIR}/setup_slab_layout.sh"
apply_slab_wallpaper
kwriteconfig6 --file plasmanotifyrc --group Notifications --key PopupPosition TopRight
kwriteconfig6 --file plasmanotifyrc --group Notifications --key ShowPopupTimeout false
kwriteconfig6 --file plasmanotifyrc --group Notifications --key PopupTimeout 5000
kwriteconfig6 --file plasmanotifyrc --group Notifications --key LowPriorityPopups false
while IFS= read -r _slu; do
  [[ -n "${_slu}" ]] || continue
  systemctl --user restart "${_slu}" >/dev/null 2>&1 || true
done <<< "$(systemctl --user list-units 'app-plasmashell@*.service' --no-legend --plain 2>/dev/null | awk '{print $1}')"
systemctl --user restart plasma-plasmashell.service >/dev/null 2>&1 || true
for _ in $(seq 1 40); do
  if "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done
sleep 2
if [[ -f "${STATE_HOME}/slab-light/theme_mode.json" && -f "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py" ]]; then
  CURRENT_MODE="$(python3 "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py" get 2>/dev/null || echo light)"
  if [[ "${CURRENT_MODE}" == *"dark"* ]]; then
    python3 "${DATA_HOME}/slab-light/scripts/slab_theme_mode.py" set dark --no-wallpaper >/dev/null 2>&1 || true
  fi
fi
echo "Live Fedora 45 Slab Light + Slab Dark v$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["meta"]["version"])' "${ROOT_DIR}/design/tokens.json") installation and apply complete."
