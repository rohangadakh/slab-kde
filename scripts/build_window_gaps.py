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
            "Description": "Padded floating maximized windows with 8px side/bottom and 2px top gaps for Slab Light",
            "Icon": "preferences-system-windows",
            "Id": "slab-window-gaps",
            "License": m["license_code"],
            "Name": "Slab Window Gaps",
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-KDE-PluginInfo-EnabledByDefault": True,
        "X-Plasma-API": "javascript",
        "X-Plasma-MainScript": "code/main.js",
    }
    return json.dumps(payload, indent=2) + "\n"


def build_main_js() -> str:
    return """var GAP_X = 8;
var GAP_BOTTOM = 8;
var GAP_TOP = 2;
var windowStates = {};
var adjusting = {};

function cloneRect(g) {
    if (!g) {
        return null;
    }
    return {
        x: Math.round(g.x),
        y: Math.round(g.y),
        width: Math.round(g.width),
        height: Math.round(g.height)
    };
}

function isNearRect(a, b, tol) {
    if (!a || !b) {
        return false;
    }
    return Math.abs(a.x - b.x) <= tol
        && Math.abs(a.y - b.y) <= tol
        && Math.abs(a.width - b.width) <= tol
        && Math.abs(a.height - b.height) <= tol;
}

function isEligibleWindow(w) {
    if (!w) {
        return false;
    }
    if (!w.normalWindow || !w.resizeable || w.minimized || w.fullScreen || w.dock || w.desktopWindow || w.popupWindow || w.notification === true || w.onScreenDisplay || w.dialog || w.utility || w.skipTaskbar || w.specialWindow) {
        return false;
    }
    var cls = String(w.resourceClass || "").toLowerCase();
    if (cls === "krunner" || cls === "plasmashell") {
        return false;
    }
    return true;
}

function computePaddedTarget(w) {
    var area = workspace.clientArea(KWin.MaximizeArea, w);
    if (!area || area.width <= 0 || area.height <= 0) {
        return null;
    }
    return {
        x: Math.round(area.x + GAP_X),
        y: Math.round(area.y + GAP_TOP),
        width: Math.round(area.width - GAP_X * 2),
        height: Math.round(area.height - GAP_TOP - GAP_BOTTOM)
    };
}

function defaultRestoreRect(w) {
    var area = workspace.clientArea(KWin.MaximizeArea, w);
    if (!area || area.width <= 0 || area.height <= 0) {
        return null;
    }
    var rw = Math.round(area.width * 0.72);
    var rh = Math.round(area.height * 0.76);
    return {
        x: Math.round(area.x + (area.width - rw) * 0.5),
        y: Math.round(area.y + (area.height - rh) * 0.5),
        width: rw,
        height: rh
    };
}

function getState(w) {
    var id = String(w.internalId);
    if (!windowStates[id]) {
        windowStates[id] = {
            preMaxGeometry: null,
            lastNormalGeometry: null,
            isPaddedMax: false,
            paddedRect: null
        };
    }
    return windowStates[id];
}

function clearPaddedState(st) {
    st.isPaddedMax = false;
    st.paddedRect = null;
}

function handleMaximizeState(w) {
    if (!isEligibleWindow(w)) {
        return;
    }
    var id = String(w.internalId);
    if (adjusting[id]) {
        return;
    }
    var st = getState(w);
    if (w.fullScreen) {
        clearPaddedState(st);
        return;
    }
    if (w.tile || (typeof w.quickTileMode !== "undefined" && w.quickTileMode !== 0)) {
        clearPaddedState(st);
        return;
    }
    if (w.maximizeMode === 1 || w.maximizeMode === 2) {
        clearPaddedState(st);
        return;
    }
    if (w.maximizeMode !== 3) {
        return;
    }
    var target = computePaddedTarget(w);
    if (!target) {
        return;
    }
    adjusting[id] = true;
    try {
        if (st.isPaddedMax) {
            w.setMaximize(false, false);
            var restore = st.preMaxGeometry || st.lastNormalGeometry || defaultRestoreRect(w);
            if (restore && restore.width > 100 && restore.height > 80) {
                w.frameGeometry = cloneRect(restore);
            }
            clearPaddedState(st);
            st.lastNormalGeometry = cloneRect(w.frameGeometry);
        } else {
            var area = workspace.clientArea(KWin.MaximizeArea, w);
            if (st.lastNormalGeometry && (!area || !isNearRect(st.lastNormalGeometry, area, 6))) {
                st.preMaxGeometry = cloneRect(st.lastNormalGeometry);
            } else if (!st.preMaxGeometry) {
                st.preMaxGeometry = defaultRestoreRect(w);
            }
            w.setMaximize(false, false);
            w.frameGeometry = target;
            st.isPaddedMax = true;
            st.paddedRect = cloneRect(target);
        }
    } finally {
        adjusting[id] = false;
    }
}

function attachWindow(w) {
    if (!w) {
        return;
    }
    var id = String(w.internalId);
    var st = getState(w);
    if (isEligibleWindow(w) && !w.fullScreen) {
        var area = workspace.clientArea(KWin.MaximizeArea, w);
        var g = cloneRect(w.frameGeometry);
        if (w.maximizeMode === 0 && g && g.width > 0 && (!area || !isNearRect(g, area, 6))) {
            st.lastNormalGeometry = g;
        } else if (w.maximizeMode === 3) {
            handleMaximizeState(w);
        }
    }
    w.maximizedChanged.connect(function () {
        handleMaximizeState(w);
    });
    w.fullScreenChanged.connect(function () {
        if (w.fullScreen) {
            clearPaddedState(st);
        }
    });
    if (w.tileChanged) {
        w.tileChanged.connect(function () {
            if (w.tile) {
                clearPaddedState(st);
            }
        });
    }
    if (w.quickTileModeChanged) {
        w.quickTileModeChanged.connect(function () {
            if (typeof w.quickTileMode === "undefined" || w.quickTileMode !== 0) {
                clearPaddedState(st);
            }
        });
    }
    w.interactiveMoveResizeFinished.connect(function () {
        if (adjusting[id] || !isEligibleWindow(w)) {
            return;
        }
        var target = computePaddedTarget(w);
        if (st.isPaddedMax && target && !isNearRect(w.frameGeometry, target, 4)) {
            clearPaddedState(st);
        }
        if (!st.isPaddedMax && !w.fullScreen && w.maximizeMode === 0) {
            st.lastNormalGeometry = cloneRect(w.frameGeometry);
        }
    });
    w.frameGeometryChanged.connect(function () {
        if (adjusting[id] || !isEligibleWindow(w) || w.minimized || w.fullScreen) {
            return;
        }
        var current = cloneRect(w.frameGeometry);
        if (st.isPaddedMax && w.maximizeMode === 0) {
            if (!st.paddedRect || !isNearRect(current, st.paddedRect, 4)) {
                clearPaddedState(st);
                if (current && current.width > 100 && current.height > 80) {
                    st.lastNormalGeometry = current;
                }
                return;
            }
        }
        if (!st.isPaddedMax && w.maximizeMode === 0) {
            var area = workspace.clientArea(KWin.MaximizeArea, w);
            var target = computePaddedTarget(w);
            if (current && current.width > 100 && current.height > 80 && (!area || !isNearRect(current, area, 6)) && (!target || !isNearRect(current, target, 4))) {
                st.lastNormalGeometry = current;
            }
        }
    });
    w.closed.connect(function () {
        delete windowStates[id];
        delete adjusting[id];
    });
}

workspace.windowAdded.connect(attachWindow);

var existing = workspace.windowList();
for (var i = 0; i < existing.length; i++) {
    attachWindow(existing[i]);
}
"""


def build_all_window_gaps(tokens: dict[str, Any], root: Path) -> list[Path]:
    base = root / "dist" / "kwin" / "scripts" / "slab-window-gaps"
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
    tokens_path = Path(__file__).resolve().parent.parent / "design" / "tokens.json"
    tokens_data = json.loads(tokens_path.read_text(encoding="utf-8"))
    for p in build_all_window_gaps(tokens_data, Path(__file__).resolve().parent.parent):
        print(p)
