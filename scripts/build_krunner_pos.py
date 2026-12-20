#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    payload = {
        "KPackageStructure": "KWin/Script",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Description": "Upper spotlight float positioning for free-floating KRunner on Slab Light",
            "Icon": "system-search",
            "Id": "slab-krunner-pos",
            "License": m["license_code"],
            "Name": "Slab KRunner Upper Float",
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-KDE-PluginInfo-EnabledByDefault": True,
        "X-Plasma-API": "javascript",
        "X-Plasma-MainScript": "code/main.js",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_js() -> str:
    return """var attachedRunners = {};

function positionKRunner(w) {
    if (!w || w.minimized || w.notification === true || w.popupWindow || w.onScreenDisplay) {
        return;
    }
    var cls = String(w.resourceClass || "").toLowerCase();
    var rname = String(w.resourceName || "").toLowerCase();
    if (cls !== "krunner" && rname !== "krunner") {
        return;
    }
    var g = w.frameGeometry;
    if (!g || g.width <= 0) {
        return;
    }
    var area = workspace.clientArea(KWin.PlacementArea, w);
    var outRect = w.output ? w.output.geometry : area;
    var targetY = Math.round(area.y + 32);
    var targetX = Math.round(outRect.x + (outRect.width - g.width) * 0.5);
    if (Math.abs(g.x - targetX) > 1 || Math.abs(g.y - targetY) > 1) {
        w.frameGeometry = {
            x: targetX,
            y: targetY,
            width: g.width,
            height: g.height
        };
    }
}

function attachRunner(w) {
    if (!w || w.notification === true || w.popupWindow || w.onScreenDisplay) {
        return;
    }
    var cls = String(w.resourceClass || "").toLowerCase();
    var rname = String(w.resourceName || "").toLowerCase();
    if (cls !== "krunner" && rname !== "krunner") {
        return;
    }
    var id = String(w.internalId);
    if (attachedRunners[id]) {
        return;
    }
    attachedRunners[id] = true;
    positionKRunner(w);
    w.frameGeometryChanged.connect(function () {
        positionKRunner(w);
    });
    w.closed.connect(function () {
        delete attachedRunners[id];
    });
}

workspace.windowAdded.connect(attachRunner);

var existing = workspace.windowList();
for (var i = 0; i < existing.length; i++) {
    attachRunner(existing[i]);
}
"""


def build_all_krunner_pos(tokens: dict[str, Any], root: Path) -> list[Path]:
    base = root / "dist" / "kwin" / "scripts" / "slab-krunner-pos"
    files = {
        base / "metadata.json": build_metadata_json(tokens),
        base / "contents" / "code" / "main.js": build_main_js(),
    }
    written: list[Path] = []
    for path, content in files.items():
        write_text(path, content)
        written.append(path)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_krunner_pos(tokens_data, root_dir)
    print(f"Built {len(out)} KRunner upper-float KWin script files.")
