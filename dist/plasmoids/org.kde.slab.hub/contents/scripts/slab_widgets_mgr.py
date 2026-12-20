#!/usr/bin/env python3
from __future__ import annotations

import argparse
import configparser
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

__author__ = "Rohan Gadakh"

WHITELIST = (
    "org.kde.slab.widget.clock",
    "org.kde.slab.widget.notes",
    "org.kde.slab.widget.media",
    "org.kde.slab.widget.timer",
)

LEGACY_REMOVAL = (
    "org.kde.slab.widget.weather",
    "org.kde.slab.widget.meters",
    "org.kde.slab.widget.sticker",
)

LAYOUT: tuple[tuple[str, int, int, int, int], ...] = (
    ("org.kde.slab.widget.clock", 0, 0, 400, 126),
    ("org.kde.slab.widget.media", 0, 138, 492, 208),
    ("org.kde.slab.widget.notes", 504, 0, 256, 346),
    ("org.kde.slab.widget.timer", 0, 358, 248, 224),
)


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


def appletsrc_path() -> Path:
    override = os.environ.get("SLAB_APPLETSRC", "").strip()
    if override:
        return Path(override)
    cfg_home = _xdg_dir("XDG_CONFIG_HOME", Path.home() / ".config")
    return cfg_home / "plasma-org.kde.plasma.desktop-appletsrc"


def parse_active(path: Path) -> list[str]:
    active: list[str] = []
    if not path.is_file():
        return active
    parser = configparser.RawConfigParser(strict=False, interpolation=None)
    parser.optionxform = str
    try:
        parser.read(path, encoding="utf-8")
    except Exception:
        return active
    desktop_ids: set[str] = set()
    for section in parser.sections():
        parts = section.strip("[]").split("][")
        if len(parts) != 2 or parts[0] != "Containments":
            continue
        cid = parts[1]
        plugin = (parser.get(section, "plugin", fallback="") or "").strip()
        formfactor = (parser.get(section, "formfactor", fallback="") or "").strip()
        if plugin == "org.kde.plasma.folder" or formfactor == "0":
            desktop_ids.add(cid)
    for section in parser.sections():
        parts = section.strip("[]").split("][")
        if len(parts) != 4 or parts[0] != "Containments" or parts[2] != "Applets":
            continue
        if parts[1] not in desktop_ids:
            continue
        plugin = (parser.get(section, "plugin", fallback="") or "").strip()
        if plugin in WHITELIST and plugin not in active:
            active.append(plugin)
    return active


def installed_ids() -> list[str]:
    data_home = _xdg_dir("XDG_DATA_HOME", Path.home() / ".local" / "share")
    roots = [data_home / "plasma" / "plasmoids", Path("/usr/share/plasma/plasmoids")]
    found: list[str] = []
    for wid in WHITELIST:
        if any((root / wid).is_dir() for root in roots):
            found.append(wid)
    return found


def _qdbus_bin() -> str:
    for name in ("qdbus6", "qdbus-qt6", "qdbus"):
        found = shutil.which(name)
        if found:
            return found
    return ""


def _c_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    return env


