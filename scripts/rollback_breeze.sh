#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKUP_DIR="${ROOT_DIR}/.backup/original_kde_config"
QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || true)"

if [[ ! -d "${BACKUP_DIR}" ]]; then
  echo "ERROR: Backup directory not found at ${BACKUP_DIR}" >&2
  exit 1
fi

if [[ -n "${QDBUS_BIN}" ]]; then
  "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
var ds = desktops();
var wtargets = ["org.kde.slab.widget.clock", "org.kde.slab.widget.weather", "org.kde.slab.widget.notes", "org.kde.slab.widget.media", "org.kde.slab.widget.timer", "org.kde.slab.widget.sticker", "org.kde.slab.widget.meters"];
for (var d = 0; d < ds.length; d++) {
  var dws = ds[d].widgets();
  for (var k = dws.length - 1; k >= 0; k--) {
    if (wtargets.indexOf(dws[k].type) >= 0) {
      dws[k].remove();
    }
  }
}
var ps = panels();
for (var i = ps.length - 1; i >= 0; i--) {
  var p = ps[i];
  var ws = p.widgets();
  for (var j = 0; j < ws.length; j++) {
    if (ws[j].type === "org.kde.slab.island" || ws[j].type === "org.kde.slab.deck" || ws[j].type === "org.kde.slab.pager" || ws[j].type === "org.kde.slab.hub") {
      p.remove();
      break;
    }
  }
}
' >/dev/null 2>&1 || true
fi

systemctl --user stop plasma-plasmashell.service >/dev/null 2>&1 || true

for cfg in kdeglobals plasmarc kwinrc kwinrulesrc kcminputrc plasmashellrc plasma-org.kde.plasma.desktop-appletsrc; do
  if [[ -f "${BACKUP_DIR}/${cfg}" ]]; then
    cp "${BACKUP_DIR}/${cfg}" "${HOME}/.config/${cfg}"
  fi
done
rm -rf "${HOME}/.local/share/kwin/scripts/slab-krunner-pos"
rm -rf "${HOME}/.local/share/kwin/scripts/slab-window-gaps"
rm -rf "${HOME}/.local/share/plasma/look-and-feel/org.kde.slab-light"
rm -f "${HOME}/.local/share/konsole/Slab Light.profile" "${HOME}/.local/share/konsole/SlabLight.profile"
rm -f "${HOME}/.config/fastfetch/slab-light.jsonc"
rm -rf "${HOME}/.local/share/plasma/look-and-feel/org.kde.slab-dark"
rm -rf "${HOME}/.local/share/plasma/desktoptheme/slab-dark"
rm -rf "${HOME}/.local/share/aurorae/themes/slab-dark"
rm -rf "${HOME}/.local/share/icons/slab-icons-dark"
rm -rf "${HOME}/.local/share/wallpapers/SlabDark"
rm -rf "${HOME}/.local/share/wallpapers/slab-dark"
rm -f "${HOME}/.local/share/color-schemes/SlabDark.colors"
rm -f "${HOME}/.local/share/konsole/SlabDark.colorscheme"
rm -f "${HOME}/.local/share/konsole/Slab Dark.profile" "${HOME}/.local/share/konsole/SlabDark.profile"
rm -rf "${HOME}/.config/Kvantum/SlabDark"
rm -f "${HOME}/.config/fastfetch/slab-dark.jsonc"
rm -f "${HOME}/.local/state/slab-light/theme_mode.json"
rm -rf "${HOME}/.local/share/slab-light"
if [[ -f "${HOME}/.config/fastfetch/slab-light.jsonc.bak" ]]; then
  mv "${HOME}/.config/fastfetch/slab-light.jsonc.bak" "${HOME}/.config/fastfetch/slab-light.jsonc"
fi
if [[ -f "${BACKUP_DIR}/ksplashrc" ]]; then
  cp "${BACKUP_DIR}/ksplashrc" "${HOME}/.config/ksplashrc"
elif [[ -f "${BACKUP_DIR}/ksplashrc.absent" ]]; then
  rm -f "${HOME}/.config/ksplashrc"
else
  kwriteconfig6 --file ksplashrc --group KSplash --key Theme org.kde.breeze.desktop >/dev/null 2>&1 || true
fi
if [[ -f "${BACKUP_DIR}/kscreenlockerrc" ]]; then
  cp "${BACKUP_DIR}/kscreenlockerrc" "${HOME}/.config/kscreenlockerrc"
elif [[ -f "${BACKUP_DIR}/kscreenlockerrc.absent" ]]; then
  rm -f "${HOME}/.config/kscreenlockerrc"
fi
kpackagetool6 -t Plasma/Applet -r org.kde.slab.hub >/dev/null 2>&1 || true
kpackagetool6 -t Plasma/Applet -r org.kde.slab.widget.meters >/dev/null 2>&1 || true
rm -rf "${HOME}/.local/share/plasma/plasmoids/org.kde.slab.widget.meters"
rm -f "${HOME}/.local/share/slab-light/scripts/slab_stickers.py"
rm -rf "${HOME}/.local/share/slab-light/sticker-venv"
rm -f "${HOME}/.cache/slab-light/models/u2netp.onnx"
for _slab_widget in clock weather notes media timer sticker; do
  kpackagetool6 -t Plasma/Applet -r "org.kde.slab.widget.${_slab_widget}" >/dev/null 2>&1 || true
  rm -rf "${HOME}/.local/share/plasma/plasmoids/org.kde.slab.widget.${_slab_widget}"
