#!/usr/bin/env bash
set -euo pipefail

QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
if [[ -z "${QDBUS_BIN}" ]]; then
  echo "ERROR: qdbus6, qdbus-qt6, or qdbus is required." >&2
  exit 1
fi

JS_SCRIPT='
var existing = null;
var ps = panels();
for (var i = 0; i < ps.length; i++) {
  var p = ps[i];
  var isIsland = false;
  var ws = p.widgets();
  for (var j = 0; j < ws.length; j++) {
    if (ws[j].type === "org.kde.slab.island") {
      isIsland = true;
      break;
    }
  }
  if (isIsland) {
    existing = p;
  } else if (p.location === "bottom") {
    p.opacity = "opaque";
  }
}

if (!existing) {
  existing = new Panel("org.kde.panel");
  existing.addWidget("org.kde.slab.island");
}
existing.location = "top";
existing.alignment = "center";
existing.lengthMode = "fit";
existing.floating = false;
existing.opacity = "translucent";
existing.hiding = "dodgewindows";
existing.height = 42;
'

"${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "${JS_SCRIPT}"

IDS_JSON="$("${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
var out = [];
var ps = panels();
for (var i = 0; i < ps.length; i++) {
  var p = ps[i];
  var isIsland = false;
  var ws = p.widgets();
  for (var j = 0; j < ws.length; j++) {
    if (ws[j].type === "org.kde.slab.island") {
      isIsland = true;
      break;
    }
  }
  out.push(p.id + ":" + (isIsland ? "island" : p.location));
}
print(out.join(","));
')"

IFS=',' read -ra PANEL_ENTRIES <<< "${IDS_JSON}"
for entry in "${PANEL_ENTRIES[@]}"; do
  pid="${entry%%:*}"
  kind="${entry##*:}"
  if [[ -z "${pid}" ]]; then
    continue
  fi
  if [[ "${kind}" == "island" ]]; then
    kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key panelOpacity 2
    kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key floating 0
  elif [[ "${kind}" == "bottom" ]]; then
    kwriteconfig6 --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key panelOpacity 1
  fi
done

echo "Configured Slab Island top panel (translucent/zero-wrapper) and bottom panel (opaque)."