def _evaluate(script: str) -> tuple[bool, str]:
    qbin = _qdbus_bin()
    if not qbin:
        return False, "qdbus not found"
    try:
        res = subprocess.run(
            [qbin, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", script],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
            env=_c_env(),
        )
    except Exception as exc:
        return False, str(exc)
    if res.returncode != 0:
        return False, (res.stderr or res.stdout or "evaluateScript failed").strip()
    return True, res.stdout.strip()


def _js_quote(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


LAYOUT_JS = """
function slabLayout(d) {
  var g = screenGeometry(d.screen);
  var sx = g.x, sy = g.y, sw = g.width, sh = g.height;
  var top = 56, bottom = 74, leftPad = 18;
  var k = Math.min(1, (sh - top - bottom) / 582);
  var leftX = sx + leftPad;
  var topY = sy + top;
  var slots = {};
""" + "".join(
    f"  slots[{_js_quote(wid)}] = [leftX + Math.round({dx} * k), topY + Math.round({dy} * k), Math.round({ww} * k), Math.round({hh} * k)];\n"
    for wid, dx, dy, ww, hh in LAYOUT
) + """  return slots;
}
"""


def _widget_ids_js() -> str:
    return "var slabIds = [" + ", ".join(_js_quote(w) for w in WHITELIST) + "];\nvar slabLegacy = [" + ", ".join(_js_quote(w) for w in LEGACY_REMOVAL) + "];\n"


def build_add_script(plugin_id: str) -> str:
    return (
        _widget_ids_js()
        + LAYOUT_JS
        + "var pluginId = " + _js_quote(plugin_id) + ";\n"
        "if (knownWidgetTypes.indexOf(pluginId) === -1) { print('SLABWIDGET_UNKNOWN ' + pluginId); }\n"
        "else {\n"
        "  var ds = desktops();\n"
        "  var d = ds.length > 0 ? ds[0] : null;\n"
        "  if (d) {\n"
        "    var ws = d.widgets(); var dup = false;\n"
        "    for (var i = 0; i < ws.length; i++) { if (ws[i].type === pluginId) { dup = true; break; } }\n"
        "    if (!dup) {\n"
        "      var slot = slabLayout(d)[pluginId];\n"
        "      d.addWidget(pluginId, slot[0], slot[1], slot[2], slot[3]);\n"
        "      print('SLABWIDGET_ADDED ' + pluginId);\n"
        "    } else { print('SLABWIDGET_PRESENT ' + pluginId); }\n"
        "  }\n"
        "}\n"
    )


def build_place_default_script() -> str:
    return (
        _widget_ids_js()
        + LAYOUT_JS
        + "var ds = desktops();\n"
        "var d = ds.length > 0 ? ds[0] : null;\n"
        "if (d) {\n"
        "  var ws = d.widgets();\n"
        "  for (var i = ws.length - 1; i >= 0; i--) { if (slabIds.indexOf(ws[i].type) >= 0 || slabLegacy.indexOf(ws[i].type) >= 0) ws[i].remove(); }\n"
        "  var slots = slabLayout(d);\n"
        "  for (var j = 0; j < slabIds.length; j++) {\n"
        "    var pid = slabIds[j];\n"
        "    if (knownWidgetTypes.indexOf(pid) === -1) continue;\n"
        "    var s = slots[pid];\n"
        "    d.addWidget(pid, s[0], s[1], s[2], s[3]);\n"
        "  }\n"
        "  print('SLABWIDGET_PLACED ' + slabIds.length);\n"
        "}\n"
    )


def build_remove_all_script() -> str:
    return (
        _widget_ids_js()
        + "var ds = desktops(); var removed = 0;\n"
        "for (var i = 0; i < ds.length; i++) {\n"
        "  var ws = ds[i].widgets();\n"
        "  for (var j = ws.length - 1; j >= 0; j--) { if (slabIds.indexOf(ws[j].type) >= 0 || slabLegacy.indexOf(ws[j].type) >= 0) { ws[j].remove(); removed++; } }\n"
        "}\n"
        "print('SLABWIDGET_REMOVED ' + removed);\n"
    )


def build_remove_script(plugin_id: str) -> str:
    return (
        "var pluginId = " + _js_quote(plugin_id) + ";\n"
        "var ds = desktops(); var removed = 0;\n"
        "for (var i = 0; i < ds.length; i++) {\n"
        "  var ws = ds[i].widgets();\n"
        "  for (var j = ws.length - 1; j >= 0; j--) { if (ws[j].type === pluginId) { ws[j].remove(); removed++; } }\n"
        "}\n"
        "print('SLABWIDGET_REMOVED ' + removed);\n"
    )


def cmd_list(path: Path) -> dict[str, Any]:
    return {"ok": True, "installed": installed_ids(), "active": parse_active(path)}


def cmd_add(plugin_id: str, dry_run: bool) -> dict[str, Any]:
    if plugin_id not in WHITELIST:
        return {"ok": False, "error": "invalid widget id"}
    script = build_add_script(plugin_id)
    if dry_run:
        return {"ok": True, "dry_run": True, "pluginId": plugin_id, "script": script}
    ok, out = _evaluate(script)
    if not ok:
        return {"ok": False, "error": out or "evaluateScript failed", "pluginId": plugin_id}
    return {"ok": True, "pluginId": plugin_id, "output": out, "active": parse_active(appletsrc_path())}


def cmd_remove(plugin_id: str, dry_run: bool) -> dict[str, Any]:
    if plugin_id not in WHITELIST:
        return {"ok": False, "error": "invalid widget id"}
    script = build_remove_script(plugin_id)
    if dry_run:
        return {"ok": True, "dry_run": True, "pluginId": plugin_id, "script": script}
    ok, out = _evaluate(script)
    if not ok:
        return {"ok": False, "error": out or "evaluateScript failed", "pluginId": plugin_id}
    return {"ok": True, "pluginId": plugin_id, "output": out, "active": parse_active(appletsrc_path())}


def cmd_place_default(dry_run: bool) -> dict[str, Any]:
    script = build_place_default_script()
    if dry_run:
        return {"ok": True, "dry_run": True, "script": script}
    ok, out = _evaluate(script)
    if not ok:
        return {"ok": False, "error": out or "evaluateScript failed"}
    return {"ok": True, "output": out, "active": parse_active(appletsrc_path())}


def cmd_remove_all(dry_run: bool) -> dict[str, Any]:
    script = build_remove_all_script()
    if dry_run:
        return {"ok": True, "dry_run": True, "script": script}
    ok, out = _evaluate(script)
    if not ok:
        return {"ok": False, "error": out or "evaluateScript failed"}
    return {"ok": True, "output": out, "active": parse_active(appletsrc_path())}


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    p_list = sub.add_parser("list")
    p_list.add_argument("--appletsrc", default="")
    p_status = sub.add_parser("status")
    p_status.add_argument("--appletsrc", default="")
    p_add = sub.add_parser("add")
    p_add.add_argument("plugin_id")
    p_add.add_argument("--dry-run", action="store_true")
    p_rm = sub.add_parser("remove")
    p_rm.add_argument("plugin_id")
    p_rm.add_argument("--dry-run", action="store_true")
    p_place = sub.add_parser("place-default")
    p_place.add_argument("--dry-run", action="store_true")
    p_rmall = sub.add_parser("remove-all")
    p_rmall.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.command in ("list", "status"):
        path = Path(args.appletsrc) if getattr(args, "appletsrc", "") else appletsrc_path()
        print(json.dumps(cmd_list(path), separators=(",", ":")))
        return 0
    if args.command == "add":
        result = cmd_add(args.plugin_id, bool(args.dry_run))
    elif args.command == "remove":
        result = cmd_remove(args.plugin_id, bool(args.dry_run))
    elif args.command == "place-default":
        result = cmd_place_default(bool(args.dry_run))
    else:
        result = cmd_remove_all(bool(args.dry_run))
    print(json.dumps(result, separators=(",", ":")))
    return 0 if result.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