done
kwriteconfig6 --file kwinrc --group Plugins --key slab-window-gapsEnabled false >/dev/null 2>&1 || true

if [[ -f "${BACKUP_DIR}/krunnerrc" ]]; then
  cp "${BACKUP_DIR}/krunnerrc" "${HOME}/.config/krunnerrc"
elif [[ -f "${BACKUP_DIR}/krunnerrc.absent" ]]; then
  rm -f "${HOME}/.config/krunnerrc"
fi
kquitapp6 krunner >/dev/null 2>&1 || killall krunner >/dev/null 2>&1 || true

if [[ -f "${BACKUP_DIR}/fonts.conf" ]]; then
  mkdir -p "${HOME}/.config/fontconfig"
  cp "${BACKUP_DIR}/fonts.conf" "${HOME}/.config/fontconfig/fonts.conf"
elif [[ -f "${BACKUP_DIR}/fonts.conf.absent" ]]; then
  rm -f "${HOME}/.config/fontconfig/fonts.conf"
fi

rm -rf "${HOME}/.local/share/fonts/slab-light"
if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f "${HOME}/.local/share/fonts" >/dev/null 2>&1 || true
fi

for gver in gtk-3.0 gtk-4.0; do
  rm -f "${HOME}/.config/${gver}/slab-light-override.css" "${HOME}/.config/${gver}/slab-dark-override.css"
  if [[ -f "${BACKUP_DIR}/${gver}-gtk.css" ]]; then
    mkdir -p "${HOME}/.config/${gver}"
    cp "${BACKUP_DIR}/${gver}-gtk.css" "${HOME}/.config/${gver}/gtk.css"
    python3 - "${HOME}/.config/${gver}/gtk.css" <<'PY'
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
if not p.is_file():
    raise SystemExit(0)
txt = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", p.read_text(encoding="utf-8", errors="ignore").replace("\r\n", "\n"))
cleaned = re.sub(
    r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/.*?/\* END SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/[ \t]*\r?\n?",
    "",
    txt,
    flags=re.S,
)
cleaned = re.sub(r"""^[ \t]*@import\s+url\(\s*(['"]?)slab-(?:light|dark)-override\.css\1\s*\)\s*;[ \t]*\r?\n?""", "", cleaned, flags=re.M)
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
    p.write_text(cleaned.strip() + "\n", encoding="utf-8", newline="\n")
else:
    p.unlink()
PY
  else
    rm -f "${HOME}/.config/${gver}/gtk.css"
  fi
done

if [[ -f "${BACKUP_DIR}/kvantum.kvconfig" ]]; then
  mkdir -p "${HOME}/.config/Kvantum"
  cp "${BACKUP_DIR}/kvantum.kvconfig" "${HOME}/.config/Kvantum/kvantum.kvconfig"
fi

if command -v python3 >/dev/null 2>&1; then
  python3 - "${HOME}/.config" <<'PY'
import configparser, os, sys, tempfile
from pathlib import Path
config_home = Path(sys.argv[1])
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
        parser.set("Settings", "gtk-application-prefer-dark-theme", "false")
        fd, tmp_name = tempfile.mkstemp(prefix=".settings.", suffix=".tmp", dir=str(ini_path.parent))
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            parser.write(handle)
        os.replace(tmp_name, ini_path)
PY
fi
if command -v gsettings >/dev/null 2>&1; then
  gsettings set org.gnome.desktop.interface color-scheme 'default' >/dev/null 2>&1 || true
fi

rm -f "${HOME}/.cache"/plasma* "${HOME}/.cache/icon-cache.kcache" "${HOME}/.cache"/ksycoca6* 2>/dev/null || true
if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
fi
if command -v plasma-apply-cursortheme >/dev/null 2>&1 && [[ -f "${BACKUP_DIR}/kcminputrc" ]]; then
  ORIG_CURSOR="$(grep -E '^cursorTheme=' "${BACKUP_DIR}/kcminputrc" | head -n 1 | cut -d= -f2- || true)"
  if [[ -n "${ORIG_CURSOR}" ]]; then
    plasma-apply-cursortheme "${ORIG_CURSOR}" >/dev/null 2>&1 || true
  fi
fi

kwriteconfig6 --file kwinrc --group Plugins --key slidingpopupsEnabled true >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Plugins --key fadingpopupsEnabled true >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideInTime --delete >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideOutTime --delete >/dev/null 2>&1 || true

if [[ -n "${QDBUS_BIN}" ]]; then
  "${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect fadingpopups >/dev/null 2>&1 || true
  "${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups >/dev/null 2>&1 || true
  "${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure || true
fi

systemctl --user start plasma-plasmashell.service || true
echo "Restored original KDE config from ${BACKUP_DIR}."
