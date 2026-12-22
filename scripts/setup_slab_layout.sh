#!/usr/bin/env bash
set -euo pipefail

HIDDEN_TRAY_ITEMS="org.kde.plasma.volume,org.kde.plasma.networkmanagement,org.kde.plasma.battery,org.kde.plasma.brightness,org.kde.plasma.bluetooth,org.kde.plasma.notifications,org.kde.plasma.mediacontroller,org.kde.kscreen"

IS_FEDORA=0
if [[ -r /etc/os-release ]]; then
  _os_id="$(sed -n 's/^ID=//p' /etc/os-release | head -n 1 | tr -d '"' | tr '[:upper:]' '[:lower:]')"
  _os_like="$(sed -n 's/^ID_LIKE=//p' /etc/os-release | head -n 1 | tr -d '"' | tr '[:upper:]' '[:lower:]')"
  if [[ "${_os_id}" == "fedora" || " ${_os_like} " == *" fedora "* ]]; then
    IS_FEDORA=1
  fi
fi
if [[ "${IS_FEDORA}" -eq 1 ]]; then
  _kcands=(fedora-logo-icon start-here-kde-fedora distributor-logo-fedora distributor-logo start-here)
else
  _kcands=(start-here-kde distributor-logo start-here kde)
fi
KICKOFF_ICON=""
for _kcand in "${_kcands[@]}"; do
  if command -v kiconfinder6 >/dev/null 2>&1; then
    _kout="$(kiconfinder6 "${_kcand}" 2>/dev/null || true)"
    if [[ -n "${_kout}" ]]; then
      KICKOFF_ICON="${_kcand}"
      break
    fi
  elif ls /usr/share/icons/hicolor/scalable/apps/"${_kcand}".svg /usr/share/icons/hicolor/*/apps/"${_kcand}".* >/dev/null 2>&1; then
    KICKOFF_ICON="${_kcand}"
    break
  fi
done
if [[ -z "${KICKOFF_ICON}" ]]; then
  KICKOFF_ICON="start-here"
fi

SANITIZE_APPLETSRC=0
RESET_LAYOUT=0
THEME_LABEL="Slab Light"
for arg in "$@"; do
  case "$arg" in
    --sanitize-appletsrc) SANITIZE_APPLETSRC=1 ;;
    --reset-layout) RESET_LAYOUT=1 ;;
    --light) THEME_LABEL="Slab Light" ;;
    --dark) THEME_LABEL="Slab Dark" ;;
    *) echo "ERROR: Unknown option: $arg" >&2; exit 2 ;;
  esac
done

if [[ "$SANITIZE_APPLETSRC" -eq 1 ]]; then
  python3 -c '
import os, pathlib, sys
config_home = pathlib.Path(os.environ.get("XDG_CONFIG_HOME", str(pathlib.Path.home() / ".config")))
cfg_path = config_home / "plasma-org.kde.plasma.desktop-appletsrc"
if not cfg_path.is_file():
    sys.exit(0)
hidden_val = sys.argv[1]
text = cfg_path.read_text(encoding="utf-8", errors="replace")
blocks = []
cur_head = None
cur_lines = []
for line in text.splitlines(keepends=False):
    if line.startswith("[") and line.endswith("]"):
        if cur_head is not None or cur_lines:
            blocks.append((cur_head, cur_lines))
        cur_head = line
        cur_lines = []
    else:
        cur_lines.append(line)
if cur_head is not None or cur_lines:
    blocks.append((cur_head, cur_lines))

tray_prefixes = set()
for head, lines in blocks:
    if head and any(l.strip() == "plugin=org.kde.plasma.systemtray" for l in lines):
        tray_prefixes.add(head)

out_blocks = []
seen_tray_general = set()
seen_tray_cfg_general = set()
for head, lines in blocks:
    skip = False
    for tp in tray_prefixes:
        if head and head.startswith(tp[:-1] + "][Applets]["):
            skip = True
            break
    if skip:
        continue
    updated = False
    for tp in tray_prefixes:
        gen_head = tp[:-1] + "][General]"
        cfg_gen_head = tp[:-1] + "][Configuration][General]"
        if head == gen_head:
            seen_tray_general.add(tp)
            new_lines = [
                "extraItems=",
                f"hiddenItems={hidden_val}",
                "knownItems=",
                "showAllItems=false",
                "shownItems=",
            ]
            out_blocks.append((head, new_lines))
            updated = True
            break
        if head == cfg_gen_head:
            seen_tray_cfg_general.add(tp)
            new_lines = [
                "extraItems=",
                f"hiddenItems={hidden_val}",
                "knownItems=",
                "showAllItems=false",
                "shownItems=",
            ]
            out_blocks.append((head, new_lines))
            updated = True
            break
    if not updated:
        out_blocks.append((head, lines))

for tp in tray_prefixes:
    if tp not in seen_tray_general:
        out_blocks.append((tp[:-1] + "][General]", [
            "extraItems=",
            f"hiddenItems={hidden_val}",
            "knownItems=",
            "showAllItems=false",
            "shownItems=",
        ]))
    if tp not in seen_tray_cfg_general:
        out_blocks.append((tp[:-1] + "][Configuration][General]", [
            "extraItems=",
            f"hiddenItems={hidden_val}",
            "knownItems=",
            "showAllItems=false",
            "shownItems=",
        ]))

rendered = []
for head, lines in out_blocks:
    if head is not None:
        rendered.append(head)
    rendered.extend(lines)
cfg_path.write_text("\n".join(rendered) + "\n", encoding="utf-8")
' "${HIDDEN_TRAY_ITEMS}"
  exit 0
fi

QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
if [[ -z "${QDBUS_BIN}" ]]; then
  echo "ERROR: qdbus6, qdbus-qt6, or qdbus is required." >&2
  exit 1
fi

if ! "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
  echo "WARNING: Cannot connect to a running Plasma session; skipping layout changes (headless or TTY session)." >&2
  exit 0
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
LIVE_APPLETSRC="${CONFIG_HOME}/plasma-org.kde.plasma.desktop-appletsrc"
BACKUP_APPLETSRC="${ROOT_DIR}/.backup/original_kde_config/plasma-org.kde.plasma.desktop-appletsrc"
SAVED_LAUNCHERS_CSV="$(python3 -c '
import os, pathlib, re, sys
app_dirs = [pathlib.Path.home() / ".local" / "share" / "applications"]
for d in os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":"):
    if d:
        app_dirs.append(pathlib.Path(d) / "applications")
app_dirs.extend([
    pathlib.Path("/var/lib/flatpak/exports/share/applications"),
    pathlib.Path.home() / ".local" / "share" / "flatpak" / "exports" / "share" / "applications",
    pathlib.Path("/var/lib/snapd/desktop/applications"),
])
def valid(entry):
    if entry.startswith("preferred://"):
        return True
    if entry.startswith("applications:"):
        fname = entry.split(":", 1)[1]
        return any((d / fname).is_file() for d in app_dirs)
    if entry.startswith("file://"):
        return pathlib.Path(entry[7:]).is_file()
    return False
for cfg_name in sys.argv[1:]:
    cfg = pathlib.Path(cfg_name)
    if not cfg.is_file():
        continue
    try:
        text = cfg.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        continue
    m = re.search(r"^launchers=(.+)$", text, re.MULTILINE)
    if not m:
        continue
    entries = []
    for raw in m.group(1).strip().split(","):
        entry = raw.strip()
        if entry and entry not in entries and valid(entry):
            entries.append(entry)
    if entries:
        print(",".join(entries))
        break
' "${LIVE_APPLETSRC}" "${BACKUP_APPLETSRC}")"
SAVED_LAUNCHERS_JSON="$(python3 -c 'import json,sys; print(json.dumps([x for x in sys.argv[1].split(",") if x]))' "${SAVED_LAUNCHERS_CSV}")"

desktop_entry_exists() {
  local entry="$1"
  local dir
  local dirs=("${HOME}/.local/share/applications")
  local xdg_parts=()
  local IFS_OLD="$IFS"
  IFS=':' read -ra xdg_parts <<< "${XDG_DATA_DIRS:-/usr/local/share:/usr/share}"
  IFS="$IFS_OLD"
  for dir in "${xdg_parts[@]}"; do
    [[ -n "$dir" ]] && dirs+=("${dir}/applications")
  done
  dirs+=(
    "/var/lib/flatpak/exports/share/applications"
    "${HOME}/.local/share/flatpak/exports/share/applications"
    "/var/lib/snapd/desktop/applications"
  )
  for dir in "${dirs[@]}"; do
    if [[ -f "${dir}/${entry}" ]]; then
      return 0
    fi
  done
  return 1
}

DEFAULT_LAUNCHERS=()
add_default_launcher() {
  local entry="$1"
  local existing
  for existing in "${DEFAULT_LAUNCHERS[@]}"; do
    [[ "$existing" == "$entry" ]] && return 0
  done
  DEFAULT_LAUNCHERS+=("$entry")
}
add_default_launcher "preferred://filemanager"
add_default_launcher "preferred://browser"
for app_entry in \
  "applications:org.kde.dolphin.desktop" \
  "applications:org.kde.konsole.desktop" \
  "applications:org.kde.spectacle.desktop" \
  "applications:systemsettings.desktop" \
  "applications:org.kde.discover.desktop"; do
  app="${app_entry#applications:}"
  if desktop_entry_exists "$app"; then
    add_default_launcher "$app_entry"
  fi
done
DEFAULT_LAUNCHERS_JSON="$(python3 -c 'import json,sys; print(json.dumps(sys.argv[1:]))' "${DEFAULT_LAUNCHERS[@]}")"
RESET_LAYOUT_JS="false"
if [[ "$RESET_LAYOUT" -eq 1 ]]; then
  RESET_LAYOUT_JS="true"
fi

JS_LAYOUT='
(function() {
  var requiredWidgets = ["org.kde.slab.pager", "org.kde.slab.hub", "org.kde.slab.island", "org.kde.slab.deck"];
  var knownList = (typeof knownWidgetTypes !== "undefined" && knownWidgetTypes) ? knownWidgetTypes : [];
  function knownHas(widgetId) {
    for (var ki = 0; ki < knownList.length; ki++) {
      if (String(knownList[ki]) === widgetId) {
        return true;
      }
    }
    return false;
  }
  var missingWidgets = [];
  for (var ri = 0; ri < requiredWidgets.length; ri++) {
    if (!knownHas(requiredWidgets[ri])) {
      missingWidgets.push(requiredWidgets[ri]);
    }
  }
  if (missingWidgets.length > 0) {
    print("SLAB_LAYOUT_ABORT: required Slab widgets are not installed: " + missingWidgets.join(","));
    return;
  }

  var resetLayout = __RESET_LAYOUT__;
  var ps = panels();

  var primaryScreen = 0;
  var sawScreenZero = false;
  for (var i = 0; i < ps.length; i++) {
    if (ps[i].screen === 0) {
      sawScreenZero = true;
      break;
    }
  }
  if (!sawScreenZero) {
    for (var i = 0; i < ps.length; i++) {
      if (ps[i].location === "top" || ps[i].location === "bottom") {
        primaryScreen = ps[i].screen;
        break;
      }
    }
  }

  function widgetTypes(panel) {
    var out = [];
    var ws = panel.widgets();
    for (var wi = 0; wi < ws.length; wi++) {
      out.push(String(ws[wi].type || ""));
    }
    return out;
  }

  function isSlabPanel(panel) {
    var types = widgetTypes(panel);
    for (var ti = 0; ti < types.length; ti++) {
      if (types[ti].indexOf("org.kde.slab.") === 0) {
        return true;
      }
    }
    return false;
  }

  function dedupe(list) {
    var out = [];
    for (var di = 0; di < list.length; di++) {
      var value = String(list[di]).trim();
      if (value.length > 0 && out.indexOf(value) < 0) {
        out.push(value);
      }
    }
    return out;
  }

  function dedupeDefaults(list) {
    var aliases = {
      "applications:org.kde.dolphin.desktop": "preferred://filemanager"
    };
    var out = [];
    var seen = [];
    for (var di = 0; di < list.length; di++) {
      var value = String(list[di]).trim();
      if (value.length === 0) {
        continue;
      }
      var canonical = aliases[value] || value;
      if (seen.indexOf(canonical) < 0) {
        seen.push(canonical);
        out.push(value);
      }
    }
    return out;
  }

  var savedLaunchers = [];
  for (var i = 0; i < ps.length; i++) {
    var ws0 = ps[i].widgets();
    for (var j = 0; j < ws0.length; j++) {
      if (ws0[j].type === "org.kde.plasma.icontasks" || ws0[j].type === "org.kde.plasma.taskmanager") {
        ws0[j].currentConfigGroup = ["General"];
        var liveLaunchers = ws0[j].readConfig("launchers", "");
        if (liveLaunchers && String(liveLaunchers).length > 0 && savedLaunchers.length === 0) {
          savedLaunchers = String(liveLaunchers).split(",").filter(function(x) { return x && x.length > 0; });
        }
      }
    }
  }
  var backupLaunchers = __SAVED_LAUNCHERS_CSV__;
  var defaultLaunchers = __DEFAULT_LAUNCHERS_CSV__;
  var chosenLaunchers = savedLaunchers.length > 0 ? savedLaunchers : (backupLaunchers.length > 0 ? backupLaunchers : dedupeDefaults(defaultLaunchers));
  var finalLaunchers = dedupe(chosenLaunchers);

  var topPanel = null;
  var bottomPanel = null;
  for (var i = 0; i < ps.length; i++) {
    var p = ps[i];
    if (p.screen !== primaryScreen) {
      continue;
    }
    if (p.location === "top" && !topPanel) {
      topPanel = p;
    } else if (p.location === "bottom" && !bottomPanel) {
      bottomPanel = p;
    }
  }

  if (resetLayout) {
    for (var i = ps.length - 1; i >= 0; i--) {
      var rp = ps[i];
      if (rp.screen === primaryScreen && (rp.location === "top" || rp.location === "bottom")) {
        rp.remove();
      }
    }
    topPanel = null;
    bottomPanel = null;
  }

  var manageTop = true;
  var manageBottom = true;
  var dockWidget = null;

  if (!resetLayout && topPanel && !isSlabPanel(topPanel)) {
    manageTop = false;
    print("SLAB_LAYOUT_NOTICE: preserving the existing non-Slab top panel on the primary screen; pass --reset-layout to replace it");
    topPanel = null;
  }

  if (!resetLayout && bottomPanel) {
    var bottomWidgets = bottomPanel.widgets();
    for (var bi = 0; bi < bottomWidgets.length; bi++) {
      if (bottomWidgets[bi].type === "org.kde.plasma.icontasks" || bottomWidgets[bi].type === "org.kde.plasma.taskmanager") {
        dockWidget = bottomWidgets[bi];
        break;
      }
    }
    if (!isSlabPanel(bottomPanel) && !dockWidget && bottomWidgets.length > 0) {
      manageBottom = false;
      print("SLAB_LAYOUT_NOTICE: preserving the existing non-Slab bottom panel on the primary screen; pass --reset-layout to replace it");
      bottomPanel = null;
    }
  }

  if (manageTop) {
    if (!topPanel) {
      topPanel = new Panel("org.kde.panel");
      topPanel.screen = primaryScreen;
    }
    topPanel.location = "top";
    topPanel.alignment = "center";
    topPanel.lengthMode = "fill";
    topPanel.floating = false;
    if (typeof topPanel.floatingApplets !== "undefined") {
      topPanel.floatingApplets = true;
    }
    topPanel.opacity = "translucent";
    topPanel.hiding = "none";
    topPanel.height = 44;

    var expectedTop = [
      "org.kde.plasma.panelspacer",
      "org.kde.plasma.kickoff",
      "org.kde.slab.pager",
      "org.kde.slab.hub",
      "org.kde.plasma.panelspacer",
      "org.kde.slab.island",
      "org.kde.plasma.panelspacer",
      "org.kde.plasma.systemtray",
      "org.kde.slab.deck",
      "org.kde.plasma.panelspacer"
    ];
    var curTop = topPanel.widgets();
    var matchesTop = curTop.length === expectedTop.length;
    if (matchesTop) {
      for (var i = 0; i < curTop.length; i++) {
        if (curTop[i].type !== expectedTop[i]) {
          matchesTop = false;
          break;
        }
      }
    }
    if (!matchesTop) {
      for (var i = curTop.length - 1; i >= 0; i--) {
        curTop[i].remove();
      }
      for (var i = 0; i < expectedTop.length; i++) {
        var nw = topPanel.addWidget(expectedTop[i]);
        if (expectedTop[i] === "org.kde.plasma.panelspacer" && nw) {
          if (i === 0 || i === expectedTop.length - 1) {
            nw.currentConfigGroup = ["General"];
            nw.writeConfig("expanding", false);
            nw.writeConfig("length", i === 0 ? 12 : 6);
          } else {
            nw.currentConfigGroup = ["General"];
            nw.writeConfig("expanding", true);
          }
        } else if (expectedTop[i] === "org.kde.plasma.kickoff" && nw) {
          nw.globalShortcut = "Alt+F1";
          nw.currentConfigGroup = ["General"];
          nw.writeConfig("icon", "__KICKOFF_ICON__");
        } else if (expectedTop[i] === "org.kde.slab.hub" && nw) {
          nw.globalShortcut = "Meta+Shift+D";
        } else if (expectedTop[i] === "org.kde.slab.island" && nw) {
          nw.globalShortcut = "Alt+F9";
        } else if (expectedTop[i] === "org.kde.slab.deck" && nw) {
          nw.globalShortcut = "Alt+F10";
        } else if (expectedTop[i] === "org.kde.plasma.systemtray" && nw) {
          var hiddenTrayArr = "__HIDDEN_TRAY_ITEMS__".split(",");
          nw.currentConfigGroup = ["General"];
          nw.writeConfig("extraItems", []);
          nw.writeConfig("knownItems", []);
          nw.writeConfig("shownItems", []);
          nw.writeConfig("showAllItems", false);
          nw.writeConfig("hiddenItems", hiddenTrayArr);
        }
      }
    } else {
      for (var i = 0; i < curTop.length; i++) {
        if (curTop[i].type === "org.kde.plasma.panelspacer") {
          if (i === 0 || i === curTop.length - 1) {
            curTop[i].currentConfigGroup = ["General"];
            curTop[i].writeConfig("expanding", false);
            curTop[i].writeConfig("length", i === 0 ? 12 : 6);
          } else {
            curTop[i].currentConfigGroup = ["General"];
            curTop[i].writeConfig("expanding", true);
          }
        } else if (curTop[i].type === "org.kde.plasma.kickoff") {
          curTop[i].globalShortcut = "Alt+F1";
          curTop[i].currentConfigGroup = ["General"];
          curTop[i].writeConfig("icon", "__KICKOFF_ICON__");
        } else if (curTop[i].type === "org.kde.slab.hub") {
          curTop[i].globalShortcut = "Meta+Shift+D";
        } else if (curTop[i].type === "org.kde.slab.island") {
          curTop[i].globalShortcut = "Alt+F9";
        } else if (curTop[i].type === "org.kde.slab.deck") {
          curTop[i].globalShortcut = "Alt+F10";
        } else if (curTop[i].type === "org.kde.plasma.systemtray") {
          var hiddenTrayArr2 = "__HIDDEN_TRAY_ITEMS__".split(",");
          curTop[i].currentConfigGroup = ["General"];
          curTop[i].writeConfig("extraItems", []);
          curTop[i].writeConfig("knownItems", []);
          curTop[i].writeConfig("shownItems", []);
          curTop[i].writeConfig("showAllItems", false);
          curTop[i].writeConfig("hiddenItems", hiddenTrayArr2);
        }
      }
    }
  }

  if (manageBottom) {
    if (!bottomPanel) {
      bottomPanel = new Panel("org.kde.panel");
      bottomPanel.screen = primaryScreen;
    }
    bottomPanel.location = "bottom";
    bottomPanel.alignment = "center";
    bottomPanel.lengthMode = "fit";
    bottomPanel.floating = true;
    bottomPanel.opacity = "opaque";
    bottomPanel.hiding = "dodgewindows";
    bottomPanel.height = 58;

    var itWidget = dockWidget;
    var curBot = bottomPanel.widgets();
    if (!itWidget) {
      for (var ci = 0; ci < curBot.length; ci++) {
        if (curBot[ci].type === "org.kde.plasma.icontasks" || curBot[ci].type === "org.kde.plasma.taskmanager") {
          itWidget = curBot[ci];
          break;
        }
      }
    }
    if (!itWidget && (curBot.length === 0 || isSlabPanel(bottomPanel))) {
      for (var bi2 = curBot.length - 1; bi2 >= 0; bi2--) {
        curBot[bi2].remove();
      }
      itWidget = bottomPanel.addWidget("org.kde.plasma.icontasks");
    }
    if (itWidget) {
      var botNow = bottomPanel.widgets();
      for (var bi3 = botNow.length - 1; bi3 >= 0; bi3--) {
        if (botNow[bi3].id !== itWidget.id) {
          botNow[bi3].remove();
        }
      }
      itWidget.currentConfigGroup = ["General"];
      itWidget.writeConfig("launchers", finalLaunchers);
      itWidget.writeConfig("iconSpacing", 0);
      itWidget.writeConfig("fill", false);
      itWidget.writeConfig("interactiveMute", true);
    }
  }

  var managed = [];
  if (manageTop && topPanel && typeof topPanel.id !== "undefined") {
    managed.push(topPanel.id + ":top");
  }
  if (manageBottom && bottomPanel && typeof bottomPanel.id !== "undefined") {
    managed.push(bottomPanel.id + ":bottom");
  }
  print("SLAB_MANAGED_PANELS:" + managed.join(","));
})();
'

JS_LAYOUT="$(printf '%s' "${JS_LAYOUT}" | python3 -c '
import sys
js = sys.stdin.read()
tray, saved, defaults, reset, kickoff_icon = sys.argv[1:6]
js = js.replace("__HIDDEN_TRAY_ITEMS__", tray)
js = js.replace("__SAVED_LAUNCHERS_CSV__", saved)
js = js.replace("__DEFAULT_LAUNCHERS_CSV__", defaults)
js = js.replace("__RESET_LAYOUT__", reset)
js = js.replace("__KICKOFF_ICON__", kickoff_icon)
sys.stdout.write(js)
' "${HIDDEN_TRAY_ITEMS}" "${SAVED_LAUNCHERS_JSON}" "${DEFAULT_LAUNCHERS_JSON}" "${RESET_LAYOUT_JS}" "${KICKOFF_ICON}")"

if ! LAYOUT_OUTPUT="$("${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "${JS_LAYOUT}")"; then
  echo "ERROR: Plasma layout scripting failed; existing panels were left untouched." >&2
  exit 1
fi

if [[ "${LAYOUT_OUTPUT}" == *"SLAB_LAYOUT_ABORT"* ]]; then
  echo "ERROR: ${LAYOUT_OUTPUT}" >&2
  exit 1
fi

printf '%s\n' "${LAYOUT_OUTPUT}" | grep -vE '^(SLAB_MANAGED_PANELS:|true$|false$|[[:space:]]*$)' || true

MANAGED_CSV="$(printf '%s\n' "${LAYOUT_OUTPUT}" | sed -n 's/.*SLAB_MANAGED_PANELS:\([^[:space:]]*\).*/\1/p' | tail -n 1)"
if [[ -n "${MANAGED_CSV}" ]] && command -v kwriteconfig6 >/dev/null 2>&1; then
  IFS=',' read -ra MANAGED_ENTRIES <<< "${MANAGED_CSV}"
  for entry in "${MANAGED_ENTRIES[@]}"; do
    [[ -n "${entry}" ]] || continue
    pid="${entry%%:*}"
    loc="${entry##*:}"
    if [[ "${loc}" == "top" ]]; then
      kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key panelOpacity 2
      kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key floating 0
      kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key floatingApplets 1
    elif [[ "${loc}" == "bottom" ]]; then
      kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key panelOpacity 1
      kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key floating 1
    fi
  done
fi

echo "Configured ${THEME_LABEL} layout: transparent top bar (Kickoff + Wallpaper Pager + Slab Hub | Dynamic Island | Tray + Slab Deck) + floating centered bottom dock."
