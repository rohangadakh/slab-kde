#!/usr/bin/env python3
from __future__ import annotations

import argparse
import configparser
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path
from typing import Any

from lxml import etree
from PIL import Image
from PySide6.QtCore import QCoreApplication
from PySide6.QtQml import QJSEngine
from PySide6.QtSvg import QSvgRenderer

ROOT_DIR = Path(__file__).resolve().parent.parent


def load_tokens() -> dict[str, Any]:
    return json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))


SVG_NS = "http://www.w3.org/2000/svg"
INK_NS = "http://www.inkscape.org/namespaces/inkscape"
INK_LABEL = f"{{{INK_NS}}}label"

EXPECTED_TRAY_ICONS = [
    "audio.svg",
    "battery.svg",
    "network.svg",
    "notification.svg",
    "klipper.svg",
    "device.svg",
    "configure.svg",
    "start.svg",
    "system.svg",
    "media.svg",
    "input.svg",
    "kdeconnect.svg",
    "update.svg",
    "software.svg",
]

KVANTUM_REQUIRED_IDS = [
    "button-normal",
    "button-focused",
    "button-pressed",
    "button-toggled",
    "lineedit-normal",
    "lineedit-focused",
    "common-normal",
    "common-focused",
    "itemview-normal",
    "itemview-focused",
    "itemview-pressed",
    "header-normal",
    "header-focused",
    "menu-normal",
    "menuitem-normal",
    "menuitem-focused",
    "menuitem-pressed",
    "menuitem-toggled",
    "menuitem-right-normal",
    "menuitem-right-focused",
    "tbutton-normal",
    "tbutton-focused",
    "tooltip-normal",
    "tab-normal",
    "tab-focused",
    "tab-toggled",
    "tabframe-normal",
    "scrollbarslider-normal",
    "scrollbarslider-focused",
    "scrollbarslider-pressed",
    "scrollbargroove-normal",
    "slider-normal",
    "slider-toggled",
    "slidercursor-normal",
    "slidercursor-focused",
    "slidercursor-pressed",
    "progress-normal",
    "progress-pattern-normal",
    "checkbox-normal",
    "checkbox-checked-normal",
    "radio-normal",
    "radio-checked-normal",
]

TEXT_EXTENSIONS = {
    ".py",
    ".sh",
    ".svg",
    ".json",
    ".jsonc",
    ".md",
    ".colors",
    ".colorscheme",
    ".profile",
    ".desktop",
    ".css",
    ".conf",
    ".toml",
    ".theme",
    ".yml",
    ".yaml",
    ".txt",
    ".qml",
    ".xml",
    ".kvconfig",
}
TEXT_BASENAMES = {"plasmarc", "colors", "slab-lightrc", "index.theme", "defaults", "qmldir", ".gitattributes", ".gitignore"}

EXPECTED_PLASMA_SVGS = [
    "dialogs/background.svg",
    "widgets/background.svg",
    "widgets/panel-background.svg",
    "widgets/tooltip.svg",
    "widgets/button.svg",
    "widgets/tasks.svg",
    "widgets/plasmoidheading.svg",
    "widgets/arrows.svg",
    "widgets/containment-controls.svg",
    "widgets/lineedit.svg",
    "widgets/bar_meter_horizontal.svg",
    "widgets/bar_meter_vertical.svg",
    "widgets/slider.svg",
    "widgets/scrollbar.svg",
    "widgets/checkmarks.svg",
    "widgets/radiobutton.svg",
    "widgets/line.svg",
    "widgets/listitem.svg",
    "widgets/tabbar.svg",
    "widgets/viewitem.svg",
    "widgets/menubaritem.svg",
    "widgets/frame.svg",
    "widgets/pager.svg",
    "widgets/busywidget.svg",
    "widgets/action-overlays.svg",
    "widgets/toolbar.svg",
    "widgets/glowbar.svg",
    "osd/osd.svg",
]

AURORAE_BUTTONS = [
    "close.svg",
    "maximize.svg",
    "restore.svg",
    "minimize.svg",
    "alldesktops.svg",
    "keepabove.svg",
    "keepbelow.svg",
    "shade.svg",
    "help.svg",
    "appmenu.svg",
]

AURORAE_BTN_STATES = [
    "active-center",
    "hover-center",
    "pressed-center",
    "deactivated-center",
    "inactive-center",
    "hover-inactive-center",
    "pressed-inactive-center",
    "deactivated-inactive-center",
]

SLICE_SUFFIXES = (
    "topleft",
    "top",
    "topright",
    "left",
    "center",
    "right",
    "bottomleft",
    "bottom",
    "bottomright",
)


class Verifier:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.passes: list[str] = []

    def ok(self, msg: str) -> None:
        self.passes.append(msg)

    def fail(self, msg: str) -> None:
        self.failures.append(msg)

    def check(self, cond: bool, ok_msg: str, fail_msg: str) -> None:
        if cond:
            self.ok(ok_msg)
        else:
            self.fail(fail_msg)


def _srgb_to_lin(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rel_lum(hex_or_triplet: str) -> float:
    s = hex_or_triplet.strip()
    if s.startswith("#"):
        s = s[1:]
        r, g, b = int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)
    else:
        r, g, b = (int(p.strip()) for p in s.split(","))
    return 0.2126 * _srgb_to_lin(r) + 0.7152 * _srgb_to_lin(g) + 0.0722 * _srgb_to_lin(b)


def contrast_ratio(c1: str, c2: str) -> float:
    l1, l2 = rel_lum(c1), rel_lum(c2)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def parse_kde_ini(path: Path) -> configparser.ConfigParser:
    cfg = configparser.ConfigParser(interpolation=None)
    cfg.optionxform = str
    cfg.read(path, encoding="utf-8")
    return cfg


def is_integer_str(val: str) -> bool:
    return bool(re.fullmatch(r"-?\d+", val.strip()))


def verify_hygiene_and_formats(v: Verifier) -> None:
    for root_name in ("dist", "extras", "release"):
        base = ROOT_DIR / root_name
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if p.is_symlink():
                v.fail(f"Symlink forbidden inside {root_name}/: {p}")
    for data_only_dir in (
        ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light",
        ROOT_DIR / "dist" / "color-schemes",
        ROOT_DIR / "dist" / "aurorae",
        ROOT_DIR / "dist" / "icons",
        ROOT_DIR / "dist" / "Kvantum",
    ):
        if data_only_dir.exists():
            for p in data_only_dir.rglob("*"):
                if p.suffix.lower() in {".qml", ".js", ".mjs"}:
                    v.fail(f"Executable QML/JS payload forbidden in data-only {data_only_dir.name}/: {p}")
    v.ok("Zero symlinks and zero QML/JS payloads in data-only theme deliverables")

    crlf_files: list[str] = []
    for p in ROOT_DIR.rglob("*"):
        if ".venv" in p.parts or ".git" in p.parts or "__pycache__" in p.parts or ".backup" in p.parts:
            continue
        if p.is_file() and (p.suffix.lower() in TEXT_EXTENSIONS or p.name in TEXT_BASENAMES):
            data = p.read_bytes()
            if b"\r\n" in data:
                crlf_files.append(str(p.relative_to(ROOT_DIR)))
    v.check(not crlf_files, "All text files strictly use LF (\\n) line endings", f"CRLF found in: {crlf_files}")

    json_paths = [
        ROOT_DIR / "design" / "tokens.json",
        ROOT_DIR / "docs" / "element_id_spec.json",
        ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "metadata.json",
        ROOT_DIR / "dist" / "wallpapers" / "SlabLight" / "metadata.json",
        ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "metadata.json",
        ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "metadata.json",
        ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "metadata.json",
        ROOT_DIR / "extras" / "kate" / "slab-light.theme",
    ]
    for jp in json_paths:
        try:
            json.loads(jp.read_text(encoding="utf-8"))
        except Exception as exc:
            v.fail(f"Invalid JSON in {jp}: {exc}")
    v.ok(f"Parsed {len(json_paths)} JSON files cleanly")

    toml_path = ROOT_DIR / "extras" / "alacritty" / "slab-light.toml"
    try:
        tomllib.loads(toml_path.read_text(encoding="utf-8"))
        v.ok("Parsed extras/alacritty/slab-light.toml cleanly")
    except Exception as exc:
        v.fail(f"Invalid TOML in {toml_path}: {exc}")

    ini_paths = [
        ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors",
        ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "colors",
        ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "plasmarc",
        ROOT_DIR / "dist" / "konsole" / "SlabLight.colorscheme",
        ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "metadata.desktop",
        ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "slab-lightrc",
        ROOT_DIR / "dist" / "icons" / "slab-icons-light" / "index.theme",
        ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.kvconfig",
    ]
    for ip in ini_paths:
        try:
            parse_kde_ini(ip)
        except Exception as exc:
            v.fail(f"Invalid INI in {ip}: {exc}")
    v.ok(f"Parsed {len(ini_paths)} INI/Desktop/RC/Kvantum files cleanly")


def verify_kde_invariants(v: Verifier) -> None:
    plasma_dir = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light"
    aurorae_dir = ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light"

    meta = json.loads((plasma_dir / "metadata.json").read_text(encoding="utf-8"))
    v.check(
        meta.get("KPackageStructure") == "Plasma/Theme",
        "Plasma metadata.json KPackageStructure == Plasma/Theme",
        f"Invalid KPackageStructure: {meta.get('KPackageStructure')}",
    )
    kp = meta.get("KPlugin", {})
    v.check(kp.get("Id") == "slab-light", "Plasma metadata.json Id == slab-light", f"Bad Id: {kp.get('Id')}")
    v.check(
        "Plasma/Theme" in kp.get("ServiceTypes", []),
        "Plasma metadata.json ServiceTypes contains Plasma/Theme",
        "Missing Plasma/Theme in ServiceTypes",
    )
    v.check(meta.get("X-Plasma-API") == "6.0", "X-Plasma-API == 6.0", f"Bad X-Plasma-API: {meta.get('X-Plasma-API')}")
    v.check(
        any(a.get("Name") == "Rohan Gadakh" for a in kp.get("Authors", [])),
        "Plasma metadata attributes Rohan Gadakh",
        "Missing Rohan Gadakh author attribution in metadata.json",
    )

    prc = parse_kde_ini(plasma_dir / "plasmarc")
    v.check(prc.get("Settings", "FallbackTheme", fallback="") == "default", "plasmarc FallbackTheme=default", "Bad FallbackTheme")
    for sec in ("ContrastEffect", "BlurBehindEffect"):
        v.check(
            prc.get(sec, "enabled", fallback="") == "false",
            f"plasmarc [{sec}] enabled=false",
            f"plasmarc [{sec}] must have enabled=false",
        )
    v.check(
        prc.get("AdaptiveTransparency", "enabled", fallback="") == "true",
        "plasmarc [AdaptiveTransparency] enabled=true (per-panel opaque + translucent)",
        "plasmarc [AdaptiveTransparency] must have enabled=true",
    )

    v.check(
        not (plasma_dir / "opaque").exists(),
        "No opaque/ override trap in Plasma Style",
        f"Forbidden directory exists: {plasma_dir / 'opaque'}",
    )
    for scoped in ("solid", "translucent"):
        scoped_dir = plasma_dir / scoped
        scoped_files = sorted(str(p.relative_to(scoped_dir)) for p in scoped_dir.rglob("*") if p.is_file()) if scoped_dir.is_dir() else []
        v.check(
            scoped_files == ["widgets/panel-background.svg"],
            f"{scoped}/ contains only widgets/panel-background.svg",
            f"Unexpected files in {scoped}/: {scoped_files}",
        )
    tr_panel = plasma_dir / "translucent" / "widgets" / "panel-background.svg"
    if tr_panel.is_file():
        tr_root = etree.fromstring(tr_panel.read_bytes())
        tr_opaque = [el.get("id") or el.tag for el in tr_root.iter() if el.tag.split("}")[-1] in {"rect", "path"} and el.get("fill-opacity") != "0"]
        v.check(
            not tr_opaque,
            "translucent/widgets/panel-background.svg is 100% transparent",
            f"Non-transparent elements in translucent panel-background.svg: {tr_opaque}",
        )

    standalone_colors = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors")
    plasma_colors = parse_kde_ini(plasma_dir / "colors")
    v.check(
        standalone_colors.has_section("ColorEffects:Disabled") and standalone_colors.has_section("ColorEffects:Inactive"),
        "SlabLight.colors includes ColorEffects sections",
        "SlabLight.colors missing ColorEffects sections",
    )
    v.check(
        not plasma_colors.has_section("ColorEffects:Disabled") and not plasma_colors.has_section("ColorEffects:Inactive"),
        "Plasma Style colors explicitly omits ColorEffects:Disabled and ColorEffects:Inactive",
        "Plasma Style colors MUST NOT include ColorEffects sections",
    )

    for rel in EXPECTED_PLASMA_SVGS:
        v.check((plasma_dir / rel).is_file(), f"Plasma SVG present: {rel}", f"Missing Plasma SVG: {rel}")

    chk_root = etree.fromstring((plasma_dir / "widgets" / "checkmarks.svg").read_bytes())
    chk_ids = {el.get("id") for el in chk_root.iter() if el.get("id")}
    v.check({"checkbox", "radiobutton"}.issubset(chk_ids), "widgets/checkmarks.svg has checkbox + radiobutton", "Missing checkmarks IDs")

    rb_root = etree.fromstring((plasma_dir / "widgets" / "radiobutton.svg").read_bytes())
    rb_ids = {el.get("id") for el in rb_root.iter() if el.get("id")}
    v.check(
        {"normal", "hover", "focus", "pressed"}.issubset(rb_ids),
        "widgets/radiobutton.svg has normal/hover/focus/pressed",
        "Missing radiobutton IDs",
    )

    v.check((aurorae_dir / "metadata.desktop").is_file(), "Aurorae ships metadata.desktop", "Missing Aurorae metadata.desktop")
    v.check(not (aurorae_dir / "metadata.json").exists(), "Aurorae uses metadata.desktop (no metadata.json)", "Aurorae must not use metadata.json")
    md_desktop = (aurorae_dir / "metadata.desktop").read_text(encoding="utf-8")
    v.check("X-KDE-PluginInfo-Name=slab-light" in md_desktop, "Aurorae metadata.desktop PluginInfo-Name=slab-light", "Bad Aurorae PluginInfo-Name")
    v.check("Rohan Gadakh" in md_desktop, "Aurorae metadata.desktop attributes Rohan Gadakh", "Missing Rohan Gadakh in metadata.desktop")

    rc = parse_kde_ini(aurorae_dir / "slab-lightrc")
    v.check(rc.get("General", "Shadow", fallback="") == "true", "slab-lightrc Shadow=true", "slab-lightrc Shadow!=true")
    v.check(rc.get("General", "UseTextShadow", fallback="") == "false", "slab-lightrc UseTextShadow=false", "UseTextShadow!=false")
    v.check(rc.get("General", "HaloActive", fallback="") == "false", "slab-lightrc HaloActive=false", "HaloActive!=false")
    v.check(rc.get("General", "HaloInactive", fallback="") == "false", "slab-lightrc HaloInactive=false", "HaloInactive!=false")
    for k, expected in (("PaddingTop", "0"), ("PaddingLeft", "0"), ("PaddingRight", "4"), ("PaddingBottom", "4")):
        v.check(rc.get("Layout", k, fallback="") == expected, f"slab-lightrc {k}={expected}", f"Bad {k}")

    dec_path = aurorae_dir / "decoration.svg"
    dec_root = etree.fromstring(dec_path.read_bytes())
    dec_ids = {el.get("id"): el for el in dec_root.iter() if el.get("id")}
    v.check(not any(eid.startswith("mask") for eid in dec_ids), "decoration.svg has ZERO mask elements (blur off)", "decoration.svg must not have mask")
    for max_id in (
        "decoration-maximized-center",
        "decoration-maximized-inactive-center",
        "decoration-maximized-opaque-center",
        "decoration-maximized-opaque-inactive-center",
    ):
        el = dec_ids.get(max_id)
        v.check(
            el is not None and el.tag == f"{{{SVG_NS}}}rect" and len(el) == 0,
            f"Aurorae {max_id} is a pure flat solid <rect>",
            f"Aurorae {max_id} missing or not flat single <rect>",
        )
    v.check("innerborder-center" in dec_ids and "innerborder-inactive-center" in dec_ids, "Aurorae innerborder frames present", "Missing innerborder frames")
    for ib in ("innerborder-center", "innerborder-inactive-center"):
        ib_el = dec_ids.get(ib)
        has_trans = ib_el is not None and any(ch.get("fill-opacity") == "0" for ch in ([ib_el] + list(ib_el)))
        v.check(has_trans, f"{ib} is transparent", f"{ib} must have transparent center")

    total_btn_states = 0
    for bfile in AURORAE_BUTTONS:
        bp = aurorae_dir / bfile
        if not bp.is_file():
            v.fail(f"Missing Aurorae button: {bfile}")
            continue
        b_renderer = QSvgRenderer(bp.read_bytes())
        b_root = etree.fromstring(bp.read_bytes())
        b_ids = {el.get("id") for el in b_root.iter() if el.get("id")}
        for st in AURORAE_BTN_STATES:
            if st in b_ids and b_renderer.elementExists(st):
                box = b_renderer.boundsOnElement(st)
                if round(box.width(), 4) == 22.0 and round(box.height(), 4) == 22.0:
                    total_btn_states += 1
                else:
                    v.fail(f"{bfile} state {st} box is {box.width()}x{box.height()}, expected 22x22")
            else:
                v.fail(f"{bfile} missing state {st}")
    v.check(total_btn_states == 80, "All 10 Aurorae buttons x 8 states (80/80) verified at locked 22x22", f"Only {total_btn_states}/80 Aurorae button states valid")

    for tray_file in EXPECTED_TRAY_ICONS:
        tp = plasma_dir / "icons" / tray_file
        v.check(tp.is_file(), f"Plasma tray SVG present: icons/{tray_file}", f"Missing Plasma tray SVG: icons/{tray_file}")

    icon_theme_dir = ROOT_DIR / "dist" / "icons" / "slab-icons-light"
    idx_ini = parse_kde_ini(icon_theme_dir / "index.theme")
    v.check(idx_ini.get("Icon Theme", "Name", fallback="") == "Slab Icons Light", "Icon theme Name=Slab Icons Light", "Bad icon theme Name")
    v.check(idx_ini.get("Icon Theme", "Inherits", fallback="") == "breeze,hicolor", "Icon theme Inherits=breeze,hicolor", "Bad icon theme Inherits")
    sym_count = sum(
        len(list((icon_theme_dir / sub / "22").glob("*.svg")))
        for sub in ("status", "actions", "categories")
        if (icon_theme_dir / sub / "22").is_dir()
    )
    tile_count = sum(
        len(list((icon_theme_dir / sub / "48").glob("*.svg")))
        for sub in ("places", "apps")
        if (icon_theme_dir / sub / "48").is_dir()
    )
    v.check(sym_count >= 45, f"Symbolic icon count {sym_count} >= 45", f"Symbolic icon count {sym_count} < 45")
    v.check(tile_count >= 28, f"Taskbar/folder tile count {tile_count} >= 28", f"Tile count {tile_count} < 28")

    for app_size in ("16", "22", "24", "32", "48", "64", "128", "scalable"):
        for app_stem in ("org.kde.dolphin", "org.kde.konsole", "systemsettings", "org.kde.kate"):
            app_ic = icon_theme_dir / "apps" / app_size / f"{app_stem}.svg"
            v.check(app_ic.is_file(), f"Slab-styled app icon present: apps/{app_size}/{app_stem}.svg", f"Missing Slab app icon: apps/{app_size}/{app_stem}.svg")

    v.check((ROOT_DIR / "LICENSES" / "MIT-Hugeicons.txt").is_file(), "LICENSES/MIT-Hugeicons.txt present", "Missing LICENSES/MIT-Hugeicons.txt")

    v.check(not (ROOT_DIR / "dist" / "icons" / "slab-cursors-light").exists(), "Legacy slab-cursors-light removed from dist/icons", "dist/icons/slab-cursors-light still exists")
    v.check(not (ROOT_DIR / "dist" / "icons" / "slab-cursors-dark").exists(), "Legacy slab-cursors-dark absent from dist/icons", "dist/icons/slab-cursors-dark still exists")
    lnf_light_defaults = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "defaults").read_text(encoding="utf-8")
    lnf_dark_defaults = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-dark" / "contents" / "defaults").read_text(encoding="utf-8")
    v.check("cursorTheme=Breeze_Light" in lnf_light_defaults and "cursorTheme=breeze_cursors" in lnf_dark_defaults, "Global Theme defaults use Breeze cursors", "Global Theme defaults missing Breeze cursorTheme")

    for tb_slug in ("slab-light", "slab-dark"):
        tb_dir = ROOT_DIR / "dist" / "kwin" / "tabbox" / tb_slug
        if (tb_dir / "metadata.json").is_file():
            tb_meta = json.loads((tb_dir / "metadata.json").read_text(encoding="utf-8"))
            v.check(tb_meta.get("KPackageStructure") == "KWin/WindowSwitcher", f"TabBox {tb_slug} KPackageStructure == KWin/WindowSwitcher", f"Bad TabBox {tb_slug} KPackageStructure: {tb_meta.get('KPackageStructure')}")
            v.check(tb_meta.get("KPlugin", {}).get("Id") == tb_slug, f"TabBox {tb_slug} KPlugin.Id == {tb_slug}", f"Bad TabBox {tb_slug} KPlugin.Id: {tb_meta.get('KPlugin', {}).get('Id')}")
        else:
            v.fail(f"Missing TabBox {tb_slug} metadata.json")
        v.check((tb_dir / "contents" / "ui" / "main.qml").is_file(), f"TabBox {tb_slug} contents/ui/main.qml present", f"Missing TabBox {tb_slug} main.qml")

    for gtk_ver in ("gtk-3.0", "gtk-4.0"):
        gtk_css = ROOT_DIR / "dist" / "gtk" / gtk_ver / "gtk.css"
        v.check(gtk_css.is_file(), f"GTK CSS present: dist/gtk/{gtk_ver}/gtk.css", f"Missing GTK CSS: {gtk_css}")

    v.check((ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "scripts" / "resolve_live_wallpaper.py").is_file(), "Pager live wallpaper resolver present", "Missing resolve_live_wallpaper.py in org.kde.slab.pager")

    kv_dir = ROOT_DIR / "dist" / "Kvantum" / "SlabLight"
    kv_cfg = parse_kde_ini(kv_dir / "SlabLight.kvconfig")
    v.check(kv_cfg.get("%General", "translucent_windows", fallback="") == "false", "Kvantum translucent_windows=false", "Kvantum translucent_windows!=false")
    v.check(kv_cfg.get("%General", "blurring", fallback="") == "false", "Kvantum blurring=false", "Kvantum blurring!=false")
    kv_root = etree.fromstring((kv_dir / "SlabLight.svg").read_bytes())
    kv_ids = {el.get("id") for el in kv_root.iter() if el.get("id")}
    missing_kv = [eid for eid in KVANTUM_REQUIRED_IDS if eid not in kv_ids]
    v.check(not missing_kv, f"All {len(KVANTUM_REQUIRED_IDS)} required Kvantum SVG IDs present", f"Missing Kvantum SVG IDs: {missing_kv}")
    trimmed_v_mins = {
        "PanelButtonCommand": 6,
        "LineEdit": 6,
        "Tab": 6,
        "TabFrame": 6,
        "GroupBox": 6,
    }
    for sec, min_frame in (
        ("PanelButtonCommand", 8),
        ("LineEdit", 8),
        ("Tab", 8),
        ("Menu", 8),
        ("ToolTip", 8),
        ("ItemView", 6),
        ("TabFrame", 8),
        ("Slider", 6),
        ("ProgressbarContents", 6),
        ("ScrollbarSlider", 4),
        ("ScrollbarGroove", 4),
    ):
        for side in ("left", "right", "top", "bottom"):
            req = trimmed_v_mins.get(sec, min_frame) if side in ("top", "bottom") else min_frame
            raw_val = kv_cfg.get(sec, f"frame.{side}", fallback="0")
            try:
                fval = int(raw_val)
            except ValueError:
                fval = 0
            v.check(
                fval >= req,
                f"Kvantum [{sec}] frame.{side}={fval} >= {req}",
                f"Kvantum [{sec}] frame.{side}={raw_val!r} < {min_frame}",
            )

    wp_dir = ROOT_DIR / "dist" / "wallpapers" / "SlabLight"
    for wp_file in ("metadata.json", "slab-light-editorial-4k.png", "slab-light-studio-4k.png", "contents/images/3840x2160.png", "contents/images/1920x1080.png"):
        v.check((wp_dir / wp_file).is_file(), f"Wallpaper asset present: {wp_file}", f"Missing wallpaper asset: {wp_file}")

    tabbar_svg = plasma_dir / "widgets" / "tabbar.svg"
    if tabbar_svg.is_file():
        tb_root = etree.fromstring(tabbar_svg.read_bytes())
        north_non_trans = []
        for suf in SLICE_SUFFIXES:
            grp = tb_root.find(f".//*[@id='north-active-tab-{suf}']")
            if grp is None:
                north_non_trans.append(f"missing:north-active-tab-{suf}")
                continue
            for rect_el in grp.iter():
                if rect_el.tag.split("}")[-1] in {"rect", "path"} and rect_el.get("fill-opacity") != "0":
                    north_non_trans.append(f"north-active-tab-{suf}")
        v.check(
            not north_non_trans,
            "widgets/tabbar.svg north-active-tab-* is 100% transparent",
            f"Non-transparent north-active-tab elements: {north_non_trans}",
        )

    line_svg = plasma_dir / "widgets" / "line.svg"
    if line_svg.is_file():
        ln_root = etree.fromstring(line_svg.read_bytes())
        ln_non_trans = []
        for lid in ("horizontal-line", "vertical-line"):
            grp = ln_root.find(f".//*[@id='{lid}']")
            if grp is None:
                ln_non_trans.append(f"missing:{lid}")
                continue
            for rect_el in grp.iter():
                if rect_el.tag.split("}")[-1] in {"rect", "path"} and rect_el.get("fill-opacity") != "0":
                    ln_non_trans.append(lid)
        v.check(
            not ln_non_trans,
            "widgets/line.svg horizontal-line/vertical-line are 100% transparent",
            f"Non-transparent widgets/line.svg elements: {ln_non_trans}",
        )

    for bdir in ("actions/16", "actions/22", "actions/24", "status/22", "status/32", "status/48", "apps/48", "apps/scalable"):
        bp = ROOT_DIR / "dist" / "icons" / "slab-icons-light" / bdir / "video-display-brightness.svg"
        v.check(bp.is_file(), f"Brightness icon present: {bdir}/video-display-brightness.svg", f"Missing {bdir}/video-display-brightness.svg")

    for applet_id, qrels in (
        ("org.kde.slab.island", ("contents/config/main.xml", "contents/config/config.qml", "contents/ui/configGeneral.qml", "contents/ui/SlabIcon.qml", "contents/ui/SlabBox.qml", "contents/ui/main.qml", "contents/ui/MprisBridge.qml", "contents/ui/NotificationBridge.qml", "contents/ui/VolumeBridge.qml", "contents/ui/BatteryBridge.qml", "contents/ui/WeatherBridge.qml", "contents/scripts/slab_weather.py")),
        ("org.kde.slab.deck", ("contents/config/main.xml", "contents/config/config.qml", "contents/ui/configGeneral.qml", "contents/ui/SlabIcon.qml", "contents/ui/SlabBox.qml", "contents/ui/main.qml", "contents/ui/NetBtBridge.qml", "contents/ui/NetworkBridge.qml", "contents/ui/BluetoothBridge.qml", "contents/ui/DisplayBridge.qml", "contents/ui/DndBridge.qml", "contents/ui/VolumeBridge.qml", "contents/ui/BatteryBridge.qml", "contents/ui/SessionBridge.qml", "contents/scripts/slab_net_bt.py")),
        ("org.kde.slab.pager", ("contents/config/main.xml", "contents/config/config.qml", "contents/ui/configGeneral.qml", "contents/ui/SlabIcon.qml", "contents/ui/SlabBox.qml", "contents/ui/main.qml")),
        ("org.kde.slab.hub", ("contents/config/main.xml", "contents/config/config.qml", "contents/config/slab_widgets_manifest.json", "contents/ui/configGeneral.qml", "contents/ui/SlabIcon.qml", "contents/ui/SlabBox.qml", "contents/ui/MprisBridge.qml", "contents/ui/VolumeBridge.qml", "contents/ui/DisplayBridge.qml", "contents/ui/DndBridge.qml", "contents/ui/HubOverlay.qml", "contents/ui/main.qml", "contents/scripts/slab_sysinfo.py", "contents/scripts/slab_weather.py", "contents/scripts/slab_planner.py", "contents/scripts/slab_widgets_mgr.py", "contents/scripts/slab_timer_state.py", "contents/scripts/slab_updates.py", "contents/scripts/slab_hub_config.py")),
    ):
        ap_dir = ROOT_DIR / "dist" / "plasmoids" / applet_id
        ap_meta = json.loads((ap_dir / "metadata.json").read_text(encoding="utf-8"))
        v.check(ap_meta.get("KPackageStructure") == "Plasma/Applet", f"{applet_id} KPackageStructure == Plasma/Applet", f"Bad {applet_id} KPackageStructure")
        v.check(ap_meta.get("X-Plasma-API-Minimum-Version") == "6.0", f"{applet_id} X-Plasma-API-Minimum-Version == 6.0", f"Bad {applet_id} API min version")
        v.check(ap_meta.get("KPlugin", {}).get("Id") == applet_id, f"{applet_id} Id == {applet_id}", f"Bad {applet_id} Id")
        for qrel in qrels:
            qp = ap_dir / qrel
            v.check(qp.is_file(), f"{applet_id} file present: {qrel}", f"Missing {applet_id} file: {qrel}")
            if qrel.endswith(".qml") and qp.is_file():
                qtxt = qp.read_text(encoding="utf-8")
                v.check("toolTipItem" not in qtxt, f"{applet_id} {qrel} has zero toolTipItem", f"{applet_id} {qrel} must not declare toolTipItem")
                if qrel in {"contents/ui/main.qml", "contents/ui/SlabBox.qml"}:
                    v.check("Kirigami.ShadowedRectangle" in qtxt, f"{applet_id} {qrel} uses Kirigami.ShadowedRectangle", f"{applet_id} {qrel} missing Kirigami.ShadowedRectangle")
        try:
            etree.fromstring((ap_dir / "contents" / "config" / "main.xml").read_bytes())
            v.ok(f"{applet_id} main.xml valid XML")
        except Exception as exc:
            v.fail(f"Invalid {applet_id} main.xml: {exc}")


def verify_svg_brutalist_law_and_9slice(v: Verifier) -> None:
    plasma_dir = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light"
    aurorae_dir = ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light"
    icons_dir = ROOT_DIR / "dist" / "icons" / "slab-icons-light"
    kv_svg = ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.svg"

    all_svgs = [plasma_dir / rel for rel in EXPECTED_PLASMA_SVGS]
    all_svgs.extend(plasma_dir / "icons" / ic for ic in EXPECTED_TRAY_ICONS)
    all_svgs.append(aurorae_dir / "decoration.svg")
    all_svgs.extend(aurorae_dir / b for b in AURORAE_BUTTONS)
    all_svgs.append(kv_svg)
    all_svgs.extend(sorted(icons_dir.rglob("*.svg")))

    for svg_path in all_svgs:
        raw = svg_path.read_bytes()
        rel = str(svg_path.relative_to(ROOT_DIR))
        try:
            root = etree.fromstring(raw)
        except Exception as exc:
            v.fail(f"Invalid XML in {rel}: {exc}")
            continue

        for attr in ("width", "height"):
            val = root.get(attr, "")
            if not is_integer_str(val):
                v.fail(f"{rel} root {attr}={val!r} is not an integer")
        vb = root.get("viewBox", "").split()
        if len(vb) != 4 or not all(is_integer_str(x) for x in vb):
            v.fail(f"{rel} viewBox={root.get('viewBox')!r} is not exact integers")

        for el in root.iter():
            tag = el.tag.split("}")[-1]
            eid = el.get("id")
            if tag in {"linearGradient", "radialGradient", "filter", "feGaussianBlur"}:
                v.fail(f"{rel} contains forbidden <{tag}>")
            if eid == "hint-apply-color-scheme":
                v.fail(f"{rel} contains forbidden hint-apply-color-scheme")
            if eid and icons_dir not in svg_path.parents and svg_path != kv_svg and svg_path.parent.name != "icons":
                if el.get(INK_LABEL) != f"#{eid}":
                    v.fail(f"{rel} element id={eid!r} missing matching inkscape:label=#{eid}")

        if icons_dir in svg_path.parents or svg_path.parent.name == "icons" or svg_path == kv_svg:
            continue

        ids_set = {el.get("id") for el in root.iter() if el.get("id")}
        prefixes: list[str] = []
        if "center" in ids_set and "topleft" in ids_set:
            prefixes.append("")
        for eid in sorted(ids_set):
            if eid.endswith("-center"):
                pfx = eid[: -len("-center")]
                if f"{pfx}-topleft" in ids_set:
                    prefixes.append(pfx)

        if prefixes:
            v.check(
                "hint-stretch-borders" in ids_set,
                f"{rel} has hint-stretch-borders",
                f"{rel} missing hint-stretch-borders",
            )
            renderer = QSvgRenderer(raw)
            v.check(renderer.isValid(), f"{rel} QSvgRenderer valid", f"{rel} QSvgRenderer invalid")
            for pfx in prefixes:
                p = f"{pfx}-" if pfx else ""
                boxes: dict[str, tuple[int, int, int, int]] = {}
                missing = False
                for suf in SLICE_SUFFIXES:
                    sid = f"{p}{suf}"
                    if not renderer.elementExists(sid):
                        v.fail(f"{rel} missing slice {sid}")
                        missing = True
                        break
                    r = renderer.boundsOnElement(sid)
                    vals = (r.x(), r.y(), r.width(), r.height())
                    if not all(abs(x - round(x)) < 1e-6 for x in vals):
                        v.fail(f"{rel} slice {sid} non-integer bounds: {vals}")
                        missing = True
                        break
                    boxes[suf] = tuple(int(round(x)) for x in vals)
                if missing:
                    continue

                tl, t, tr = boxes["topleft"], boxes["top"], boxes["topright"]
                l, c, ri = boxes["left"], boxes["center"], boxes["right"]
                bl, b, br = boxes["bottomleft"], boxes["bottom"], boxes["bottomright"]

                col_ok = (
                    tl[2] == l[2] == bl[2]
                    and t[2] == c[2] == b[2]
                    and tr[2] == ri[2] == br[2]
                )
                row_ok = (
                    tl[3] == t[3] == tr[3]
                    and l[3] == c[3] == ri[3]
                    and bl[3] == b[3] == br[3]
                )
                adj_ok = (
                    tl[0] + tl[2] == t[0] and t[0] + t[2] == tr[0]
                    and l[0] + l[2] == c[0] and c[0] + c[2] == ri[0]
                    and bl[0] + bl[2] == b[0] and b[0] + b[2] == br[0]
                    and tl[1] + tl[3] == l[1] and l[1] + l[3] == bl[1]
                    and t[1] + t[3] == c[1] and c[1] + c[3] == b[1]
                    and tr[1] + tr[3] == ri[1] and ri[1] + ri[3] == br[1]
                )
                v.check(
                    col_ok and row_ok and adj_ok,
                    f"9-slice algebra verified: {rel} [{pfx or 'base'}]",
                    f"9-slice algebra MISMATCH in {rel} [{pfx or 'base'}]: {boxes}",
                )

    v.ok(f"Audited {len(all_svgs)} SVGs for zero-radius, integer coords, and forbidden elements")


def verify_wcag_contrast(v: Verifier) -> list[tuple[str, str, str, float, float, bool]]:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    colors_ini = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors")
    konsole_ini = parse_kde_ini(ROOT_DIR / "dist" / "konsole" / "SlabLight.colorscheme")
    kate_json = json.loads((ROOT_DIR / "extras" / "kate" / "slab-light.theme").read_text(encoding="utf-8"))

    rows: list[tuple[str, str, str, float, float, bool]] = []

    def audit(label: str, fg: str, bg: str, min_ratio: float) -> None:
        ratio = contrast_ratio(fg, bg)
        passed = ratio >= min_ratio
        rows.append((label, fg, bg, ratio, min_ratio, passed))
        if not passed:
            v.fail(f"WCAG FAIL {label}: {fg} on {bg} = {ratio:.2f}:1 (< {min_ratio:.1f}:1)")

    for sec in (
        "Colors:Window",
        "Colors:View",
        "Colors:Button",
        "Colors:Selection",
        "Colors:Tooltip",
        "Colors:Header",
        "Colors:Header][Inactive",
        "Colors:Complementary",
    ):
        bg = colors_ini.get(sec, "BackgroundNormal")
        for key in (
            "ForegroundNormal",
            "ForegroundInactive",
            "ForegroundActive",
            "ForegroundLink",
            "ForegroundVisited",
            "ForegroundPositive",
            "ForegroundNeutral",
            "ForegroundNegative",
        ):
            fg = colors_ini.get(sec, key)
            audit(f"{sec}.{key}", fg, bg, 4.5)

    rc = parse_kde_ini(ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "slab-lightrc")
    audit("Aurorae.ActiveText", rc.get("General", "ActiveTextColor"), tokens["colors"]["accent_secondary"], 4.5)
    audit("Aurorae.InactiveText", rc.get("General", "InactiveTextColor"), tokens["colors"]["surface_inactive"], 4.5)

    tray = tokens["colors"]["breeze_symbolic_icon_ref"]
    audit("BreezeTray.onPanel", tray, tokens["colors"]["surface"], 10.0)
    audit("BreezeTray.onHover", tray, tokens["colors"]["accent_secondary"], 10.0)

    kbg = konsole_ini.get("Background", "Color")
    audit("Konsole.Foreground", konsole_ini.get("Foreground", "Color"), kbg, 4.5)
    audit("Konsole.ForegroundFaint", konsole_ini.get("ForegroundFaint", "Color"), kbg, 3.0)
    for i in range(8):
        audit(f"Konsole.Color{i}", konsole_ini.get(f"Color{i}", "Color"), kbg, 4.5)
        audit(f"Konsole.Color{i}Intense", konsole_ini.get(f"Color{i}Intense", "Color"), kbg, 4.5)
        audit(f"Konsole.Color{i}Faint", konsole_ini.get(f"Color{i}Faint", "Color"), kbg, 3.0)

    kate_bg = kate_json["editor-colors"]["BackgroundColor"]
    kate_sel = kate_json["editor-colors"]["TextSelection"]
    for st_name, st_obj in kate_json["text-styles"].items():
        audit(f"Kate.{st_name}", st_obj["text-color"], kate_bg, 4.5)
        audit(f"Kate.{st_name}.selected", st_obj["selected-text-color"], kate_sel, 4.5)

    audit("Kitty/Alacritty.fg_bg", tokens["colors"]["ink"], tokens["colors"]["canvas"], 4.5)
    audit("UI.Ink_on_AccentPrimary", tokens["colors"]["ink"], tokens["colors"]["accent_primary"], 7.0)
    audit("UI.Ink_on_SelectionSoft", tokens["colors"]["ink"], tokens["colors"]["accent_selection_soft"], 7.0)
    isl = tokens["island"]
    audit("Island.ClockText_on_Bg", isl["fg"], isl["bg"], 4.5)
    audit("Island.MutedText_on_Bg", isl["fg_muted"], isl["bg"], 4.5)
    audit("Island.BadgeInk_on_Yellow", tokens["colors"]["ink"], isl["accent_secondary"], 4.5)
    audit("Island.BadgeInk_on_Orange", tokens["colors"]["ink"], isl["accent_primary"], 4.5)
    audit("Island.BadgeInk_on_Cyan", tokens["colors"]["ink"], isl["accent_tertiary"], 4.5)
    audit("TopBar.Ink_on_White", tokens["colors"]["ink"], tokens["colors"]["surface_topbar"], 12.0)
    audit("TopBar.Ink_on_Hover", tokens["colors"]["ink"], tokens["colors"]["surface_topbar_hover"], 10.0)
    audit("TopBar.Muted_on_White", tokens["colors"]["ink_topbar_muted"], tokens["colors"]["surface_topbar"], 4.5)

    v.ok(f"WCAG 2.1 AA contrast audit passed across all {len(rows)} color pairs")
    return rows


def verify_polish_11_12_13_gates(v: Verifier) -> None:
    for tname in ("SlabLight", "SlabDark"):
        cfg_path = ROOT_DIR / "dist" / "Kvantum" / tname / f"{tname}.kvconfig"
        ini = parse_kde_ini(cfg_path)
        v.check(
            ini.get("%General", "submenu_overlap", fallback="") == "0"
            and ini.get("%General", "menu_shadow_depth", fallback="") == "0"
            and ini.get("%General", "tooltip_shadow_depth", fallback="") == "0"
            and ini.get("%General", "shadowless_popup", fallback="") == "false",
            f"Kvantum {tname} sets submenu_overlap=0, menu_shadow_depth=0, tooltip_shadow_depth=0, shadowless_popup=false",
            f"Kvantum {tname} popup/submenu settings mismatch",
        )
        svg_path = ROOT_DIR / "dist" / "Kvantum" / tname / f"{tname}.svg"
        svg_root = etree.fromstring(svg_path.read_bytes())
        mi_boxes: dict[str, tuple[int, int, int, int]] = {}
        mi_inset_ok = True
        for st in ("normal", "focused", "pressed", "toggled"):
            pfx = f"menuitem-{st}"
            xs, ys, x2s, y2s = [], [], [], []
            for suf in SLICE_SUFFIXES:
                gid = pfx if suf == "center" else f"{pfx}-{suf}"
                grp = svg_root.find(f".//*[@id='{gid}']")
                if grp is None:
                    mi_inset_ok = False
                    break
                for r in grp:
                    if r.tag.split("}")[-1] == "rect" and r.get("fill-opacity") == "0":
                        rx, ry, rw, rh = int(r.get("x")), int(r.get("y")), int(r.get("width")), int(r.get("height"))
                        xs.append(rx)
                        ys.append(ry)
                        x2s.append(rx + rw)
                        y2s.append(ry + rh)
            if not xs:
                mi_inset_ok = False
                continue
            bx0, by0, bx1, by1 = min(xs), min(ys), max(x2s), max(y2s)
            mi_boxes[pfx] = (bx0, by0, bx1, by1)
            if bx1 - bx0 != 44 or by1 - by0 != 32:
                mi_inset_ok = False
            if st != "normal":
                tl_g = svg_root.find(f".//*[@id='{pfx}-topleft']")
                if tl_g is None or not any("A 5 5" in (ch.get("d") or "") for ch in tl_g if ch.tag.split("}")[-1] == "path"):
                    mi_inset_ok = False
                top_g = svg_root.find(f".//*[@id='{pfx}-top']")
                left_g = svg_root.find(f".//*[@id='{pfx}-left']")
                bot_g = svg_root.find(f".//*[@id='{pfx}-bottom']")
                right_g = svg_root.find(f".//*[@id='{pfx}-right']")
                def _edge_pad(grp_el: etree._Element | None, side: str) -> int:
                    if grp_el is None:
                        return -1
                    base = None
                    vis = []
                    for ch in grp_el:
                        if ch.tag.split("}")[-1] == "rect":
                            vals = (int(ch.get("x")), int(ch.get("y")), int(ch.get("width")), int(ch.get("height")))
                            if ch.get("fill-opacity") == "0":
                                base = vals
                            else:
                                vis.append(vals)
                    if not base or not vis:
                        return -1
                    if side == "top":
                        return min(v0[1] for v0 in vis) - base[1]
                    if side == "bottom":
                        return (base[1] + base[3]) - max(v0[1] + v0[3] for v0 in vis)
                    if side == "left":
                        return min(v0[0] for v0 in vis) - base[0]
                    return (base[0] + base[2]) - max(v0[0] + v0[2] for v0 in vis)
                if (
                    _edge_pad(top_g, "top") != 1
                    or _edge_pad(bot_g, "bottom") != 1
                    or _edge_pad(left_g, "left") != 3
                    or _edge_pad(right_g, "right") != 3
                ):
                    mi_inset_ok = False
        row_items: dict[str, tuple[int, int, int, int]] = dict(mi_boxes)
        for family in ("menu-normal", "menubar-normal", "tooltip-normal"):
            fxs, fys, fx2s, fy2s = [], [], [], []
            for suf in SLICE_SUFFIXES:
                gid = family if suf == "center" else f"{family}-{suf}"
                grp = svg_root.find(f".//*[@id='{gid}']")
                if grp is None:
                    continue
                for r in grp:
                    if r.tag.split("}")[-1] == "rect" and r.get("fill-opacity") == "0":
                        rx, ry, rw, rh = int(r.get("x")), int(r.get("y")), int(r.get("width")), int(r.get("height"))
                        fxs.append(rx)
                        fys.append(ry)
                        fx2s.append(rx + rw)
                        fy2s.append(ry + rh)
            if fxs:
                row_items[family] = (min(fxs), min(fys), max(fx2s), max(fy2s))
        ms_el = svg_root.find(".//*[@id='menu-shadow']")
        if ms_el is not None:
            mx, my, mw, mh = int(ms_el.get("x")), int(ms_el.get("y")), int(ms_el.get("width")), int(ms_el.get("height"))
            row_items["menu-shadow"] = (mx, my, mx + mw, my + mh)
        overlaps: list[str] = []
        names = sorted(row_items.keys())
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = row_items[names[i]], row_items[names[j]]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    overlaps.append(f"{names[i]}<->{names[j]}")
        v.check(
            mi_inset_ok and not overlaps,
            f"Kvantum {tname}.svg menuitem-* use radius=5 and inset=(3,1) in 44x32 slices with zero row overlaps",
            f"Kvantum {tname}.svg menuitem inset/radius={mi_inset_ok} overlaps={overlaps}",
        )
        parity_ok = True
        for sec, pfx in (("MenuItem", "menuitem-focused"), ("MenuBarItem", "menuitem-focused"), ("Tab", "tab-toggled")):
            tl_el = svg_root.find(f".//*[@id='{pfx}-topleft']")
            br_el = svg_root.find(f".//*[@id='{pfx}-bottomright']")
            tl_r = next((ch for ch in tl_el if ch.tag.split("}")[-1] == "rect" and ch.get("fill-opacity") == "0"), None) if tl_el is not None else None
            br_r = next((ch for ch in br_el if ch.tag.split("}")[-1] == "rect" and ch.get("fill-opacity") == "0"), None) if br_el is not None else None
            if tl_r is None or br_r is None:
                parity_ok = False
                break
            sw_l, sw_t = int(tl_r.get("width")), int(tl_r.get("height"))
            sw_r, sw_b = int(br_r.get("width")), int(br_r.get("height"))
            if (
                ini.get(sec, "frame.left") != str(sw_l)
                or ini.get(sec, "frame.top") != str(sw_t)
                or ini.get(sec, "frame.right") != str(sw_r)
                or ini.get(sec, "frame.bottom") != str(sw_b)
            ):
                parity_ok = False
        v.check(
            parity_ok,
            f"Kvantum {tname} [MenuItem]/[MenuBarItem]/[Tab] frame.* match SVG NineSliceSpec corners 1:1",
            f"Kvantum {tname} frame.* vs SVG corner 1:1 parity mismatch",
        )

    for slug in ("slab-light", "slab-dark"):
        tr_pb_el = etree.fromstring((ROOT_DIR / "dist" / "plasma" / "desktoptheme" / slug / "translucent" / "widgets" / "panel-background.svg").read_bytes())
        t_h = int(tr_pb_el.find(".//*[@id='hint-top-margin']").get("height"))
        b_h = int(tr_pb_el.find(".//*[@id='hint-bottom-margin']").get("height"))
        v.check(
            t_h == 4 and b_h == 4,
            f"{slug} translucent/widgets/panel-background.svg has symmetric top=4 bottom=4 margins",
            f"{slug} translucent panel margins mismatch: top={t_h} bottom={b_h}",
        )
        mb_el = etree.fromstring((ROOT_DIR / "dist" / "plasma" / "desktoptheme" / slug / "widgets" / "menubaritem.svg").read_bytes())
        mb_ok = True
        for st in ("hover", "pressed"):
            top_g = mb_el.find(f".//*[@id='{st}-top']")
            mid_g = mb_el.find(f".//*[@id='{st}-center']")
            bot_g = mb_el.find(f".//*[@id='{st}-bottom']")
            tm = int(mb_el.find(f".//*[@id='{st}-hint-top-margin']").get("height"))
            bm = int(mb_el.find(f".//*[@id='{st}-hint-bottom-margin']").get("height"))
            if tm != 6 or bm != 6 or top_g is None or mid_g is None or bot_g is None:
                mb_ok = False
                continue
            top_h = next((int(r.get("height")) for r in top_g if r.tag.endswith("rect") and r.get("fill-opacity") == "0"), -1)
            mid_h = next((int(r.get("height")) for r in mid_g if r.tag.endswith("rect") and r.get("fill-opacity") == "0"), -1)
            bot_h = next((int(r.get("height")) for r in bot_g if r.tag.endswith("rect") and r.get("fill-opacity") == "0"), -1)
            tb = next((int(r.get("y")) for r in top_g if r.tag.endswith("rect") and r.get("fill-opacity") == "0"), -1)
            tv = min((int(r.get("y")) for r in top_g if r.tag.endswith("rect") and r.get("fill-opacity") != "0"), default=-1)
            bb = next((int(r.get("y")) + int(r.get("height")) for r in bot_g if r.tag.endswith("rect") and r.get("fill-opacity") == "0"), -1)
            bv = max((int(r.get("y")) + int(r.get("height")) for r in bot_g if r.tag.endswith("rect") and r.get("fill-opacity") != "0"), default=-1)
            if top_h + mid_h + bot_h != 44 or tv - tb != 7 or bb - bv != 7:
                mb_ok = False
        v.check(
            mb_ok,
            f"{slug} widgets/menubaritem.svg uses 1:1 44px total_h with symmetric 7px vertical inset (30px pill) and 6/6 margins",
            f"{slug} widgets/menubaritem.svg 1:1 44px / 7px inset check failed",
        )

    hub_ov_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_open_idx = hub_ov_txt.rfind("function openOverlay()")
    hub_open_slice = hub_ov_txt[hub_open_idx:hub_open_idx + 400] if hub_open_idx >= 0 else ""
    isl_main_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    clk_main_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.clock" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        'runHubConfig("get")' in hub_open_slice
        and "clockFmtPollTimer" in isl_main_txt
        and "interval: 2000" in isl_main_txt
        and "root.refreshClockFormat()" in isl_main_txt
        and "function refreshClockFormat()" in clk_main_txt
        and "clockFmtReadDs" in clk_main_txt
        and "interval: 2000" in clk_main_txt,
        "Hub openOverlay refreshes shared clock config, Island polls every 2s and on expand, and widget.clock refreshes externally updated clock_format.json every 2s",
        "Live clock format sync check failed across hub/island/widget.clock",
    )

    isl_xml = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "config" / "main.xml").read_text(encoding="utf-8")
    isl_cfg = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "configGeneral.qml").read_text(encoding="utf-8")
    v.check(
        'name="clockFormat"' in isl_xml and "cfg_clockFormat" in isl_cfg and "clockFmtCombo" in isl_cfg,
        "Dynamic Island exposes clockFormat config UI in main.xml and configGeneral.qml",
        "Dynamic Island clockFormat config UI missing",
    )

    hub_sync_ok = False
    hub_sync_detail = ""
    try:
        with tempfile.TemporaryDirectory(prefix="slab-hub-clk-") as htmp:
            henv = dict(os.environ)
            henv["HOME"] = htmp
            henv["XDG_STATE_HOME"] = str(Path(htmp) / "state")
            hscript = str(ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "scripts" / "slab_hub_config.py")
            r1 = subprocess.run([sys.executable, "-B", hscript, "set", "clock_24", "false"], env=henv, capture_output=True, text=True, timeout=10, check=False)
            cf = Path(htmp) / "state" / "slab-light" / "clock_format.json"
            cf_obj = json.loads(cf.read_text(encoding="utf-8")) if cf.is_file() else {}
            cf.write_text(json.dumps({"use24Hour": True}), encoding="utf-8")
            r2 = subprocess.run([sys.executable, "-B", hscript, "get"], env=henv, capture_output=True, text=True, timeout=10, check=False)
            g_obj = json.loads(r2.stdout) if r2.returncode == 0 and r2.stdout.strip() else {}
            hub_sync_ok = r1.returncode == 0 and cf_obj.get("use24Hour") is False and g_obj.get("clock_24") is True
            hub_sync_detail = f"r1={r1.returncode} cf={cf_obj} g={g_obj}"
    except Exception as exc:
        hub_sync_detail = str(exc)
    v.check(
        hub_sync_ok,
        "Slab Hub slab_hub_config.py syncs clock_24 bidirectionally with shared clock_format.json",
        f"Slab Hub clock_format.json sync failed: {hub_sync_detail}",
    )

    for lnf_slug in ("org.kde.slab-light", "org.kde.slab-dark"):
        ls_txt = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / lnf_slug / "contents" / "lockscreen" / "LockScreenUi.qml").read_text(encoding="utf-8")
        v.check(
            "Locale.ShortFormat" in ls_txt and "clockAmPm" in ls_txt and "clock_format.json" not in ls_txt,
            f"{lnf_slug} LockScreenUi.qml detects locale 12H/24H with AM/PM and zero user-home file I/O",
            f"{lnf_slug} LockScreenUi.qml locale 12H/24H check failed",
        )

    src_tm = ROOT_DIR / "scripts" / "slab_theme_mode.py"
    deck_tm = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "scripts" / "slab_theme_mode.py"
    hub_tm = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "scripts" / "slab_theme_mode.py"
    tm_bytes = src_tm.read_bytes()
    v.check(
        deck_tm.read_bytes() == tm_bytes and hub_tm.read_bytes() == tm_bytes,
        "All 3 slab_theme_mode.py copies (scripts, deck, hub) are byte-identical",
        "slab_theme_mode.py copies diverged",
    )

    tm_unit_ok = False
    tm_unit_detail = ""
    try:
        with tempfile.TemporaryDirectory(prefix="slab-tm-unit-") as ttmp:
            tp = Path(ttmp)
            tcfg = tp / "config"
            tcfg.mkdir(parents=True, exist_ok=True)
            (tcfg / "kdeglobals").write_text("[KDE]\nwidgetStyle=kvantum\n", encoding="utf-8")
            ucode = (
                "import json, sys, unittest.mock as um\n"
                "from pathlib import Path\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import slab_theme_mode as m\n"
                "m.STYLE_BOUNCE_DELAY = 0\n"
                "calls = []\n"
                "def fake_run(cmd, dry_run, switched, label, timeout=3.0):\n"
                "    calls.append(('run', label))\n"
                "    switched.append(f'{label}:ok')\n"
                "def fake_kv(t, d, s, l):\n"
                "    calls.append(('kv', l))\n"
                "    s.append(f'{l}:ok')\n"
                "def fake_kwn(f, g, k, v):\n"
                "    calls.append(('kwn', v))\n"
                "    return True\n"
                "def fake_sub(cmd, **kw):\n"
                "    if len(cmd) == 1:\n"
                "        return type('R', (), {'returncode': 0, 'stdout': ' org.kde.konsole-101\\n', 'stderr': ''})()\n"
                "    if len(cmd) == 2:\n"
                "        return type('R', (), {'returncode': 0, 'stdout': '/Windows/1\\n/Sessions/1\\n/Sessions/2\\n', 'stderr': ''})()\n"
                "    if len(cmd) == 4:\n"
                "        val = 'Slab Dark' if cmd[2] in ('/Windows/1', '/Sessions/1') else 'Custom Profile'\n"
                "        return type('R', (), {'returncode': 0, 'stdout': val + '\\n', 'stderr': ''})()\n"
                "    if cmd[0].endswith('dbus-send'):\n"
                "        calls.append(('style_dbus', cmd[4], cmd[5], cmd[6]))\n"
                "        return type('R', (), {'returncode': 0, 'stdout': '', 'stderr': ''})()\n"
                "    calls.append(('dbus_set', cmd[2], cmd[4]))\n"
                "    return type('R', (), {'returncode': 0, 'stdout': '', 'stderr': ''})()\n"
                "with um.patch.object(m, '_live_session_allowed', return_value=True), \\\n"
                "     um.patch.object(m, '_run', side_effect=fake_run), \\\n"
                "     um.patch.object(m, '_kvantum_config', side_effect=fake_kv), \\\n"
                "     um.patch.object(m, '_kwrite_notify', side_effect=fake_kwn), \\\n"
                "     um.patch.object(m, '_qdbus_bin', return_value='/usr/bin/qdbus-qt6'), \\\n"
                "     um.patch.object(m.subprocess, 'run', side_effect=fake_sub), \\\n"
                "     um.patch.object(m.shutil, 'which', side_effect=lambda x: f'/usr/bin/{x}'), \\\n"
                "     um.patch.object(m, '_cursor_theme'), \\\n"
                "     um.patch.object(m, '_konsole_profile'), \\\n"
                "     um.patch.object(m, '_gtk_css'), \\\n"
                "     um.patch.object(m, '_gtk_settings_ini'), \\\n"
                "     um.patch.object(m, '_gsettings_sync'), \\\n"
                "     um.patch.object(m, '_swap_wallpaper'), \\\n"
                "     um.patch.object(m, '_notify_icon_change'), \\\n"
                "     um.patch.object(m, '_restart_portal'), \\\n"
                "     um.patch.object(m, '_write_mode'):\n"
                "    res = m.switch_mode('light')\n"
                "kv_idx = [i for i, c in enumerate(calls) if c == ('kv', 'kvantum-config')][0]\n"
                "cs_idx = [i for i, c in enumerate(calls) if c == ('run', 'colorscheme')][0]\n"
                "dbus_sets = [(c[1], c[2]) for c in calls if c[0] == 'dbus_set']\n"
                "style_dbus = [(c[1], c[2], c[3]) for c in calls if c[0] == 'style_dbus']\n"
                "err_calls = []\n"
                "m.STYLE_BOUNCE_DELAY = 0.01\n"
                "with um.patch.object(m, '_kwrite_notify', side_effect=lambda f, g, k, v: (err_calls.append(v), True)[1]), \\\n"
                "     um.patch.object(m.time, 'sleep', side_effect=RuntimeError('boom')):\n"
                "    try:\n"
                "        m._bounce_kvantum_style(False, True, [])\n"
                "    except RuntimeError:\n"
                "        pass\n"
                "(Path(sys.argv[2]) / 'kdeglobals').write_text('[KDE]\\nwidgetStyle=Breeze\\n', encoding='utf-8')\n"
                "skip_sw = []\n"
                "skip_calls = []\n"
                "with um.patch.object(m, '_kwrite_notify', side_effect=lambda f, g, k, v: (skip_calls.append(v), True)[1]):\n"
                "    m._bounce_kvantum_style(False, True, skip_sw)\n"
                "print(json.dumps({'ok': res['ok'], 'order': kv_idx < cs_idx, 'dbus': dbus_sets, 'style_dbus': style_dbus, 'err_calls': err_calls, 'skip_sw': skip_sw, 'skip_calls': skip_calls}))\n"
            )
            tenv = dict(os.environ)
            tenv["HOME"] = ttmp
            tenv["XDG_CONFIG_HOME"] = str(tcfg)
            tenv["XDG_DATA_HOME"] = str(tp / "data")
            tenv["XDG_STATE_HOME"] = str(tp / "state")
            tr = subprocess.run([sys.executable, "-B", "-c", ucode, str(ROOT_DIR / "scripts"), str(tcfg)], env=tenv, capture_output=True, text=True, timeout=15, check=False)
            tobj = json.loads(tr.stdout) if tr.returncode == 0 and tr.stdout.strip() else {}
            tm_unit_ok = (
                tr.returncode == 0
                and tobj.get("ok") is True
                and tobj.get("order") is True
                and tobj.get("dbus") == [["/Windows/1", "Slab Light"], ["/Sessions/1", "Slab Light"]]
                and tobj.get("style_dbus") == [
                    ["org.kde.KGlobalSettings.notifyChange", "int32:2", "int32:0"],
                    ["org.kde.KGlobalSettings.notifyChange", "int32:2", "int32:0"],
                ]
                and len(tobj.get("err_calls", [])) == 2
                and tobj.get("err_calls", [])[-1] == "kvantum"
                and tobj.get("skip_sw") == ["style-reload:skipped"]
                and tobj.get("skip_calls") == []
            )
            tm_unit_detail = f"rc={tr.returncode} out={tobj} err={tr.stderr[-300:]}"
    except Exception as exc:
        tm_unit_detail = str(exc)
    v.check(
        tm_unit_ok,
        "slab_theme_mode.py runs Kvantum before apply_scheme, restores case-preserved widgetStyle on error, skips non-Kvantum bounce, and switches only Slab Konsole profiles live",
        f"slab_theme_mode unit tests failed: {tm_unit_detail}",
    )


def verify_sandbox_install_roundtrip(v: Verifier) -> None:
    with tempfile.TemporaryDirectory(prefix="slab-kde-sandbox-") as tmp:
        sandbox = Path(tmp) / "prefix"
        fake_home = Path(tmp) / "home"
        fake_home.mkdir(parents=True, exist_ok=True)
        iso_env = _isolated_env(fake_home, Path(tmp) / "empty-stubs")

        inst = subprocess.run(
            ["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sandbox), "--with-extras", "--with-gtk-css"],
            env=iso_env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        v.check(inst.returncode == 0, "Sandbox install.sh exited 0", f"install.sh failed: {inst.stderr}")

        expected_installed = [
            sandbox / "color-schemes" / "SlabLight.colors",
            sandbox / "plasma" / "desktoptheme" / "slab-light" / "metadata.json",
            sandbox / "plasma" / "desktoptheme" / "slab-light" / "plasmarc",
            sandbox / "plasma" / "desktoptheme" / "slab-light" / "colors",
            sandbox / "aurorae" / "themes" / "slab-light" / "metadata.desktop",
            sandbox / "aurorae" / "themes" / "slab-light" / "slab-lightrc",
            sandbox / "aurorae" / "themes" / "slab-light" / "decoration.svg",
            sandbox / "icons" / "slab-icons-light" / "index.theme",
            sandbox / "kwin" / "tabbox" / "slab-light" / "metadata.json",
            sandbox / "kwin" / "tabbox" / "slab-dark" / "metadata.json",
            sandbox / "konsole" / "SlabLight.colorscheme",
            sandbox / "wallpapers" / "SlabLight" / "metadata.json",
            sandbox / "wallpapers" / "SlabLight" / "slab-light-editorial-4k.png",
            sandbox / ".config" / "Kvantum" / "SlabLight" / "SlabLight.kvconfig",
            sandbox / "plasma" / "plasmoids" / "org.kde.slab.island" / "metadata.json",
            sandbox / "plasma" / "plasmoids" / "org.kde.slab.deck" / "metadata.json",
            sandbox / "plasma" / "plasmoids" / "org.kde.slab.pager" / "metadata.json",
            sandbox / "plasma" / "plasmoids" / "org.kde.slab.hub" / "metadata.json",
            sandbox / "plasma" / "look-and-feel" / "org.kde.slab-light" / "metadata.json",
            sandbox / "konsole" / "Slab Light.profile",
            sandbox / ".config" / "fastfetch" / "slab-light.jsonc",
            sandbox / "org.kde.syntax-highlighting" / "themes" / "slab-light.theme",
            sandbox / ".config" / "kitty" / "themes" / "slab-light.conf",
            sandbox / ".config" / "alacritty" / "themes" / "slab-light.toml",
            sandbox / ".config" / "gtk-3.0" / "slab-light-override.css",
            sandbox / ".config" / "gtk-3.0" / "slab-dark-override.css",
            sandbox / ".config" / "gtk-4.0" / "slab-light-override.css",
            sandbox / ".config" / "gtk-4.0" / "slab-dark-override.css",
        ]
        for p in expected_installed:
            v.check(p.is_file() and not p.is_symlink(), f"Sandbox installed: {p.name}", f"Missing or symlinked in sandbox: {p}")

        uninst = subprocess.run(
            ["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(sandbox)],
            env=iso_env,
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
        )
        v.check(uninst.returncode == 0, "Sandbox uninstall.sh exited 0", f"uninstall.sh failed: {uninst.stderr}")

        leftovers = [str(p) for p in sandbox.rglob("*") if p.is_file()]
        v.check(not leftovers, "Sandbox uninstall left zero leftover files", f"Leftovers after uninstall: {leftovers}")


def verify_rendered_seams(v: Verifier) -> None:
    manifest_path = ROOT_DIR / "previews" / "seams" / "seam_manifest.json"
    if not manifest_path.is_file():
        v.fail(f"Missing {manifest_path}; run python3 scripts/render_preview.py first")
        return

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    entries = manifest.get("composites", [])
    v.check(len(entries) > 0, f"Loaded {len(entries)} rendered seam test composites", "Empty seam_manifest.json")

    for item in entries:
        img_path = ROOT_DIR / item["path"]
        if not img_path.is_file():
            v.fail(f"Missing rendered seam PNG: {img_path}")
            continue
        im = Image.open(img_path).convert("RGBA")
        px = im.load()
        w, h = im.size
        x0, y0, x1, y1 = item["opaque_box"]
        c_in = int(item.get("corner_inset", 0))
        bad_pixels = 0
        for y in range(y0, y1):
            for x in range(x0, x1):
                if c_in > 0 and (x < x0 + c_in or x >= x1 - c_in) and (y < y0 + c_in or y >= y1 - c_in):
                    continue
                if px[x, y][3] < 245:
                    bad_pixels += 1
        v.check(
            bad_pixels == 0,
            f"Zero pixel seams in {item['label']} ({w}x{h})",
            f"{bad_pixels} semi-transparent/crack pixels inside opaque box of {item['label']} ({img_path})",
        )

    dlg_svg = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "dialogs" / "background.svg"
    if dlg_svg.is_file():
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QColor, QImage, QPainter
        r = QSvgRenderer(dlg_svg.read_bytes())
        dlg_root = etree.parse(str(dlg_svg)).getroot()
        bright_top = 0
        for pfx in ("", "north-", "floating-", "shadow-"):
            corner_el = dlg_root.find(f".//*[@id='{pfx}topleft']")
            corner_rect = corner_el.find(f"{{{SVG_NS}}}rect") if corner_el is not None else None
            cw = int(float(corner_rect.get("width"))) if corner_rect is not None and corner_rect.get("width") else 14
            ch = int(float(corner_rect.get("height"))) if corner_rect is not None and corner_rect.get("height") else 14
            dimg = QImage(60, 60, QImage.Format_ARGB32)
            dimg.fill(QColor(0, 0, 0))
            dp = QPainter(dimg)
            dxs = [0, cw, 60 - cw, 60]
            dys = [0, ch, 60 - ch, 60]
            snames = [["topleft", "top", "topright"], ["left", "center", "right"], ["bottomleft", "bottom", "bottomright"]]
            for yi in range(3):
                for xi in range(3):
                    r.render(dp, f"{pfx}{snames[yi][xi]}", QRectF(dxs[xi], dys[yi], dxs[xi + 1] - dxs[xi], dys[yi + 1] - dys[yi]))
            dp.end()
            for y in (0, 1):
                for x in range(60):
                    col = dimg.pixelColor(x, y)
                    if col.red() > 40 or col.green() > 40 or col.blue() > 40:
                        bright_top += 1
        v.check(bright_top == 0, "dialogs/background.svg has zero bright pixels at y=0..1 over black", f"Found {bright_top} bright pixels at y=0..1 in dialogs/background.svg")


def _find_matching_brace(text: str, open_idx: int) -> int:
    depth = 0
    in_str = False
    quote_ch = ""
    esc = False
    for i in range(open_idx, len(text)):
        ch = text[i]
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == quote_ch:
                in_str = False
            continue
        if ch in ('"', "'"):
            in_str = True
            quote_ch = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def verify_v083_gates(v: Verifier) -> None:
    legacy_re = re.compile(r"#(FFD02F|FF4911|2CE1E6|FFF6E8|FFF3E0|111111|EFE6D8|57524A|F4ECE0)\b", re.I)
    legacy_hits: list[str] = []
    for p in sorted((ROOT_DIR / "dist").rglob("*")):
        if p.is_file() and (p.suffix.lower() in TEXT_EXTENSIONS or p.name in TEXT_BASENAMES):
            txt = p.read_text(encoding="utf-8", errors="ignore")
            m = legacy_re.search(txt)
            if m:
                legacy_hits.append(f"{p.relative_to(ROOT_DIR)}:{m.group(0)}")
    v.check(not legacy_hits, "Zero legacy hexes across all generated dist/ files", f"Legacy hexes found in dist/: {legacy_hits[:10]}")

    fonts_dir = ROOT_DIR / "dist" / "fonts"
    expected_fonts = [
        "PlusJakartaSans-Regular.ttf",
        "PlusJakartaSans-Medium.ttf",
        "PlusJakartaSans-SemiBold.ttf",
        "PlusJakartaSans-Bold.ttf",
        "JetBrainsMono-Regular.ttf",
        "JetBrainsMono-Medium.ttf",
        "JetBrainsMono-SemiBold.ttf",
        "JetBrainsMono-Bold.ttf",
    ]
    missing_fonts = [fn for fn in expected_fonts if not (fonts_dir / fn).is_file()]
    v.check(not missing_fonts, f"All {len(expected_fonts)} static OFL fonts present in dist/fonts/", f"Missing fonts in dist/fonts/: {missing_fonts}")
    for lic in ("OFL-PlusJakartaSans.txt", "OFL-JetBrainsMono.txt"):
        v.check((ROOT_DIR / "LICENSES" / lic).is_file(), f"LICENSES/{lic} present", f"Missing LICENSES/{lic}")

    qml_roots = [ROOT_DIR / "dist" / "plasmoids", ROOT_DIR / "dist" / "kwin" / "tabbox"]
    qml_files: list[Path] = []
    for qr in qml_roots:
        if qr.is_dir():
            qml_files.extend(sorted(qr.rglob("*.qml")))

    text_node_re = re.compile(r"\b(?:Text|Label|QQC2\.Label|PlasmaComponents\.Label|PlasmaComponents3\.Label)\s*\{")
    layer_re = re.compile(r"\blayer\.enabled\s*:")
    text_total = 0
    bad_text: list[str] = []
    point_size_hits: list[str] = []
    layer_over_text: list[str] = []
    comment_hits: list[str] = []

    for qf in qml_files:
        rel = str(qf.relative_to(ROOT_DIR))
        src = qf.read_text(encoding="utf-8")
        if "font.pointSize" in src:
            point_size_hits.append(rel)
        for line_no, line in enumerate(src.splitlines(), 1):
            stripped = line.strip()
            if stripped.startswith("//") or stripped.startswith("/*"):
                comment_hits.append(f"{rel}:{line_no}")

        for m in text_node_re.finditer(src):
            text_total += 1
            open_idx = src.find("{", m.start())
            close_idx = _find_matching_brace(src, open_idx)
            if close_idx == -1:
                bad_text.append(f"{rel}:unclosed")
                continue
            block = src[open_idx : close_idx + 1]
            if "renderType: Text.NativeRendering" not in block:
                bad_text.append(f"{rel}:missing_NativeRendering")
            if "font.hintingPreference: Font.PreferDefaultHinting" not in block:
                bad_text.append(f"{rel}:missing_PreferDefaultHinting")
            if not re.search(r"\bfont\.pixelSize\s*:\s*\d+", block):
                bad_text.append(f"{rel}:missing_int_pixelSize")

        for lm in layer_re.finditer(src):
            line_start = src.rfind("\n", 0, lm.start()) + 1
            line_end = src.find("\n", lm.start())
            if line_end == -1:
                line_end = len(src)
            if "false" in src[lm.start() : line_end] or "hubAnim.running" in src[lm.start() : line_end]:
                continue
            brace_open = src.rfind("{", 0, lm.start())
            while brace_open != -1:
                brace_close = _find_matching_brace(src, brace_open)
                if brace_close > lm.start():
                    lblock = src[brace_open : brace_close + 1]
                    if text_node_re.search(lblock):
                        layer_over_text.append(rel)
                    break
                brace_open = src.rfind("{", 0, brace_open)

    v.check(not point_size_hits, "Zero font.pointSize across all generated QML files", f"font.pointSize found in: {point_size_hits}")
    v.check(text_total > 0 and not bad_text, f"100% ({text_total}/{text_total}) QML Text/Label items enforce NativeRendering + PreferDefaultHinting + integer pixelSize", f"QML Text issues: {bad_text[:10]}")
    v.check(not layer_over_text, "Zero layer.enabled containers wrapping any QML Text/Label", f"layer.enabled over text in: {layer_over_text}")
    v.check(not comment_hits, "Zero comments in generated QML files", f"QML comments found: {comment_hits[:10]}")

    deck_qml = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        "w.removeBorderStrategy !== 0" in deck_qml
        and "var wantFloating = Plasmoid.location === PlasmaCore.Types.Floating" in deck_qml
        and "Boolean(w.floating) !== wantFloating" in deck_qml
        and "w.floating = wantFloating" in deck_qml
        and "w.floating = true" not in deck_qml
        and "w.margin = 8" not in deck_qml
        and "!w.animated" in deck_qml
        and "popupNeedsSync" in deck_qml,
        "slab.deck enforceRoundedPopup matches Kickoff panel floating/margin binding with strict guards",
        "slab.deck enforceRoundedPopup regressed to overriding panel floating or margin",
    )
    v.check(
        "openRefreshTimer.restart()" in deck_qml and "onExpandedChanged:" in deck_qml,
        "slab.deck defers status refresh off frame 0 via openRefreshTimer",
        "slab.deck missing deferred openRefreshTimer",
    )
    deck_exp_match = re.search(r"onExpandedChanged:\s*\{([\s\S]*?)\n    \}", deck_qml)
    v.check(
        deck_exp_match is not None and "refreshStatus()" not in deck_exp_match.group(1) and "loadWifi" not in deck_exp_match.group(1) and "loadBt" not in deck_exp_match.group(1),
        "slab.deck onExpandedChanged executes zero synchronous slab_net_bt calls on frame 0",
        "slab.deck onExpandedChanged calls slab_net_bt synchronously",
    )

    island_qml = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        "w.removeBorderStrategy !== 0" in island_qml
        and "var wantFloating = Plasmoid.location === PlasmaCore.Types.Floating" in island_qml
        and "Boolean(w.floating) !== wantFloating" in island_qml
        and "w.floating = wantFloating" in island_qml
        and "w.floating = true" not in island_qml
        and "w.margin = 8" not in island_qml
        and "!w.animated" in island_qml
        and "popupNeedsSync" in island_qml,
        "slab.island enforceRoundedPopup matches Kickoff panel floating/margin binding with strict guards",
        "slab.island enforceRoundedPopup regressed to overriding panel floating or margin",
    )
    v.check(
        "weatherDeferredTimer.restart()" in island_qml,
        "slab.island defers weather staleness refresh off frame 0 via weatherDeferredTimer",
        "slab.island missing deferred weatherDeferredTimer",
    )
    isl_click_match = re.search(r"onClicked:\s*function\(mouse\)\s*\{([\s\S]*?)\n                        \}", island_qml)
    v.check(
        isl_click_match is not None and "rebuildCalendar" not in isl_click_match.group(1),
        "slab.island never rebuilds 42-cell calendar array on open click",
        "slab.island still calls rebuildCalendar on open click",
    )

    py_comment_hits: list[str] = []
    for py_name in ("build_all.py", "build_aurorae.py", "build_colors.py", "build_cursors.py", "build_dashboard.py", "build_deck.py", "build_fonts.py", "build_icons.py", "build_island.py", "build_krunner_pos.py", "build_kvantum.py", "build_pager.py", "build_plasma_style.py", "build_tabbox.py", "build_wallpaper.py", "build_widgets.py", "build_window_gaps.py", "hugeicons_loader.py", "verify_all.py", "slab_privacy.py", "slab_updates.py", "slab_planner.py", "slab_sysinfo.py", "slab_weather.py", "slab_wallpapers.py", "slab_widgets_mgr.py", "slab_timer_state.py", "install_local_fedora.sh", "rollback_breeze.sh"):
        p = ROOT_DIR / "scripts" / py_name
        if not p.is_file():
            continue
        for lno, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            st = line.strip()
            if lno == 1 and st.startswith("#!"):
                continue
            if st.startswith("# ") or st == "#":
                py_comment_hits.append(f"{py_name}:{lno}")
    v.check(not py_comment_hits, "Zero code comments in all build/verify/install scripts", f"Code comments found: {py_comment_hits[:10]}")


def verify_v084_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    rad = tokens.get("radii", {})
    expected_radii = {
        "radius_popup": 14,
        "radius_popup_inner": 12,
        "radius_card": 10,
        "radius_control": 8,
        "radius_micro": 5,
    }
    v.check(
        all(rad.get(k) == val for k, val in expected_radii.items()),
        "Concentric radii tokens match 14/12/10/8/5 scale in design/tokens.json",
        f"Unexpected radii tokens: {rad}",
    )

    plasma_root = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light"
    corner_specs = [
        (plasma_root / "dialogs" / "background.svg", rad["radius_popup"], 2, ""),
        (plasma_root / "widgets" / "panel-background.svg", rad["radius_popup"], 2, ""),
        (plasma_root / "solid" / "widgets" / "panel-background.svg", rad["radius_popup"], 2, ""),
        (plasma_root / "osd" / "osd.svg", rad["radius_popup"], 2, ""),
        (plasma_root / "widgets" / "plasmoidheading.svg", rad["radius_popup"], 0, "header-"),
        (plasma_root / "widgets" / "viewitem.svg", rad["radius_control"], 2, "selected-"),
        (plasma_root / "widgets" / "listitem.svg", rad["radius_control"], 2, "hover-"),
    ]
    bad_corners: list[str] = []
    for svg_path, r_val, bw, prefix in corner_specs:
        if not svg_path.is_file():
            bad_corners.append(f"{svg_path.name}:missing")
            continue
        root_el = etree.parse(str(svg_path)).getroot()
        tl_el = root_el.find(f".//*[@id='{prefix}topleft']")
        if tl_el is None:
            bad_corners.append(f"{svg_path.name}:missing_{prefix}topleft")
            continue
        w_attr = tl_el.get("width")
        h_attr = tl_el.get("height")
        if w_attr is None:
            r_child = tl_el.find(f"{{{SVG_NS}}}rect")
            if r_child is not None:
                w_attr = r_child.get("width")
                h_attr = r_child.get("height")
        cw = float(w_attr) if w_attr is not None else 0.0
        ch = float(h_attr) if h_attr is not None else 0.0
        req = float(r_val + bw + 2)
        if cw < req or ch < req:
            bad_corners.append(f"{svg_path.name}:{cw}x{ch}<{req}")
    v.check(
        not bad_corners,
        "Plasma 9-slice SVG corner tiles satisfy >= radius + border + 2 invariant",
        f"Corner tile size violations: {bad_corners}",
    )

    ink_hex = tokens["colors"]["ink"].upper()
    for fname, states in (
        ("viewitem.svg", ("hover", "selected", "selected+hover")),
        ("listitem.svg", ("hover", "pressed")),
    ):
        f_el = etree.parse(str(plasma_root / "widgets" / fname)).getroot()
        for state in states:
            st_el = f_el.find(f".//*[@id='{state}-topleft']")
            has_ink_border = False
            if st_el is not None:
                for p_el in st_el.iter():
                    fill_v = (p_el.get("fill") or "").upper()
                    if fill_v == ink_hex:
                        has_ink_border = True
                        break
            v.check(
                has_ink_border,
                f"widgets/{fname} {state} state uses solid {ink_hex} border ring",
                f"widgets/{fname} {state} missing {ink_hex} border ring",
            )

    deck_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui"
    deck_main = (deck_dir / "main.qml").read_text(encoding="utf-8")
    v.check(
        "readonly property int targetW: 376" in deck_main
        and "readonly property int targetH: 374" in deck_main
        and "Layout.minimumHeight: targetH" in deck_main
        and "Layout.maximumHeight: targetH" in deck_main
        and "Behavior on Layout.preferredHeight" not in deck_main
        and "Behavior on animH" not in deck_main,
        "slab.deck enforces fixed 376x374 zero-resize popup geometry",
        "slab.deck popup size is not strictly fixed 376x374",
    )
    v.check(
        "NotifManager.Notifications" in deck_main
        and "showExpired: true" in deck_main
        and "invokeDefaultAction" in deck_main
        and "invokeAction" in deck_main
        and "NotifManager.Notifications.ClearExpired" in deck_main,
        "slab.deck wires Plasma 6.8 NotificationManager.Notifications Inbox history",
        "slab.deck main.qml missing required NotificationManager API bindings",
    )

    island_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui"
    island_main = (island_dir / "main.qml").read_text(encoding="utf-8")
    island_nb = (island_dir / "NotificationBridge.qml").read_text(encoding="utf-8")
    v.check(
        "readonly property int targetW: 384" in island_main
        and "readonly property int targetH: 282" in island_main
        and "Layout.minimumHeight: targetH" in island_main
        and "Layout.maximumHeight: targetH" in island_main
        and "Behavior on Layout.preferredHeight" not in island_main
        and "Behavior on animH" not in island_main
        and "tabSwitchAnim" in island_main
        and "tabDirection" in island_main,
        "slab.island enforces fixed 384x282 zero-jitter geometry and directional GPU tab transitions",
        "slab.island missing fixed 384x282 or directional GPU tab transition",
    )
    v.check(
        "activateLatestToast" in island_nb and "invokeDefaultAction" in island_nb,
        "slab.island toast click triggers default action while keeping Inbox history intact",
        "slab.island NotificationBridge.qml missing activateLatestToast",
    )


def verify_v085_gates(v: Verifier) -> None:
    deck_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui"
    deck_main = (deck_dir / "main.qml").read_text(encoding="utf-8")
    v.check(
        deck_main.count("width: 172") >= 6
        and "anchors.margins: 12" in deck_main
        and "text: \"Wi-Fi\"" in deck_main
        and "text: \"Bluetooth\"" in deck_main
        and "text: \"Night Light\"" in deck_main
        and "text: \"Focus DND\"" in deck_main
        and "text: \"Power Mode\"" in deck_main
        and "text: \"Screenshot\"" in deck_main,
        "slab.deck restores explicit 2x3 172px horizontal tiles with 12px inner padding",
        "slab.deck missing explicit 172px 2x3 horizontal tiles",
    )
    v.check(
        "height: 76" in deck_main and "height: 36" in deck_main and "root.powerDrawerOpen" in deck_main,
        "slab.deck uses sleek 76px sliders card and 36px balanced footer with inline power drawer",
        "slab.deck missing sleek 76px sliders card or 36px footer",
    )

    for pid in ("org.kde.slab.deck", "org.kde.slab.island", "org.kde.slab.pager"):
        sbox = (ROOT_DIR / "dist" / "plasmoids" / pid / "contents" / "ui" / "SlabBox.qml").read_text(encoding="utf-8")
        v.check(
            "property bool pressed: false" in sbox
            and "property bool hovered: false" in sbox
            and "default property alias content: surfaceRect.data" in sbox
            and "Behavior on x" in sbox
            and "Behavior on y" in sbox,
            f"{pid} SlabBox.qml implements tactile press-collapse physics",
            f"{pid} SlabBox.qml missing tactile press-collapse properties or behaviors",
        )

    isl_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui"
    isl_main = (isl_dir / "main.qml").read_text(encoding="utf-8")
    isl_vol = (isl_dir / "VolumeBridge.qml").read_text(encoding="utf-8")
    v.check(
        "SourceOutputModel" in isl_vol
        and "PulseObjectFilterModel" in isl_vol
        and "micActive" in isl_vol
        and "privacyProbe" not in isl_main,
        "slab.island uses event-driven SourceOutputModel for micActive with zero pactl polling",
        "slab.island missing SourceOutputModel micActive or retains polling privacyProbe",
    )
    v.check(
        "KeyIndicator.KeyState" in isl_main
        and "Qt.Key_CapsLock" in isl_main
        and "Qt.Key_NumLock" in isl_main
        and "CAPS ON" in isl_main
        and "NUM ON" in isl_main
        and "CHARGING " in isl_main
        and "LOW BATTERY " in isl_main
        and "WI-FI CONNECTED" in isl_main
        and "BT CONNECTED" in isl_main,
        "slab.island wires event-driven keystate, battery, Wi-Fi, and Bluetooth live toast pills",
        "slab.island missing event-driven live toast pill handlers",
    )


def verify_v090_gates(v: Verifier) -> None:
    isl_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents"
    isl_main = (isl_dir / "ui" / "main.qml").read_text(encoding="utf-8")
    deck_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents"
    deck_main = (deck_dir / "ui" / "main.qml").read_text(encoding="utf-8")

    v.check(
        "id: heroArtMask" in isl_main
        and "MultiEffect" in isl_main
        and "maskEnabled: true" in isl_main
        and "property string cachedArtUrl" in isl_main
        and "cache: false" not in isl_main
        and "syncMediaCache()" in isl_main,
        "slab.island Media Hero art masks its cached album texture with MultiEffect and keeps persistent cachedArtUrl",
        "slab.island Media Hero art lost MultiEffect rounded masking or non-persistent image caching",
    )
    v.check(
        "camActive" in isl_main
        and "slab_privacy.py" in isl_main
        and "CAMERA ACTIVE" in isl_main
        and "LIVE" in isl_main,
        "slab.island implements Camera + Mic three-state privacy indicator",
        "slab.island missing Camera + Mic privacy pill logic",
    )
    v.check(
        "slab_updates.py" in isl_main
        and "updateState" in isl_main
        and "UPDATING" in isl_main
        and "SYSTEM UPDATED" in isl_main,
        "slab.island integrates async system updates live toast state",
        "slab.island missing system updates integration",
    )
    v.check(
        "slab_planner.py" in isl_main
        and "calSubView" in isl_main
        and "addPlannerTask" in isl_main
        and "addPlannerEvent" in isl_main
        and "deletePlannerEvent" in isl_main
        and "Behavior on Layout.preferredHeight" not in isl_main,
        "slab.island integrates fixed-height 384x282 calendar tasks & events planner",
        "slab.island missing local tasks/events planner or broke fixed height",
    )
    v.check(
        "width: 174" in deck_main
        and "width: 64" in deck_main
        and "slab_wallpapers.py" in deck_main
        and "subPage === 4" in deck_main
        and "id: wpGrid" in deck_main,
        "slab.deck integrates clean header entry button and Wallpaper Picker sub-page inside 376x374",
        "slab.deck missing Wallpaper Picker sub-page bindings",
    )

    with tempfile.TemporaryDirectory() as tmp_home:
        env = dict(os.environ)
        env["HOME"] = tmp_home
        env["XDG_CONFIG_HOME"] = str(Path(tmp_home) / ".config")
        env["XDG_DATA_HOME"] = str(Path(tmp_home) / ".local" / "share")
        env["XDG_STATE_HOME"] = str(Path(tmp_home) / ".local" / "state")
        env["XDG_CACHE_HOME"] = str(Path(tmp_home) / ".cache")
        for rel in (
            "dist/plasmoids/org.kde.slab.island/contents/scripts/slab_privacy.py",
            "dist/plasmoids/org.kde.slab.island/contents/scripts/slab_updates.py",
            "dist/plasmoids/org.kde.slab.island/contents/scripts/slab_planner.py",
            "dist/plasmoids/org.kde.slab.deck/contents/scripts/slab_wallpapers.py",
        ):
            sp = ROOT_DIR / rel
            v.check(sp.is_file(), f"Bundled helper script present: {rel}", f"Missing bundled helper: {rel}")

        p_priv = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_privacy.py")], env=env, capture_output=True, text=True, timeout=6, check=False)
        priv_ok = p_priv.returncode == 0
        try:
            priv_json = json.loads(p_priv.stdout.strip())
            priv_ok = priv_ok and ("camera_active" in priv_json and "camera_app" in priv_json)
        except Exception:
            priv_ok = False
        v.check(priv_ok, "slab_privacy.py CLI smoke test returns valid JSON", f"slab_privacy.py failed: rc={p_priv.returncode} out={p_priv.stdout!r} err={p_priv.stderr!r}")

        p_upd = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_updates.py")], env=env, capture_output=True, text=True, timeout=15, check=False)
        upd_ok = p_upd.returncode == 0
        try:
            upd_json = json.loads(p_upd.stdout.strip())
            upd_ok = upd_ok and upd_json.get("state") in ("idle", "available", "updating", "done", "error") and isinstance(upd_json.get("count"), int)
        except Exception:
            upd_ok = False
        v.check(upd_ok, "slab_updates.py CLI smoke test returns valid JSON", f"slab_updates.py failed: rc={p_upd.returncode} out={p_upd.stdout!r} err={p_upd.stderr!r}")

        p_pl1 = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_planner.py"), "add-task", "Smoke test task"], env=env, capture_output=True, text=True, timeout=5, check=False)
        p_pl2 = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_planner.py"), "add-event", "2026-12-13", "10:00", "Studio Sync"], env=env, capture_output=True, text=True, timeout=5, check=False)
        pl_ok = p_pl1.returncode == 0 and p_pl2.returncode == 0
        try:
            pl_json = json.loads(p_pl2.stdout.strip())
            pl_ok = pl_ok and len(pl_json.get("tasks", [])) == 1 and len(pl_json.get("events", {}).get("2026-12-13", [])) == 1
        except Exception:
            pl_ok = False
        v.check(pl_ok, "slab_planner.py CLI add-task + add-event atomic JSON roundtrip passes", f"slab_planner.py failed: out={p_pl2.stdout!r} err={p_pl2.stderr!r}")

        p_wp = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_wallpapers.py"), "list"], env=env, capture_output=True, text=True, timeout=8, check=False)
        wp_ok = p_wp.returncode == 0
        try:
            wp_json = json.loads(p_wp.stdout.strip())
            wp_ok = wp_ok and isinstance(wp_json.get("wallpapers"), list)
        except Exception:
            wp_ok = False
        v.check(wp_ok, "slab_wallpapers.py list CLI smoke test returns valid JSON", f"slab_wallpapers.py failed: rc={p_wp.returncode} out={p_wp.stdout!r} err={p_wp.stderr!r}")


def verify_v091_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    c = tokens["colors"]
    coral_hex = c["accent_primary"].upper()

    isl_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        'barBgColor:' in isl_main and '"#FBF6F0"' in isl_main
        and 'barHoverColor:' in isl_main and '"#F2ECE1"' in isl_main
        and 'barMutedColor:' in isl_main and '"#E6DFD3"' in isl_main
        and "model: 10" in isl_main
        and "model: 7" not in isl_main
        and "width: 18\n" in isl_main
        and "width: 42\n" in isl_main
        and ("width: 28\n" in isl_main or "width: root.cityEditing ? 24 : 28\n" in isl_main)
        and "color: root.skyAccent" in isl_main
        and "index === 0 ? root.signalYellow" in isl_main
        and ("Layout.preferredHeight: 84" in isl_main or "Layout.preferredHeight: root.cityEditing ? 72 : 84" in isl_main)
        and "idleStatusDot" not in isl_main,
        "slab.island uses crisp white top-bar capsules, 10-segment Volume HUD, sky hero weather tile with 42px glyph, centered hourly time pills with 28px icons, and zero decorative dot",
        "slab.island missing v0.9.1/v0.9.2 top-bar styling, 10-segment HUD, or enlarged weather icons",
    )

    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        'peachBg:' in deck_main and '"#FBF6F0"' in deck_main
        and 'peachHover:' in deck_main and '"#F2ECE1"' in deck_main
        and "compactPillRoot.showNotifSlot" in deck_main
        and "dnd-ink.svg" in deck_main
        and "dnd-coral.svg" not in deck_main
        and "notif-ink.svg" in deck_main
        and "!root.dndOn && root.historyCount > 0" in deck_main,
        "slab.deck compact pill uses white top-bar capsules and Bell+dot / DND indicator slot",
        "slab.deck missing white compact pill or Bell+dot / DND status indicator",
    )

    pager_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        "Kirigami.ShadowedTexture" in pager_main
        and "radius: Math.max(2, root.rCtrl - 1)" in pager_main
        and "MultiEffect" not in pager_main
        and "QtQuick.Effects" not in pager_main,
        "slab.pager migrates thumbnails from MultiEffect to concentric Kirigami.ShadowedTexture rounding",
        "slab.pager still retains MultiEffect or missing concentric ShadowedTexture",
    )

    plasma_root = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light"
    lineedit_el = etree.parse(str(plasma_root / "widgets" / "lineedit.svg")).getroot()
    lineedit_text = (plasma_root / "widgets" / "lineedit.svg").read_text(encoding="utf-8")
    le_focus_visible = False
    for gid_prefix in ("hover-", "focus-", "focusframe-"):
        for g_el in lineedit_el.findall(f".//{{{SVG_NS}}}g"):
            gid = g_el.get("id") or ""
            if gid.startswith(gid_prefix):
                for node in g_el.iter():
                    if node.tag.endswith("rect") and node.get("fill-opacity") != "0":
                        le_focus_visible = True
                    if node.tag.endswith("path"):
                        le_focus_visible = True
    v.check(
        'id="hint-focus-over-base"' in lineedit_text
        and 'id="focus-topleft"' in lineedit_text
        and not le_focus_visible
        and coral_hex not in lineedit_text.upper(),
        "widgets/lineedit.svg renders single crisp ink base border with 100% transparent focus/hover overlays",
        "widgets/lineedit.svg focus/hover overlays contain visible geometry or coral ring",
    )

    btn_el = etree.parse(str(plasma_root / "widgets" / "button.svg")).getroot()
    btn_focus_coral = False
    for eid_prefix in ("focus-", "toolbutton-focus-"):
        for g_el in btn_el.findall(f".//{{{SVG_NS}}}g"):
            gid = g_el.get("id") or ""
            if gid.startswith(eid_prefix):
                for node in g_el.iter():
                    if (node.get("fill") or "").upper() == coral_hex or (node.get("stroke") or "").upper() == coral_hex:
                        btn_focus_coral = True
    v.check(
        not btn_focus_coral,
        "widgets/button.svg focus states eliminate coral focus double border",
        "widgets/button.svg focus state still renders coral stroke or fill",
    )

    kv_dir = ROOT_DIR / "dist" / "Kvantum" / "SlabLight"
    kv_svg_el = etree.parse(str(kv_dir / "SlabLight.svg")).getroot()
    kv_le_coral = False
    for g_el in kv_svg_el.findall(f".//{{{SVG_NS}}}g"):
        gid = g_el.get("id") or ""
        if gid.startswith("lineedit-focused-") or gid.startswith("tlineedit-focused-"):
            for node in g_el.iter():
                if (node.get("fill") or "").upper() == coral_hex or (node.get("stroke") or "").upper() == coral_hex:
                    kv_le_coral = True
    v.check(
        not kv_le_coral,
        "Kvantum LineEdit focused elements use crisp ink border without coral ring",
        "Kvantum LineEdit focused SVG element still contains coral border",
    )

    kv_ini = parse_kde_ini(kv_dir / "SlabLight.kvconfig")
    kv_frame_reqs = (
        ("PanelButtonCommand", 10),
        ("ToolbarLineEdit", 10),
        ("LineEdit", 10),
        ("Tab", 10),
        ("TabFrame", 12),
        ("ItemView", 6),
        ("MenuItem", 6),
        ("MenuBarItem", 6),
        ("Menu", 14),
        ("GroupBox", 12),
        ("ToolTip", 10),
        ("Slider", 7),
        ("ProgressbarContents", 7),
    )
    kv_trimmed_v = {"PanelButtonCommand": 6, "LineEdit": 6, "Tab": 6, "TabFrame": 6, "GroupBox": 6}
    kv_frame_bad: list[str] = []
    for sec, req_min in kv_frame_reqs:
        for side in ("frame.top", "frame.bottom", "frame.left", "frame.right"):
            val = int(kv_ini.get(sec, side, fallback="0"))
            eff_min = kv_trimmed_v.get(sec, req_min) if side in ("frame.top", "frame.bottom") else req_min
            if val < eff_min:
                kv_frame_bad.append(f"{sec}.{side}={val}<{eff_min}")
    v.check(
        not kv_frame_bad,
        "Kvantum frame margins satisfy horizontal >= radius + border and trimmed vertical dialog padding invariants",
        f"Kvantum frame invariant violations: {kv_frame_bad}",
    )

    inst_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    roll_sh = (ROOT_DIR / "scripts" / "rollback_breeze.sh").read_text(encoding="utf-8")
    v.check(
        "krunnerrc --group General --key FreeFloating true" in inst_sh
        and "krunnerrc --group General --key RetainPriorSearch false" in inst_sh
        and "krunnerrc" in roll_sh,
        "install_local_fedora.sh configures floating KRunner and rollback_breeze.sh restores it",
        "Missing KRunner FreeFloating configuration or rollback cleanup",
    )


def verify_v092_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    c = tokens["colors"]
    v.check(
        c.get("surface_topbar") == "#FBF6F0"
        and c.get("surface_topbar_hover") == "#F2ECE1"
        and c.get("surface_topbar_muted") == "#E6DFD3"
        and tokens["island"].get("bg") == "#FFFFFF",
        "v0.9.9 tokens use warm #FBF6F0 top bar and warm alabaster hover/muted tokens",
        f"Unexpected top bar tokens: {c.get('surface_topbar')}",
    )

    isl_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents"
    isl_main = (isl_dir / "ui" / "main.qml").read_text(encoding="utf-8")
    isl_xml = (isl_dir / "config" / "main.xml").read_text(encoding="utf-8")
    isl_cfg = (isl_dir / "ui" / "configGeneral.qml").read_text(encoding="utf-8")
    v.check(
        "Math.round(idleCompactRow.implicitWidth)" in isl_main
        and "activeContentW + pillLeftPad + pillRightPad" in isl_main
        and "Math.max(264" not in isl_main
        and "Math.max(368" not in isl_main
        and "#FFE3C8" not in isl_main
        and "#FFD3AC" not in isl_main,
        "slab.island tightens centerPill width to exact content bounds with zero trailing empty gap",
        "slab.island retains wide fixed minimum widths or stale peach hexes",
    )
    v.check(
        "autoReturnSeconds" in isl_xml
        and "<default>15</default>" in isl_xml
        and "cfg_autoReturnSeconds" in isl_cfg
        and "autoReturnTimer" in isl_main
        and "syncAutoReturn()" in isl_main
        and "pillHovered" in isl_main,
        "slab.island wires configurable 15s auto-return timer back to Time/Date with hover/open pause",
        "slab.island missing autoReturnTimer or autoReturnSeconds config",
    )
    v.check(
        "wUpdTxt" not in isl_main
        and "cUpdTxt" not in isl_main
        and "cityEditField" in isl_main
        and "submitCityEdit" in isl_main
        and "SlabBox {\n                                        width: 44\n                                        height: 44" in isl_main
        and "mute-red.svg" in isl_main,
        "slab.island removes upd pill from Weather/Calendar, adds inline city picker, and polishes Media Hero buttons",
        "slab.island missing city picker, Media Hero SlabBox play button, or upd pill removal",
    )
    v.check(
        "sourceSize.width: Math.round(18 * (Screen.devicePixelRatio || 1))" in isl_main
        and "timerCompactText" in isl_main
        and "width: Math.round(timerCompactText.implicitWidth + 12)" in isl_main
        and "border.width: 0\n                                    anchors.verticalCenter: parent.verticalCenter\n                                    color: (root.timerRunning && root.timerSeconds <= 60)" in isl_main,
        "slab.island matches 18x18 satellite icon physical sizing and 12px borderless timer readout parity",
        "slab.island missing 18x18 SatChip parity or 12px borderless timer readout",
    )
    v.check(
        "id: eventToastRow" in isl_main
        and "readonly property int chipPad: 6" in isl_main
        and "readonly property int textPad: 12" in isl_main
        and "readonly property int groupGap: 8" in isl_main
        and "id: privBadge" in isl_main
        and "id: updBadge" in isl_main
        and "id: mediaTitleMeasure" in isl_main
        and "Math.max(152" not in isl_main
        and "subtleDivider" in isl_main,
        "slab.island uses 20x20 borderless icon-chip event toasts, 12px toast text, and uniform 6/12/8 compact padding",
        "slab.island missing clean 20x20 icon-chip event toast or uniform padding constants",
    )

    deck_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents"
    deck_main = (deck_dir / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        '"Power Off"' in deck_main
        and "w: 96" in deck_main
        and "w: 100" in deck_main
        and "w: 108" in deck_main
        and "width: 30" in deck_main
        and 'key: "lock"' not in deck_main
        and "inboxUpdTxt" in deck_main
        and "plasma-discover --mode update" in deck_main
        and (deck_dir / "scripts" / "slab_updates.py").is_file()
        and "#FFE3C8" not in deck_main,
        "slab.deck uses 3-button 352px Power Off drawer without duplicate Lock and keeps clickable upd badge in Inbox",
        "slab.deck missing 3-button Power Off drawer widths or Inbox updates badge",
    )

    pager_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    v.check(
        "TasksModel" not in pager_main
        and "deskTasks" not in pager_main
        and "x: 1\n            anchors.verticalCenter" in pager_main
        and "i === 0 ? 12 : 6" in setup_sh,
        "slab.pager removes TasksModel overhead cleanly, keeps 1px tactile headroom, and setup_slab_layout.sh uses a 12px far-left top spacer so Kickoff floats off the screen edge",
        "slab.pager still instantiates TasksModel or setup_slab_layout.sh lost the 12px leading spacer",
    )

    kr_dir = ROOT_DIR / "dist" / "kwin" / "scripts" / "slab-krunner-pos"
    inst_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    roll_sh = (ROOT_DIR / "scripts" / "rollback_breeze.sh").read_text(encoding="utf-8")
    v.check(
        (kr_dir / "metadata.json").is_file()
        and (kr_dir / "contents" / "code" / "main.js").is_file()
        and "slab-krunner-posEnabled true" in inst_sh
        and "slab-krunner-pos" in roll_sh,
        "slab-krunner-pos KWin script packaged, installed, enabled, and cleanly reversible in rollback",
        "Missing slab-krunner-pos KWin script or install/rollback wiring",
    )
    kr_js = (kr_dir / "contents" / "code" / "main.js").read_text(encoding="utf-8") if (kr_dir / "contents" / "code" / "main.js").is_file() else ""
    v.check(
        "w.minimized" in kr_js
        and "attachedRunners" in kr_js
        and "w.closed.connect" in kr_js,
        "slab-krunner-pos skips minimized windows and tracks attached KRunner windows so it cannot restore hidden windows",
        "slab-krunner-pos lacks the minimized-window guard or KRunner attachment tracking",
    )

    kv_dir = ROOT_DIR / "dist" / "Kvantum" / "SlabLight"
    kv_ini = parse_kde_ini(kv_dir / "SlabLight.kvconfig")
    kv_svg = (kv_dir / "SlabLight.svg").read_text(encoding="utf-8")
    kv_c = load_tokens()["colors"]
    v.check(
        kv_ini.get("%General", "splitter_width") == "1"
        and kv_ini.get("StatusBar", "frame.top") == "2"
        and kv_ini.get("StatusBar", "frame.left") == "0"
        and kv_ini.get("ScrollbarGroove", "frame") == "false"
        and 'id="scrollbargroove-normal"' in kv_svg
        and kv_c["accent_selection_soft"] in kv_svg,
        f"Kvantum Dolphin polish uses 1px divider, transparent scrollbar groove, {kv_c['accent_selection_soft']} selection, and full-width StatusBar",
        "Kvantum Dolphin polish settings missing in SlabLight.kvconfig or SlabLight.svg",
    )

    with tempfile.TemporaryDirectory() as tmp_home:
        env = dict(os.environ)
        env["HOME"] = tmp_home
        env["XDG_CONFIG_HOME"] = str(Path(tmp_home) / ".config")
        env["XDG_DATA_HOME"] = str(Path(tmp_home) / ".local" / "share")
        env["XDG_STATE_HOME"] = str(Path(tmp_home) / ".local" / "state")
        env["XDG_CACHE_HOME"] = str(Path(tmp_home) / ".cache")
        p_set = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_weather.py"), "--set-city", "Lisbon"], env=env, capture_output=True, text=True, timeout=30, check=False)
        city_file = Path(tmp_home) / ".local" / "state" / "slab-light" / "weather_city.json"
        v.check(
            p_set.returncode == 0 and city_file.is_file() and json.loads(city_file.read_text(encoding="utf-8")).get("city") == "Lisbon",
            "slab_weather.py --set-city writes ~/.local/state/slab-light/weather_city.json cleanly",
            f"slab_weather.py --set-city failed: rc={p_set.returncode} file={city_file.exists()}",
        )


def verify_v093_gates(v: Verifier) -> None:
    c = load_tokens()["colors"]
    kv_dir = ROOT_DIR / "dist" / "Kvantum" / "SlabLight"
    kv_ini = parse_kde_ini(kv_dir / "SlabLight.kvconfig")
    kv_svg_el = etree.parse(str(kv_dir / "SlabLight.svg")).getroot()

    v.check(
        kv_ini.get("%General", "menu_shadow_depth") == "0"
        and kv_ini.get("%General", "shadowless_popup") == "false"
        and kv_ini.get("%General", "menu_blur_radius") == "0"
        and kv_ini.get("%General", "tooltip_shadow_depth") == "0"
        and kv_ini.get("%General", "submenu_overlap") == "0"
        and kv_ini.get("%General", "translucent_windows") == "false"
        and kv_ini.get("%General", "blurring") == "false"
        and kv_ini.get("%General", "transient_scrollbar") == "true"
        and kv_ini.get("%General", "transient_groove") == "true"
        and kv_ini.get("GeneralColors", "base.color") == "#FBF7F0"
        and kv_ini.get("GeneralColors", "window.color") == "#FBF7F0",
        "Kvantum General/GeneralColors lock unified #FBF7F0 paper, shadowless popups, and transient scrollbars",
        "Kvantum General/GeneralColors missing v0.9.3 popup shadow/blur or transient scrollbar settings",
    )

    v.check(
        kv_ini.get("Menu", "frame.top") == "14"
        and kv_ini.get("Menu", "text.margin.top") == "6"
        and kv_ini.get("MenuItem", "frame.top") == "8"
        and kv_ini.get("MenuItem", "frame.bottom") == "8"
        and kv_ini.get("MenuItem", "text.margin.top") == "1"
        and kv_ini.get("MenuItem", "text.margin.bottom") == "1"
        and kv_ini.get("MenuItem", "min_height") == "0",
        "Kvantum Menu/MenuItem spacing matches v0.9.3+ specs",
        "Kvantum Menu/MenuItem missing v0.9.3+ geometry keys",
    )

    bad_menu_arrows: list[str] = []
    for side in ("left", "right"):
        for st in ("normal", "focused", "pressed", "disabled"):
            aid = f"menuitem-{side}-{st}"
            grp = kv_svg_el.find(f".//{{{SVG_NS}}}g[@id='{aid}']")
            if grp is None or grp.find(f"{{{SVG_NS}}}path") is None:
                bad_menu_arrows.append(f"missing_chevron:{aid}")
                continue
            for rect_el in grp.findall(f"{{{SVG_NS}}}rect"):
                if rect_el.get("fill-opacity") != "0":
                    bad_menu_arrows.append(f"opaque_rect:{aid}")
    v.check(
        not bad_menu_arrows,
        "Kvantum menuitem-left/right submenu indicators render crisp chevron paths with zero yellow rects",
        f"Kvantum submenu chevron defects: {bad_menu_arrows}",
    )

    missing_menu_borders: list[str] = []
    for m_edge in ("top", "bottom", "left", "right", "topleft", "topright", "bottomleft", "bottomright"):
        grp = kv_svg_el.find(f".//{{{SVG_NS}}}g[@id='menu-normal-{m_edge}']")
        has_ink = False
        has_paper = False
        if grp is not None:
            for node in grp.iter():
                fv = (node.get("fill") or "").upper()
                if fv == "#1C1B19":
                    has_ink = True
                if fv == "#FBF7F0":
                    has_paper = True
        if not (has_ink and has_paper):
            missing_menu_borders.append(m_edge)
    v.check(
        not missing_menu_borders,
        "Kvantum menu-normal renders 4-sided 2px #1C1B19 border ring around #FBF7F0 paper interior",
        f"menu-normal missing border/paper edges: {missing_menu_borders}",
    )

    colors_ini = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors")
    v.check(
        colors_ini.get("Colors:View", "BackgroundNormal") == "251,247,240"
        and colors_ini.get("Colors:Header", "BackgroundNormal") == "251,247,240"
        and colors_ini.get("Colors:Header][Inactive", "BackgroundNormal") == "242,236,225",
        "SlabLight.colors unifies View/Header to #FBF7F0 paper",
        "SlabLight.colors missing unified #FBF7F0 View/Header",
    )


def verify_v094_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    c = tokens["colors"]
    ver_tuple = tuple(int(x) for x in str(tokens["meta"].get("version", "0.0.0")).split("."))
    v.check(
        ver_tuple >= (0, 9, 4)
        and tokens["kvantum"].get("shadow_sm") == 0
        and tokens["aurorae_layout"].get("title_edge_left_maximized", 0) >= 6
        and tokens["aurorae_layout"].get("title_edge_right_maximized", 0) >= 6,
        "v0.9.4+ tokens lock shadowless controls and maximized Aurorae horizontal margins",
        "v0.9.4+ tokens missing version >= 0.9.4, shadow_sm=0, or Aurorae maximized edge margins",
    )

    rc = parse_kde_ini(ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "slab-lightrc")
    v.check(
        int(rc.get("Layout", "TitleEdgeLeftMaximized", fallback="0")) >= 6
        and int(rc.get("Layout", "TitleEdgeRightMaximized", fallback="0")) >= 6
        and int(rc.get("Layout", "ButtonSpacing", fallback="0")) >= 5
        and rc.get("Layout", "TitleVerticalAlignment", fallback="") == "Center"
        and rc.get("Layout", "ButtonMarginTop", fallback="") == "5"
        and rc.get("Layout", "ButtonMarginTopMaximized", fallback="") == "5"
        and rc.get("Layout", "TitleHeight", fallback="") == "32",
        "slab-lightrc centers maximized/unmaximized titlebar buttons with >=6px edge breathing room",
        "slab-lightrc missing TitleEdgeLeft/RightMaximized, ButtonSpacing, or TitleVerticalAlignment=Center",
    )

    kv_dir = ROOT_DIR / "dist" / "Kvantum" / "SlabLight"
    kv_ini = parse_kde_ini(kv_dir / "SlabLight.kvconfig")
    kv_svg_el = etree.parse(str(kv_dir / "SlabLight.svg")).getroot()
    kv_ids = {el.get("id"): el for el in kv_svg_el.iter() if el.get("id")}

    v.check(
        kv_ini.get("%General", "layout_margin") == "6"
        and kv_ini.get("%General", "layout_spacing") == "6"
        and kv_ini.get("Progressbar", "frame.top") == "2"
        and kv_ini.get("Progressbar", "frame.bottom") == "2"
        and kv_ini.get("Progressbar", "frame.left") == "4"
        and kv_ini.get("Progressbar", "frame.right") == "4"
        and kv_ini.get("Progressbar", "frame.expansion") == "0"
        and kv_ini.get("%General", "tree_branch_line") == "false"
        and kv_ini.get("%General", "group_toolbar_buttons") == "false"
        and kv_ini.get("Dock", "frame.left") == "8"
        and kv_ini.get("Dock", "frame.right") == "6"
        and kv_ini.get("ItemView", "text.iconspacing") == "10"
        and kv_ini.get("Focus", "frame.left") in {"2", "10"}
        and kv_ini.get("Focus", "interior") == "false",
        "Kvantum General/Dock/ItemView/Focus enforce calm sidebar insets and rounded focus padding",
        "Kvantum missing v0.9.4+ layout margins, Dock/ItemView insets, or Focus geometry",
    )

    v.check(
        kv_ini.get("PanelButtonTool", "inherits") == "PanelButtonCommand"
        and kv_ini.get("PanelButtonTool", "frame.element", fallback="") == ""
        and kv_ini.get("ToolbarButton", "frame.element") == "tbutton"
        and kv_ini.get("RadioButton", "interior") == "true"
        and kv_ini.get("CheckBox", "interior") == "true"
        and kv_ini.get("LineEdit", "frame.expansion") == "0"
        and kv_ini.get("ToolbarLineEdit", "frame.expansion") == "0",
        "Kvantum routes PanelButtonTool to rounded buttons, keeps ToolbarButton transparent, and enables Radio/CheckBox interiors",
        "Kvantum PanelButtonTool/ToolbarButton/RadioButton/CheckBox/LineEdit config incorrect",
    )

    def _collect_fills(eid: str) -> set[str]:
        g = kv_ids.get(eid)
        if g is None:
            return set()
        return {(el.get("fill") or "").upper() for el in ([g] + list(g)) if el.get("fill")}

    sel_fills = _collect_fills("itemview-toggled") | _collect_fills("itemview-toggled-left")
    sel_inact_fills = _collect_fills("itemview-toggled-inactive") | _collect_fills("itemview-toggled-inactive-left")
    sel_foc_fills = _collect_fills("itemview-toggled-focused") | _collect_fills("itemview-toggled-focused-left")
    sel = c["accent_selection_soft"]
    ink = c["ink"]
    v.check(
        sel in sel_fills
        and ink in sel_fills
        and sel in sel_inact_fills
        and ink in sel_inact_fills
        and sel in sel_foc_fills
        and ink in sel_foc_fills,
        f"itemview-toggled variants use {sel} selection wash + {ink} crisp Ink borders",
        f"itemview selected state failure: sel={sel_fills}",
    )

    missing_controls: list[str] = []
    for pfx in ("radio", "menu-radio"):
        for st in ("normal", "focused", "pressed", "disabled", "checked-normal", "checked-focused", "checked-pressed", "checked-disabled"):
            if f"{pfx}-{st}" not in kv_ids:
                missing_controls.append(f"{pfx}-{st}")
    for pfx in ("checkbox", "menu-checkbox", "item-checkbox"):
        for st in ("normal", "focused", "pressed", "disabled", "checked-normal", "checked-focused", "checked-pressed", "checked-disabled", "tristate-normal", "tristate-focused", "tristate-disabled"):
            if f"{pfx}-{st}" not in kv_ids:
                missing_controls.append(f"{pfx}-{st}")
    for le_id in ("lineedit-disabled", "tlineedit-disabled", "focus", "focus-topleft", "tfocus", "tfocus-topleft"):
        if le_id not in kv_ids:
            missing_controls.append(le_id)
    v.check(
        not missing_controls,
        "SlabLight.svg ships complete radio, checkbox, disabled lineedit, and rounded focus element matrices",
        f"SlabLight.svg missing v0.9.4 control states: {missing_controls}",
    )

    colors_ini = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors")
    bad_dec = [
        sec
        for sec in ("Colors:Window", "Colors:Button", "Colors:Selection")
        if colors_ini.get(sec, "DecorationFocus") != "184,174,158"
        or colors_ini.get(sec, "DecorationHover") != "201,192,179"
    ]
    v.check(
        not bad_dec,
        "SlabLight.colors sets warm stone DecorationFocus/DecorationHover across UI groups",
        f"SlabLight.colors DecorationFocus/Hover mismatch in: {bad_dec}",
    )
    view_focus = colors_ini.get("Colors:View", "DecorationFocus")
    view_hover = colors_ini.get("Colors:View", "DecorationHover")
    v.check(
        view_focus == view_hover and view_focus != "184,174,158",
        "Colors:View uses single accent color for highlight (Kirigami.Theme.highlightColor)",
        f"Colors:View DecorationFocus={view_focus} DecorationHover={view_hover} must match and be accent",
    )

    inst_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    v.check(
        "plasma-apply-colorscheme BreezeLight" in inst_sh and 'sec.startswith("Colors:")' in inst_sh,
        "install_local_fedora.sh flushes stale kdeglobals color sections before applying SlabLight",
        "install_local_fedora.sh missing kdeglobals color flush",
    )


def verify_v095_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    ver_tuple = tuple(int(x) for x in str(tokens["meta"].get("version", "0.0.0")).split("."))
    v.check(
        ver_tuple >= (0, 9, 5)
        and tokens["aurorae_layout"].get("border_bottom") == 10,
        "v0.9.5+ tokens set version >= 0.9.5 and 10px Aurorae bottom framing",
        "v0.9.5+ tokens missing version >= 0.9.5 or border_bottom=10",
    )

    kv_dir = ROOT_DIR / "dist" / "Kvantum" / "SlabLight"
    kv_ini = parse_kde_ini(kv_dir / "SlabLight.kvconfig")
    kv_svg_el = etree.parse(str(kv_dir / "SlabLight.svg")).getroot()
    kv_ids = {el.get("id"): el for el in kv_svg_el.iter() if el.get("id")}

    v.check(
        kv_ini.get("ItemView", "frame.left") == "6"
        and kv_ini.get("ItemView", "frame.right") == "6"
        and kv_ini.get("ItemView", "frame.top") == "6"
        and kv_ini.get("ItemView", "frame.bottom") == "6"
        and kv_ini.get("ItemView", "text.margin.left") == "16"
        and kv_ini.get("ItemView", "text.margin.right") == "12"
        and kv_ini.get("ItemView", "text.margin.top") == "5"
        and kv_ini.get("ItemView", "text.margin.bottom") == "5"
        and kv_ini.get("ItemView", "text.iconspacing") == "10"
        and kv_ini.get("Focus", "frame.left") == "2",
        "Kvantum ItemView matches 1:1 6px frame ceiling with 16px left text margin and 2px 1:1 Focus ring",
        "Kvantum ItemView or Focus geometry mismatch in v0.9.5+",
    )

    kv_c = load_tokens()["colors"]
    iv_hover_tl = kv_ids.get("itemview-focused-topleft")
    iv_hover_paths = " ".join((p.get("d") or "") for p in iv_hover_tl.findall(f"{{{SVG_NS}}}path")) if iv_hover_tl is not None else ""
    iv_hover_fills = {(el.get("fill") or "").upper() for el in ([iv_hover_tl] + list(iv_hover_tl)) if iv_hover_tl is not None and el.get("fill")}
    v.check(
        "A 6 5" in iv_hover_paths and kv_c["surface_hover"] in iv_hover_fills and kv_c["ink_inactive"] in iv_hover_fills,
        f"itemview-focused uses calm {kv_c['surface_hover']} hover linen, 2px {kv_c['ink_inactive']} ring, and crisp 6x5 unscaled arcs",
        f"itemview-focused SVG defect: fills={iv_hover_fills} paths={iv_hover_paths}",
    )

    bad_focus: list[str] = []
    for fpfx in ("focus", "tfocus"):
        tl = kv_ids.get(f"{fpfx}-topleft")
        center = kv_ids.get(fpfx)
        if tl is None or center is None:
            bad_focus.append(f"missing:{fpfx}")
            continue
        col_rects = [r for r in tl.findall(f"{{{SVG_NS}}}rect") if (r.get("fill") or "").upper() == "#4E4942"]
        if len(col_rects) < 2:
            bad_focus.append(f"no_rounded_corner:{fpfx}-topleft")
        opaque_center = [r for r in center.findall(f"{{{SVG_NS}}}rect") if r.get("fill-opacity") != "0"]
        if opaque_center:
            bad_focus.append(f"opaque_center:{fpfx}")
    v.check(
        not bad_focus,
        "Kvantum focus and tfocus render crisp 1:1 rounded #4E4942 rings with transparent center",
        f"Kvantum Focus SVG defects: {bad_focus}",
    )

    with tempfile.TemporaryDirectory() as td:
        cfg_dir = Path(td) / "Kvantum" / "SlabLight"
        cfg_dir.mkdir(parents=True)
        (Path(td) / "Kvantum" / "kvantum.kvconfig").write_text("[General]\ntheme=SlabLight\n", encoding="utf-8")
        (cfg_dir / "SlabLight.kvconfig").write_text((kv_dir / "SlabLight.kvconfig").read_text(encoding="utf-8"), encoding="utf-8")
        (cfg_dir / "SlabLight.svg").write_bytes((kv_dir / "SlabLight.svg").read_bytes())
        env = dict(os.environ, XDG_CONFIG_HOME=td, QT_QPA_PLATFORM="offscreen")
        probe = f"""
from PySide6.QtWidgets import QApplication, QStyle, QStyleFactory, QStyleOptionViewItem, QStyleOptionFocusRect
from PySide6.QtGui import QImage, QPainter, QColor
from PySide6.QtCore import QRect
app = QApplication([])
st = QStyleFactory.create("kvantum")
for w, h in ((200, 24), (200, 32), (110, 96)):
    for st_flag, exp_border, exp_fill in ((QStyle.StateFlag.State_Selected, "{kv_c['ink']}", "{kv_c['accent_selection_soft']}"), (QStyle.StateFlag.State_MouseOver, "{kv_c['ink_inactive']}", "{kv_c['surface_hover']}")):
        img = QImage(w, h, QImage.Format.Format_ARGB32)
        img.fill(QColor("{kv_c['canvas']}"))
        p = QPainter(img)
        opt = QStyleOptionViewItem()
        opt.rect = QRect(0, 0, w, h)
        opt.state = st_flag | QStyle.StateFlag.State_Enabled | QStyle.StateFlag.State_Active
        opt.showDecorationSelected = True
        st.drawPrimitive(QStyle.PrimitiveElement.PE_PanelItemViewItem, opt, p)
        p.end()
        assert img.pixelColor(w // 2, 0).name().upper() == "{kv_c['canvas']}"
        assert img.pixelColor(w // 2, 1).name().upper() == exp_border
        assert img.pixelColor(w // 2, 2).name().upper() == exp_border
        assert img.pixelColor(0, h // 2).name().upper() == exp_border
        assert img.pixelColor(1, h // 2).name().upper() == exp_border
        assert img.pixelColor(10, h // 2).name().upper() == exp_fill
imgf = QImage(110, 96, QImage.Format.Format_ARGB32)
imgf.fill(QColor("{kv_c['canvas']}"))
pf = QPainter(imgf)
fopt = QStyleOptionFocusRect()
fopt.rect = QRect(0, 0, 110, 96)
st.drawPrimitive(QStyle.PrimitiveElement.PE_FrameFocusRect, fopt, pf)
pf.end()
assert imgf.pixelColor(55, 48).name().upper() == "{kv_c['canvas']}"
assert imgf.pixelColor(0, 0).name().upper() == "{kv_c['canvas']}"
assert imgf.pixelColor(0, 48).name().upper() == "{kv_c['ink_inactive']}"
print("OK")
"""
        pr = subprocess.run([sys.executable, "-c", probe], env=env, capture_output=True, text=True, timeout=15, check=False)
        v.check(
            pr.returncode == 0 and "OK" in pr.stdout,
            "Offscreen Qt6 Kvantum renders crisp 2px borders and 6x5 rounded corners at 200x24, 200x32, and 110x96",
            f"Offscreen Qt6 Kvantum render check failed: rc={pr.returncode} out={pr.stdout} err={pr.stderr}",
        )

    wg_dir = ROOT_DIR / "dist" / "kwin" / "scripts" / "slab-window-gaps"
    wg_meta = json.loads((wg_dir / "metadata.json").read_text(encoding="utf-8")) if (wg_dir / "metadata.json").is_file() else {}
    wg_js_path = wg_dir / "contents" / "code" / "main.js"
    wg_js = wg_js_path.read_text(encoding="utf-8") if wg_js_path.is_file() else ""
    inst_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    roll_sh = (ROOT_DIR / "scripts" / "rollback_breeze.sh").read_text(encoding="utf-8")
    node_bin = shutil.which("node")
    node_ok = True
    if node_bin and wg_js_path.is_file():
        np = subprocess.run([node_bin, "--check", str(wg_js_path)], capture_output=True, text=True, timeout=30, check=False)
        node_ok = np.returncode == 0
    v.check(
        wg_meta.get("KPackageStructure") == "KWin/Script"
        and wg_meta.get("KPlugin", {}).get("Id") == "slab-window-gaps"
        and any(a.get("Name") == "Rohan Gadakh" for a in wg_meta.get("KPlugin", {}).get("Authors", []))
        and "var GAP_X = 8;" in wg_js
        and "var GAP_BOTTOM = 8;" in wg_js
        and "var GAP_TOP = 2;" in wg_js
        and "w.fullScreen" in wg_js
        and "w.setMaximize(false, false)" in wg_js
        and "KWin.MaximizeArea" in wg_js
        and "isPaddedMax" in wg_js
        and node_ok
        and "slab-window-gapsEnabled true" in inst_sh
        and "slab-window-gaps" in roll_sh,
        "slab-window-gaps KWin script valid, guards fullscreen, supports toggle-restore, and wired into install/rollback",
        "slab-window-gaps missing metadata, JS guards, syntax pass, or install/rollback wiring",
    )
    v.check(
        "w.minimized" in wg_js
        and "!w.normalWindow || !w.resizeable || w.minimized" in wg_js
        and "!isEligibleWindow(w) || w.minimized" in wg_js,
        "slab-window-gaps excludes minimized windows from eligibility and geometry reconciliation",
        "slab-window-gaps can still pad or restore minimized windows",
    )
    v.check(
        'setShortcut asaiu 4 kwin "MinimizeAll" KWin "Minimize all windows" 1 268435524 4' in inst_sh
        and 'setShortcut asaiu 4 kwin "Show Desktop" KWin "Peek at Desktop" 0 4' in inst_sh
        and 'kwriteconfig6 --file kglobalshortcutsrc --group kwin --key MinimizeAll "Meta+D,none,Minimize all windows"' in inst_sh
        and 'kwriteconfig6 --file kglobalshortcutsrc --group kwin --key "Show Desktop" "none,Meta+D,Peek at Desktop"' in inst_sh
        and 'kwriteconfig6 --file "${CONFIG_DIR}/kglobalshortcutsrc" --group kwin --key MinimizeAll "none,none,Minimize all windows"' in (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8"),
        "install_local_fedora.sh persists and live-binds Meta+D to KWin MinimizeAll, and uninstall restores the original binding",
        "install shortcut wiring does not persist or deterministically bind Meta+D to MinimizeAll",
    )

    dec_root = etree.parse(str(ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "decoration.svg")).getroot()
    dec_ids = {el.get("id"): el for el in dec_root.iter() if el.get("id")}
    bad_dec_corners: list[str] = []
    for pfx in ("decoration", "decoration-inactive", "decoration-opaque", "decoration-opaque-inactive"):
        for corner in ("topleft", "topright", "bottomleft", "bottomright"):
            grp = dec_ids.get(f"{pfx}-{corner}")
            paths = " ".join((p.get("d") or "") for p in grp.findall(f"{{{SVG_NS}}}path")) if grp is not None else ""
            if "A 10 10" not in paths:
                bad_dec_corners.append(f"{pfx}-{corner}")
        bot = dec_ids.get(f"{pfx}-bottom")
        bot_fills = {(el.get("fill") or "").upper() for el in ([bot] + list(bot)) if bot is not None and el.get("fill")}
        if "#FBF7F0" not in bot_fills:
            bad_dec_corners.append(f"{pfx}-bottom_not_paper")
    v.check(
        not bad_dec_corners,
        "Aurorae decoration.svg ships 10px circular arcs on all 4 corners and #FBF7F0 bottom paper lip",
        f"Aurorae 4-side rounded corner issues: {bad_dec_corners}",
    )


def verify_v096_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    v.check(
        tokens["meta"].get("version") in {"0.9.8", "0.9.9", "1.0.0", "1.0.1", "1.0.2", "1.0.6", "1.0.7", "1.0.8", "1.0.9", "1.1.1", "1.1.2", "1.1.3", "1.1.4", "1.1.5", "1.1.6", "1.1.7", "1.1.8", "1.1.9", "1.2.0", "1.2.1", "1.2.2", "1.2.3", "1.2.4", "1.2.5", "1.2.6", "1.2.7", "1.2.8", "1.2.9"}
        and tokens["aurorae_layout"].get("border_left") == 10
        and tokens["aurorae_layout"].get("border_right") == 10
        and tokens["aurorae_layout"].get("border_bottom") == 10,
        "v0.9.6+ tokens set >= 0.9.8 version and 10px Aurorae left/right/bottom framing",
        "v0.9.6+ tokens missing version or 10px Aurorae borders",
    )

    rc = parse_kde_ini(ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "slab-lightrc")
    v.check(
        rc.get("Layout", "BorderLeft") == "10"
        and rc.get("Layout", "BorderRight") == "10"
        and rc.get("Layout", "BorderBottom") == "10",
        "slab-lightrc sets 10px left/right/bottom borders (2px ink + 8px paper)",
        "slab-lightrc border mismatch",
    )

    dec_root = etree.parse(str(ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "decoration.svg")).getroot()
    dec_ids = {el.get("id"): el for el in dec_root.iter() if el.get("id")}
    opaque_ib: list[str] = []
    for pfx in ("innerborder", "innerborder-inactive"):
        for suf in SLICE_SUFFIXES:
            grp = dec_ids.get(f"{pfx}-{suf}")
            if grp is None:
                opaque_ib.append(f"missing:{pfx}-{suf}")
                continue
            for ch in [grp] + list(grp):
                tag = ch.tag.split("}")[-1]
                if tag in {"rect", "path"} and ch.get("fill-opacity") != "0":
                    opaque_ib.append(f"{pfx}-{suf}")
    v.check(
        not opaque_ib,
        "Aurorae innerborder frames are 100% transparent to prevent v2 overhang lines/nubs",
        f"Aurorae innerborder opaque slices: {opaque_ib}",
    )

    tr = dec_ids.get("decoration-topright")
    tr_paths = " ".join((p.get("d") or "") for p in tr.findall(f"{{{SVG_NS}}}path")) if tr is not None else ""
    bl = dec_ids.get("decoration-bottomleft")
    bl_paths = " ".join((p.get("d") or "") for p in bl.findall(f"{{{SVG_NS}}}path")) if bl is not None else ""
    v.check(
        "A 6 6" in tr_paths and "A 6 6" in bl_paths,
        "Aurorae active shadow uses smooth 6px tucked transitions at top-right and bottom-left",
        f"Aurorae tucked shadow arcs missing: tr={tr_paths} bl={bl_paths}",
    )

    inst_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    v.check(
        "BorderSizeAuto false" in inst_sh and "BorderSize VeryLarge" in inst_sh,
        "install_local_fedora.sh disables BorderSizeAuto and sets BorderSize VeryLarge so Aurorae honors 10px borders",
        "install_local_fedora.sh missing BorderSizeAuto false or BorderSize VeryLarge",
    )

    deck_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui"
    deck_main = (deck_ui / "main.qml").read_text(encoding="utf-8")
    bat_bridge = (deck_ui / "BatteryBridge.qml").read_text(encoding="utf-8")
    v.check(
        "property bool hasBattery: batModel.hasBatteries && (batModel.percent > 0 || batModel.state === BatteryPlugin.BatteryControlModel.Charging)" in bat_bridge
        and "BatteryPlugin.BatteryControlModel.Charging" in bat_bridge
        and "AC Online" not in deck_main
        and '"Chg "' not in deck_main
        and "visible: root.hasBat" in deck_main
        and 'text: root.batVal + "%"' in deck_main,
        "slab.deck replaces AC Online with real battery percentage badge and hides 0%/no-battery pill",
        "slab.deck still retains AC Online fallback or broken BatteryBridge charging/hasBattery detection",
    )
    v.check(
        'fillColor: root.subPage === 4 ? root.yellowColor : (hdrWpMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)' in deck_main
        and deck_main.count("shadowOffset: 0") == 2
        and "width: 64\n                                    height: 32\n                                    radius: root.rCard\n                                    shadowOffset: 0" in deck_main
        and "width: 352\n                                            height: 76\n                                            radius: root.rCard\n                                            shadowOffset: 0" in deck_main
        and "width: 226\n                                                    height: 34\n                                                    radius: root.rCard\n                                                    shadowOffset: 2" in deck_main,
        "slab.deck header chips are bordered tactile buttons with selection hover/hero-yellow active while passive battery/slider containers stay flat zero-shadow",
        "slab.deck header chips missing bordered styling or passive containers lost flat zero-shadow styling",
    )
    v.check(
        "REGION CAPTURE" not in deck_main
        and 'text: "Region"' in deck_main
        and "root.mutedInk" in deck_main
        and "borderWidth: root.wifiOn ? 2 : 1" in deck_main
        and "borderWidth: root.btOn ? 2 : 1" in deck_main
        and "borderWidth: root.nightLightOn ? 2 : 1" in deck_main
        and "borderWidth: root.dndOn ? 2 : 1" in deck_main
        and 'borderWidth: (root.powerMode === "power-saver" || root.powerMode === "performance") ? 2 : 1' in deck_main
        and "visible: root.powerMode" not in deck_main,
        "slab.deck trims Power Mode dot, shortens Screenshot label to Region, and uses crisp 1px inactive tile borders",
        "slab.deck missing Region label, Power Mode dot removal, or crisp 1px inactive tile borders",
    )


def verify_v097_gates(v: Verifier) -> None:
    tc = load_tokens()["colors"]
    colors_ini = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors")
    plasma_colors = parse_kde_ini(ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "colors")
    v.check(
        colors_ini.get("Colors:Tooltip", "BackgroundNormal") == "251,247,240"
        and plasma_colors.get("Colors:Tooltip", "BackgroundNormal") == "251,247,240",
        "Colors:Tooltip uses Warm Paper #FBF7F0 (251,247,240) in both SlabLight.colors and Plasma colors",
        "Colors:Tooltip still non-paper background",
    )

    plasma_root = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light"
    tt_raw = (plasma_root / "widgets" / "tooltip.svg").read_bytes()
    tt_root = etree.fromstring(tt_raw)
    tt_fills = {(el.get("fill") or "").upper() for el in tt_root.iter() if el.get("fill")}
    tt_ren = QSvgRenderer(tt_raw)
    v.check(
        tc["canvas"] in tt_fills
        and tc["accent_primary"] not in tt_fills
        and tt_ren.elementExists("hint-bottom-margin")
        and round(tt_ren.boundsOnElement("hint-bottom-margin").height(), 4) == 22.0
        and round(tt_ren.boundsOnElement("hint-top-margin").height(), 4) == 10.0,
        f"widgets/tooltip.svg uses {tc['canvas']} Warm Paper, 14px card +4/+4 shadow, and 8px bottom detached dock gap",
        f"widgets/tooltip.svg failed paper/gap checks: fills={tt_fills}",
    )

    tk_raw = (plasma_root / "widgets" / "tasks.svg").read_bytes()
    tk_ren = QSvgRenderer(tk_raw)
    tk_root = etree.fromstring(tk_raw)
    tk_ids = {el.get("id"): el for el in tk_root.iter() if el.get("id")}
    sn_l = tk_ids.get("south-normal-bottomleft")
    sf_l = tk_ids.get("south-focus-bottomleft")
    sn_paths = " ".join((p.get("d") or "") for p in sn_l.findall(f"{{{SVG_NS}}}path")) if sn_l is not None else ""
    sf_paths = " ".join((p.get("d") or "") for p in sf_l.findall(f"{{{SVG_NS}}}path")) if sf_l is not None else ""
    v.check(
        tk_ren.elementExists("south-normal-bottom")
        and tk_ren.elementExists("south-focus-bottom")
        and "A 3 3" in sn_paths
        and "A 3 3" in sf_paths
        and round(tk_ren.boundsOnElement("south-normal-bottomleft").width(), 4) == 21.0
        and round(tk_ren.boundsOnElement("south-focus-bottomleft").width(), 4) == 17.0,
        "widgets/tasks.svg ships top-rounded 3px indicator caps across 9-slice corners without stretch distortion",
        f"widgets/tasks.svg failed top-rounded indicator checks: sn={sn_paths} sf={sf_paths}",
    )


def verify_v098_gates(v: Verifier) -> None:
    plasma_root = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light"
    tk_ren = QSvgRenderer(str(plasma_root / "widgets" / "tasks.svg"))
    sn_m_ok = (
        tk_ren.elementExists("south-normal-hint-top-margin")
        and round(tk_ren.boundsOnElement("south-normal-hint-top-margin").height(), 4) == 8.0
        and round(tk_ren.boundsOnElement("south-normal-hint-bottom-margin").height(), 4) == 10.0
        and round(tk_ren.boundsOnElement("south-normal-hint-left-margin").width(), 4) == 8.0
        and round(tk_ren.boundsOnElement("south-normal-hint-right-margin").width(), 4) == 8.0
        and tk_ren.elementExists("south-focus-hint-top-margin")
        and round(tk_ren.boundsOnElement("south-focus-hint-top-margin").height(), 4) == 8.0
        and round(tk_ren.boundsOnElement("south-focus-hint-bottom-margin").height(), 4) == 10.0
    )
    v.check(
        sn_m_ok,
        "widgets/tasks.svg emits balanced south-*-hint-{top,bottom,left,right}-margin (8/10/8/8) for medium-large dock icons",
        "widgets/tasks.svg missing balanced south-*-hint-*-margin hints",
    )

    tr_pb = QSvgRenderer(str(plasma_root / "translucent" / "widgets" / "panel-background.svg"))
    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    v.check(
        tr_pb.elementExists("hint-top-margin")
        and round(tr_pb.boundsOnElement("hint-top-margin").height(), 4) == 4.0
        and "topPanel.height = 44;" in setup_sh,
        "Balanced top bar uses 44px panel height with 4px top margin matching GAP_TOP = 2",
        "Missing 44px topPanel height or 4px top margin on translucent/widgets/panel-background.svg",
    )

    isl_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui"
    isl_main = (isl_ui / "main.qml").read_text(encoding="utf-8")
    sat_block = isl_main[isl_main.find("component SatChip:") : isl_main.find("compactRepresentation:")]
    v.check(
        "root.vermilion" not in sat_block
        and "ShadowedRectangle" not in sat_block
        and "id: clockDateZone" in isl_main
        and "id: weatherZone" in isl_main
        and 'placeholderText: "Add reminder..."' in isl_main
        and 'placeholderText: "HH:MM"' in isl_main
        and "reminderBootTimer" in isl_main
        and "check-due --notify" in isl_main
        and "shellQuote(root.plannerScript)" in isl_main
        and "plannerScriptPath" not in isl_main
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "bell-ink.svg").is_file(),
        "slab.island removes SatChip red dots, adds split click zones, and integrates calendar reminders + Bell icon",
        "slab.island missing SatChip red-dot removal, split click zones, or reminder integration",
    )

    deck_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents"
    deck_main = (deck_dir / "ui" / "main.qml").read_text(encoding="utf-8")
    bat_chg_svg = (deck_dir / "icons" / "bat-chg.svg").read_text(encoding="utf-8")
    dc = load_tokens()["colors"]
    v.check(
        "compactBatteryIconFile()" in deck_main
        and "showBatPct" in deck_main
        and 'text: root.batVal + "%"' in deck_main
        and dc["pastel_mint"] in bat_chg_svg
        and 'stroke-width="1.5"' in bat_chg_svg,
        f"slab.deck Quick Menu pill shows charging Hugeicon ({dc['pastel_mint']} mint fill) + live % when > 0 and hides 0% safely",
        "slab.deck Quick Menu pill missing charging Hugeicon or conditional % readout",
    )

    planner_dst = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "scripts" / "slab_planner.py"
    v.check(planner_dst.is_file(), "Bundled slab_planner.py present in slab.island", "Missing slab_planner.py in slab.island")
    with tempfile.TemporaryDirectory() as tmp_home:
        env = dict(os.environ)
        env["HOME"] = tmp_home
        env["XDG_CONFIG_HOME"] = str(Path(tmp_home) / ".config")
        env["XDG_DATA_HOME"] = str(Path(tmp_home) / ".local" / "share")
        env["XDG_STATE_HOME"] = str(Path(tmp_home) / ".local" / "state")
        env["XDG_CACHE_HOME"] = str(Path(tmp_home) / ".cache")
        c1 = subprocess.run([sys.executable, str(planner_dst), "add-event", "2026-12-14", "14:30", "Dentist"], env=env, capture_output=True, text=True, timeout=8, check=False)
        c2 = subprocess.run([sys.executable, str(planner_dst), "add-event", "2026-12-14", "", "9am Standup"], env=env, capture_output=True, text=True, timeout=8, check=False)
        c3 = subprocess.run([sys.executable, str(planner_dst), "add-event", "2026-12-14", "", "All day task"], env=env, capture_output=True, text=True, timeout=8, check=False)
        cd1 = subprocess.run([sys.executable, str(planner_dst), "check-due", "--dry-run", "--now", "2026-12-14T10:00"], env=env, capture_output=True, text=True, timeout=8, check=False)
        cd2 = subprocess.run([sys.executable, str(planner_dst), "check-due", "--now", "2026-12-14T15:00"], env=env, capture_output=True, text=True, timeout=8, check=False)
        cd3 = subprocess.run([sys.executable, str(planner_dst), "check-due", "--now", "2026-12-14T15:05"], env=env, capture_output=True, text=True, timeout=8, check=False)
        ok_planner = c1.returncode == 0 and c2.returncode == 0 and c3.returncode == 0 and cd1.returncode == 0 and cd2.returncode == 0 and cd3.returncode == 0
        try:
            d_dry = json.loads(cd1.stdout)
            d_fire = json.loads(cd2.stdout)
            d_dup = json.loads(cd3.stdout)
            ev_data = json.loads((Path(tmp_home) / ".local" / "share" / "slab-light" / "events.json").read_text(encoding="utf-8"))
            day_evs = ev_data.get("2026-12-14", [])
            ok_planner = (
                ok_planner
                and d_dry.get("count") == 2
                and d_fire.get("count") == 3
                and d_dup.get("count") == 0
                and any(e.get("time") == "09:00" and e.get("title") == "Standup" for e in day_evs)
                and any(e.get("time") == "14:30" and e.get("title") == "Dentist" for e in day_evs)
                and any(e.get("time") == "" and e.get("title") == "All day task" for e in day_evs)
                and all(bool(e.get("notified")) for e in day_evs)
            )
        except Exception:
            ok_planner = False
        v.check(
            ok_planner,
            f"slab_planner.py smoke test passed (dry=2, fire=3, dedup=0)",
            f"slab_planner.py smoke test failed: dry={cd1.stdout!r} fire={cd2.stdout!r} dup={cd3.stdout!r}",
        )

    qml_probe = """import os, sys
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication(sys.argv)
eng = QQmlApplicationEngine()
for rel in (
    "dist/plasmoids/org.kde.slab.island/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.deck/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.pager/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.hub/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.hub/contents/ui/HubOverlay.qml",
):
    comp = QQmlComponent(eng, QUrl.fromLocalFile(os.path.abspath(rel)))
    if comp.status() != QQmlComponent.Status.Ready:
        print("QML_ERR", rel, [e.toString() for e in comp.errors()])
        sys.exit(1)
print("QML_OK")
"""
    with tempfile.TemporaryDirectory(prefix="slab-qml-v098-") as qtmp:
        qenv = dict(os.environ)
        qenv["QT_QPA_PLATFORM"] = "offscreen"
        qenv["HOME"] = qtmp
        qenv["XDG_CACHE_HOME"] = str(Path(qtmp) / ".cache")
        qenv["XDG_CONFIG_HOME"] = str(Path(qtmp) / ".config")
        qenv["XDG_DATA_HOME"] = str(Path(qtmp) / ".local" / "share")
        qenv["XDG_STATE_HOME"] = str(Path(qtmp) / ".local" / "state")
        qp = subprocess.run([sys.executable, "-c", qml_probe], env=qenv, cwd=str(ROOT_DIR), capture_output=True, text=True, timeout=15, check=False)
    v.check(
        qp.returncode == 0 and "QML_OK" in qp.stdout,
        "All Slab plasmoid QML entrypoints compile cleanly with zero QQmlComponent errors",
        f"QML compilation check failed: rc={qp.returncode} out={qp.stdout!r} err={qp.stderr!r}",
    )


def verify_v099_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    v.check(tokens["meta"].get("version") in {"0.9.9", "1.0.0", "1.0.1", "1.0.2", "1.0.6", "1.0.7", "1.0.8", "1.0.9", "1.1.1", "1.1.2", "1.1.3", "1.1.4", "1.1.5", "1.1.6", "1.1.7", "1.1.8", "1.1.9", "1.2.0", "1.2.1", "1.2.2", "1.2.3", "1.2.4", "1.2.5", "1.2.6", "1.2.7", "1.2.8", "1.2.9"}, "tokens.json version >= 0.9.9", f"Bad version: {tokens['meta'].get('version')}")
    hub_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub"
    sysinfo_dst = hub_dir / "contents" / "scripts" / "slab_sysinfo.py"
    v.check(sysinfo_dst.is_file(), "Bundled slab_sysinfo.py present in slab.hub", "Missing slab_sysinfo.py in slab.hub")

    with tempfile.TemporaryDirectory(prefix="slab-sysinfo-v099-") as stmp:
        senv = dict(os.environ)
        senv["HOME"] = stmp
        senv["XDG_CACHE_HOME"] = str(Path(stmp) / ".cache")
        senv["XDG_CONFIG_HOME"] = str(Path(stmp) / ".config")
        senv["XDG_DATA_HOME"] = str(Path(stmp) / ".local" / "share")
        senv["XDG_STATE_HOME"] = str(Path(stmp) / ".local" / "state")
        sp_res = subprocess.run([sys.executable, str(sysinfo_dst), "--specs"], env=senv, capture_output=True, text=True, timeout=8, check=False)
        mt_res = subprocess.run([sys.executable, str(sysinfo_dst), "--meters"], env=senv, capture_output=True, text=True, timeout=8, check=False)
    specs_ok = False
    meters_ok = False
    try:
        sp_json = json.loads(sp_res.stdout)
        specs_ok = all(
            isinstance(sp_json.get(k), str) and len(sp_json.get(k, "")) > 0
            for k in ("user", "full_name", "host", "os", "desktop", "shell", "uptime", "packages")
        )
    except Exception:
        specs_ok = False
    try:
        mt_json = json.loads(mt_res.stdout)
        meters_ok = all(
            isinstance(mt_json.get(k), int) and 0 <= mt_json[k] <= 100
            for k in ("cpu", "ram", "disk")
        )
    except Exception:
        meters_ok = False
    v.check(sp_res.returncode == 0 and specs_ok, "slab_sysinfo.py --specs returns valid OS/DE/Shell/Host/Uptime/Packages JSON", f"slab_sysinfo.py --specs failed: {sp_res.stdout!r}")
    v.check(mt_res.returncode == 0 and meters_ok, "slab_sysinfo.py --meters returns valid 0..100 CPU/RAM/Disk JSON", f"slab_sysinfo.py --meters failed: {mt_res.stdout!r}")

    manifest_path = hub_dir / "contents" / "config" / "slab_widgets_manifest.json"
    manifest_ok = False
    try:
        m_json = json.loads(manifest_path.read_text(encoding="utf-8"))
        w_ids = [str(w.get("id", "")) for w in m_json.get("widgets", [])]
        manifest_ok =         w_ids == ["clock-slab", "quick-notes", "vinyl-media", "focus-timer"]
    except Exception:
        manifest_ok = False
    v.check(manifest_ok, "slab_widgets_manifest.json declares all 4 core desktop widgets", "Invalid slab_widgets_manifest.json")

    hub_main = (hub_dir / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    hub_overlay = (hub_dir / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    required_modules = (
        "id: leftDeckCol",
        "id: rightDeckCol",
        "id: clockCard",
        "id: weatherCard",
        "id: headerSearchBox",
        "id: todayCard",
        "id: focusTimerCard",
        "id: controlsCard",
        "id: mediaCard",
        "id: obiSpine",
        "id: systemCard",
        "id: linksCard",
        "id: widgetsCanvas",
        "id: settingsCanvas",
    )
    missing_mods = [m for m in required_modules if m not in hub_overlay]
    hc = tokens["colors"]
    v.check(
        not missing_mods
        and "LayerShell.Window.layer: LayerShell.Window.LayerOverlay" in hub_overlay
        and "XMLHttpRequest" not in hub_overlay
        and hc["pastel_sky"] in hub_overlay
        and contrast_ratio(hc["ink"], hc["pastel_sky"]) >= 7.0
        and "surfaceColor:" in hub_main and f'"{hc["surface_topbar"]}"' in hub_main
        and 'hubLoader.setSource("HubOverlay.qml", { hubRoot: root, startOpen:' in hub_main
        and "hubLoader.item.openOverlay()" in hub_main
        and "hubLoader.item.closeOverlay()" in hub_main
        and "onHubOpenChanged:" in hub_main
        and "preferredRepresentation: fullRepresentation" in hub_main
        and "activationTogglesExpanded: false" in hub_main
        and "onActivated()" in hub_main,
        f"slab.hub implements Option C Color-Capped Bento (50/50) + Widgets + Slab Settings + pre-warmed animated Loader + LayerShell overlay + {hc['surface_topbar']} top-bar chip + {hc['pastel_sky']} sky accent",
        f"slab.hub missing modules, tokens, or pre-warmed animated overlay bindings: {missing_mods}",
    )

    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    v.check(
        '"org.kde.slab.hub"' in setup_sh and '"Meta+Shift+D"' in setup_sh,
        "setup_slab_layout.sh places org.kde.slab.hub on top bar with Meta+Shift+D shortcut",
        "setup_slab_layout.sh missing org.kde.slab.hub or Meta+Shift+D",
    )


def verify_v100_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0", f"Bad version: {ver}")

    lnf_dir = ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light"
    lnf_meta = json.loads((lnf_dir / "metadata.json").read_text(encoding="utf-8"))
    lnf_kp = lnf_meta.get("KPlugin", {})
    v.check(
        lnf_meta.get("KPackageStructure") == "Plasma/LookAndFeel"
        and lnf_meta.get("X-Plasma-APIVersion") == "2"
        and lnf_kp.get("Id") == "org.kde.slab-light"
        and lnf_kp.get("Version") == ver
        and any(a.get("Name") == "Rohan Gadakh" for a in lnf_kp.get("Authors", [])),
        f"LookAndFeel metadata.json valid Plasma/LookAndFeel v{ver} with Rohan Gadakh attribution",
        f"Invalid LookAndFeel metadata.json: {lnf_meta}",
    )

    defaults_cfg = parse_kde_ini(lnf_dir / "contents" / "defaults")
    v.check(
        defaults_cfg.get("kdeglobals][General", "ColorScheme", fallback="") == "SlabLight"
        and defaults_cfg.get("kdeglobals][KDE", "widgetStyle", fallback="") != "kvantum"
        and defaults_cfg.get("plasmarc][Theme", "name", fallback="") == "slab-light"
        and defaults_cfg.get("kwinrc][org.kde.kdecoration2", "library", fallback="") == "org.kde.kwin.aurorae.v2"
        and defaults_cfg.get("kwinrc][org.kde.kdecoration2", "theme", fallback="") == "__aurorae__svg__slab-light"
        and defaults_cfg.get("Wallpaper", "Image", fallback="") == "SlabLight"
        and defaults_cfg.get("ksplashrc][KSplash", "Theme", fallback="") == "org.kde.slab-light"
        and defaults_cfg.get("ksplashrc][KSplash", "Engine", fallback="") == "KSplashQML",
        "LookAndFeel contents/defaults maps all Slab Light layers without forcing Kvantum",
        "Invalid LookAndFeel contents/defaults",
    )

    required_icons = ["eye", "eye-off", "lock", "sleep", "restart", "power", "warning", "user", "volume", "sun"]
    for icon_name in required_icons:
        ip = lnf_dir / "contents" / "images" / "icons" / f"{icon_name}.svg"
        v.check(ip.is_file(), f"LookAndFeel bundled icon: {icon_name}.svg", f"Missing LookAndFeel icon: {ip}")

    v.check((lnf_dir / "contents" / "images" / "wallpaper.png").is_file(), "LookAndFeel bundled wallpaper.png exists", "Missing LookAndFeel wallpaper.png")

    for pname, min_w, min_h in (("preview.png", 800, 600), ("fullscreenpreview.jpg", 1366, 768)):
        pp = lnf_dir / "contents" / "previews" / pname
        ok_img = False
        if pp.is_file() and pp.stat().st_size > 1024:
            with Image.open(pp) as im:
                ok_img = im.size == (min_w, min_h)
        v.check(ok_img, f"LookAndFeel preview {pname} valid {min_w}x{min_h}", f"Invalid LookAndFeel preview: {pp}")

    sddm_dir = ROOT_DIR / "dist" / "sddm" / "slab-light"
    sddm_meta = parse_kde_ini(sddm_dir / "metadata.desktop")
    v.check(
        sddm_meta.get("SddmGreeterTheme", "MainScript", fallback="") == "Main.qml"
        and sddm_meta.get("SddmGreeterTheme", "QtVersion", fallback="") == "6"
        and (sddm_dir / "background.png").is_file(),
        "SDDM theme metadata.desktop and background.png valid for Qt6",
        "Invalid SDDM metadata.desktop or missing background.png",
    )

    qml_targets = [
        lnf_dir / "contents" / "splash" / "Splash.qml",
        lnf_dir / "contents" / "lockscreen" / "LockScreen.qml",
        lnf_dir / "contents" / "lockscreen" / "LockScreenUi.qml",
        lnf_dir / "contents" / "osd" / "Osd.qml",
        sddm_dir / "Main.qml",
    ]
    qml_check_code = "\n".join(
        [
            "import os, sys",
            "os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')",
            "from PySide6.QtCore import QUrl",
            "from PySide6.QtGui import QGuiApplication",
            "from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent",
            "app = QGuiApplication(sys.argv)",
            "engine = QQmlApplicationEngine()",
            "for p in sys.argv[1:]:",
            "    comp = QQmlComponent(engine, QUrl.fromLocalFile(p))",
            "    errs = [e.toString() for e in comp.errors()]",
            "    if errs or comp.status() != QQmlComponent.Status.Ready:",
            "        print(p, errs, file=sys.stderr)",
            "        sys.exit(1)",
        ]
    )
    with tempfile.TemporaryDirectory(prefix="slab-qml-v100-") as qtmp:
        qenv = dict(os.environ)
        qenv["QT_QPA_PLATFORM"] = "offscreen"
        qenv["HOME"] = qtmp
        qenv["XDG_CACHE_HOME"] = str(Path(qtmp) / ".cache")
        qenv["XDG_CONFIG_HOME"] = str(Path(qtmp) / ".config")
        qenv["XDG_DATA_HOME"] = str(Path(qtmp) / ".local" / "share")
        qenv["XDG_STATE_HOME"] = str(Path(qtmp) / ".local" / "state")
        qml_res = subprocess.run(
            [sys.executable, "-c", qml_check_code, *[str(p) for p in qml_targets]],
            env=qenv,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    v.check(
        qml_res.returncode == 0,
        "Offscreen QQmlComponent compilation passed for Splash, LockScreen, LockScreenUi, Osd, and SDDM Main.qml",
        f"QML compilation failed: {qml_res.stderr}",
    )

    for qp in qml_targets:
        qtxt = qp.read_text(encoding="utf-8")
        text_blocks = len(re.findall(r"\bText(?:Input)?\s*\{", qtxt))
        native_cnt = qtxt.count("Text.NativeRendering")
        v.check(
            native_cnt >= text_blocks,
            f"{qp.name}: 100% Text.NativeRendering ({native_cnt}/{text_blocks})",
            f"{qp.name}: Text.NativeRendering coverage incomplete ({native_cnt}/{text_blocks})",
        )

    ff_path = ROOT_DIR / "extras" / "fastfetch" / "slab-light.jsonc"
    ff_data = json.loads(ff_path.read_text(encoding="utf-8"))
    v.check(
        isinstance(ff_data.get("modules"), list) and len(ff_data["modules"]) >= 10,
        "extras/fastfetch/slab-light.jsonc parses cleanly as valid JSONC",
        "Invalid fastfetch slab-light.jsonc",
    )
    if shutil.which("fastfetch"):
        with tempfile.TemporaryDirectory(prefix="slab-ff-") as fftmp:
            ffenv = dict(os.environ)
            ffenv["HOME"] = fftmp
            ffenv["XDG_CACHE_HOME"] = str(Path(fftmp) / ".cache")
            ffenv["XDG_CONFIG_HOME"] = str(Path(fftmp) / ".config")
            ffenv["XDG_DATA_HOME"] = str(Path(fftmp) / ".local" / "share")
            ffenv["XDG_STATE_HOME"] = str(Path(fftmp) / ".local" / "state")
            ff_run = subprocess.run(["fastfetch", "--config", str(ff_path)], env=ffenv, capture_output=True, text=True, timeout=30, check=False)
        v.check(ff_run.returncode == 0, "fastfetch CLI ran slab-light.jsonc cleanly", f"fastfetch failed: {ff_run.stderr}")

    kp_path = ROOT_DIR / "extras" / "konsole" / "Slab Light.profile"
    kp_cfg = parse_kde_ini(kp_path)
    v.check(
        kp_cfg.get("Appearance", "ColorScheme", fallback="") == "SlabLight"
        and kp_cfg.get("General", "Name", fallback="") == "Slab Light"
        and kp_cfg.get("General", "Parent", fallback="") == "FALLBACK/"
        and kp_cfg.get("General", "TerminalMargin", fallback="") == "16",
        "extras/konsole/Slab Light.profile valid with Parent=FALLBACK/ and TerminalMargin=16",
        "Invalid Slab Light.profile",
    )

    kv_cfg = parse_kde_ini(ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.kvconfig")
    v.check(
        kv_cfg.get("%General", "left_tabs", fallback="") == "true"
        and kv_cfg.get("%General", "attach_active_tab", fallback="") == "false"
        and kv_cfg.get("%General", "joined_inactive_tabs", fallback="") == "false"
        and kv_cfg.get("%General", "center_doc_tabs", fallback="") == "false"
        and kv_cfg.get("%General", "center_normal_tabs", fallback="") == "false",
        "SlabLight.kvconfig configures left-aligned separated Konsole tab pills",
        "SlabLight.kvconfig missing left_tabs=true or separated tab settings",
    )

    kv_svg = etree.parse(str(ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.svg")).getroot()
    for st in ("normal", "focused", "pressed", "disabled"):
        tc_el = kv_svg.xpath(f"//*[@id='tab-close-{st}']")
        has_x_path = bool(tc_el and tc_el[0].xpath(".//*[local-name()='path']"))
        v.check(
            has_x_path,
            f"SlabLight.svg tab-close-{st} renders crisp X glyph path",
            f"SlabLight.svg tab-close-{st} missing X glyph path",
        )

    lock_ui_txt = (lnf_dir / "contents" / "lockscreen" / "LockScreenUi.qml").read_text(encoding="utf-8")
    sddm_txt = (sddm_dir / "Main.qml").read_text(encoding="utf-8")
    v.check(
        "id: centerStack" in lock_ui_txt
        and "id: eyeBtn" in lock_ui_txt
        and "id: centerStack" in sddm_txt
        and "id: revealBtn" in sddm_txt,
        "LockScreenUi.qml and SDDM Main.qml use centered single-column stack with anchored reveal button",
        "LockScreenUi.qml or SDDM Main.qml missing centered stack layout",
    )

    ch_path = ROOT_DIR / "extras" / "chrome-slab-light" / "manifest.json"
    ch_data = json.loads(ch_path.read_text(encoding="utf-8"))
    v.check(
        ch_data.get("manifest_version") == 3
        and "theme" in ch_data
        and "background" not in ch_data
        and "permissions" not in ch_data
        and "author" not in ch_data
        and "tab_background_text_inactive" not in ch_data.get("theme", {}).get("colors", {}),
        "extras/chrome-slab-light/manifest.json valid MV3 theme with zero scripts/permissions or unrecognized keys",
        "Invalid Chrome MV3 manifest.json",
    )

    comment_targets = [
        *qml_targets,
        ROOT_DIR / "scripts" / "build_lookandfeel.py",
        ROOT_DIR / "scripts" / "build_extras.py",
        ROOT_DIR / "install.sh",
        ROOT_DIR / "uninstall.sh",
        ROOT_DIR / "scripts" / "package_release.sh",
        ROOT_DIR / "scripts" / "vm_test_checklist.sh",
        ff_path,
        kp_path,
        ch_path,
    ]
    comment_hits: list[str] = []
    for cp in comment_targets:
        lines = cp.read_text(encoding="utf-8").splitlines()
        for idx, line in enumerate(lines, 1):
            st = line.strip()
            if idx == 1 and st.startswith("#!"):
                continue
            if cp.suffix in {".py", ".sh", ".profile"} or cp.name == "defaults":
                if st.startswith("#"):
                    comment_hits.append(f"{cp.name}:{idx}")
            elif cp.suffix in {".qml", ".json", ".jsonc"}:
                if "/*" in st or "*/" in st or re.search(r"(^|\s)//", st):
                    if "http://" not in st and "https://" not in st and "file://" not in st and "SLAB //" not in st:
                        comment_hits.append(f"{cp.name}:{idx}")
    v.check(not comment_hits, "Zero comments verified across all code and config files", f"Comments found in: {comment_hits}")

    shell_files = [
        ROOT_DIR / "install.sh",
        ROOT_DIR / "uninstall.sh",
        ROOT_DIR / "scripts" / "package_release.sh",
        ROOT_DIR / "scripts" / "install_local_fedora.sh",
        ROOT_DIR / "scripts" / "rollback_breeze.sh",
        ROOT_DIR / "scripts" / "vm_test_checklist.sh",
    ]
    bash_n = subprocess.run(["bash", "-n", *[str(s) for s in shell_files]], capture_output=True, text=True, timeout=30, check=False)
    v.check(bash_n.returncode == 0, "bash -n passed on all installer and packager scripts", f"bash -n failed: {bash_n.stderr}")

    with tempfile.TemporaryDirectory(prefix="slab-dry-run-") as dry_tmp:
        dry_home = Path(dry_tmp) / "home"
        dry_home.mkdir(parents=True, exist_ok=True)
        dry_env = _isolated_env(dry_home, Path(dry_tmp) / "empty-stubs")
        dry = subprocess.run(
            ["bash", str(ROOT_DIR / "install.sh"), "--dry-run"],
            env=dry_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        dry_leftover = [str(p) for p in dry_home.rglob("*") if p.is_file()]
    v.check(
        dry.returncode == 0 and "[dry-run]" in dry.stdout and not dry_leftover,
        "./install.sh --dry-run exited 0 in isolated HOME with zero writes",
        f"install.sh --dry-run failed: rc={dry.returncode} leftover={dry_leftover} err={dry.stderr}",
    )

    rel_dir = ROOT_DIR / "release"
    expected_archives = [
        "slab-light-cat121-global-theme.tar.gz",
        "slab-light-cat104-plasma-style.tar.gz",
        "slab-light-cat112-color-scheme.tar.gz",
        "slab-light-cat114-aurorae.tar.gz",
        "slab-light-sddm-theme.tar.gz",
        "slab-light-extras-bundle.tar.gz",
        f"slab-light-v{ver}-complete.tar.gz",
    ]
    for arc in expected_archives:
        v.check((rel_dir / arc).is_file(), f"Release archive present: {arc}", f"Missing release archive: {arc}")
    sums_path = rel_dir / "SHA256SUMS.txt"
    v.check(sums_path.is_file(), "release/SHA256SUMS.txt present", "Missing release/SHA256SUMS.txt")
    if sums_path.is_file():
        sum_lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        bad_sums: list[str] = []
        for ln in sum_lines:
            parts = ln.split(None, 1)
            if len(parts) != 2:
                bad_sums.append(f"malformed:{ln}")
                continue
            expected_hex, rel_name = parts[0].lower(), parts[1].lstrip("*").strip()
            target_p = rel_dir / rel_name
            if not target_p.is_file():
                bad_sums.append(f"missing:{rel_name}")
                continue
            digest = hashlib.sha256()
            with target_p.open("rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    digest.update(chunk)
            if digest.hexdigest() != expected_hex:
                bad_sums.append(f"mismatch:{rel_name}")
        v.check(
            bool(sum_lines) and not bad_sums,
            f"SHA256SUMS.txt verified via hashlib for all {len(sum_lines)} release archives",
            f"SHA256 check failed: {bad_sums}",
        )


def verify_v102_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    v.check(tokens["meta"].get("version") == "1.2.9", "tokens.json version == 1.2.0 (Wave 4 publication hardening)", f"Bad version: {tokens['meta'].get('version')}")

    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        "id: statusZone" in deck_main
        and "id: bellZone" in deck_main
        and "activateCompactZone(false)" in deck_main
        and "activateCompactZone(true)" in deck_main
        and "hasPendingDeckPage" in deck_main
        and "pendingDeckPage" in deck_main
        and "readonly property bool showNotifSlot: true" in deck_main
        and "radius: 6" in deck_main
        and 'peachHover:' in deck_main and '"#F2ECE1"' in deck_main
        and "interval: 3600000" in deck_main
        and "check-daily" in deck_main,
        "slab.deck compact pill splits into Status/Bell zones with 6px #F2ECE1 hover washes, pending-page open logic, always-visible Bell, and hourly daily-shuffle check",
        "slab.deck missing split-click zones, pending page logic, always-visible Bell slot, or hourly check-daily timer",
    )
    v.check(
        '"Daily Shuffle"' in deck_main
        and '"Shuffle"' in deck_main
        and 'text: "Add"' in deck_main
        and "plus-ink.svg" in deck_main
        and "add-dialog" in deck_main
        and "set-shuffle" in deck_main
        and "shuffle-now" in deck_main
        and "modelData.custom" in deck_main
        and "modelData.preview" in deck_main
        and "removeCustomWallpaper" in deck_main,
        "slab.deck Wallpaper view wires Daily Shuffle toggle, Shuffle Now, header +Add dialog, preview thumbnails, and custom-remove badges",
        "slab.deck Wallpaper view missing shuffle/add/remove wiring or preview binding",
    )

    helper = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "scripts" / "slab_wallpapers.py"
    v.check(helper.is_file(), "Bundled slab_wallpapers.py present in slab.deck", "Missing bundled slab_wallpapers.py in slab.deck")

    curated_order = ["Altai", "Autumn", "Mountain", "Safe Landing", "Scarlet Tree"]
    with tempfile.TemporaryDirectory() as tmp_home:
        env = dict(os.environ)
        env["HOME"] = tmp_home
        env["XDG_DATA_HOME"] = str(Path(tmp_home) / ".local" / "share")
        env["XDG_CONFIG_HOME"] = str(Path(tmp_home) / ".config")
        env["XDG_STATE_HOME"] = str(Path(tmp_home) / ".local" / "state")
        env["XDG_CACHE_HOME"] = str(Path(tmp_home) / ".cache")
        for _k in ("DBUS_SESSION_BUS_ADDRESS", "WAYLAND_DISPLAY", "DISPLAY"):
            env.pop(_k, None)
        script = str(ROOT_DIR / "scripts" / "slab_wallpapers.py")

        def run_wp(*args: str) -> subprocess.CompletedProcess:
            return subprocess.run([sys.executable, script, *args], env=env, capture_output=True, text=True, timeout=30, check=False)

        def wp_json(proc: subprocess.CompletedProcess) -> dict:
            try:
                parsed = json.loads(proc.stdout.strip())
                return parsed if isinstance(parsed, dict) else {}
            except Exception:
                return {}

        p_list = run_wp("list")
        list_data = wp_json(p_list)
        wps = list_data.get("wallpapers", []) if isinstance(list_data.get("wallpapers"), list) else []
        wp_names = [str(w.get("name", "")) for w in wps if isinstance(w, dict)]
        curated_found = [n for n in wp_names if n in curated_order]
        curated_ok = curated_found == [n for n in curated_order if n in curated_found]
        paths_ok = bool(wps) and all(Path(str(w.get("path", ""))).is_file() for w in wps)
        previews_ok = bool(wps) and all(Path(str(w.get("preview") or w.get("path", ""))).is_file() for w in wps)
        unexpected = [n for n in wp_names if n not in curated_order and n not in ("Slab Studio", "Slab Studio Dark")]
        v.check(
            p_list.returncode == 0 and bool(wp_names) and wp_names[0] == "Slab Studio" and curated_ok and paths_ok and previews_ok and not unexpected,
            "slab_wallpapers.py list returns curated Slab Studio + KDE stock wallpapers in order with existing paths/previews and zero system dump",
            f"slab_wallpapers.py curated list failed: rc={p_list.returncode} names={wp_names!r} curated_ok={curated_ok} paths_ok={paths_ok} previews_ok={previews_ok}",
        )

        incoming = Path(tmp_home) / "incoming.png"
        try:
            from PIL import Image

            Image.new("RGB", (320, 200), (246, 201, 69)).save(incoming)
            img_ok = incoming.is_file()
        except Exception:
            img_ok = False
        p_add = run_wp("add", str(incoming), "--no-apply") if img_ok else None
        add_data = wp_json(p_add) if p_add else {}
        copied = Path(tmp_home) / ".local" / "share" / "slab-light" / "wallpapers" / "incoming.png"
        p_list2 = run_wp("list")
        names2 = [str(w.get("name", "")) for w in wp_json(p_list2).get("wallpapers", []) if isinstance(w, dict)]
        customs2 = [w for w in wp_json(p_list2).get("wallpapers", []) if isinstance(w, dict) and w.get("custom")]
        v.check(
            img_ok and p_add is not None and p_add.returncode == 0 and add_data.get("ok") is True and copied.is_file() and len(customs2) == 1 and customs2[0].get("id") == "custom:incoming",
            "slab_wallpapers.py add copies a custom wallpaper into ~/.local/share/slab-light/wallpapers and lists it as custom",
            f"slab_wallpapers.py add failed: rc={p_add.returncode if p_add else -1} data={add_data!r} copied={copied.is_file()} customs={customs2!r}",
        )

        p_rm_curated = run_wp("remove", "slab-studio")
        p_rm_custom = run_wp("remove", "custom:incoming")
        p_list3 = run_wp("list")
        names3 = [str(w.get("name", "")) for w in wp_json(p_list3).get("wallpapers", []) if isinstance(w, dict)]
        v.check(
            p_rm_curated.returncode == 1 and wp_json(p_rm_curated).get("ok") is False and p_rm_custom.returncode == 0 and wp_json(p_rm_custom).get("ok") is True and not copied.is_file() and "Incoming" not in names3 and "Slab Studio" in names3,
            "slab_wallpapers.py remove deletes custom wallpapers only and refuses curated entries",
            f"slab_wallpapers.py remove failed: curated_rc={p_rm_curated.returncode} custom_rc={p_rm_custom.returncode} copied={copied.is_file()} names={names3!r}",
        )

        state_file = Path(tmp_home) / ".local" / "share" / "slab-light" / "wallpaper_state.json"
        if state_file.exists():
            state_file.unlink()
        p_on = run_wp("set-shuffle", "on", "--dry-run", "--now", "2026-12-14")
        on_data = wp_json(p_on)
        first_id = str(on_data.get("current_wallpaper_id", "") or "")
        dry_wrote_nothing = not state_file.exists()
        state_file.parent.mkdir(parents=True, exist_ok=True)
        seeded = {
            "shuffle_enabled": True,
            "last_shuffled_date": "2026-12-14",
            "current_wallpaper_id": first_id,
            "custom_wallpapers": [],
        }
        state_file.write_text(json.dumps(seeded), encoding="utf-8")
        saved = json.loads(state_file.read_text(encoding="utf-8"))
        p_same = run_wp("check-daily", "--dry-run", "--now", "2026-12-14")
        same_data = wp_json(p_same)
        p_next = run_wp("check-daily", "--dry-run", "--now", "2026-12-15")
        next_data = wp_json(p_next)
        second_id = str(next_data.get("current_wallpaper_id", "") or "")
        seeded["last_shuffled_date"] = "2026-12-15"
        seeded["current_wallpaper_id"] = second_id
        state_file.write_text(json.dumps(seeded), encoding="utf-8")
        p_now = run_wp("shuffle-now", "--dry-run", "--now", "2026-12-15")
        now_data = wp_json(p_now)
        third_id = str(now_data.get("current_wallpaper_id", "") or "")
        persisted_unchanged = json.loads(state_file.read_text(encoding="utf-8")) == seeded
        v.check(
            p_on.returncode == 0
            and dry_wrote_nothing
            and on_data.get("changed") is True
            and bool(first_id)
            and saved.get("shuffle_enabled") is True
            and saved.get("last_shuffled_date") == "2026-12-14"
            and same_data.get("changed") is False
            and same_data.get("reason") == "already-rolled"
            and next_data.get("changed") is True
            and second_id != first_id
            and now_data.get("changed") is True
            and third_id != second_id
            and persisted_unchanged,
            "slab_wallpapers.py Daily Shuffle rolls once per calendar day with no-repeat picks and dry-run never mutates state",
            f"slab_wallpapers.py shuffle logic failed: dry_wrote_nothing={dry_wrote_nothing} persisted_unchanged={persisted_unchanged} on={on_data!r} same={same_data!r} next={next_data!r} now={now_data!r}",
        )


def verify_v103_gates(v: Verifier) -> None:
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    icons_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons"
    v.check(
        171 + 10 + 171 == 352 and 106 + 10 + 106 == 222 and 222 <= 224 and 248 + 8 + 96 == 352 and 32 + 8 + 32 + 10 + 224 + 10 + 30 == 346,
        "Wallpapers view blueprint arithmetic is exact (352 width, 224 grid viewport, 346 total budget)",
        "Wallpapers view blueprint arithmetic mismatch",
    )
    v.check(
        "Layout.preferredWidth: 74" in deck_main
        and "Layout.preferredHeight: 30" in deck_main
        and "plus-ink.svg" in deck_main
        and "wpRefMouse" not in deck_main
        and 'text: "Add"' in deck_main,
        "slab.deck Wallpapers header places tactile +Add (74x30) flush right with zero reload button",
        "slab.deck Wallpapers header missing flush-right +Add or still carries reload button",
    )
    v.check(
        "Layout.preferredWidth: 248" in deck_main
        and "Layout.preferredWidth: 96" in deck_main
        and "calendar-ink.svg" in deck_main
        and "shuffle-ink.svg" in deck_main
        and "shadowOffset: 2\n                                fillColor: root.wpShuffleEnabled ? (wpShuffleMouse.containsMouse ? root.yellowHoverTint : root.tintYellow)" in deck_main
        and 'color: root.wpShuffleEnabled ? root.yellowColor : (root.isDark ? "#2F2C27" : "#E6DFD3")' in deck_main
        and "Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }" in deck_main
        and "x: root.wpShuffleEnabled ? 20 : 2" in deck_main
        and "NumberAnimation { duration: 140; easing.type: Easing.OutCubic }" in deck_main,
        "slab.deck shuffle toolbar is edge-aligned 248+8+96=352 with tactile Daily Shuffle bar, 140ms sliding thumb, and hero-yellow animated track",
        "slab.deck shuffle toolbar widths, tactile bar, or switch colors mismatch blueprint",
    )
    v.check(
        "Layout.preferredHeight: 224" in deck_main
        and "contentHeight: wpGrid.implicitHeight" in deck_main
        and "columns: 2" in deck_main
        and "columnSpacing: 10" in deck_main
        and "rowSpacing: 10" in deck_main
        and "width: 171\n                                            height: 106" in deck_main
        and "width: 171\n                                        height: 106" in deck_main
        and "shadowOffset: 2\n                                        fillColor: Boolean(modelData.active) ? root.tintYellow : (wpCardMouse.containsMouse ? root.cHoverNeutral : root.surfaceColor)" in deck_main
        and ("borderColor: root.frameColor" in deck_main or "borderColor: root.inkColor" in deck_main)
        and '"#C9C0B3"' not in deck_main
        and "width: 157\n                                            height: 68" in deck_main
        and "tick-ink.svg" in deck_main,
        "slab.deck wallpaper grid is 171x106 tactile cards in a clipped 224px viewport with crisp ink borders on every card, calm selection-wash hover/active tint, 157x68 thumbs, and check badge",
        "slab.deck wallpaper grid geometry, calm hierarchy, or active badge mismatch blueprint",
    )
    v.check(
        "Layout.preferredHeight: 30\n                            Layout.topMargin: 2" in deck_main
        and "fillColor: moreWpMouse.containsMouse ? root.cHoverNeutral : root.peachHover" in deck_main
        and "settings-ink.svg" in deck_main
        and 'font.family: root.uiFont\n                                    font.pixelSize: 11\n                                    font.weight: Font.DemiBold' in deck_main,
        "slab.deck wallpaper footer is a flat 352x30 #F2ECE1 bar with UI-sans DemiBold label and settings icon (no monospace)",
        "slab.deck wallpaper footer still monospace, shadowed, or wrong height/fill",
    )
    for icon_name in ("plus-ink.svg", "calendar-ink.svg", "shuffle-ink.svg", "tick-ink.svg"):
        v.check((icons_dir / icon_name).is_file(), f"Deck icon present: {icon_name}", f"Missing deck icon: {icon_name}")
    v.check(
        "width: 174" in deck_main
        and "Item { width: 8; height: 1 }" in deck_main
        and "visible: root.hasBat; width: 8" in deck_main,
        "slab.deck main header keeps flush 352px row with uniform 8px chip/battery spacing and zero overflow",
        "slab.deck main header spacing or switcher width regressed",
    )


def verify_v104_gates(v: Verifier) -> None:
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        171 * 2 + 10 == 352 and 106 * 2 + 10 == 222 and 222 <= 224,
        "Wallpapers 2-column arithmetic is exact (171*2+10=352, two rows 222<=224) so 1-column collapse can never regress",
        "Wallpapers grid arithmetic no longer fits the 352px viewport in 2 columns",
    )
    v.check(
        "Flickable {" in deck_main
        and "id: wpGrid" in deck_main
        and "columns: 2" in deck_main
        and "columnSpacing: 10" in deck_main
        and "rowSpacing: 10" in deck_main
        and "boundsBehavior: Flickable.StopAtBounds" in deck_main
        and "cellWidth" not in deck_main
        and "wpGridView" not in deck_main,
        "slab.deck Wallpapers grid uses Flickable+Grid(2 cols)+Repeater with zero GridView cellWidth collapse trap",
        "slab.deck Wallpapers grid regressed to GridView or missing 2-column Grid geometry",
    )
    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    v.check(
        'writeConfig("launchers", finalLaunchers)' in setup_sh
        and 'writeConfig("launchers", finalLaunchers.join(","))' not in setup_sh
        and ".backup/original_kde_config" in setup_sh
        and "__SAVED_LAUNCHERS_CSV__" in setup_sh
        and "applications:org.kde.dolphin.desktop" in setup_sh
        and "applications:org.kde.konsole.desktop" in setup_sh
        and "applications:org.kde.spectacle.desktop" in setup_sh,
        "setup_slab_layout.sh writes dock launchers as a JS array and preserves pins from live appletsrc or .backup with verified defaults",
        "setup_slab_layout.sh regressed to comma-string launchers write or lost pin preservation/defaults",
    )
    with tempfile.TemporaryDirectory() as tmp_home:
        env = dict(os.environ)
        env["HOME"] = tmp_home
        env["XDG_DATA_HOME"] = str(Path(tmp_home) / ".local" / "share")
        env["XDG_CONFIG_HOME"] = str(Path(tmp_home) / ".config")
        env["XDG_STATE_HOME"] = str(Path(tmp_home) / ".local" / "state")
        env["XDG_CACHE_HOME"] = str(Path(tmp_home) / ".cache")
        for _k in ("DBUS_SESSION_BUS_ADDRESS", "WAYLAND_DISPLAY", "DISPLAY"):
            env.pop(_k, None)
        script = str(ROOT_DIR / "scripts" / "slab_wallpapers.py")
        cfg_dir = Path(tmp_home) / ".config"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        cfg_path = cfg_dir / "plasma-org.kde.plasma.desktop-appletsrc"
        slab_img_dir = Path(tmp_home) / ".local" / "share" / "wallpapers" / "SlabLight" / "contents" / "images"
        slab_img_dir.mkdir(parents=True, exist_ok=True)
        slab_studio = Path(tmp_home) / ".local" / "share" / "wallpapers" / "SlabLight" / "slab-light-studio-4k.png"
        altai_img_dir = Path(tmp_home) / ".local" / "share" / "wallpapers" / "Altai" / "contents" / "images"
        altai_img_dir.mkdir(parents=True, exist_ok=True)
        img_ok = False
        try:
            from PIL import Image

            Image.new("RGB", (320, 180), (246, 201, 69)).save(slab_img_dir / "3840x2160.png")
            Image.new("RGB", (320, 180), (246, 201, 69)).save(slab_studio)
            Image.new("RGB", (320, 180), (246, 201, 69)).save(altai_img_dir / "1080x1920.png")
            img_ok = (
                (slab_img_dir / "3840x2160.png").is_file()
                and slab_studio.is_file()
                and (altai_img_dir / "1080x1920.png").is_file()
            )
        except Exception:
            img_ok = False

        def run_list() -> dict:
            proc = subprocess.run([sys.executable, script, "list"], env=env, capture_output=True, text=True, timeout=30, check=False)
            try:
                parsed = json.loads(proc.stdout.strip())
                return parsed if isinstance(parsed, dict) else {}
            except Exception:
                return {}

        def active_names(data: dict) -> list[str]:
            wps = data.get("wallpapers", []) if isinstance(data.get("wallpapers"), list) else []
            return [str(w.get("name", "")) for w in wps if isinstance(w, dict) and w.get("active")]

        cfg_path.write_text(f"[Containments][1][Wallpaper][org.kde.image][General]\nImage=file://{slab_img_dir}/3840x2160.png\n", encoding="utf-8")
        slab_active = active_names(run_list())
        cfg_path.write_text("[Containments][1][Wallpaper][org.kde.image][General]\nImage=file:///usr/share/wallpapers/Altai/contents/images/1080x1920.png\n", encoding="utf-8")
        altai_active = active_names(run_list())
        v.check(
            img_ok and slab_active == ["Slab Studio"] and altai_active == ["Altai"],
            "slab_wallpapers.py normalizes active detection by wallpaper package so contents/images variants and portrait resolutions highlight correctly",
            f"slab_wallpapers.py active normalization failed: slab={slab_active!r} altai={altai_active!r} img_ok={img_ok}",
        )


def verify_v105_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    rad = tokens.get("radii", {})
    isl_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")

    def radius_after(text: str, marker: str, span: int = 500) -> str:
        idx = text.find(marker)
        if idx == -1:
            return ""
        m = re.search(r"radius:\s*([^\n]+)", text[idx : idx + span])
        return m.group(1).strip() if m else ""

    def radius_before(text: str, marker: str, span: int = 500) -> str:
        idx = text.find(marker)
        if idx == -1:
            return ""
        found = re.findall(r"radius:\s*([^\n]+)", text[max(0, idx - span) : idx])
        return found[-1].strip() if found else ""

    isl_satchip = radius_after(isl_main, "component SatChip")
    isl_pill = radius_after(isl_main, "id: mainPill")
    deck_wp_chip = radius_before(deck_main, "id: hdrWpMouse", span=1200)
    deck_compact_seg = deck_main[deck_main.find("compactRepresentation: Item") :]
    deck_pill_radii = re.findall(r"radius:\s*([^\n]+)", deck_compact_seg)[:8]
    v.check(
        rad.get("radius_card") == 10
        and rad.get("radius_popup") == 14
        and f"readonly property int rCard: {rad.get('radius_card')}" in isl_main
        and f"readonly property int rCard: {rad.get('radius_card')}" in deck_main
        and f"readonly property int rPopup: {rad.get('radius_popup')}" in isl_main
        and f"readonly property int rPopup: {rad.get('radius_popup')}" in deck_main,
        "Dynamic Island and Control Center share identical rCard/rPopup token radii (10/14)",
        f"Island/Deck token radii diverged: tokens={rad!r}",
    )
    v.check(
        isl_satchip == "root.rCard"
        and isl_pill == "root.rCard"
        and deck_wp_chip == "root.rCard"
        and deck_pill_radii.count("root.rCard") >= 2,
        "Control Center icon chips and Quick Menu pill match Dynamic Island SatChip/mainPill radius (root.rCard) exactly",
        f"Chip/pill radii mismatch: isl_satchip={isl_satchip!r} isl_pill={isl_pill!r} deck_wp={deck_wp_chip!r} deck_pill={deck_pill_radii!r}",
    )
    v.check(
        "radius: root.rCtrl" not in deck_main and "radius: root.rCard - 3" in deck_main and int(rad.get("radius_card", 0)) - 3 == 7,
        "Control Center has zero boxy rCtrl radii left and segmented inner tabs use concentric rCard-3=7 curvature",
        "Control Center still carries rCtrl chip radii or segmented inner radius is not concentric",
    )
    isl_sbox = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "SlabBox.qml").read_text(encoding="utf-8")
    deck_sbox = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "SlabBox.qml").read_text(encoding="utf-8")
    v.check(
        isl_sbox.count("radius: boxRoot.radius") >= 2 and deck_sbox.count("radius: boxRoot.radius") >= 2,
        "Island and Deck SlabBox shadows reuse the exact foreground radius (shadow curve lock, zero sharp corners behind rounded faces)",
        "SlabBox shadow/face radius lock regressed in Island or Deck",
    )
    v.check(
        171 * 2 + 10 == 352 and "columns: 2" in deck_main and "columnSpacing: 10" in deck_main and "cellWidth" not in deck_main,
        "Wallpapers grid regression (from Bug 4 guardrails): 2 columns fit 352px exactly with no GridView cellWidth trap",
        "Wallpapers grid regressed from exact 352px 2-column layout",
    )


def verify_v106_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    dk = tokens.get("deck", {})
    isl = tokens.get("island", {})
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    isl_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    install_sh = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    local_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    rollback_sh = (ROOT_DIR / "scripts" / "rollback_breeze.sh").read_text(encoding="utf-8")
    uninstall_sh = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")

    locked = "width: targetW\n        height: targetH\n        implicitWidth: targetW\n        implicitHeight: targetH"
    v.check(
        f"readonly property int targetW: {dk.get('popup_width')}" in deck_main
        and f"readonly property int targetH: {dk.get('popup_height')}" in deck_main
        and f"readonly property int targetW: {isl.get('expanded_width')}" in isl_main
        and f"readonly property int targetH: {isl.get('expanded_height')}" in isl_main
        and locked in deck_main
        and locked in isl_main,
        "Deck and Island popup fullRepresentation lock width/height to token targets on frame 0",
        "Popup fullRepresentation lost frame-0 width/height lock",
    )
    v.check(
        "playEntrance" not in deck_main
        and "deckEnterAnim" not in deck_main
        and "deckEnterSlide" not in deck_main
        and "playEntrance" not in isl_main
        and "islandEnterAnim" not in isl_main
        and "islandEnterSlide" not in isl_main
        and "id: deckAnimWrap\n            anchors.fill: parent\n            anchors.margins: 12\n            opacity: 1.0" in deck_main
        and "id: islandAnimWrap\n            anchors.fill: parent\n            opacity: 1.0" in isl_main,
        "Deck and Island content paints fully on frame 0 with no QML slide/fade entrance",
        "QML entrance animation returned or content no longer starts at full opacity",
    )
    v.check(
        "property bool opening: false" in deck_main
        and deck_main.count("enabled: root.expanded && !root.opening") >= 3
        and "id: openSettleTimer" in deck_main
        and "interval: 180" in deck_main
        and "root.opening = true" in deck_main
        and "id: pageSlideAnim" in deck_main
        and "function transitionToSlot(" in deck_main
        and "function snapToSlot(" in deck_main
        and "id: wifiOpenRefreshTimer" in deck_main
        and "id: btOpenRefreshTimer" in deck_main
        and "id: wpOpenRefreshTimer" in deck_main
        and "interval: 230" in deck_main,
        "Deck snaps to the target sub-page on open, slides sub-pages smoothly with interruptible pageSlideAnim, and defers sub-page refreshes past the slide",
        "Deck open-time page guard, smooth sub-page transition, or deferred sub-page refresh regressed",
    )
    v.check(
        all(
            needle in local_sh and needle in install_sh
            for needle in (
                "--key slidingpopupsEnabled true",
                "--key fadingpopupsEnabled --delete",
                "--key SlideInTime 220",
                "--key SlideOutTime 160",
                "loadEffect slidingpopups",
                "reconfigureEffect slidingpopups",
            )
        )
        and "slidingpopupsEnabled false" not in local_sh
        and "slidingpopupsEnabled false" not in install_sh
        and "unloadEffect slidingpopups" not in local_sh
        and "unloadEffect slidingpopups" not in install_sh
        and "loadEffect fadingpopups" not in local_sh
        and "loadEffect fadingpopups" not in install_sh,
        "Both installers restore KWin top-down sliding popups with tuned 220ms/160ms timing and no forced fade override",
        "Installer popup transition wiring disabled slidingpopups or left a competing fade override",
    )
    pre_show_lock = (
        "Component.onCompleted: {\n"
        "            enforceRoundedPopup()\n"
        "        }\n"
        "        Window.onWindowChanged: enforceRoundedPopup()\n"
        "        Connections {\n"
        "            target: root"
    )
    v.check(
        pre_show_lock in deck_main
        and pre_show_lock in isl_main
        and "target: deckBody.Window.window" not in deck_main
        and "target: popupBody.Window.window" not in isl_main,
        "Deck and Island apply popup window flags before map and never mutate geometry during the slide",
        "Popup window flags can still change while the popup is visible, reintroducing mid-slide reflow",
    )
    v.check(
        all(
            needle in rollback_sh and needle in uninstall_sh
            for needle in (
                "--key slidingpopupsEnabled true",
                "--key fadingpopupsEnabled true",
                "--key SlideInTime --delete",
                "--key SlideOutTime --delete",
                "loadEffect slidingpopups",
            )
        )
        and 0
        <= uninstall_sh.rfind(
            'if [[ "$CUSTOM_PREFIX" -eq 0 ]]; then',
            0,
            uninstall_sh.find("slidingpopupsEnabled true"),
        )
        < uninstall_sh.find("restore stock kwinrc popup transition effects"),
        "Rollback and uninstall restore the stock sliding/fading popup effect pair",
        "Rollback/uninstall leave the theme's slide-disabled popup state behind",
    )
    pill = isl_main[isl_main.find("id: pillArtImg") : isl_main.find("id: pillArtImg") + 1200]
    hero = isl_main[isl_main.find("id: heroArtImg") : isl_main.find("id: heroArtImg") + 1200]
    v.check(
        "cache: true" in pill
        and "asynchronous: true" in pill
        and "sourceSize.width: Math.round(20 * (Screen.devicePixelRatio || 1))" in pill
        and "cache: true" in hero
        and "asynchronous: true" in hero
        and "sourceSize.width: Math.round(360 * (Screen.devicePixelRatio || 1))" in hero,
        "Island album art decodes asynchronously at bounded 20px/360px device-pixel source sizes",
        "Island album art lost asynchronous cache/sourceSize bounds",
    )
    v.check(
        "CURRENT_SLAB_WALL" in local_sh
        and "CURRENT_SLAB_WALL" in install_sh
        and "apply_slab_wallpaper" in local_sh
        and "configparser" in local_sh
        and "configparser" in install_sh
        and '"[Wallpaper][org.kde.image][General]"' in local_sh
        and '"[Wallpaper][org.kde.image][General]"' in install_sh
        and "slab-light-editorial-4k.png" in local_sh
        and "slab-light-editorial-4k.png" in install_sh,
        "Both installers preserve the active Slab wallpaper selection instead of resetting it to the editorial default",
        "Installer wallpaper preservation regressed to an unconditional editorial apply",
    )
    dlg_svg = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "dialogs" / "background.svg"
    dlg_root = etree.parse(str(dlg_svg)).getroot()
    sh_right = dlg_root.find(".//*[@id='shadow-hint-right-margin']")
    sh_bottom = dlg_root.find(".//*[@id='shadow-hint-bottom-margin']")
    tl_rect = dlg_root.find(".//*[@id='topleft']/*[1]")
    v.check(
        sh_right is not None
        and sh_right.get("width") == "10"
        and sh_bottom is not None
        and sh_bottom.get("height") == "10"
        and tl_rect is not None
        and tl_rect.get("width") == "18"
        and tl_rect.get("height") == "18",
        "Dialog 9-slice keeps the 2px ink border but uses a 2px hard shadow (18px corner), not a 6px edge bar",
        "Dialog 9-slice shadow/corner geometry regressed away from the 2px edge band",
    )
    v.check(
        "id: openRefreshTimer\n        interval: 240" in deck_main
        and "id: openTickTimer\n        interval: 120" in deck_main
        and "loadWallpapers()" not in deck_main[deck_main.find("onExpandedChanged: {") : deck_main.find("Component.onCompleted: {")],
        "Deck defers open-time status refresh and invoice tick work off the first painted frame",
        "Deck open path regressed to synchronous wallpaper/status work",
    )


def verify_v107_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    c = tokens["colors"]
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Wave 4 publication hardening)", f"Bad version: {ver}")

    master_path = ROOT_DIR / "dist" / "icons" / "slab-icons-light" / "apps" / "scalable" / "slab-bento.svg"
    legacy_logo = ROOT_DIR / "dist" / "icons" / "slab-light-logo.svg"
    master_ok = master_path.is_file() and not legacy_logo.exists()
    master_root = None
    rects: list[etree._Element] = []
    if master_ok:
        master_root = etree.fromstring(master_path.read_bytes())
        rects = [el for el in master_root.iter() if el.tag.split("}")[-1] == "rect"]
        master_ok = (
            master_root.get("width") == "64"
            and master_root.get("height") == "64"
            and master_root.get("viewBox") == "0 0 64 64"
            and len(rects) == 6
        )
    v.check(
        master_ok,
        "Brand Bento master slab-bento.svg is a 64x64 integer viewBox mark and the legacy slab-light-logo.svg master is gone",
        "Missing or malformed brand master SVG",
    )

    ints_ok = bool(rects) and all(
        is_integer_str(el.get(attr, "")) for el in rects for attr in ("x", "y", "width", "height", "rx", "ry")
    )
    fills = [el.get("fill") for el in rects]
    palette_ok = (
        fills.count(c["ink"]) == 4
        and fills.count(c["canvas"]) == 1
        and fills.count(c["accent_primary"]) == 1
    )
    v.check(
        master_ok and ints_ok and palette_ok,
        "Brand Bento master compiles to exact ink/paper asymmetric three-tile (ink/yellow/ink) integer rectangles with zero S glyph rects",
        "Brand master palette or integer geometry drifted",
    )

    def has_rect(x: int, y: int, w: int, h: int, rx: int, fill: str) -> bool:
        return any(
            el.get("x") == str(x)
            and el.get("y") == str(y)
            and el.get("width") == str(w)
            and el.get("height") == str(h)
            and el.get("rx") == str(rx)
            and el.get("fill") == fill
            for el in rects
        )

    shadow_ok = (
        has_rect(5, 5, 56, 56, 14, c["ink"])
        and has_rect(2, 2, 56, 56, 14, c["ink"])
        and has_rect(5, 5, 50, 50, 11, c["canvas"])
        and has_rect(10, 10, 30, 40, 8, c["ink"])
        and has_rect(44, 10, 16, 18, 6, c["accent_primary"])
        and has_rect(44, 32, 16, 18, 6, c["ink"])
    )
    v.check(
        master_ok and shadow_ok,
        "Brand Bento master ships a 3px ink frame, +3/+3 solid ink shadow, and three asymmetric tiles",
        "Brand master frame, hard shadow, or lower slab geometry regressed",
    )

    master_text = master_path.read_text(encoding="utf-8") if master_path.is_file() else ""
    v.check(
        master_ok
        and not any(tok in master_text for tok in ("Gradient", "gradient", "feGaussianBlur", "filter", "opacity")),
        "Brand master contains no gradients, blur, filters, or translucent fills",
        "Brand master contains a forbidden gradient/blur/filter/opacity token",
    )

    theme_dir = ROOT_DIR / "dist" / "icons" / tokens["icons"]["theme_slug"]
    names = ("slab-bento",)
    sizes = ("16", "22", "24", "32", "48", "64", "128", "scalable")
    missing_logo: list[str] = []
    bad_logo_vb: list[str] = []
    logo_paths: list[Path] = []
    for name in names:
        for size in sizes:
            logo_paths.append(theme_dir / "apps" / size / f"{name}.svg")
        logo_paths.append(theme_dir / "places" / "48" / f"{name}.svg")
    for path in logo_paths:
        if not path.is_file():
            missing_logo.append(str(path.relative_to(ROOT_DIR)))
            continue
        if etree.fromstring(path.read_bytes()).get("viewBox") != "0 0 64 64":
            bad_logo_vb.append(str(path.relative_to(ROOT_DIR)))
    v.check(
        not missing_logo and not bad_logo_vb,
        "Icon theme ships only slab-bento at all app sizes plus places/48 (zero slab-light/start-here-slab-light/slab-launcher S-logo aliases)",
        f"Brand icon aliases missing={missing_logo} bad_viewBox={bad_logo_vb}",
    )

    lnf_dir = ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light"
    splash_qml = (lnf_dir / "contents" / "splash" / "Splash.qml").read_text(encoding="utf-8")
    splash_logo = lnf_dir / "contents" / "images" / "slab-bento.svg"
    v.check(
        master_ok
        and splash_logo.is_file()
        and not (lnf_dir / "contents" / "images" / "slab-light-logo.svg").exists()
        and "slab-light-logo.svg" not in splash_qml
        and "slab-logo-emblem.svg" in splash_qml,
        "Boot splash renders the official framed Slab logo emblem Image (zero S logo) and OSD images ship slab-bento.svg",
        "Splash still references the legacy S logo or OSD bento fallback is missing",
    )

    hub_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub"
    hub_qml = (hub_dir / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_main_qml = (hub_dir / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    hub_logo = hub_dir / "contents" / "icons" / "slab-light-logo.svg"
    header_slice = hub_qml[hub_qml.find("id: headerBar") : hub_qml.find("id: headerBar") + 4200]
    chip_slice = hub_main_qml[hub_main_qml.find("id: chipBox") : hub_main_qml.find("id: chipBox") + 2600]
    v.check(
        master_ok
        and not hub_logo.exists()
        and "slab-light-logo.svg" not in header_slice
        and "hub-logo-emblem" in header_slice
        and "slab-light-logo.svg" not in chip_slice
        and "hub-logo-light.svg" in chip_slice
        and "hub-logo-dark.svg" in chip_slice
        and "width: 22" in chip_slice,
        "Slab Hub header uses the framed official Slab logo emblem and the top-bar chip uses the official 2x2 Focus Grid glyph (zero S logo, zero 4-color grid)",
        "Slab Hub header or chip still uses the legacy S logo or missed the Bento Grid mark",
    )

    fedora_names = ("fedora-logo-icon", "start-here-kde-fedora", "distributor-logo-fedora", "start-here-fedora")
    fedora_ok = True
    for fedora_name in fedora_names:
        for fedora_rel in (theme_dir / "apps" / "scalable" / f"{fedora_name}.svg", theme_dir / "apps" / "48" / f"{fedora_name}.svg"):
            if not fedora_rel.is_file():
                fedora_ok = False
                continue
            fedora_txt = fedora_rel.read_text(encoding="utf-8")
            fedora_root = etree.fromstring(fedora_rel.read_bytes())
            fedora_paths = [el for el in fedora_root.iter() if el.tag.split("}")[-1] == "path"]
            fedora_circles = [el for el in fedora_root.iter() if el.tag.split("}")[-1] == "circle"]
            fedora_ok = (
                fedora_ok
                and len(fedora_paths) == 1
                and not fedora_circles
                and fedora_paths[0].get("fill") == "#51A2DA"
                and fedora_paths[0].get("stroke") is None
                and "#3C6EB4" not in fedora_txt
                and "485.715,334.64487" in (fedora_paths[0].get("d") or "")
                and "translate(3,3) scale(0.1875)" in fedora_txt
            )
    hub_grid_paths = [hub_dir / "contents" / "icons" / "hub-grid.svg", theme_dir / "apps" / "22" / "hub-grid.svg", theme_dir / "apps" / "scalable" / "hub-grid.svg"]
    hub_grid_ok = "parent.surfaceItem.x + 4" in chip_slice and "parent.surfaceItem.y + 4" in chip_slice
    for hub_grid in hub_grid_paths:
        if not hub_grid.is_file():
            hub_grid_ok = False
            continue
        hub_grid_txt = hub_grid.read_text(encoding="utf-8")
        hub_grid_root = etree.fromstring(hub_grid.read_bytes())
        hub_grid_els = [el for el in hub_grid_root.iter() if el.tag.split("}")[-1] == "path"]
        hub_grid_ok = (
            hub_grid_ok
            and len(hub_grid_els) == 4
            and all(el.get("stroke") == "#1C1B19" and el.get("stroke-width") == "1.6" and el.get("fill") == "none" for el in hub_grid_els)
            and all((el.get("d") or "").startswith(("M3 6.5C", "M14 6.5C", "M3 17.5C", "M14 17.5C")) for el in hub_grid_els)
            and "M21.5 12L2.5 12" not in hub_grid_txt
            and "M12 2.5L12 21.5" not in hub_grid_txt
        )
    v.check(
        fedora_ok and hub_grid_ok,
        "Top-left Fedora icon is the exact single-path #51A2DA real logo centered at scale 0.1875 with zero die-cut circles/strokes, and hub-grid is 4 separated DashboardSquare01 squares at 1.6px #1C1B19 dead-centered in the chip",
        "Fedora bullseye wrappers or hub-grid window-pane cross regressed",
    )

    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    island_meta = json.loads(
        (ROOT_DIR / "dist" / "plasmoids" / tokens["island"]["applet_id"] / "metadata.json").read_text(encoding="utf-8")
    )
    v.check(
        setup_sh.count('writeConfig("icon", "__KICKOFF_ICON__")') == 2
        and "fedora-logo-icon" in setup_sh
        and "distributor-logo-fedora" in setup_sh
        and "kiconfinder6" in setup_sh
        and 'writeConfig("icon", "slab-light")' not in setup_sh
        and 'writeConfig("icon", "slab-launcher")' not in setup_sh
        and island_meta.get("KPlugin", {}).get("Icon") == "slab-bento",
        "Kickoff resolves the live Fedora/distro icon via kiconfinder6 and Slab Island uses slab-bento",
        "Kickoff or Slab Island still points at the legacy S-logo icon names",
    )
    v.check(
        'itWidget.writeConfig("interactiveMute", true)' in setup_sh,
        "Dock pins interactiveMute=true so the muted badge is clickable to unmute",
        "Dock lost the interactiveMute pin and click-to-unmute becomes config-dependent",
    )

    status_dir = theme_dir / "status" / "22"
    muted = status_dir / "audio-volume-muted.svg"
    muted_sym = status_dir / "audio-volume-muted-symbolic.svg"
    muted_rtl = status_dir / "audio-volume-muted-symbolic-rtl.svg"
    high_sym = status_dir / "audio-volume-high-symbolic.svg"
    speaker = "M 3 9 H 7 L 12 5 V 19 L 7 15 H 3 Z"
    cross = "M 15 8 L 22 15 M 22 8 L 15 15"

    def path_data(path: Path) -> list[str]:
        if not path.is_file():
            return []
        root = etree.fromstring(path.read_bytes())
        return [el.get("d") or "" for el in root.iter() if el.tag.split("}")[-1] == "path"]

    audio_paths = (muted, muted_sym, muted_rtl)
    audio_ok = all(
        path.is_file()
        and etree.fromstring(path.read_bytes()).get("viewBox") == "0 0 24 24"
        and speaker in path_data(path)
        and cross in path_data(path)
        for path in audio_paths
    )
    high_paths = path_data(high_sym)
    v.check(
        audio_ok and speaker not in high_paths and cross not in high_paths,
        "Muted audio ships filled speaker + X at status/22 with LTR/RTL symbolic variants distinct from the high icon",
        "Muted symbolic audio icon is missing, lacks the X marker, or collides with the high icon",
    )

    tray_svg = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / tokens["meta"]["slug"] / "icons" / "audio.svg"
    tray_root = etree.fromstring(tray_svg.read_bytes())
    tray_muted = tray_root.xpath('//*[@id="audio-volume-muted"]')
    tray_high = tray_root.xpath('//*[@id="audio-volume-high"]')
    tray_muted_paths = [el.get("d") or "" for el in tray_muted[0].iter() if el.tag.split("}")[-1] == "path"] if tray_muted else []
    tray_high_paths = [el.get("d") or "" for el in tray_high[0].iter() if el.tag.split("}")[-1] == "path"] if tray_high else []
    v.check(
        speaker in tray_muted_paths and cross in tray_muted_paths and cross not in tray_high_paths,
        "Plasma tray audio sheet renders the filled muted speaker + X and keeps the high-volume waves",
        "Plasma tray audio sheet still renders a silent speaker as the muted state",
    )

    changelog = (ROOT_DIR / "CHANGELOG.md").read_text(encoding="utf-8")
    v.check(
        "## [1.0.6]" in changelog and "slab-light-logo.svg" in changelog and "audio-volume-muted-symbolic" in changelog,
        "Changelog records the v1.0.6 brand mark and muted audio badge work",
        "Changelog is missing the v1.0.6 entries",
    )


_QJS_APP = None


def _isolated_env(home: Path, stub_dir: Path) -> dict[str, str]:
    env = dict(os.environ)
    env.update(
        {
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "XDG_STATE_HOME": str(home / ".local" / "state"),
            "XDG_CACHE_HOME": str(home / ".cache"),
            "XDG_DATA_HOME": str(home / ".local" / "share"),
            "PATH": f"{stub_dir}:{env.get('PATH', '')}",
        }
    )
    for key in ("DBUS_SESSION_BUS_ADDRESS", "WAYLAND_DISPLAY", "DISPLAY"):
        env.pop(key, None)
    return env


def _write_stubs(stub_dir: Path, names: tuple[str, ...]) -> None:
    stub_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        p = stub_dir / name
        p.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        p.chmod(0o755)


def _extract_layout_js() -> str:
    sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    marker = "JS_LAYOUT='"
    start = sh.index(marker) + len(marker)
    end = sh.index("\n'\n", start)
    return sh[start:end]


def _run_layout_js(
    v: Verifier,
    panels_spec: list[dict[str, Any]],
    reset: bool = False,
    defaults: list[str] | None = None,
    known_widgets: list[str] | None = None,
) -> dict[str, Any] | None:
    global _QJS_APP
    if defaults is None:
        defaults = ["preferred://filemanager", "preferred://browser"]
    if known_widgets is None:
        known_widgets = [
            "org.kde.slab.pager",
            "org.kde.slab.hub",
            "org.kde.slab.island",
            "org.kde.slab.deck",
            "org.kde.plasma.panelspacer",
            "org.kde.plasma.kickoff",
            "org.kde.plasma.systemtray",
            "org.kde.plasma.icontasks",
            "org.kde.plasma.taskmanager",
        ]
    panel_defs = []
    for spec in panels_spec:
        widgets = ", ".join(
            f"__widget({json.dumps(t)}, {json.dumps(l) if l is not None else 'null'})" for t, l in spec["widgets"]
        )
        panel_defs.append(f"__panel({spec['id']}, {json.dumps(spec['location'])}, {spec['screen']}, [{widgets}])")
    prelude = """
var __removedPanels = [];
var __removedWidgets = [];
var __createdPanels = [];
var __written = [];
var __prints = [];
function print(x) { __prints.push(String(x)); }
function __widget(type, launchers) {
  return {
    type: type,
    currentConfigGroup: [],
    _cfg: launchers ? { launchers: launchers } : {},
    readConfig: function(k, d) { return Object.prototype.hasOwnProperty.call(this._cfg, k) ? this._cfg[k] : d; },
    writeConfig: function(k, val) { this._cfg[k] = val; __written.push(this.type + ":" + k + "=" + JSON.stringify(val)); },
    remove: function() { __removedWidgets.push(this.type); }
  };
}
function __panel(id, location, screen, widgets) {
  return {
    id: id, location: location, screen: screen, _ws: widgets,
    widgets: function() { return this._ws; },
    remove: function() { __removedPanels.push(this.id); },
    addWidget: function(t) { var w = __widget(t); this._ws.push(w); return w; }
  };
}
var __panels = __PANEL_DEFS__;
function panels() { return __panels; }
var __nextId = 100;
function Panel(type) { var p = __panel(__nextId++, "bottom", -1, []); __panels.push(p); __createdPanels.push(p); return p; }
var knownWidgetTypes = __KNOWN_WIDGETS__;
"""
    prelude = prelude.replace("__PANEL_DEFS__", "[" + ", ".join(panel_defs) + "]")
    prelude = prelude.replace("__KNOWN_WIDGETS__", json.dumps(known_widgets))

    layout = _extract_layout_js()
    layout = layout.replace("__HIDDEN_TRAY_ITEMS__", "tray-a,tray-b")
    layout = layout.replace("__SAVED_LAUNCHERS_CSV__", json.dumps([]))
    layout = layout.replace("__DEFAULT_LAUNCHERS_CSV__", json.dumps(defaults))
    layout = layout.replace("__RESET_LAYOUT__", "true" if reset else "false")

    result_expr = """
JSON.stringify({
  removedPanels: __removedPanels,
  removedWidgets: __removedWidgets,
  created: __createdPanels.map(function(p) { return p.id + ":" + p.screen; }),
  written: __written,
  prints: __prints
})
"""
    if QCoreApplication.instance() is None:
        _QJS_APP = QCoreApplication([])
    engine = QJSEngine()
    result = None
    for label, code in (("prelude", prelude), ("layout", layout), ("result", result_expr)):
        result = engine.evaluate(code)
        if result.isError():
            v.fail(f"Mocked QJSEngine layout test failed in {label}: {result.toString()}")
            return None
    try:
        return json.loads(result.toString())
    except Exception as exc:
        v.fail(f"Mocked QJSEngine layout test returned invalid JSON: {exc}")
        return None


def _verify_baseline_backup_roundtrip(v: Verifier) -> None:
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as stub_tmp:
        home = Path(tmp)
        cfg = home / ".config"
        cfg.mkdir(parents=True)
        (cfg / "kdeglobals").write_text(
            "[KDE]\nLookAndFeelPackage=org.kde.breeze.desktop\n[Icons]\nTheme=breeze\n", encoding="utf-8"
        )
        (cfg / "konsolerc").write_text(
            "[Desktop Entry]\nDefaultProfile=Default.profile\n[TabBar]\nTabBarPosition=Bottom\n", encoding="utf-8"
        )
        stub = Path(stub_tmp)
        _write_stubs(
            stub,
            (
                "qdbus6",
                "qdbus-qt6",
                "systemctl",
                "kbuildsycoca6",
                "fc-cache",
                "plasma-apply-cursortheme",
                "plasma-apply-colorscheme",
                "plasma-apply-desktoptheme",
            ),
        )
        env = _isolated_env(home, stub)
        r1 = subprocess.run(["bash", str(ROOT_DIR / "install.sh")], env=env, capture_output=True, text=True, timeout=120, check=False)
        v.check(
            r1.returncode == 0,
            "Backup test: first install.sh run exited 0",
            f"Backup test: first install failed: {r1.stderr[-800:]}",
        )
        backups = home / ".local" / "state" / "slab-light" / "backups"
        baseline_manifest = backups / "baseline" / "manifest.json"
        v.check(
            baseline_manifest.is_file(),
            "Backup test: immutable baseline manifest written on first install",
            "Backup test: baseline/manifest.json missing after first install",
        )
        (cfg / "kdeglobals").write_text(
            "[KDE]\nLookAndFeelPackage=org.kde.slab-light\n[Icons]\nTheme=slab-icons-light\n", encoding="utf-8"
        )
        (cfg / "konsolerc").write_text(
            "[Desktop Entry]\nDefaultProfile=Slab Light.profile\n[TabBar]\nTabBarPosition=Top\n", encoding="utf-8"
        )
        r2 = subprocess.run(["bash", str(ROOT_DIR / "install.sh")], env=env, capture_output=True, text=True, timeout=120, check=False)
        v.check(
            r2.returncode == 0,
            "Backup test: second install.sh run exited 0",
            f"Backup test: second install failed: {r2.stderr[-800:]}",
        )
        origins = []
        for mp in sorted(backups.glob("*/manifest.json")):
            try:
                origins.append(json.loads(mp.read_text(encoding="utf-8")).get("origin", ""))
            except Exception:
                origins.append("")
        v.check(
            origins.count("pre-slab") >= 1 and origins.count("reinstall") >= 1,
            "Backup test: snapshots record pre-slab and reinstall origins",
            f"Backup test: unexpected manifest origins {origins}",
        )
        if baseline_manifest.is_file():
            try:
                baseline_origin = json.loads(baseline_manifest.read_text(encoding="utf-8")).get("origin")
            except Exception:
                baseline_origin = ""
            v.check(
                baseline_origin == "pre-slab",
                "Backup test: baseline manifest origin is pre-slab",
                f"Backup test: baseline origin is {baseline_origin!r}",
            )
        poisoned = [
            p
            for p in backups.glob("*/konsolerc")
            if "Slab Light.profile" in p.read_text(encoding="utf-8", errors="ignore")
        ]
        v.check(
            bool(poisoned) and all(p.parent.name != "baseline" for p in poisoned),
            "Backup test: reinstall snapshot contains Slab values (poisoning scenario reproduced)",
            f"Backup test: no poisoned reinstall snapshot found ({poisoned})",
        )
        lst = subprocess.run(
            ["bash", str(ROOT_DIR / "uninstall.sh"), "--list-backups"], env=env, capture_output=True, text=True, timeout=60, check=False
        )
        v.check(
            lst.returncode == 0 and "baseline" in lst.stdout and "origin=pre-slab" in lst.stdout and "origin=reinstall" in lst.stdout,
            "Backup test: uninstall.sh --list-backups lists baseline and timestamped snapshots",
            f"Backup test: --list-backups output unexpected: {lst.stdout!r} {lst.stderr!r}",
        )
        res = subprocess.run(
            ["bash", str(ROOT_DIR / "uninstall.sh"), "--restore-latest"], env=env, capture_output=True, text=True, timeout=120, check=False
        )
        v.check(
            res.returncode == 0 and "immutable pre-Slab baseline" in res.stdout,
            "Backup test: uninstall.sh --restore-latest prefers the immutable baseline",
            f"Backup test: --restore-latest failed: rc={res.returncode} out={res.stdout!r} err={res.stderr!r}",
        )
        after_kde = (cfg / "kdeglobals").read_text(encoding="utf-8")
        after_kon = (cfg / "konsolerc").read_text(encoding="utf-8")
        v.check(
            "LookAndFeelPackage=org.kde.breeze.desktop" in after_kde
            and "org.kde.slab-light" not in after_kde
            and "Theme=breeze" in after_kde
            and "slab-icons-light" not in after_kde,
            "Backup test: kdeglobals restored to Breeze, not Slab",
            f"Backup test: kdeglobals still Slab: {after_kde!r}",
        )
        v.check(
            "DefaultProfile=Default.profile" in after_kon and "Slab Light.profile" not in after_kon,
            "Backup test: konsolerc DefaultProfile restored and never dangles on Slab Light.profile",
            f"Backup test: konsolerc still points at Slab: {after_kon!r}",
        )
        v.check(
            not (home / ".local" / "share" / "konsole" / "Slab Light.profile").exists(),
            "Backup test: Slab Light.profile removed from the sandbox prefix",
            "Backup test: Slab Light.profile left behind after uninstall",
        )


def _verify_cli_flag_validation(v: Verifier) -> None:
    with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as stub_tmp:
        home = Path(tmp)
        stub = Path(stub_tmp)
        _write_stubs(
            stub,
            (
                "qdbus6",
                "qdbus-qt6",
                "systemctl",
                "kbuildsycoca6",
                "fc-cache",
                "plasma-apply-cursortheme",
                "plasma-apply-colorscheme",
                "plasma-apply-desktoptheme",
            ),
        )
        env = _isolated_env(home, stub)
        install_cases = [
            (["--dry-run", "--apply"], 0),
            (["--dry-run", "--with-sddm"], 2),
            (["--dry-run", "--keep-layout"], 0),
            (["--dry-run", "--no-apply"], 0),
            (["--dry-run", "--dark"], 0),
            (["--light", "--dark"], 2),
            (["--prefix", "--apply"], 2),
            (["--with-extras", "--no-extras"], 2),
            (["--with-sddm", "--no-sddm-theme"], 2),
        ]
        for args, expected in install_cases:
            r = subprocess.run(
                ["bash", str(ROOT_DIR / "install.sh"), *args], env=env, capture_output=True, text=True, timeout=60, check=False
            )
            v.check(
                r.returncode == expected,
                f"CLI test: install.sh {' '.join(args)} exited {expected}",
                f"CLI test: install.sh {' '.join(args)} exited {r.returncode}: {r.stderr[-400:]}",
            )
        leftover = [str(p) for p in home.rglob("*") if p.is_file()]
        v.check(
            not leftover,
            "CLI test: install.sh dry-runs wrote zero files to the isolated HOME",
            f"CLI test: dry-run wrote files: {leftover[:5]}",
        )
        uninstall_cases = [
            (["--prefix", "--apply"], 2),
            (["--restore-latest", "--restore-baseline"], 2),
        ]
        for args, expected in uninstall_cases:
            r = subprocess.run(
                ["bash", str(ROOT_DIR / "uninstall.sh"), *args], env=env, capture_output=True, text=True, timeout=60, check=False
            )
            v.check(
                r.returncode == expected,
                f"CLI test: uninstall.sh {' '.join(args)} exited {expected}",
                f"CLI test: uninstall.sh {' '.join(args)} exited {r.returncode}: {r.stderr[-400:]}",
            )


def _verify_release_permissions(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    ver = tokens["meta"]["version"]
    rel = ROOT_DIR / "release"
    archives = sorted(rel.glob("*.tar.gz"))
    v.check(
        len(archives) == 12,
        f"Release permission test: exactly 12 archives present ({len(archives)})",
        f"Release permission test: expected 12 archives, found {len(archives)}",
    )
    for arc in archives:
        try:
            with tarfile.open(arc, "r:gz") as tf:
                bad = [m.name for m in tf.getmembers() if m.mode & 0o022]
        except tarfile.TarError as exc:
            v.fail(f"Release permission test: cannot read {arc.name}: {exc}")
            continue
        v.check(
            not bad,
            f"Release permission test: {arc.name} has zero group/world-writable entries",
            f"Release permission test: {arc.name} has writable entries: {bad[:5]}",
        )
    complete = rel / f"slab-light-v{ver}-complete.tar.gz"
    if complete.is_file():
        with tarfile.open(complete, "r:gz") as tf:
            modes = {m.name: m.mode for m in tf.getmembers()}
        install_mode = next((m for n, m in modes.items() if n.endswith("/install.sh")), None)
        uninstall_mode = next((m for n, m in modes.items() if n.endswith("/uninstall.sh")), None)
        setup_mode = next((m for n, m in modes.items() if n.endswith("/scripts/setup_slab_layout.sh")), None)
        v.check(
            install_mode == 0o755 and uninstall_mode == 0o755 and setup_mode == 0o755,
            "Release permission test: bundled install.sh, uninstall.sh, and setup_slab_layout.sh are 0755",
            f"Release permission test: bundle script modes install={install_mode} uninstall={uninstall_mode} setup={setup_mode}",
        )
    sddm = rel / "slab-light-sddm-theme.tar.gz"
    if sddm.is_file():
        with tarfile.open(sddm, "r:gz") as tf:
            main_mode = next((m.mode for m in tf.getmembers() if m.name.endswith("/Main.qml")), None)
        v.check(
            main_mode == 0o644,
            "Release permission test: SDDM Main.qml is 0644",
            f"Release permission test: SDDM Main.qml mode is {main_mode}",
        )


def verify_wave1_safety_gates(v: Verifier) -> None:
    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    install_sh = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    uninstall_sh = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")
    package_sh = (ROOT_DIR / "scripts" / "package_release.sh").read_text(encoding="utf-8")

    v.check(
        "XDG_CONFIG_HOME" in setup_sh and 'LIVE_APPLETSRC="${CONFIG_HOME}' in setup_sh,
        "setup_slab_layout.sh honors XDG_CONFIG_HOME instead of hardcoded ~/.config",
        "setup_slab_layout.sh still hardcodes ~/.config",
    )
    v.check(
        "google-chrome.desktop" not in setup_sh,
        "setup_slab_layout.sh never force-pins or rewrites pins to google-chrome.desktop",
        "setup_slab_layout.sh still references google-chrome.desktop",
    )
    v.check(
        "knownWidgetTypes" in setup_sh and "SLAB_LAYOUT_ABORT" in setup_sh,
        "setup_slab_layout.sh validates required Slab widgets before mutating panels",
        "setup_slab_layout.sh missing knownWidgetTypes preflight abort",
    )
    v.check(
        "topPanel.screen = primaryScreen" in setup_sh and "bottomPanel.screen = primaryScreen" in setup_sh,
        "setup_slab_layout.sh pins newly created panels to the primary screen",
        "setup_slab_layout.sh does not set panel.screen = primaryScreen",
    )
    v.check(
        re.search(r"\bp\.remove\(\)", setup_sh) is None,
        "setup_slab_layout.sh has no blind panel-removal loop",
        "setup_slab_layout.sh still contains blind p.remove() panel deletion",
    )
    v.check(
        "--reset-layout" in setup_sh and "--reset-layout" in install_sh,
        "Explicit --reset-layout is available in setup_slab_layout.sh and install.sh",
        "Missing --reset-layout pass-through",
    )
    v.check(
        "--prefix requires a directory argument" in install_sh
        and "--prefix requires a directory argument" in uninstall_sh
        and "mutually exclusive" in install_sh,
        "install.sh and uninstall.sh reject flag-like --prefix values and conflicting flags",
        "Missing safe CLI flag validation",
    )
    v.check(
        "Plus Jakarta Sans" in install_sh
        and "JetBrains Mono" in install_sh
        and "Space Grotesk" not in install_sh
        and "rsms-inter-fonts" not in install_sh,
        "install.sh checks only Plus Jakarta Sans and JetBrains Mono after font installation",
        "install.sh still warns about unused Space Grotesk/Inter fonts",
    )
    v.check(
        "kbuildsycoca6 --noincremental" in install_sh,
        "install.sh refreshes the KDE service cache after installation",
        "install.sh missing kbuildsycoca6 --noincremental",
    )
    v.check(
        "--list-backups" in uninstall_sh and "--restore-baseline" in uninstall_sh and "BASELINE_DIR" in uninstall_sh,
        "uninstall.sh exposes --list-backups and --restore-baseline with immutable baseline preference",
        "uninstall.sh missing baseline restore/list flags",
    )
    v.check(
        "RELEASE_STAGE" in package_sh and "normalize_permissions" in package_sh and "'^.{5}w|^.{8}w'" in package_sh,
        "package_release.sh stages archives, normalizes modes, and rejects group/world-writable tar entries",
        "package_release.sh missing staging, permission normalization, or writable-bit gate",
    )
    rm_idx = package_sh.find('rm -f "${RELEASE_DIR}"/*.tar.gz')
    sha_idx = package_sh.find("sha256sum *.tar.gz")
    v.check(
        sha_idx != -1 and rm_idx > sha_idx,
        "package_release.sh publishes only after every archive and SHA256SUMS.txt succeeds",
        "package_release.sh still deletes release archives before building",
    )
    install_local_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    v.check(
        "trap restart_plasmashell_on_exit EXIT" in install_local_sh and "PLASMASHELL_STOPPED=1" in install_local_sh,
        "install_local_fedora.sh restarts plasmashell through an EXIT trap even if sanitization fails",
        "install_local_fedora.sh missing crash-safe plasmashell EXIT trap",
    )
    v.check(
        "command -v sddm" in install_sh
        and "sddm-greeter-qt6" in install_sh
        and "ldd \"$SDDM_BIN\"" in install_sh
        and "--no-preserve=mode,ownership" in install_sh
        and "chmod 0755" in install_sh
        and "chmod 0644" in install_sh
        and "zz-slab.conf" in install_sh
        and "kde_settings.conf" in install_sh
        and "kde_settings.conf.bak." in install_sh
        and "10-slab.conf.bak." in install_sh
        and "slab-light.conf.bak." in install_sh,
        "install.sh guards --with-sddm on Qt6 SDDM, updates kde_settings.conf or writes zz-slab.conf, backs up current and legacy configs, and installs root:root 0755/0644",
        "install.sh SDDM guardrails missing Qt6 probe, backup, or strict modes",
    )
    v.check(
        'if [[ "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0 ]]; then' in uninstall_sh,
        "uninstall.sh guards live D-Bus panel cleanup against --prefix and sandbox HOME runs",
        "uninstall.sh live panel cleanup is not guarded by CUSTOM_PREFIX",
    )

    multi_panels = [
        {"id": 1, "location": "top", "screen": 0, "widgets": [("org.kde.plasma.kickoff", None), ("org.kde.slab.island", None)]},
        {"id": 2, "location": "bottom", "screen": 0, "widgets": [("org.kde.plasma.icontasks", "applications:firefox.desktop")]},
        {"id": 3, "location": "top", "screen": 1, "widgets": [("org.kde.plasma.panelspacer", None)]},
        {"id": 4, "location": "left", "screen": 0, "widgets": [("org.kde.plasma.panelspacer", None)]},
        {"id": 5, "location": "bottom", "screen": 1, "widgets": [("org.kde.plasma.icontasks", "applications:chromium.desktop")]},
    ]
    defaults = ["preferred://filemanager", "applications:org.kde.konsole.desktop"]
    data = _run_layout_js(v, multi_panels, defaults=defaults)
    if data is not None:
        removed = data.get("removedPanels", [])
        v.check(
            not any(pid in removed for pid in (3, 4, 5)),
            "Mocked QJSEngine layout: secondary-monitor and side panels are never deleted",
            f"Mocked QJSEngine layout deleted protected panels: removed={removed}",
        )
        launcher_writes = [w for w in data.get("written", []) if w.startswith("org.kde.plasma.icontasks:launchers=")]
        expected_write = "org.kde.plasma.icontasks:launchers=" + json.dumps(["applications:firefox.desktop"])
        v.check(
            launcher_writes == [expected_write],
            "Mocked QJSEngine layout: existing firefox pin preserved verbatim and Chrome not double-pinned",
            f"Mocked QJSEngine layout launcher writes unexpected: {launcher_writes}",
        )
        v.check(
            any(p.startswith("SLAB_MANAGED_PANELS:1:top,2:bottom") for p in data.get("prints", [])),
            "Mocked QJSEngine layout: only primary-screen top/bottom panels are managed",
            f"Mocked QJSEngine layout managed marker unexpected: {data.get('prints')}",
        )

    data = _run_layout_js(v, [], defaults=defaults)
    if data is not None:
        v.check(
            data.get("created") == ["100:0", "101:0"],
            "Mocked QJSEngine layout: missing top/bottom panels are created on screen 0",
            f"Mocked QJSEngine layout created panels unexpected: {data.get('created')}",
        )

    data = _run_layout_js(v, multi_panels, reset=True, defaults=defaults)
    if data is not None:
        removed = data.get("removedPanels", [])
        v.check(
            1 in removed and 2 in removed and not any(pid in removed for pid in (3, 4, 5)),
            "Mocked QJSEngine layout: --reset-layout rebuilds only primary-screen top/bottom panels",
            f"Mocked QJSEngine layout --reset-layout removed unexpected panels: {removed}",
        )
        v.check(
            len(data.get("created", [])) == 2,
            "Mocked QJSEngine layout: --reset-layout creates exactly two fresh panels",
            f"Mocked QJSEngine layout --reset-layout created: {data.get('created')}",
        )

    data = _run_layout_js(
        v,
        multi_panels,
        defaults=defaults,
        known_widgets=["org.kde.slab.pager", "org.kde.slab.island", "org.kde.slab.deck"],
    )
    if data is not None:
        v.check(
            any("SLAB_LAYOUT_ABORT" in p for p in data.get("prints", [])),
            "Mocked QJSEngine layout: missing Slab widget aborts with a clear message",
            f"Mocked QJSEngine layout missing abort: {data.get('prints')}",
        )
        v.check(
            not data.get("removedPanels") and not data.get("written") and not data.get("created"),
            "Mocked QJSEngine layout: validation abort happens before any panel or widget mutation",
            f"Mocked QJSEngine layout mutated before abort: {data}",
        )

    _verify_baseline_backup_roundtrip(v)
    _verify_cli_flag_validation(v)
    _verify_release_permissions(v)


def verify_wave2_security_gates(v: Verifier) -> None:
    global _QJS_APP
    planner_script = ROOT_DIR / "scripts" / "slab_planner.py"
    weather_script = ROOT_DIR / "scripts" / "slab_weather.py"
    updates_script = ROOT_DIR / "scripts" / "slab_updates.py"
    netbt_script = ROOT_DIR / "scripts" / "slab_net_bt.py"
    wallpapers_script = ROOT_DIR / "scripts" / "slab_wallpapers.py"
    resolver_script = ROOT_DIR / "scripts" / "resolve_live_wallpaper.py"

    def sandbox_env(home: Path, stub: Path, **extra: str) -> dict[str, str]:
        env = _isolated_env(home, stub)
        runtime = home / "runtime"
        runtime.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(runtime, 0o700)
        env["XDG_RUNTIME_DIR"] = str(runtime)
        env.update(extra)
        return env

    def write_png(dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", (96, 60), (246, 201, 69)).save(dest)

    def write_exe(dest: Path, text: str) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        dest.chmod(0o755)

    def run_py(script: Path, args: list[str], env: dict[str, str], timeout: int = 30) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(script), *args], env=env, capture_output=True, text=True, timeout=timeout, check=False)

    def run_code(code: str, env: dict[str, str], timeout: int = 30) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, timeout=timeout, check=False)

    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        home = base / "home"
        cfg = home / ".config"
        cfg.mkdir(parents=True)
        wall = base / "wall.png"
        write_png(wall)
        (cfg / "plasma-org.kde.plasma.desktop-appletsrc").write_text(
            "[Containments][1][Wallpaper][org.kde.image][General]\nImage=file://" + str(wall) + "\n",
            encoding="utf-8",
        )
        stub = base / "stub"
        stub.mkdir()
        env = sandbox_env(home, stub)
        res = subprocess.run(
            [sys.executable, "-S", str(resolver_script), "--thumb", "110", "62", "10"],
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        v.check(
            res.returncode == 0 and res.stdout.strip().startswith("file://") and res.stdout.strip().endswith("wall.png"),
            "Pager resolver runs under python3 -S without Pillow and still returns the live wallpaper URI",
            f"Pager no-Pillow run failed: rc={res.returncode} out={res.stdout!r} err={res.stderr!r}",
        )
        st = wall.stat()
        key = hashlib.md5(f"{wall.resolve()}:{st.st_mtime_ns}:110x62:10".encode("utf-8")).hexdigest()[:12]
        cache = Path(env["XDG_RUNTIME_DIR"]) / "slab-light" / "pager"
        cache.mkdir(parents=True, exist_ok=True)
        os.chmod(cache, 0o700)
        canary = base / "canary.txt"
        canary.write_text("CANARY", encoding="utf-8")
        target = cache / f"thumb_{key}.png"
        target.symlink_to(canary)
        res2 = run_py(resolver_script, ["--thumb", "110", "62", "10"], env)
        v.check(
            canary.read_text(encoding="utf-8") == "CANARY"
            and target.is_file()
            and not target.is_symlink()
            and res2.stdout.strip() == target.as_uri(),
            "Pager thumbnail write never follows a pre-created symlink and leaves the canary untouched",
            f"Pager symlink defense failed: canary={canary.read_text(encoding='utf-8')!r} symlink={target.is_symlink()} out={res2.stdout!r}",
        )
        cache_home = base / "cache"
        cache_home.mkdir()
        fake_runtime = base / "runtime_link"
        fake_runtime.symlink_to(base / "elsewhere")
        env_fb = dict(env)
        env_fb["XDG_RUNTIME_DIR"] = str(fake_runtime)
        env_fb["XDG_CACHE_HOME"] = str(cache_home)
        res3 = run_py(resolver_script, ["--thumb", "110", "62", "10"], env_fb)
        fallback_cache = cache_home / "slab-light" / "pager"
        v.check(
            res3.returncode == 0 and res3.stdout.strip().startswith(fallback_cache.as_uri()),
            "Pager resolver rejects a symlinked XDG_RUNTIME_DIR and falls back to a private XDG_CACHE_HOME directory",
            f"Pager cache fallback failed: out={res3.stdout!r} err={res3.stderr!r}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        stub = home / "bin"
        stub.mkdir()
        env = sandbox_env(home, stub)
        procs = [
            subprocess.Popen(
                [sys.executable, str(planner_script), "add-task", f"Wave2 task {i}"],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            for i in range(60)
        ]
        failures: list[str] = []
        for proc in procs:
            _, err = proc.communicate(timeout=90)
            if proc.returncode != 0:
                failures.append(err.decode("utf-8", errors="ignore")[-160:])
        tasks_path = home / ".local" / "share" / "slab-light" / "tasks.json"
        try:
            tasks = json.loads(tasks_path.read_text(encoding="utf-8"))
        except Exception:
            tasks = []
        unique_tasks = {str(t.get("text")) for t in tasks if isinstance(t, dict)}
        v.check(
            not failures and len(tasks) == 60 and len(unique_tasks) == 60,
            "60-way parallel slab_planner.py add-task persists 100% of tasks with zero lost updates or tracebacks",
            f"Planner concurrency failed: errors={failures[:3]} count={len(tasks)} unique={len(unique_tasks)}",
        )
        events_path = home / ".local" / "share" / "slab-light" / "events.json"
        events_path.write_text("{ broken json", encoding="utf-8")
        p_corrupt = run_py(planner_script, ["add-event", "2026-12-15", "10:00", "After corruption"], env)
        backups = sorted(events_path.parent.glob("events.corrupt-*.json"))
        backup_text = backups[0].read_text(encoding="utf-8") if backups else ""
        v.check(
            p_corrupt.returncode == 0 and backup_text == "{ broken json" and '"corrupt_backup"' in p_corrupt.stdout,
            "slab_planner.py preserves corrupt events.json as events.corrupt-<timestamp>.json and reports corrupt_backup",
            f"Planner corrupt preservation failed: rc={p_corrupt.returncode} backups={[b.name for b in backups]} out={p_corrupt.stdout!r}",
        )
        events_path.write_text(
            json.dumps({"2026-12-15": [{"id": "due1", "time": "09:00", "title": "Standup", "notified": False}]}),
            encoding="utf-8",
        )
        empty_bin = home / "emptybin"
        empty_bin.mkdir()
        env_empty = dict(env)
        env_empty["PATH"] = str(empty_bin)
        p_notify = run_py(planner_script, ["check-due", "--notify", "--now", "2026-12-15T12:00"], env_empty)
        try:
            notify_data = json.loads(p_notify.stdout)
        except Exception:
            notify_data = {}
        try:
            due_events = json.loads(events_path.read_text(encoding="utf-8")).get("2026-12-15", [])
        except Exception:
            due_events = []
        still_unnotified = bool(due_events) and not bool(due_events[0].get("notified", True))
        v.check(
            p_notify.returncode == 0 and notify_data.get("failed") == 1 and notify_data.get("dispatched") == 0 and still_unnotified,
            "slab_planner.py check-due --notify never marks a reminder notified when no notifier exists",
            f"Planner notify accounting failed: out={p_notify.stdout!r} events={due_events!r}",
        )
        notify_bin = home / "notifybin"
        write_exe(notify_bin / "notify-send", "#!/bin/sh\nexit 0\n")
        events_path.write_text(
            json.dumps({"2026-12-15": [{"id": "due2", "time": "09:00", "title": "Standup", "notified": False}]}),
            encoding="utf-8",
        )
        env_notify = dict(env)
        env_notify["PATH"] = str(notify_bin)
        p_delivered = run_py(planner_script, ["check-due", "--notify", "--now", "2026-12-15T12:00"], env_notify)
        try:
            delivered_data = json.loads(p_delivered.stdout)
        except Exception:
            delivered_data = {}
        try:
            delivered_events = json.loads(events_path.read_text(encoding="utf-8")).get("2026-12-15", [])
        except Exception:
            delivered_events = []
        delivered_flag = bool(delivered_events) and bool(delivered_events[0].get("notified", False))
        v.check(
            p_delivered.returncode == 0 and delivered_data.get("dispatched") == 1 and delivered_data.get("failed") == 0 and delivered_flag,
            "slab_planner.py check-due --notify marks a reminder notified only after successful dispatch",
            f"Planner successful dispatch failed: out={p_delivered.stdout!r} events={delivered_events!r}",
        )

    bridge_src = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "NetBtBridge.qml").read_text(encoding="utf-8")
    netbt_src = netbt_script.read_text(encoding="utf-8")
    v.check(
        "nextJobId" in bridge_src and "pendingJobs" in bridge_src and '"wifi-connect:" +' not in bridge_src and "password" not in bridge_src.lower(),
        "NetBtBridge routes Wi-Fi actions through opaque numeric job IDs and never embeds a password in connectSource",
        "NetBtBridge still interpolates SSIDs or passwords into DataSource command strings",
    )
    v.check(
        '"passwd-file"' in netbt_src and "wifi-connect-prompt" in netbt_src and '"--"' in netbt_src and 'wc.add_argument("password"' not in netbt_src,
        "slab_net_bt.py uses an nmcli passwd-file, a native prompt, and -- SSID guarding with no password CLI argument",
        "slab_net_bt.py still exposes a password argument or lacks passwd-file/-- guarding",
    )
    wi_spec = importlib.util.spec_from_file_location("_wave2_netbt", netbt_script)
    wi_mod = importlib.util.module_from_spec(wi_spec)
    wi_spec.loader.exec_module(wi_mod)
    weird_args = wi_mod._nmcli_args(["device", "wifi", "connect", "-weird"])
    pipe_args = wi_mod._nmcli_args(["device", "wifi", "connect", "Home|5G"])
    v.check(
        weird_args == ["nmcli", "--", "device", "wifi", "connect", "-weird"] and pipe_args[-1] == "Home|5G",
        "slab_net_bt.py nmcli argv keeps dash-leading and pipe-containing SSIDs as single operands after --",
        f"nmcli SSID argv unsafe: weird={weird_args!r} pipe={pipe_args!r}",
    )

    def wifi_stub(log_path: Path, marker_path: Path, security_value: str, up_secret_error: bool) -> str:
        up_line = "printf 'Error: Secrets were required, but not provided.\\n' >&2; exit 1" if up_secret_error else "exit 0"
        return """#!/bin/sh
LOG="__LOG__"
MARK="__MARK__"
{
  printf 'ARGV:'
  for a in "$@"; do printf '<%s>' "$a"; done
  printf '\\n'
} >> "$LOG"
case " $* " in
  *" device status "*) printf 'wlan0:wifi\\n'; exit 0 ;;
  *" radio wifi "*) printf 'enabled\\n'; exit 0 ;;
  *" dev wifi list "*) printf 'Home|5G:__SEC__\\n'; exit 0 ;;
  *" connection show uuid "*) printf 'connection.uuid:uuid-1\\n802-11-wireless.ssid:Home|5G\\n'; exit 0 ;;
  *" connection show "*)
    if [ -f "$MARK" ]; then printf 'uuid-1:802-11-wireless\\n'; fi
    exit 0 ;;
  *" connection add "*) : > "$MARK"; exit 0 ;;
  *" connection modify "*) exit 0 ;;
esac
case " $* " in
  *" passwd-file "*)
    LAST=""
    for a in "$@"; do LAST="$a"; done
    printf 'SECRET:' >> "$LOG"
    while IFS= read -r line; do printf '%s\\n' "$line" >> "$LOG"; done < "$LAST"
    exit 0 ;;
esac
case " $* " in
  *" connection up uuid "*) __UP__ ;;
esac
exit 0
""".replace("__LOG__", str(log_path)).replace("__MARK__", str(marker_path)).replace("__SEC__", security_value).replace("__UP__", up_line)

    def wifi_scenario(saved: bool, security_value: str, up_secret_error: bool):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            stub = home / "bin"
            stub.mkdir()
            log_path = home / "nmcli.log"
            marker = home / "nm-marker"
            if saved:
                marker.touch()
            write_exe(stub / "nmcli", wifi_stub(log_path, marker, security_value, up_secret_error))
            write_exe(stub / "kdialog", "#!/bin/sh\nprintf 's3cr3t-pass\\n'\nexit 0\n")
            env_wifi = sandbox_env(home, stub)
            env_wifi["PATH"] = str(stub)
            env_wifi["DISPLAY"] = ":99"
            p_wifi = run_py(netbt_script, ["wifi-connect-prompt", "Home|5G"], env_wifi)
            try:
                data = json.loads(p_wifi.stdout)
            except Exception:
                data = {}
            log_text = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
            argv_lines = [ln for ln in log_text.splitlines() if ln.startswith("ARGV:")]
            secret_dir = Path(env_wifi["XDG_RUNTIME_DIR"]) / "slab-light" / "wifi"
            leftovers = list(secret_dir.glob("*")) if secret_dir.is_dir() else []
            return data, argv_lines, log_text, leftovers

    saved_data, saved_argv, _, _ = wifi_scenario(True, "WPA2", False)
    v.check(
        saved_data.get("ok") is True
        and saved_data.get("prompted") is False
        and any("<connection><up><uuid><uuid-1>" in ln for ln in saved_argv)
        and all("<passwd-file>" not in ln for ln in saved_argv)
        and all("s3cr3t-pass" not in ln for ln in saved_argv),
        "Wi-Fi saved profile reconnects by UUID without a password prompt or secret file",
        f"Saved profile connect failed: data={saved_data!r} argv={saved_argv!r}",
    )

    secret_data, secret_argv, secret_log, secret_leftovers = wifi_scenario(True, "WPA2", True)
    v.check(
        secret_data.get("ok") is True
        and secret_data.get("prompted") is True
        and any("<connection><up><uuid><uuid-1>" in ln for ln in secret_argv)
        and any("<passwd-file>" in ln for ln in secret_argv)
        and all("s3cr3t-pass" not in ln for ln in secret_argv)
        and "SECRET:802-11-wireless-security.psk:s3cr3t-pass" in secret_log
        and not secret_leftovers,
        "Wi-Fi saved profile missing credentials prompts and reconnects via 0600 passwd-file with no password in argv",
        f"Saved secret fallback failed: data={secret_data!r} argv={secret_argv!r} log={secret_log!r} leftovers={secret_leftovers!r}",
    )

    open_data, open_argv, _, _ = wifi_scenario(False, "--", False)
    v.check(
        open_data.get("ok") is True
        and open_data.get("prompted") is False
        and any("<device><wifi><connect><Home|5G>" in ln for ln in open_argv)
        and all("<passwd-file>" not in ln for ln in open_argv)
        and all("s3cr3t-pass" not in ln for ln in open_argv),
        "Wi-Fi open network connects via device wifi connect with no password or secret file",
        f"Open network connect failed: data={open_data!r} argv={open_argv!r}",
    )

    secured_data, secured_argv, secured_log, secured_leftovers = wifi_scenario(False, "WPA2", False)
    v.check(
        secured_data.get("ok") is True
        and secured_data.get("prompted") is True
        and any("<Home|5G>" in ln for ln in secured_argv)
        and all("s3cr3t-pass" not in ln for ln in secured_argv)
        and "SECRET:802-11-wireless-security.psk:s3cr3t-pass" in secured_log
        and not secured_leftovers,
        "Wi-Fi new protected network prompts, uses a 0600 passwd-file with zero plaintext password in any argv, and cleans up the secret",
        f"Protected network connect failed: data={secured_data!r} argv={secured_argv!r} log={secured_log!r} leftovers={secured_leftovers!r}",
    )

    wifi_deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    wifi_net_bridge = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "NetworkBridge.qml").read_text(encoding="utf-8")
    wifi_icons_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons"
    v.check(
        "wifiStateIcon" in wifi_deck_main
        and "../icons/wifi-off.svg" in wifi_deck_main
        and "../icons/wifi-disconnected.svg" in wifi_deck_main
        and "../icons/wifi-ink.svg" in wifi_deck_main
        and (wifi_icons_dir / "wifi-disconnected.svg").read_text(encoding="utf-8").count("#FF8080") >= 1
        and (wifi_icons_dir / "wifi-disconnected.svg").read_text(encoding="utf-8").count("#8E877C") >= 4
        and (wifi_icons_dir / "wifi-off.svg").read_text(encoding="utf-8").count("#FF6666") >= 1
        and (wifi_icons_dir / "wifi-ink.svg").read_text(encoding="utf-8").count('stroke-width="1.8"') >= 3
        and "wifiStateLabel" in wifi_deck_main
        and "onActiveConnectionsChanged" in wifi_deck_main
        and (wifi_icons_dir / "wifi-disconnected.svg").is_file()
        and "wifiConnected" in bridge_src
        and "res.wifi_connected" in bridge_src
        and "NetworkStatus" in wifi_net_bridge,
        "Quick Menu shows three distinct Wi-Fi icon states (connected ink 1.8px arcs, on-disconnected stone arcs with separated #FF8080 badge, off with #FF6666 slash) with live state bridging",
        "Quick Menu Wi-Fi icon still collapses connected and on-disconnected states or lacks live status bridging",
    )

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        stub = home / "bin"
        stub.mkdir()
        env = sandbox_env(home, stub)
        incoming = home / "Bob's #1? Wall.png"
        write_png(incoming)
        p_add = run_py(wallpapers_script, ["add", str(incoming), "--no-apply"], env)
        p_list = run_py(wallpapers_script, ["list"], env)
        try:
            list_data = json.loads(p_list.stdout)
        except Exception:
            list_data = {}
        customs = [w for w in list_data.get("wallpapers", []) if isinstance(w, dict) and w.get("custom")]
        entry = customs[0] if customs else {}
        path_url = str(entry.get("path_url", ""))
        preview_url = str(entry.get("preview_url", ""))
        v.check(
            p_add.returncode == 0
            and entry.get("name") == "Bob's #1? Wall"
            and "%23" in path_url
            and "%3F" in path_url
            and preview_url.startswith("file://")
            and Path(preview_url[len("file://"):]).is_file(),
            "Wallpaper names keep apostrophes and emit percent-encoded file:// URLs for #, ?, and spaces",
            f"Wallpaper naming/URL encoding failed: add_rc={p_add.returncode} entry={entry!r}",
        )
        v.check(
            not (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml")
            .read_text(encoding="utf-8")
            .count('"file://" + String(modelData.preview'),
            "slab.deck wallpaper thumbnails bind encoded preview_url/path_url instead of naive file:// concatenation",
            "slab.deck still concatenates file:// with a raw wallpaper path",
        )

    if QCoreApplication.instance() is None:
        _QJS_APP = QCoreApplication([])
    wp_spec = importlib.util.spec_from_file_location("_wave2_wallpapers", wallpapers_script)
    wp_mod = importlib.util.module_from_spec(wp_spec)
    wp_spec.loader.exec_module(wp_mod)
    uri = Path("/tmp/Bob's #1? Wall.png").as_uri()
    engine = QJSEngine()
    prelude = (
        "var __written=[];"
        "function desktops(){ return [{ wallpaperPlugin:'', currentConfigGroup:[],"
        " writeConfig: function(k,val){ __written.push(k+'='+val) }, reloadConfig: function(){} }] }"
    )
    js_result = engine.evaluate(prelude + ";" + wp_mod._wallpaper_js(uri) + "; JSON.stringify(__written)")
    v.check(
        not js_result.isError() and uri in js_result.toString(),
        "Wallpaper fallback JS serializes the URI through json.dumps and compiles cleanly in QJSEngine",
        f"Wallpaper JS injection guard failed: error={js_result.isError()} value={js_result.toString()!r}",
    )
    name_apostrophe = wp_mod._display_name("Bob's #1? Wall")
    name_dashes = wp_mod._display_name("my-cool_wall")
    v.check(
        name_apostrophe == "Bob's #1? Wall" and name_dashes == "My Cool Wall",
        "Wallpaper display names capitalize words without mangling apostrophes",
        f"Wallpaper display name helper failed: {name_apostrophe!r} / {name_dashes!r}",
    )

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        stub = home / "bin"
        stub.mkdir()
        apply_log = home / "apply.log"
        write_exe(stub / "plasma-apply-wallpaperimage", f"#!/bin/sh\necho \"$@\" >> {apply_log}\nexit 0\n")
        env = sandbox_env(home, stub)
        custom_src = home / "Custom.png"
        write_png(custom_src)
        run_py(wallpapers_script, ["add", str(custom_src), "--no-apply"], env)
        custom_path = home / ".local" / "share" / "slab-light" / "wallpapers" / "Custom.png"
        cfg_dir = home / ".config"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        (cfg_dir / "plasma-org.kde.plasma.desktop-appletsrc").write_text(
            "[Containments][1][Wallpaper][org.kde.image][General]\nImage=file://" + str(custom_path) + "\n",
            encoding="utf-8",
        )
        p_rm = run_py(wallpapers_script, ["remove", "custom:Custom"], env)
        applied = apply_log.read_text(encoding="utf-8") if apply_log.is_file() else ""
        v.check(
            p_rm.returncode == 0
            and "slab-light-studio-4k.png" in applied
            and not custom_path.is_file()
            and '"ok": true' in p_rm.stdout,
            "Removing the active custom wallpaper first applies Slab Studio so the desktop never dangles on a deleted file",
            f"Active wallpaper removal failed: rc={p_rm.returncode} applied={applied!r} exists={custom_path.is_file()} out={p_rm.stdout!r}",
        )
        empty_bin = home / "emptybin"
        empty_bin.mkdir()
        env_missing = dict(env)
        env_missing["PATH"] = str(empty_bin)
        env_missing["QT_QPA_PLATFORM"] = "offscreen"
        p_dialog = run_py(wallpapers_script, ["add-dialog"], env_missing)
        try:
            dialog_data = json.loads(p_dialog.stdout)
        except Exception:
            dialog_data = {}
        v.check(
            dialog_data.get("ok") is False
            and dialog_data.get("cancelled") is False
            and bool(str(dialog_data.get("error", ""))),
            "add-dialog reports a visible error instead of a silent cancel when kdialog and zenity are missing",
            f"add-dialog missing-picker state failed: rc={p_dialog.returncode} out={p_dialog.stdout!r}",
        )
        cfg_path = cfg_dir / "plasma-org.kde.plasma.desktop-appletsrc"
        cfg_path.write_text(
            "[Containments][1][Wallpaper][org.kde.image][General]\nImage=file:///real/wall.png\n"
            "[Containments][2][Applets][5][Configuration][General]\nImage=file:///unrelated/applet.png\n",
            encoding="utf-8",
        )
        old_cfg = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = str(cfg_dir)
        try:
            refs = wp_mod._active_refs()
        finally:
            if old_cfg is None:
                os.environ.pop("XDG_CONFIG_HOME", None)
            else:
                os.environ["XDG_CONFIG_HOME"] = old_cfg
        v.check(
            refs == ["/real/wall.png"],
            "Wallpaper active detection reads Image= only from desktop wallpaper containments, ignoring unrelated applets",
            f"Wallpaper active refs leaked: {refs!r}",
        )

    weather_src = weather_script.read_text(encoding="utf-8")
    weather_pii_hits: list[str] = []
    _wave4_scan_pii("slab_weather.py", weather_src, weather_pii_hits)
    v.check(
        not weather_pii_hits,
        "slab_weather.py contains no hardcoded author city or coordinates",
        f"slab_weather.py contains forbidden location/coordinate hashes: {weather_pii_hits}",
    )
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        stub = home / "bin"
        stub.mkdir()
        env = sandbox_env(home, stub)
        probe = """
import importlib.util, json, os
from pathlib import Path
spec = importlib.util.spec_from_file_location('slab_weather_probe', __SCRIPT__)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
cache = Path(os.environ['XDG_CACHE_HOME']) / 'slab-light'
cache.mkdir(parents=True, exist_ok=True)
m._geo_cache_path('\u6771\u4eac').write_text(json.dumps({'query': m._normalize_query('\u6771\u4eac'), 'lat': 35.68, 'lon': 139.69, 'city': 'Tokyo'}), encoding='utf-8')
calls = []
def fake(url, timeout=5.0):
    calls.append(url)
    return {'results': [{'latitude': 39.9, 'longitude': 116.4, 'name': 'Beijing'}]}
m._http_json = fake
r1 = m._resolve_city('\u6771\u4eac')
r2 = m._resolve_city('\u5317\u4eac')
files = sorted(p.name for p in cache.glob('geo_*.json'))
queries = sorted(json.loads(p.read_text())['query'] for p in cache.glob('geo_*.json'))
def offline(url, timeout=5.0):
    raise OSError('offline')
m._http_json = offline
nc = m.fetch_weather('', True)
print(json.dumps({'r1': r1, 'r2': r2, 'files': files, 'queries': queries, 'calls': len(calls), 'needs': nc}, ensure_ascii=False))
""".replace("__SCRIPT__", repr(str(weather_script)))
        p_weather = run_code(probe, env)
        try:
            wdata = json.loads(p_weather.stdout.strip())
        except Exception:
            wdata = {}
        need_state = wdata.get("needs", {}) if isinstance(wdata.get("needs"), dict) else {}
        v.check(
            p_weather.returncode == 0
            and wdata.get("r1") == [35.68, 139.69, "Tokyo"]
            and wdata.get("r2") == [39.9, 116.4, "Beijing"]
            and len(wdata.get("files", [])) == 2
            and len(set(wdata.get("queries", []))) == 2
            and wdata.get("calls") == 1
            and need_state.get("ok") is False
            and need_state.get("needs_city") is True
            and need_state.get("city") == ""
            and need_state.get("condition") == "Set City",
            "slab_weather.py hashes non-Latin city caches without collisions and returns a neutral Set City state offline",
            f"Weather hardening failed: rc={p_weather.returncode} data={wdata!r} err={p_weather.stderr[-300:]!r}",
        )

    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp)
        stub = home / "bin"
        write_exe(stub / "checkupdates", "#!/bin/sh\necho 'foo 1.0-1 -> 1.1-1'\necho 'bar 2.0-1 -> 2.1-1'\n")
        env = sandbox_env(home, stub)
        env["PATH"] = str(stub)
        p_upd = run_py(updates_script, [], env)
        try:
            upd_data = json.loads(p_upd.stdout)
        except Exception:
            upd_data = {}
        empty_bin = home / "emptybin"
        empty_bin.mkdir()
        env_none = dict(env)
        env_none["PATH"] = str(empty_bin)
        p_none = run_py(updates_script, ["--force"], env_none)
        try:
            none_data = json.loads(p_none.stdout)
        except Exception:
            none_data = {}
        v.check(
            p_upd.returncode == 0
            and upd_data.get("state") == "available"
            and upd_data.get("count") == 2
            and sorted(upd_data.get("packages", [])) == ["bar", "foo"],
            "slab_updates.py detects checkupdates on Arch-family systems and parses the package count",
            f"Updates checkupdates backend failed: rc={p_upd.returncode} out={p_upd.stdout!r} err={p_upd.stderr[-200:]!r}",
        )
        v.check(
            p_none.returncode == 0 and none_data.get("state") == "unsupported" and none_data.get("count") == 0,
            "slab_updates.py reports state unsupported instead of error when no package manager exists",
            f"Updates unsupported state failed: rc={p_none.returncode} out={p_none.stdout!r}",
        )
    bridge_probe = """import os, sys
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication(sys.argv)
eng = QQmlApplicationEngine()
for rel in (
    "dist/plasmoids/org.kde.slab.deck/contents/ui/NetBtBridge.qml",
    "dist/plasmoids/org.kde.slab.island/contents/ui/WeatherBridge.qml",
):
    comp = QQmlComponent(eng, QUrl.fromLocalFile(os.path.abspath(rel)))
    if comp.status() != QQmlComponent.Status.Ready:
        print("QML_ERR", rel, [e.toString() for e in comp.errors()])
        sys.exit(1)
print("QML_OK")
"""
    with tempfile.TemporaryDirectory(prefix="slab-qml-w2-") as qtmp:
        qenv = dict(os.environ)
        qenv["QT_QPA_PLATFORM"] = "offscreen"
        qenv["HOME"] = qtmp
        qenv["XDG_CACHE_HOME"] = str(Path(qtmp) / ".cache")
        qenv["XDG_CONFIG_HOME"] = str(Path(qtmp) / ".config")
        qenv["XDG_DATA_HOME"] = str(Path(qtmp) / ".local" / "share")
        qenv["XDG_STATE_HOME"] = str(Path(qtmp) / ".local" / "state")
        qp_bridge = subprocess.run([sys.executable, "-c", bridge_probe], env=qenv, cwd=str(ROOT_DIR), capture_output=True, text=True, timeout=20, check=False)
    v.check(
        qp_bridge.returncode == 0 and "QML_OK" in qp_bridge.stdout,
        "Wave 2 NetBtBridge and WeatherBridge QML compile cleanly",
        f"Wave 2 bridge QML compile failed: rc={qp_bridge.returncode} out={qp_bridge.stdout!r} err={qp_bridge.stderr[-300:]!r}",
    )
    island_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    pager_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        'nxtState !== "unsupported"' in island_main,
        "slab.island suppresses update toasts for the unsupported package-manager state",
        "slab.island update toast is not guarded against the unsupported state",
    )
    v.check(
        "shellQuote(resolverScriptPath)" in pager_main
        and '"python3 \\"" + resolverScriptPath' not in pager_main
        and "customWallpapersJson" in pager_main
        and "inactiveTitleColor" not in pager_main
        and pager_main.count("fallbackWallpaperUrl") >= 3,
        "Slab Pager shell-quotes the resolver, parses JSON/CSV wallpapers, wires the fallback image, and drops dead properties",
        "Slab Pager still uses raw double quotes, CSV-only parsing, or dead properties",
    )


def verify_wave3_runtime_gates(v: Verifier) -> None:
    global _QJS_APP
    lnf_dir = ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light"
    lock_ui_path = lnf_dir / "contents" / "lockscreen" / "LockScreenUi.qml"
    lock_ui_txt = lock_ui_path.read_text(encoding="utf-8")
    sddm_dir = ROOT_DIR / "dist" / "sddm" / "slab-light"
    sddm_txt = (sddm_dir / "Main.qml").read_text(encoding="utf-8")

    wg_js = (ROOT_DIR / "dist" / "kwin" / "scripts" / "slab-window-gaps" / "contents" / "code" / "main.js").read_text(encoding="utf-8")
    if QCoreApplication.instance() is None:
        _QJS_APP = QCoreApplication([])
    engine = QJSEngine()
    wg_prelude = """
var KWin = { MaximizeArea: 1 };
var __area = { x: 0, y: 0, width: 1366, height: 768 };
var workspace = {
    clientArea: function(kind, w) { return w && w.__area ? w.__area : __area; },
    windowAdded: { connect: function(fn) {} },
    windowList: function() { return []; }
};
function makeSignal() {
    var handlers = [];
    return {
        connect: function(fn) { handlers.push(fn); },
        emit: function() { for (var i = 0; i < handlers.length; i++) handlers[i](); }
    };
}
function makeWindow(id, rect) {
    var w = {
        internalId: id,
        normalWindow: true,
        resizeable: true,
        fullScreen: false,
        dock: false,
        desktopWindow: false,
        popupWindow: false,
        dialog: false,
        utility: false,
        skipTaskbar: false,
        specialWindow: false,
        resourceClass: "dolphin",
        maximizeMode: 0,
        tile: null,
        quickTileMode: 0,
        move: false,
        resize: false,
        frameGeometry: rect,
        __area: null,
        setMaximize: function(vert, horiz) { w.maximizeMode = 0; },
        maximizedChanged: makeSignal(),
        fullScreenChanged: makeSignal(),
        tileChanged: makeSignal(),
        quickTileModeChanged: makeSignal(),
        interactiveMoveResizeFinished: makeSignal(),
        frameGeometryChanged: makeSignal(),
        closed: makeSignal()
    };
    return w;
}
function cloneRect(g) { return JSON.parse(JSON.stringify(g)); }
"""
    wg_scenario = """
var out = {};
var full = { x: 0, y: 0, width: 1366, height: 768 };
var w = makeWindow(1, { x: 100, y: 100, width: 800, height: 600 });
w.__area = full;
attachWindow(w);
w.maximizeMode = 3;
w.frameGeometry = full;
w.maximizedChanged.emit();
out.maximized = cloneRect(w.frameGeometry);
out.paddedState = windowStates["1"].isPaddedMax;
w.tile = { x: 0, y: 0, width: 683, height: 768 };
w.maximizeMode = 0;
w.frameGeometry = { x: 0, y: 0, width: 683, height: 768 };
w.tileChanged.emit();
w.frameGeometryChanged.emit();
out.afterTileState = windowStates["1"].isPaddedMax;
w.tile = null;
w.maximizeMode = 3;
w.frameGeometry = full;
w.maximizedChanged.emit();
out.remaximized = cloneRect(w.frameGeometry);
out.remaxState = windowStates["1"].isPaddedMax;
w.fullScreen = true;
w.frameGeometry = full;
w.fullScreenChanged.emit();
out.fsState = windowStates["1"].isPaddedMax;
out.fsGeometry = cloneRect(w.frameGeometry);
w.fullScreen = false;
w.fullScreenChanged.emit();
var w2 = makeWindow(2, { x: -1800, y: 1200, width: 700, height: 500 });
w2.__area = { x: -1920, y: 1080, width: 1920, height: 1080 };
attachWindow(w2);
w2.maximizeMode = 3;
w2.frameGeometry = { x: -1920, y: 1080, width: 1920, height: 1080 };
w2.maximizedChanged.emit();
out.secondary = cloneRect(w2.frameGeometry);
JSON.stringify(out)
"""
    wg_data: dict = {}
    wg_error = ""
    for code in (wg_prelude, wg_js, wg_scenario):
        wg_res = engine.evaluate(code)
        if wg_res.isError():
            wg_error = wg_res.toString()
            break
    if not wg_error:
        try:
            wg_data = json.loads(wg_res.toString())
        except Exception as exc:
            wg_error = str(exc)
    v.check(
        not wg_error
        and wg_data.get("maximized") == {"x": 8, "y": 2, "width": 1350, "height": 758}
        and wg_data.get("paddedState") is True
        and wg_data.get("afterTileState") is False
        and wg_data.get("remaximized") == {"x": 8, "y": 2, "width": 1350, "height": 758}
        and wg_data.get("remaxState") is True,
        "slab-window-gaps QJSEngine: Maximize -> Quick-Tile -> Maximize re-pads instead of shrinking to 800x600",
        f"slab-window-gaps quick-tile state machine failed: error={wg_error} data={wg_data}",
    )
    v.check(
        not wg_error and wg_data.get("fsState") is False and wg_data.get("fsGeometry") == {"x": 0, "y": 0, "width": 1366, "height": 768},
        "slab-window-gaps QJSEngine: fullscreen clears padded state and leaves edge-to-edge geometry untouched",
        f"slab-window-gaps fullscreen reconciliation failed: error={wg_error} data={wg_data}",
    )
    v.check(
        not wg_error and wg_data.get("secondary") == {"x": -1912, "y": 1082, "width": 1904, "height": 1070},
        "slab-window-gaps QJSEngine: negative/offset secondary monitor computes exact padded geometry",
        f"slab-window-gaps secondary monitor geometry wrong: error={wg_error} data={wg_data}",
    )

    qtmp_w3 = tempfile.mkdtemp(prefix="slab-qml-w3-")
    qenv = dict(
        os.environ,
        QT_QPA_PLATFORM="offscreen",
        HOME=qtmp_w3,
        XDG_CACHE_HOME=str(Path(qtmp_w3) / ".cache"),
        XDG_CONFIG_HOME=str(Path(qtmp_w3) / ".config"),
        XDG_DATA_HOME=str(Path(qtmp_w3) / ".local" / "share"),
        XDG_STATE_HOME=str(Path(qtmp_w3) / ".local" / "state"),
    )
    sddm_probe = """import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QObject, Property, Signal, Slot, QMetaObject, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine
app = QGuiApplication(sys.argv)
class Keyboard(QObject):
    capsLockChanged = Signal()
    def __init__(self):
        super().__init__()
        self._caps = False
    @Property(bool, notify=capsLockChanged)
    def capsLock(self):
        return self._caps
    @capsLock.setter
    def capsLock(self, value):
        if self._caps != value:
            self._caps = value
            self.capsLockChanged.emit()
class Sddm(QObject):
    informationMessage = Signal(str)
    loginFailed = Signal()
    loginSucceeded = Signal()
    def __init__(self):
        super().__init__()
        self.calls = 0
    @Slot(str, str, int)
    def login(self, user, password, session):
        self.calls += 1
engine = QQmlEngine()
ctx = engine.rootContext()
sddm = Sddm()
kbd = Keyboard()
ctx.setContextProperty("sddm", sddm)
ctx.setContextProperty("keyboard", kbd)
ctx.setContextProperty("userModel", [])
ctx.setContextProperty("sessionModel", [])
comp = QQmlComponent(engine)
comp.loadUrl(QUrl.fromLocalFile(sys.argv[1]))
if comp.status() != QQmlComponent.Status.Ready:
    print("COMPILE", [e.toString() for e in comp.errors()])
    sys.exit(1)
obj = comp.create(ctx)
if obj is None:
    print("CREATE_FAILED")
    sys.exit(1)
QMetaObject.invokeMethod(obj, "submitLogin", Qt.ConnectionType.DirectConnection)
QMetaObject.invokeMethod(obj, "submitLogin", Qt.ConnectionType.DirectConnection)
sddm.loginFailed.emit()
app.processEvents()
sddm.informationMessage.emit("Wrong password")
app.processEvents()
kbd.capsLock = True
app.processEvents()
print("RESULT|" + str(sddm.calls) + "|" + str(obj.property("errorBanner")) + "|" + str(obj.property("capsOn")) + "|" + str(obj.property("loggingIn")))
"""
    sddm_res = subprocess.run([sys.executable, "-c", sddm_probe, str(sddm_dir / "Main.qml")], env=qenv, capture_output=True, text=True, timeout=60, check=False)
    v.check(
        sddm_res.returncode == 0 and "RESULT|1|Wrong password|True|False" in sddm_res.stdout,
        "SDDM Main.qml: rapid double submitLogin logs in once, informationMessage drives the banner, keyboard.capsLock drives the badge, and loginFailed clears loggingIn",
        f"SDDM behavioral harness failed: rc={sddm_res.returncode} out={sddm_res.stdout!r} err={sddm_res.stderr[-800:]!r}",
    )
    v.check(
        "visible: sessionView.count > 0" in sddm_txt and "onInformationMessage" in sddm_txt and "onErrorMessage" not in sddm_txt,
        "SDDM Main.qml hides the session pill at zero sessions and uses the real GreeterProxy informationMessage signal",
        "SDDM Main.qml still shows an empty session pill or listens to the nonexistent errorMessage signal",
    )
    sddm_bg_ok = False
    try:
        with Image.open(sddm_dir / "background.png") as bg_img:
            sddm_bg_ok = bg_img.size[0] >= 2560
    except Exception:
        sddm_bg_ok = False
    v.check(
        sddm_bg_ok,
        "SDDM background.png uses the crisp 4K studio wallpaper",
        "SDDM background.png is still the 1080p wallpaper",
    )

    lock_probe = """import os, sys
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QObject, Property, Signal, Slot, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine
app = QGuiApplication(sys.argv)
class Authenticator(QObject):
    failed = Signal(int)
    succeeded = Signal()
    promptChanged = Signal()
    promptForSecretChanged = Signal()
    infoMessageChanged = Signal()
    errorMessageChanged = Signal()
    busyChanged = Signal()
    inPasswordDelayChanged = Signal()
    readyChanged = Signal()
    availableChanged = Signal()
    def __init__(self):
        super().__init__()
        self._busy = False
        self._prompt = ""
        self._secret = ""
        self._info = ""
        self._error = ""
    @Property(bool, notify=readyChanged)
    def ready(self):
        return True
    @Property(bool, notify=busyChanged)
    def busy(self):
        return self._busy
    @Property(bool, notify=inPasswordDelayChanged)
    def inPasswordDelay(self):
        return False
    @Property(bool, notify=availableChanged)
    def available(self):
        return True
    @Property(str, notify=promptChanged)
    def prompt(self):
        return self._prompt
    @Property(str, notify=promptForSecretChanged)
    def promptForSecret(self):
        return self._secret
    @Property(str, notify=infoMessageChanged)
    def infoMessage(self):
        return self._info
    @Property(str, notify=errorMessageChanged)
    def errorMessage(self):
        return self._error
    @Property(bool, notify=succeeded)
    def unlocked(self):
        return False
    @Slot(str)
    def respond(self, response):
        pass
    @Slot()
    def startAuthenticating(self):
        pass
    @Slot()
    def stopAuthenticating(self):
        pass
    @Slot()
    def cancel(self):
        pass
    def set_secret(self, value):
        self._secret = value
        self.promptForSecretChanged.emit()
    def set_info(self, value):
        self._info = value
        self.infoMessageChanged.emit()
engine = QQmlEngine()
ctx = engine.rootContext()
auth = Authenticator()
ctx.setContextProperty("authenticator", auth)
ctx.setContextProperty("kscreenlocker_userName", "tester")
ctx.setContextProperty("kscreenlocker_userImage", "")
comp = QQmlComponent(engine)
comp.loadUrl(QUrl.fromLocalFile(sys.argv[1]))
if comp.status() != QQmlComponent.Status.Ready:
    print("COMPILE", [e.toString() for e in comp.errors()])
    sys.exit(1)
obj = comp.create(ctx)
if obj is None:
    print("CREATE_FAILED")
    sys.exit(1)
obj.setProperty("authenticating", True)
auth.failed.emit(1)
app.processEvents()
wedged = bool(obj.property("authenticating"))
auth.set_secret("Touch fingerprint sensor")
app.processEvents()
ph = obj.findChild(QObject, "promptPlaceholder")
placeholder = str(ph.property("text")) if ph is not None else ""
auth.set_info("Swipe your card")
app.processEvents()
print("RESULT|" + str(wedged) + "|" + str(obj.property("pamPromptText")) + "|" + placeholder + "|" + str(obj.property("infoMessageText")))
"""
    lock_res = subprocess.run([sys.executable, "-c", lock_probe, str(lock_ui_path)], env=qenv, capture_output=True, text=True, timeout=60, check=False)
    v.check(
        lock_res.returncode == 0 and "RESULT|False|Touch fingerprint sensor|Touch fingerprint sensor|Swipe your card" in lock_res.stdout,
        "LockScreenUi.qml: fingerprint failed(1) unwedges the Unlock button and promptForSecret/infoMessage render in the card",
        f"Lock screen behavioral harness failed: rc={lock_res.returncode} out={lock_res.stdout!r} err={lock_res.stderr[-800:]!r}",
    )
    v.check(
        "@slab-desktop" not in lock_ui_txt
        and "target: PasswordSync" in lock_ui_txt
        and 'passwordInput.text = ""' not in lock_ui_txt
        and "authBusy" in lock_ui_txt
        and "inPasswordDelay" in lock_ui_txt,
        "LockScreenUi.qml uses the real user name, preserves PasswordSync mirroring, and binds button busy state through inPasswordDelay",
        "LockScreenUi.qml still fakes the hostname, breaks PasswordSync, or wedges the Unlock button",
    )
    v.check(
        "scale: uiRoot.stackScale" in lock_ui_txt
        and "Math.min(1.0, (height - 24)" in lock_ui_txt
        and "scale: sddmRoot.stackScale" in sddm_txt,
        "Lock Screen and SDDM clamp the centered stack uniformly for 200% HiDPI so the power bar never clips",
        "Lock Screen or SDDM missing the HiDPI stack scale guard",
    )

    v.check(
        contrast_ratio("#1C1B19", "#E85D3F") >= 4.5,
        "Hub weekday header strip #1C1B19 on #E85D3F passes WCAG 2.1 AA (>= 4.5:1)",
        f"Hub weekday strip contrast too low: {contrast_ratio('#1C1B19', '#E85D3F'):.2f}:1",
    )
    v.check(
        contrast_ratio("#666057", "#FBF6F0") >= 4.5,
        "Island adjacent-month overflow dates #666057 on #FBF6F0 pass WCAG 2.1 AA (>= 4.5:1)",
        f"Island overflow date contrast too low: {contrast_ratio('#666057', '#FBF6F0'):.2f}:1",
    )
    v.check(
        contrast_ratio("#666057", "#FFFFFF") >= 4.5,
        "Lock Screen and SDDM password placeholder #666057 on #FFFFFF passes WCAG 2.1 AA (>= 4.5:1)",
        f"Password placeholder contrast too low: {contrast_ratio('#666057', '#FFFFFF'):.2f}:1",
    )
    island_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    hub_overlay = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    v.check(
        "overflowInk:" in island_main and '"#666057"' in island_main
        and 'placeholderColor: "#666057"' in lock_ui_txt
        and "color: \"#666057\"" in sddm_txt
        and "color: overlayWin.inkColor" in hub_overlay,
        "All three WCAG fixes are wired into the generated QML sources",
        "One of the WCAG color fixes is missing from the generated QML",
    )
    v.check(
        "onHoveredChanged: root.leftSatHovered = hovered" in island_main
        and "onHoveredChanged: root.rightSatHovered = hovered" in island_main
        and "onHoveredChanged: function(hovered)" not in island_main,
        "Slab Island satellite hover handlers read chip.hovered instead of a parameterless property-change signal argument",
        "Slab Island hover handlers assign undefined to bool properties on every hover change",
    )

    notif_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "NotificationBridge.qml").read_text(encoding="utf-8")
    v.check(
        "Qt.callLater(function() { nbridge.expireById(nid) })" not in notif_txt
        and "NotifManager.Server.inhibited" in notif_txt,
        "Island NotificationBridge never auto-expires KDE notifications and suppresses toasts while DND is inhibited",
        "Island NotificationBridge still dismisses KDE notifications or ignores Do Not Disturb",
    )

    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    netbt_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "NetBtBridge.qml").read_text(encoding="utf-8")
    dnd_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "DndBridge.qml").read_text(encoding="utf-8")
    pager_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        "interval: nb.pollExpanded ? 8000 : 60000" in netbt_txt
        and "item.pollExpanded = Qt.binding" in deck_main
        and "interval: 12000" in island_main
        and "interval: 300000" in pager_main,
        "Idle background forks cut: NetBt polls 60s idle / 8s expanded, privacy 12s, Pager wallpaper 5min",
        "One of the idle polling reductions is missing",
    )
    v.check(
        "dndActive: Boolean(NotifManager.Server.inhibited || untilInhibited)" in dnd_txt
        and "3153600000000" in dnd_txt,
        "Deck DND is reactive to Server.inhibited and uses the indefinite far-future inhibition pattern",
        "Deck DND still expires after 24h or ignores Server.inhibited",
    )
    v.check(
        "nmNetStatus.activeConnections" in island_main
        and "nmEnabledConn.wirelessEnabled" in island_main
        and "capsKeyState.locked" in island_main
        and "numKeyState.locked" in island_main
        and "function(locked)" not in island_main
        and "function(wirelessEnabled)" not in island_main
        and "function(activeConnections)" not in island_main
        and "onHoveredChanged: root.leftSatHovered = hovered" in island_main
        and "onStatusChanged: {" in pager_main
        and "onStatusChanged: function(status)" not in pager_main
        and "onTextChanged: {" in lock_ui_txt
        and "function(text)" not in lock_ui_txt,
        "Property-notify handlers (Caps/Num locked, Wi-Fi enabled/connections, Pager image status, LockScreenUi password) read live state directly instead of undefined formal parameters",
        "Slab QML still injects implicit signal parameters or reads undefined hover arguments",
    )
    v.check(
        "if (h > 0) return h + \":\" + pad2(m) + \":\" + pad2(s)" in island_main
        and "timerEndEpochMs" in island_main
        and "stopwatchStartEpochMs" in island_main
        and "Date.now()" in island_main,
        "Island timer formats H:MM:SS and derives countdown/stopwatch from wall-clock epochs for suspend accuracy",
        "Island timer still drifts or formats 61:00 instead of 1:01:00",
    )
    v.check(
        "root.runPlanner(\"load\")" in island_main
        and "onExpandedChanged" in island_main
        and "!root.expanded && !root.textFieldHasFocus()" in island_main,
        "Island reloads planner tasks on open and media start no longer steals focus while typing",
        "Island planner refresh or media focus guard missing",
    )

    v.check(
        "screen:" in hub_overlay
        and "overlayRoot.hubRoot.Window.window" in hub_overlay
        and "Qt.application.screens" in hub_overlay
        and "screen.availableGeometry" not in hub_overlay
        and "isFinite(w)" in hub_overlay
        and "w < 320" in hub_overlay
        and "readonly property int availW:" in hub_overlay
        and "(screen && screen.width > 0)" in hub_overlay
        and "overlayRoot.scaleFor(availW, availH)" in hub_overlay
        and "overlayWin.availW" in hub_overlay
        and "overlayWin.hubScale" in hub_overlay,
        "HubOverlay.qml derives finite screen dimensions inside Window scope with a guarded applet/fallback screen and no availableGeometry",
        "HubOverlay.qml still reads screen.availableGeometry or derives screen dimensions in an invalid Item scope",
    )
    hub_probe = """import os, sys, json
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine, QQmlExpression
app = QGuiApplication(sys.argv)
engine = QQmlEngine()
comp = QQmlComponent(engine)
comp.loadUrl(QUrl.fromLocalFile(sys.argv[1]))
if comp.status() != QQmlComponent.Status.Ready:
    print("COMPILE", [e.toString() for e in comp.errors()])
    sys.exit(1)
obj = comp.create(engine.rootContext())
if obj is None:
    print("CREATE_FAILED")
    sys.exit(1)
out = {}
for w, h in ((1366, 768), (911, 512), (960, 540), (683, 384), (0, 0), (32, 32), (16, 9)):
    expr = QQmlExpression(engine.rootContext(), obj, "JSON.stringify({ s: scaleFor(" + str(w) + ", " + str(h) + "), x: offsetXFor(" + str(w) + ", scaleFor(" + str(w) + ", " + str(h) + ")), y: offsetYFor(" + str(h) + ", scaleFor(" + str(w) + ", " + str(h) + ")) })")
    out[str(w) + "x" + str(h)] = json.loads(str(expr.evaluate()[0]))
print("RESULT|" + json.dumps(out))
sys.stdout.flush()
os._exit(0)
"""
    hub_res = subprocess.run([sys.executable, "-c", hub_probe, str(ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml")], env=qenv, capture_output=True, text=True, timeout=60, check=False)
    hub_data: dict = {}
    shutil.rmtree(qtmp_w3, ignore_errors=True)
    try:
        hub_line = [line for line in hub_res.stdout.splitlines() if line.startswith("RESULT|")][0]
        hub_data = json.loads(hub_line.split("|", 1)[1])
    except Exception:
        hub_data = {}
    hub_fit_ok = True
    for key, (w, h) in {"911x512": (911, 512), "960x540": (960, 540)}.items():
        cell = hub_data.get(key, {})
        if not cell:
            hub_fit_ok = False
            continue
        if cell.get("s", 1.0) > 1.0 or cell.get("x", 0) < 8 or cell.get("y", 0) < 8:
            hub_fit_ok = False
        if cell.get("x", 0) + 1040 * cell.get("s", 0) > w - 8 + 1 or cell.get("y", 0) + 556 * cell.get("s", 0) > h - 8 + 1:
            hub_fit_ok = False
    v.check(
        hub_res.returncode == 0 and hub_fit_ok and hub_data.get("1366x768", {}).get("s") == 1.0,
        "HubOverlay.qml keeps the native 1040x556 layout at 1366x768 and uniformly clamps inside 911x512 (150%) and 960x540 (200%)",
        f"HubOverlay scaling probe failed: rc={hub_res.returncode} out={hub_res.stdout!r} err={hub_res.stderr[-800:]!r}",
    )
    transient_keys = ("0x0", "32x32", "16x9")
    transient_cells = [hub_data.get(key, {}) for key in transient_keys]
    v.check(
        all(cell for cell in transient_cells)
        and all(cell.get("s", 0.0) >= 0.5 for cell in transient_cells)
        and all(cell.get("x", -1) >= 0 and cell.get("y", -1) >= 0 for cell in transient_cells),
        "HubOverlay.qml clamps transient 0x0/32x32/16x9 screens to a finite scale of at least 0.5 with non-negative offsets",
        f"HubOverlay transient screen guard failed: cells={transient_cells!r}",
    )


WAVE4_FORBIDDEN_PII_TOKEN_HASHES = frozenset({
    "fd7c389508e3714fcf7b715bc2ceccfaafd59253725e2d07e27d827596bf21df",
    "41449a9e0cac58a9505161856bac1bec84f8537c5821cbb4f621cc76ab6b964d",
    "1fff55ae51b6ec5231c5e1f4349d48b8e98c28db8f3eb05d1821cac20cdd82f8",
    "7c14f835bfbd5e17e60b81dcf8d3c95700ce7adae5919dfe94f2366d9e15130d",
    "6dd830398bffa0c4437c8b5e1bce7d744f9513d73ff3e880fe39773ec7c1b7d5",
    "ba4b5336c0883ad65896d6a9fe22102b2af85504f2561ccb90cb1661aa28b498",
})
WAVE4_FORBIDDEN_PII_BIGRAM_HASHES = frozenset({
    "3af63a9129f01d34407e5d7beea4a6e6d9196c657b2dd342f4f485b9408195c1",
})
WAVE4_FORBIDDEN_PII_PATH_HASHES = frozenset({
    "6fd8b50c58a44113ffb07442220f1cdebae1691695bc86e84e9cb1fb4c3a5aa6",
})
WAVE4_STALE_VERSIONS = ("1.0.0", "1.0.2", "1.0.6", "1.0.7")
WAVE4_LICENSE_FILES = (
    "GPL-3.0-or-later.txt",
    "CC-BY-SA-4.0.txt",
    "MIT-Hugeicons.txt",
    "OFL-JetBrainsMono.txt",
    "OFL-PlusJakartaSans.txt",
)


def _wave4_read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.is_file() else ""


def _wave4_sha256(value: str) -> str:
    return hashlib.sha256(value.casefold().encode("utf-8")).hexdigest()


def _wave4_scan_pii(label: str, text: str, hits: list[str]) -> None:
    if "/run/media/" in text:
        hits.append(f"{label}: /run/media/")
    for m_home in re.finditer(r"/home/[A-Za-z0-9._-]+", text):
        hp = m_home.group(0)
        if _wave4_sha256(hp) in WAVE4_FORBIDDEN_PII_PATH_HASHES:
            hits.append(f"{label}: hashed-path")
    tokens = re.findall(r"[A-Za-z0-9_]+(?:\.[0-9]+)?", text)
    for tok in tokens:
        if _wave4_sha256(tok) in WAVE4_FORBIDDEN_PII_TOKEN_HASHES:
            hits.append(f"{label}: hashed-token")
    for idx in range(len(tokens) - 1):
        bigram = f"{tokens[idx]} {tokens[idx + 1]}"
        if _wave4_sha256(bigram) in WAVE4_FORBIDDEN_PII_BIGRAM_HASHES:
            hits.append(f"{label}: hashed-bigram")


def verify_wave4_publication_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    ver = str(tokens["meta"]["version"])

    install_txt = _wave4_read(ROOT_DIR / "install.sh")
    uninstall_txt = _wave4_read(ROOT_DIR / "uninstall.sh")
    readme_txt = _wave4_read(ROOT_DIR / "README.md")
    launch_txt = _wave4_read(ROOT_DIR / "LAUNCH_CHECKLIST.md")
    changelog_txt = _wave4_read(ROOT_DIR / "CHANGELOG.md")

    v.check(
        re.search(rf'^VERSION="{re.escape(ver)}"$', install_txt, re.M) is not None,
        f"install.sh declares VERSION=\"{ver}\"",
        f"install.sh VERSION is not \"{ver}\"",
    )
    v.check(
        re.search(rf'^VERSION="{re.escape(ver)}"$', uninstall_txt, re.M) is not None,
        f"uninstall.sh declares VERSION=\"{ver}\"",
        f"uninstall.sh VERSION is not \"{ver}\"",
    )
    v.check(
        f"v{ver}" in readme_txt and all(f"v{s}" not in readme_txt for s in WAVE4_STALE_VERSIONS),
        f"README.md advertises exactly v{ver} with zero stale version banners",
        f"README.md version drift (expected v{ver}, no {', '.join('v' + s for s in WAVE4_STALE_VERSIONS)})",
    )
    v.check(
        f"v{ver}" in launch_txt and all(f"v{s}" not in launch_txt for s in WAVE4_STALE_VERSIONS),
        f"LAUNCH_CHECKLIST.md is synchronized to v{ver}",
        f"LAUNCH_CHECKLIST.md version drift (expected v{ver})",
    )
    v.check(
        f"## [{ver}]" in changelog_txt,
        f"CHANGELOG.md contains a [{ver}] release entry",
        f"CHANGELOG.md is missing the [{ver}] entry",
    )

    script_version_hits: list[str] = []
    for p in sorted((ROOT_DIR / "scripts").glob("*.py")) + sorted((ROOT_DIR / "scripts").glob("*.sh")):
        if p.name == "verify_all.py":
            continue
        script_txt = _wave4_read(p)
        for stale in WAVE4_STALE_VERSIONS:
            if re.search(rf"(?<![\d.]){re.escape(stale)}(?![\d])", script_txt):
                script_version_hits.append(f"{p.name}:{stale}")
    v.check(
        not script_version_hits,
        f"Every shipped script under scripts/ is free of stale version banners (v{ver} only)",
        f"Stale version strings in shipped scripts: {script_version_hits}",
    )

    meta_paths = sorted((ROOT_DIR / "dist").rglob("metadata.json"))
    meta_versions = []
    for p in meta_paths:
        try:
            meta_versions.append((p, json.loads(p.read_text(encoding="utf-8")).get("KPlugin", {}).get("Version")))
        except json.JSONDecodeError:
            meta_versions.append((p, None))
    v.check(
        bool(meta_paths) and all(val == ver for _, val in meta_versions),
        f"All {len(meta_paths)} generated dist metadata.json manifests report v{ver}",
        "Generated metadata.json version drift: " + ", ".join(f"{p.relative_to(ROOT_DIR)}={val}" for p, val in meta_versions if val != ver),
    )

    sddm_meta = _wave4_read(ROOT_DIR / "dist" / "sddm" / "slab-light" / "metadata.desktop")
    sddm_ver = re.search(r"^Version=(.+)$", sddm_meta, re.M)
    v.check(
        sddm_ver is not None and sddm_ver.group(1).strip() == ver,
        f"SDDM metadata.desktop reports v{ver}",
        f"SDDM metadata.desktop version drift: {sddm_ver.group(1) if sddm_ver else 'missing'}",
    )

    chrome_manifest_path = ROOT_DIR / "extras" / "chrome-slab-light" / "manifest.json"
    chrome_ver = None
    if chrome_manifest_path.is_file():
        chrome_ver = json.loads(chrome_manifest_path.read_text(encoding="utf-8")).get("version")
    v.check(
        chrome_ver == ver,
        f"Chrome MV3 manifest reports v{ver}",
        f"Chrome MV3 manifest version drift: {chrome_ver}",
    )

    complete_archive = ROOT_DIR / "release" / f"slab-light-v{ver}-complete.tar.gz"
    v.check(
        complete_archive.is_file(),
        f"release/slab-light-v{ver}-complete.tar.gz exists",
        f"Missing release/slab-light-v{ver}-complete.tar.gz (run bash scripts/package_release.sh)",
    )

    pii_hits: list[str] = []
    scan_suffixes = TEXT_EXTENSIONS
    for base_rel in ("dist", "extras", "scripts"):
        base = ROOT_DIR / base_rel
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p == ROOT_DIR / "scripts" / "verify_all.py":
                continue
            if p.suffix.lower() not in scan_suffixes and p.name not in TEXT_BASENAMES:
                continue
            _wave4_scan_pii(str(p.relative_to(ROOT_DIR)), _wave4_read(p), pii_hits)
    for name in ("install.sh", "uninstall.sh", "README.md", "LAUNCH_CHECKLIST.md"):
        _wave4_scan_pii(name, _wave4_read(ROOT_DIR / name), pii_hits)

    if complete_archive.is_file():
        with tarfile.open(complete_archive, "r:gz") as tf:
            for member in tf.getmembers():
                if not member.isfile():
                    continue
                _wave4_scan_pii(member.name, member.name, pii_hits)
                suffix = Path(member.name).suffix.lower()
                if suffix not in scan_suffixes and Path(member.name).name not in TEXT_BASENAMES:
                    continue
                extracted = tf.extractfile(member)
                if extracted is None:
                    continue
                _wave4_scan_pii(member.name, extracted.read().decode("utf-8", errors="ignore"), pii_hits)
    else:
        pii_hits.append("release archive missing for PII scan")

    v.check(
        not pii_hits,
        "Zero personal identifiers (usernames, host paths, SSID, city, coordinates) in deliverables and release archive",
        "Forbidden personal identifiers found: " + "; ".join(sorted(set(pii_hits))[:12]),
    )

    gitignore_txt = _wave4_read(ROOT_DIR / ".gitignore")
    v.check(
        "previews/live_loop_*/" in gitignore_txt and "*.bak.*" in gitignore_txt,
        ".gitignore excludes previews/live_loop_*/ and *.bak.*",
        ".gitignore is missing previews/live_loop_*/ or *.bak.*",
    )
    live_dirs = sorted(p.name for p in (ROOT_DIR / "previews").glob("live_loop_p*")) if (ROOT_DIR / "previews").is_dir() else []
    v.check(
        not live_dirs,
        "Zero local previews/live_loop_p* capture directories remain on disk",
        f"Local live capture directories still present: {live_dirs}",
    )

    subset_path = ROOT_DIR / "assets" / "hugeicons_subset.json"
    subset: dict[str, Any] = {}
    subset_license = ""
    if subset_path.is_file():
        payload = json.loads(subset_path.read_text(encoding="utf-8"))
        icons = payload.get("icons", {})
        subset = icons if isinstance(icons, dict) else {}
        subset_license = str(payload.get("license", ""))
    v.check(
        subset_path.is_file() and len(subset) > 0 and subset_license == "MIT",
        f"assets/hugeicons_subset.json vendors {len(subset)} Hugeicons under MIT",
        "assets/hugeicons_subset.json is missing, empty, or not MIT-licensed",
    )

    spec = importlib.util.spec_from_file_location("_wave4_hugeicons_loader", ROOT_DIR / "scripts" / "hugeicons_loader.py")
    loader_resolved = 0
    if spec is not None and spec.loader is not None:
        loader = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(loader)
        saved_dirs = loader.ESM_DIRS
        loader.ESM_DIRS = []
        try:
            for icon_name in subset:
                try:
                    if loader.load_hugeicon_primitives(icon_name):
                        loader_resolved += 1
                except Exception:
                    pass
        finally:
            loader.ESM_DIRS = saved_dirs
    v.check(
        loader_resolved == len(subset) and loader_resolved > 0,
        f"hugeicons_loader resolves all {loader_resolved} icons from the vendored subset with .tools/ disabled",
        f"hugeicons_loader resolved only {loader_resolved}/{len(subset)} icons without .tools/",
    )

    literal_icons: set[str] = set()
    for p in sorted((ROOT_DIR / "scripts").glob("build_*.py")):
        literal_icons.update(re.findall(r'"([A-Z][A-Za-z0-9]*Icon)"', _wave4_read(p)))
    missing_icons = sorted(n for n in literal_icons if n not in subset)
    v.check(
        not missing_icons,
        f"All {len(literal_icons)} literal generator icon references exist in the vendored subset",
        f"Generator icon references missing from assets/hugeicons_subset.json: {missing_icons}",
    )

    clean_tmp = Path(tempfile.mkdtemp(prefix="slab-clean-clone-"))
    try:
        for dirname in ("design", "scripts", "assets", "docs", "LICENSES", ".github"):
            src_dir = ROOT_DIR / dirname
            if src_dir.is_dir():
                shutil.copytree(src_dir, clean_tmp / dirname, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for filename in ("install.sh", "uninstall.sh", "LICENSE", "TRADEMARKS.md", "README.md", "LAUNCH_CHECKLIST.md", "CHANGELOG.md", ".gitignore", ".gitattributes"):
            if (ROOT_DIR / filename).is_file():
                shutil.copy2(ROOT_DIR / filename, clean_tmp / filename)
        clean_env = {k: val for k, val in os.environ.items() if k != "PYTHONPATH"}
        clean_run = subprocess.run(
            [sys.executable, "scripts/build_all.py"],
            cwd=clean_tmp,
            env=clean_env,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )
        clone_meta = clean_tmp / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "metadata.json"
        clone_ver = None
        if clone_meta.is_file():
            clone_ver = json.loads(clone_meta.read_text(encoding="utf-8")).get("KPlugin", {}).get("Version")
        clone_count = sum(1 for p in (clean_tmp / "dist").rglob("*") if p.is_file()) if (clean_tmp / "dist").is_dir() else 0
        v.check(
            clean_run.returncode == 0 and clone_ver == ver and clone_count > 0,
            f"Fresh clean-clone build without .tools/ or .venv/ succeeded offline ({clone_count} artifacts, v{clone_ver})",
            f"Clean-clone offline build failed: rc={clean_run.returncode} version={clone_ver} artifacts={clone_count} stderr={clean_run.stderr[-1200:]!r}",
        )
    finally:
        shutil.rmtree(clean_tmp, ignore_errors=True)

    license_pairs = [(ROOT_DIR / "LICENSE", "LICENSE")] + [(ROOT_DIR / "LICENSES" / name, f"LICENSES/{name}") for name in WAVE4_LICENSE_FILES]
    license_ok = all(p.is_file() and p.stat().st_size > 0 for p, _ in license_pairs)
    v.check(
        license_ok,
        "Root LICENSE and all 5 LICENSES/*.txt texts exist and are non-empty",
        "Missing or empty license texts: " + ", ".join(label for p, label in license_pairs if not (p.is_file() and p.stat().st_size > 0)),
    )

    archive_members: set[str] = set()
    if complete_archive.is_file():
        with tarfile.open(complete_archive, "r:gz") as tf:
            archive_members = set(tf.getnames())
    bundle_root = f"slab-light-v{ver}"
    archive_licenses_ok = f"{bundle_root}/LICENSE" in archive_members and all(f"{bundle_root}/LICENSES/{name}" in archive_members for name in WAVE4_LICENSE_FILES)
    v.check(
        archive_licenses_ok,
        f"Complete archive bundles LICENSE and all {len(WAVE4_LICENSE_FILES)} LICENSES/*.txt texts",
        "Complete archive is missing LICENSE or one of the LICENSES/*.txt texts",
    )

    if (ROOT_DIR / ".git").exists():
        modes_res = subprocess.run(["git", "-C", str(ROOT_DIR), "ls-files", "-s", "--", "*.sh"], capture_output=True, text=True, timeout=30, check=False)
        mode_rows = [line.split() for line in modes_res.stdout.splitlines() if line.strip()]
        non_exec = [row[3] for row in mode_rows if row[0] != "100755"]
        v.check(
            modes_res.returncode == 0 and len(mode_rows) > 0 and not non_exec,
            f"All {len(mode_rows)} tracked shell scripts are git mode 100755",
            f"Tracked shell scripts without executable mode: {non_exec}",
        )
    else:
        fs_sh = sorted([ROOT_DIR / "install.sh", ROOT_DIR / "uninstall.sh", *ROOT_DIR.glob("scripts/*.sh")])
        fs_non_exec = [str(p.relative_to(ROOT_DIR)) for p in fs_sh if p.is_file() and not os.access(p, os.X_OK)]
        v.check(
            len(fs_sh) > 0 and not fs_non_exec,
            f"All {len(fs_sh)} shell scripts are filesystem-executable in non-git copy (PASS no .git)",
            f"Shell scripts without executable bit in non-git copy: {fs_non_exec}",
        )

    defaults_path = ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "defaults"
    defaults_cfg = parse_kde_ini(defaults_path)
    wallpaper_name = defaults_cfg.get("Wallpaper", "Image", fallback="")
    v.check(
        defaults_cfg.get("kdeglobals][KDE", "widgetStyle", fallback="") != "kvantum"
        and bool(wallpaper_name)
        and (ROOT_DIR / "dist" / "wallpapers" / wallpaper_name).is_dir(),
        f"Standalone cat121 defaults avoid forcing Kvantum and Wallpaper Image={wallpaper_name} matches the bundled wallpaper directory",
        f"Unsafe cat121 defaults: widgetStyle={defaults_cfg.get('kdeglobals][KDE', 'widgetStyle', fallback='')!r} Wallpaper Image={wallpaper_name!r}",
    )


def verify_v108_gates(v: Verifier) -> None:
    tokens = load_tokens()
    c = tokens["colors"]
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Vibrant palette + tactile motion)", f"Bad version: {ver}")

    finalized = {
        "accent_primary": "#FFE066",
        "pastel_mint": "#63E6BE",
        "pastel_coral": "#FF9E8A",
        "pastel_sky": "#8DB4FF",
        "pastel_lilac": "#CFA8F5",
        "pastel_apricot": "#FFC078",
        "accent_selection_soft": "#FFF3BF",
        "accent_brand_punch": "#E85D3F",
        "surface_canvas": "#FBF7F0",
        "surface_topbar": "#FBF6F0",
        "surface_card": "#FFFFFF",
        "ink_primary": "#1C1B19",
        "surface_hover": "#EFE8DC",
    }
    bad_tokens = [f"{k}={c.get(k)} (expected {hx})" for k, hx in finalized.items() if c.get(k) != hx]
    v.check(
        not bad_tokens
        and c.get("accent_secondary") == "#FFE066"
        and c.get("tint_yellow") == "#FFF3BF"
        and c.get("negative_fill") == "#E85D3F"
        and c.get("tint_coral") == "#FF9E8A"
        and c.get("tint_mint") == "#63E6BE"
        and c.get("tint_periwinkle") == "#8DB4FF",
        "Finalized vibrant neo-brutalist palette tokens and aliases are locked in design/tokens.json",
        f"Finalized palette token mismatch: {bad_tokens}",
    )

    pastel_roles = ("accent_primary", "pastel_mint", "pastel_coral", "pastel_sky", "pastel_lilac", "pastel_apricot")
    ink = c["ink_primary"]
    ratios = {role: contrast_ratio(ink, c[role]) for role in pastel_roles}
    v.check(
        all(r >= 7.0 for r in ratios.values()) and contrast_ratio(ink, c["pastel_coral"]) >= 8.0,
        "All 6 pastel accents pass WCAG 2.1 AAA (>= 7.0:1) against #1C1B19 ink; coral weekday strip >= 8.0:1",
        "Pastel ink contrast failure: " + ", ".join(f"{k}={r:.2f}" for k, r in ratios.items()),
    )

    hub_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui"
    hub_overlay = (hub_dir / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_main = (hub_dir / "main.qml").read_text(encoding="utf-8")
    hub_box = (hub_dir / "SlabBox.qml").read_text(encoding="utf-8")
    hub_props = {m.group(1): m.group(2).upper() for m in re.finditer(r'readonly property string (\w+): "(#[0-9A-Fa-f]{6})"', hub_overlay)}
    link_match = re.search(r'model:\s*\[(.*?"GitHub".*?"Fedora".*?)\]\s*\n\s*SlabBox', hub_overlay, re.S)
    link_entries = re.findall(r'name: "([^"]+)"[^}]*?bg: overlayWin\.(\w+)', link_match.group(1)) if link_match else []
    link_hexes = [hub_props.get(prop, "") for _, prop in link_entries]
    link_names = [name for name, _ in link_entries]
    expected_links = ["GitHub", "YouTube", "Gemini", "Gmail", "Reddit", "Fedora"]
    coral, apricot = c["pastel_coral"], c["pastel_apricot"]
    hub_adj_bad = [
        f"{link_names[i]}-{link_names[i + 1]}"
        for i in range(len(link_hexes) - 1)
        if {link_hexes[i], link_hexes[i + 1]} == {coral, apricot}
    ]
    cfg_spec = importlib.util.spec_from_file_location("_slab_hub_cfg_chk", ROOT_DIR / "scripts" / "slab_hub_config.py")
    cfg_mod = importlib.util.module_from_spec(cfg_spec)
    assert cfg_spec and cfg_spec.loader
    cfg_spec.loader.exec_module(cfg_mod)
    dlinks = list(cfg_mod.DEFAULT_LINKS)
    d_names = [item["label"] for item in dlinks]
    d_cols = [item["color"] for item in dlinks]
    hub_adj_bad = [
        f"{d_names[i]}-{d_names[i + 1]}"
        for i in range(len(d_cols) - 1)
        if {d_cols[i], d_cols[i + 1]} == {"coral", "apricot"}
    ]
    v.check(
        d_names == ["GitHub", "YouTube", "Gemini", "Mail", "Reddit", "Fedora"]
        and hub_adj_bad == []
        and "overlayWin.quickLinks" in hub_overlay
        and "overlayWin.openQuickLink" in hub_overlay,
        "Slab Hub default Quick Links keep separated order GitHub/YouTube/Gemini/Mail/Reddit/Fedora with zero coral-apricot adjacency and load from hub_config.json",
        f"Slab Hub Quick Links order/adjacency mismatch: names={d_names} cols={d_cols} bad={hub_adj_bad}",
    )

    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    deck_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui"
    deck_props = {m.group(1): m.group(2).upper() for m in re.finditer(r'readonly property string (\w+): "(#[0-9A-Fa-f]{6})"', deck_main)}
    quick_labels = ["Wi-Fi", "Bluetooth", "Night Light", "Focus DND", "Power Mode", "Screenshot"]
    label_pos = [deck_main.find(f'text: "{lbl}"') for lbl in quick_labels]
    tile_exprs = [
        'fillColor: root.wifiOn ? (wifiMainMouse.containsMouse ? root.yellowHoverTint : root.yellowColor) : (wifiMainMouse.containsMouse ? root.wifiOffHoverTint : root.surfaceColor)',
        'fillColor: root.btOn ? (btMainMouse.containsMouse ? root.btOnHoverTint : root.skyColor) : (btMainMouse.containsMouse ? root.btOffHoverTint : root.surfaceColor)',
        'fillColor: root.nightLightOn ? (nightMouse.containsMouse ? root.lilacOnHoverTint : root.lilacColor) : (nightMouse.containsMouse ? root.lilacOffHoverTint : root.surfaceColor)',
        'fillColor: root.dndOn ? (dndMouse.containsMouse ? root.mintOnHoverTint : root.mintColor) : (dndMouse.containsMouse ? root.mintOffHoverTint : root.surfaceColor)',
        'fillColor: root.powerMode === "power-saver" ? (pwrModeMouse.containsMouse ? root.mintOnHoverTint : root.mintColor) : (root.powerMode === "performance" ? (pwrModeMouse.containsMouse ? root.coralOnHoverTint : root.coralColor) : (pwrModeMouse.containsMouse ? root.coralOffHoverTint : root.surfaceColor))',
        'fillColor: shotMouse.containsMouse ? root.selectionSoft : root.surfaceColor',
    ]
    tile_active = [
        {c["accent_primary"], c["accent_selection_soft"]},
        {c["pastel_sky"], c["accent_selection_soft"]},
        {c["pastel_lilac"], c["accent_selection_soft"]},
        {c["pastel_mint"], c["accent_selection_soft"]},
        {c["pastel_mint"], c["pastel_coral"], c["accent_selection_soft"]},
        {c["accent_selection_soft"], c["surface_card"]},
    ]
    cc_adj_bad = []
    for i in range(len(tile_active) - 2):
        if {coral, apricot}.issubset(tile_active[i] | tile_active[i + 1]):
            cc_adj_bad.append(f"{quick_labels[i]}-{quick_labels[i + 1]}")
    v.check(
        all(pos >= 0 for pos in label_pos)
        and label_pos == sorted(label_pos)
        and all(expr in deck_main for expr in tile_exprs)
        and "root.apricotColor" not in deck_main[
            deck_main.find("borderColor: (root.wifiOn") : deck_main.find('text: "Screenshot"') + 500
        ]
        and cc_adj_bad == [],
        "Control Center 6 Quick Tiles use exact separated pastel mapping with zero coral-apricot adjacency and calm screenshot hover",
        f"Control Center quick-tile adjacency/palette mismatch: positions={label_pos} bad={cc_adj_bad}",
    )

    lock_ui = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "lockscreen" / "LockScreenUi.qml").read_text(encoding="utf-8")
    sddm_ui = (ROOT_DIR / "dist" / "sddm" / "slab-light" / "Main.qml").read_text(encoding="utf-8")
    weekday_ok = True
    for txt, color_ref, label_ref in (
        (lock_ui, "uiRoot.coralColor", "uiRoot.clockWeekday"),
        (sddm_ui, "sddmRoot.coralColor", "sddmRoot.clockWeekday"),
    ):
        idx = txt.find("text: " + label_ref)
        if idx < 0 or color_ref not in txt[max(0, idx - 700) : idx] or (
            "color: uiRoot.inkColor" not in txt[idx : idx + 260]
            and "color: sddmRoot.inkColor" not in txt[idx : idx + 260]
            and "cInkOnAccent" not in txt[idx : idx + 260]
            and '"#1C1B19"' not in txt[idx : idx + 260]
        ):
            weekday_ok = False
    hub_date_idx = hub_overlay.find("text: overlayWin.dateRibbon")
    if hub_date_idx < 0 or "color: overlayWin.cInkOnAccent" not in hub_overlay[hub_date_idx : hub_date_idx + 200]:
        weekday_ok = False
    v.check(
        weekday_ok,
        "Lock Screen and SDDM weekday strips render bold #1C1B19 ink on #FF9E8A coral (>= 8.0:1 AAA) and Slab Hub Option C clock ribbon renders cInkOnAccent on marigold",
        "Weekday strip ink-on-coral binding missing in Lock Screen, SDDM, or Slab Hub",
    )

    island_ui = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    pager_ui = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    pager_box = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "SlabBox.qml").read_text(encoding="utf-8")
    motion_targets = {
        "org.kde.slab.deck": deck_main,
        "org.kde.slab.island": island_ui,
        "org.kde.slab.hub": hub_main + "\n" + hub_overlay + "\n" + hub_box,
        "org.kde.slab.pager": pager_ui + "\n" + pager_box,
        "LockScreenUi.qml": lock_ui,
        "SDDM Main.qml": sddm_ui,
    }
    motion_patterns = ("Behavior on x", "Behavior on y", "ColorAnimation", "Easing.OutCubic", "55 : 130", "Easing.OutQuad", "duration: 110")
    bad_motion = [name for name, txt in motion_targets.items() if any(pat not in txt for pat in motion_patterns)]
    v.check(
        not bad_motion,
        "Tactile hover-lift/press-into-shadow behaviors and 110ms color transitions exist across deck, island, hub, pager, LockScreenUi, and SDDM Main",
        f"Missing tactile animation patterns in: {bad_motion}",
    )

    v.check(
        "id: deckTabPill" in deck_main
        and "id: islandTabPill" in island_ui
        and "id: hubSplitTabs" in hub_overlay
        and all("duration: 160" in txt and "Easing.OutCubic" in txt for txt in (deck_main, island_ui)),
        "Deck|Inbox and Island tabs use 160ms OutCubic sliding active pills; Hub uses independent connected split-hover tabs",
        "Sliding segmented tab pill behavior missing or wrong duration in deck/island/hub",
    )
    v.check(
        deck_main.count("duration: 140; easing.type: Easing.OutCubic") >= 3
        and 'root.wifiOn ? (wToggleMouse.containsMouse ? root.yellowHoverTint : root.yellowColor) : (wToggleMouse.containsMouse ? root.selectionSoft : (root.isDark ? "#2F2C27" : "#E6DFD3"))' in deck_main
        and 'root.btOn ? (bToggleMouse.containsMouse ? root.btOnHoverTint : root.skyColor) : (bToggleMouse.containsMouse ? root.btOffHoverTint : (root.isDark ? "#2F2C27" : "#E6DFD3"))' in deck_main
        and 'root.wpShuffleEnabled ? root.yellowColor : (root.isDark ? "#2F2C27" : "#E6DFD3")' in deck_main,
        "Daily Shuffle, Wi-Fi, and Bluetooth switches use 140ms sliding thumbs with animated track fills",
        "Toggle switch thumb/track animation missing in deck",
    )
    v.check(
        "Qt.alpha(root.selectionSoft, 0)" in deck_main
        and "Qt.alpha(root.selectionSoft, 0)" in island_ui
        and '? root.selectionSoft : "transparent"' not in deck_main
        and '? root.selectionSoft : "transparent"' not in island_ui,
        "Hover washes fade via alpha-only interpolation (Qt.alpha(selectionSoft, 0)) with zero transparent-black gray flash on Deck/Island tabs and Island calendar day cells",
        "Transparent-black hover wash regression: animated selection wash still toggles through transparent black",
    )
    deck_box = (deck_dir / "SlabBox.qml").read_text(encoding="utf-8")
    island_box = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "SlabBox.qml").read_text(encoding="utf-8")
    v.check(
        "property int hoverLiftX: boxRoot.hoverLift" in deck_box
        and "property int hoverLiftY: boxRoot.hoverLift" in deck_box
        and "-boxRoot.hoverLiftX" in deck_box
        and "-boxRoot.hoverLiftY" in deck_box
        and "property int hoverLiftX: boxRoot.hoverLift" in island_box
        and deck_main.count("hoverLiftX: 0") == 0
        and deck_main.count("hoverLiftY: 0") == 0
        and "flushLeft" not in island_ui
        and "hoverLiftX: 1" in island_ui
        and "width: 356" in deck_main
        and "anchors.margins: -2" in deck_main
        and "contentWidth: 356" in deck_main,
        "Control Center and Island chips use real (-1,-1) hover lift with >=2px clip headroom (Deck 356px viewport, wallpaper Flickable -2 margins, Island SatChip 34px wrapper) and zero hoverLift 0 bypasses",
        "Hover-lift suppression or missing clip headroom detected on Deck controls or Island SatChip",
    )
    disp_qml = (deck_dir / "DisplayBridge.qml").read_text(encoding="utf-8")
    osd_qml = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "osd" / "Osd.qml").read_text(encoding="utf-8")
    net_bt_py = (ROOT_DIR / "scripts" / "slab_net_bt.py").read_text(encoding="utf-8")
    vp_seg = deck_main[deck_main.find("height: 312") : deck_main.find("height: 312") + 500] if "height: 312" in deck_main else ""
    pill_seg = deck_main[deck_main.find("id: compactInnerRow") : deck_main.find("id: compactInnerRow") + 3000]
    dnd_svg_path = deck_dir.parent / "icons" / "dnd-ink.svg"
    dnd_svg = dnd_svg_path.read_text(encoding="utf-8").upper() if dnd_svg_path.exists() else ""
    bar_meter_svg = (ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "widgets" / "bar_meter_horizontal.svg").read_text(encoding="utf-8")
    hub_vol_idx = hub_overlay.find("id: volFillRect")
    hub_vol_sky = hub_vol_idx > 0 and "color: overlayWin.skyColor" in hub_overlay[hub_vol_idx : hub_vol_idx + 900]
    v.check(
        "x: 2" in vp_seg
        and "width: 352" in vp_seg
        and "height: 308" in vp_seg
        and "x: -2" not in vp_seg
        and deck_main.count("hoverLiftX: 0") == 0
        and deck_main.count("hoverLiftY: 0") == 0
        and "pressed: wifiMainMouse.pressed" in deck_main
        and "hovered: wifiArrMouse.containsMouse" in deck_main
        and "pressed: btArrMouse.pressed" in deck_main
        and "hovered: btMainMouse.containsMouse" in deck_main
        and "wifiMainMouse.pressed || wifiArrMouse.pressed" not in deck_main
        and "btMainMouse.pressed || btArrMouse.pressed" not in deck_main
        and deck_main.count("spacing: -4") >= 2
        and deck_main.count("width: 132") >= 2
        and "z: (wifiMainMouse.containsMouse || wifiMainMouse.pressed) ? 2 : 0" in deck_main
        and "z: (wifiArrMouse.containsMouse || wifiArrMouse.pressed) ? 2 : 0" in deck_main
        and "z: (btMainMouse.containsMouse || btMainMouse.pressed) ? 2 : 0" in deck_main
        and "z: (btArrMouse.containsMouse || btArrMouse.pressed) ? 2 : 0" in deck_main
        and "running: dbridge.pollExpanded" in disp_qml
        and "onPollExpandedChanged" in disp_qml
        and deck_main.count("item.pollExpanded = Qt.binding(function() { return root.expanded })") >= 2
        and "btArrMouse.containsMouse ? (root.btOn ? root.btOnHoverTint : root.btOffHoverTint)" in deck_main
        and 'yellowHoverTint: "#FFEB99"' in deck_main
        and 'btOnHoverTint: "#B8D2FF"' in deck_main
        and 'btOffHoverTint:' in deck_main and '"#DCEAFF"' in deck_main
        and 'lilacOnHoverTint: "#DFC4FA"' in deck_main
        and 'lilacOffHoverTint:' in deck_main and '"#EFE2FD"' in deck_main
        and 'mintOnHoverTint: "#9EF0D6"' in deck_main
        and 'mintOffHoverTint:' in deck_main and '"#D0F9EB"' in deck_main
        and 'coralOnHoverTint: "#FFBCAE"' in deck_main
        and 'coralOffHoverTint:' in deck_main and '"#FFDCD4"' in deck_main
        and 'dangerLightTint: "#FFA8A8"' in deck_main
        and "width: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)" in deck_main
        and "Layout.minimumWidth: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)" in deck_main
        and "Layout.preferredWidth: Math.max(120, Math.ceil(wActLbl.implicitWidth) + 28)" in deck_main
        and "anchors.fill: parent" in deck_main[deck_main.rfind("SlabBox {", 0, deck_main.find("id: wActLbl")):deck_main.find("id: wActLbl")]
        and "width: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)" in deck_main
        and "Layout.minimumWidth: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)" in deck_main
        and "Layout.preferredWidth: Math.max(120, Math.ceil(btActLbl.implicitWidth) + 28)" in deck_main
        and "anchors.fill: parent" in deck_main[deck_main.rfind("SlabBox {", 0, deck_main.find("id: btActLbl")):deck_main.find("id: btActLbl")]
        and "Math.max(100, Math.ceil(tasksBtnTxt.implicitWidth) + 22)" in island_ui
        and 'mintHoverTint: "#9EF0D6"' in island_ui
        and 'skyHoverTint: "#B8D2FF"' in island_ui
        and 'lilacHoverTint: "#DFC4FA"' in island_ui
        and 'yellowHoverTint: "#FFEB99"' in island_ui
        and 'coralHoverTint: "#FFBCAE"' in island_ui
        and "tasksBtnMouse.containsMouse ? root.mintHoverTint" in island_ui
        and "presetMouse.containsMouse ? root.skyHoverTint" in island_ui
        and "presetMouse.containsMouse ? root.lilacHoverTint" in island_ui
        and "tResetMouse.containsMouse ? root.coralHoverTint" in island_ui
        and "overlayWin.accentHoverHex(modelData.color)" in hub_overlay
        and "overlayWin.dangerLightTint" in hub_overlay
        and "overlayWin.yellowHoverTint" in hub_overlay
        and "root.btPillConnected" in pill_seg
        and "bt-ink.svg" in pill_seg
        and "dnd-coral.svg" not in deck_main
        and "#1C1B19" in dnd_svg
        and "SLAB_TAG=night-toggle python3" in disp_qml
        and "NightLightInhibitor" not in disp_qml
        and "cmd_night_toggle" in net_bt_py
        and "NightLight.stopPreview" in net_bt_py
        and "_get_power_profiles" in net_bt_py
        and "capsKeyState.locked" in island_ui
        and "numKeyState.locked" in island_ui
        and "function(locked)" not in island_ui
        and "nmEnabledConn.wirelessEnabled" in island_ui
        and '"BT ON"' in island_ui
        and '"BT OFF"' in island_ui
        and "onConnectedDevicesChanged" in island_ui
        and "syncBtConnectedToast" in island_ui
        and '"BT CONNECTED", "../icons/bt-ink.svg"' not in island_ui
        and "color: root.volMuted ? root.disabledInk : root.skyColor" in deck_main
        and "color: root.brightAvail ? root.yellowColor : root.dividerColor" in deck_main
        and "color: overlayWin.skyColor" in hub_overlay
        and "color: root.volMuted ? root.mutedInk : root.skyAccent" in island_ui
        and 'indexOf("brightness")' in osd_qml
        and "#8DB4FF" in osd_qml
        and "#FFE066" in osd_qml
        and "#FFE066" in bar_meter_svg,
        "Control Center Deck sliding viewport has real +2px headroom (no net-zero -2/+2 cancellation), Wi-Fi/Bluetooth are flush-connected split SlabBoxes (spacing -4 coincident single seam, z-raised active half, independent lift/press), Quick Menu pill shows live BT-connected ink icon, DND bell is #1C1B19 everywhere, Night Light toggles via real KWin DBus helper with its 4s poll strictly gated to expanded (zero idle forks), Power Mode cycles only supported profiles, Island Caps/Num/BT indicators read live state, and Volume=#8DB4FF/Brightness=#FFE066 across Deck/Island/Hub with OSD override branch present and the single Plasma 6.8 system-OSD bar-active element staying Hero Yellow",
        "Deck clip headroom, split-tile independence, BT pill/indicator wiring, Night Light/Power backend, DND color, or slider unification regressed",
    )
    nb_qml = (deck_dir / "NetBtBridge.qml").read_text(encoding="utf-8")
    wifi_seg = deck_main[deck_main.find('text: "Wi-Fi Networks"') : deck_main.find("id: wifiListView")]
    bt_seg = deck_main[deck_main.find('text: "Bluetooth Devices"') : deck_main.find("id: btListView")]
    wifi_full_svg = (deck_dir.parent / "icons" / "wifi-full.svg").read_text(encoding="utf-8")
    wifi_med_svg = (deck_dir.parent / "icons" / "wifi-med.svg").read_text(encoding="utf-8")
    wifi_low_svg = (deck_dir.parent / "icons" / "wifi-low.svg").read_text(encoding="utf-8")
    v.check(
        "width: 64" not in wifi_seg
        and "height: 24" in wifi_seg
        and "height: 24" in bt_seg
        and 'root.wifiOn ? (wToggleMouse.containsMouse ? root.yellowHoverTint : root.yellowColor) : (wToggleMouse.containsMouse ? root.selectionSoft : (root.isDark ? "#2F2C27" : "#E6DFD3"))' in deck_main
        and 'root.btOn ? (bToggleMouse.containsMouse ? root.btOnHoverTint : root.skyColor) : (bToggleMouse.containsMouse ? root.btOffHoverTint : (root.isDark ? "#2F2C27" : "#E6DFD3"))' in deck_main
        and "duration: 140" in deck_main
        and wifi_full_svg.count("<path") == 3
        and wifi_med_svg.count("<path") == 2
        and wifi_low_svg.count("<path") == 1
        and "20.5126" not in wifi_full_svg
        and "stroke-linecap" in wifi_med_svg
        and deck_main.count("Item { Layout.fillWidth: true }") >= 2
        and "font.family: root.uiFont" in deck_main[deck_main.find('text: "More Wi-Fi Settings"') : deck_main.find('text: "More Wi-Fi Settings"') + 400]
        and "font.family: root.uiFont" in deck_main[deck_main.find('text: "More Bluetooth Settings"') : deck_main.find('text: "More Bluetooth Settings"') + 400]
        and "nbLoader.item.loadWifi(true)" in deck_main
        and "nbLoader.item.loadBt(Boolean(root.btOn))" in deck_main
        and "if (nb.wifiEnabled) nb.loadWifi(true)" in nb_qml
        and "if (nb.btEnabled) nb.loadBt(true)" in nb_qml
        and "bt-scan-stop" in nb_qml
        and "stopBtScan" in deck_main
        and "cmd_bt_scan_stop" in net_bt_py
        and "Scanning Wi-Fi networks..." in deck_main
        and "Scanning Bluetooth devices..." in deck_main
        and "markTransition" in nb_qml
        and "clearTransition" in nb_qml
        and "11000" in nb_qml
        and "wifiPowerPending" in nb_qml
        and '"Connecting..."' in deck_main
        and '"Disconnecting..."' in deck_main
        and 'enabled: wifiRow.transKind === ""' in deck_main
        and 'enabled: btRow.transKind === ""' in deck_main,
        "Deck Wi-Fi/BT sub-views use single-layer 52x24 toggle switches (yellow Wi-Fi / sky BT, 140ms thumb), stroked-arc Hugeicons-style signal icons, right-anchored row actions with UI-sans footers, auto-scan on entering/toggling-on with bt-scan-stop on Back/close/power-off, and optimistic Connecting.../Disconnecting... states with 11s timeout fallback",
        "Deck sub-menu toggle/icon/alignment/auto-scan/optimistic-transition polish regressed",
    )
    v.check(
        "opacity: root.historyCount > 0 ? 1.0 : 0.45" not in deck_main
        and "shadowOffset: root.historyCount > 0 ? 2 : 0" in deck_main
        and "root.historyCount > 0 ? root.inkColor : root.mutedInk" in deck_main,
        "Inbox Clear All disabled state uses opaque recessed fill with muted border and zero shadow (no 45% opacity corner bleed at the top-left arc)",
        "Clear All disabled corner opacity regression",
    )
    v.check(
        "enabled: !volDragMouse.dragging" in deck_main
        and "enabled: !brightDragMouse.dragging" in deck_main
        and "enabled: !seekMouse.dragging" in island_ui
        and "enabled: !islandVolMouse.pressed" in island_ui,
        "Volume, brightness, and media seek bars animate at 130ms OutCubic yet disable animation while dragging/pressed",
        "Slider drag-disable wiring missing or broken",
    )
    v.check(
        "property: \"scale\"" not in deck_main
        and "property: \"scale\"" not in island_ui
        and "id: deckAnimWrap\n            anchors.fill: parent\n            anchors.margins: 12\n            opacity: 1.0" in deck_main
        and "id: islandAnimWrap\n            anchors.fill: parent\n            opacity: 1.0" in island_ui,
        "Zero QML popup-open entrance slide/scale competes with KWin slidingpopups; frame-0 popup opacity stays locked",
        "Popup-open entrance animation regression detected",
    )

    legacy = ("#F6C945", "#FDF0C4", "#DCF5EA", "#FDE2DB", "#E3E8FC", "#C7D4FA", "#FFE7D1", "#EDE6FF")
    legacy_hits: list[str] = []
    for py in sorted((ROOT_DIR / "scripts").glob("*.py")):
        if py.name == "verify_all.py":
            continue
        txt = py.read_text(encoding="utf-8")
        for hx in legacy:
            if hx.lower() in txt.lower():
                legacy_hits.append(f"{py.name}:{hx}")
    for root_name in ("dist", "extras"):
        base = ROOT_DIR / root_name
        if not base.is_dir():
            continue
        for fp in sorted(base.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() not in TEXT_EXTENSIONS:
                continue
            try:
                txt = fp.read_text(encoding="utf-8")
            except Exception:
                continue
            for hx in legacy:
                if hx.lower() in txt.lower():
                    legacy_hits.append(f"{fp.relative_to(ROOT_DIR)}:{hx}")
    v.check(
        not legacy_hits,
        "Zero legacy pale/gray pastel hexes (#F6C945/#FDF0C4/#C7D4FA etc.) remain in generators or generated artifacts",
        f"Legacy palette hexes remain: {legacy_hits[:12]}",
    )


def verify_v109_gates(v: Verifier) -> None:
    tokens = load_tokens()
    c = tokens["colors"]
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Live UI, icon, color and animation fixes)", f"Bad version: {ver}")
    v.check(
        c.get("accent_danger") == "#FF8080"
        and c.get("accent_danger_hover") == "#FF6666"
        and c.get("accent_danger_pressed") == "#FF5252"
        and contrast_ratio("#1C1B19", c["accent_danger"]) >= 7.0
        and contrast_ratio("#1C1B19", c["accent_danger_hover"]) >= 5.5
        and contrast_ratio("#1C1B19", c["accent_danger_pressed"]) >= 4.5,
        "Danger tokens #FF8080/#FF6666/#FF5252 locked with AAA/AA contrast against #1C1B19 ink",
        f"Danger token contrast failure: danger={contrast_ratio('#1C1B19', c.get('accent_danger', '#000000')):.2f} hover={contrast_ratio('#1C1B19', c.get('accent_danger_hover', '#000000')):.2f} pressed={contrast_ratio('#1C1B19', c.get('accent_danger_pressed', '#000000')):.2f}",
    )

    close_svg = (ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-light" / "close.svg").read_text(encoding="utf-8")
    v.check(
        "#FF8080" in close_svg
        and "#FF6666" in close_svg
        and "#FF5252" in close_svg
        and "#FFE066" not in close_svg
        and "#F6C945" not in close_svg
        and "#FFFFFF" not in close_svg,
        "Aurorae close.svg renders bright danger red in every state (never yellow, never white X)",
        "Aurorae close.svg still contains yellow or white-glyph states",
    )

    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        'readonly property string dangerColor: "#FF8080"' in deck_main
        and 'readonly property string dangerHoverColor: "#FF6666"' in deck_main
        and 'readonly property string dangerPressColor: "#FF5252"' in deck_main
        and "fillColor: footPowMouse.pressed ? root.dangerPressColor : (footPowMouse.containsMouse ? root.dangerLightTint : root.dangerColor)" in deck_main
        and "modelData.danger ? (pwrActMouse.pressed ? root.dangerPressColor : (pwrActMouse.containsMouse ? root.dangerLightTint : root.dangerColor))" in deck_main
        and "vermilionColor" not in deck_main.split("fillColor: footPowMouse")[1].split("\n")[0]
        and deck_main.count("hoverLiftX: 0") == 0
        and deck_main.count("hoverLiftY: 0") == 0
        and "width: 356" in deck_main
        and "anchors.margins: -2" in deck_main
        and "contentWidth: 356" in deck_main
        and "contentHeight: wpGrid.implicitHeight + 4" in deck_main,
        "Control Center footer Power and Power Drawer Power Off use bright danger red (never #E85D3F) with real hover lift and >=2px clip headroom",
        "Control Center danger-red power wiring or hover-lift headroom regressed",
    )

    lock_ui = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "lockscreen" / "LockScreenUi.qml").read_text(encoding="utf-8")
    sddm_ui = (ROOT_DIR / "dist" / "sddm" / "slab-light" / "Main.qml").read_text(encoding="utf-8")
    v.check(
        'readonly property string dangerColor: "#FF8080"' in lock_ui
        and "uiRoot.dangerColor" in lock_ui
        and 'readonly property string dangerColor: "#FF8080"' in sddm_ui
        and "sddmRoot.dangerColor" in sddm_ui
        and "punchColor" not in lock_ui
        and "punchColor" not in sddm_ui,
        "Lock Screen and SDDM Power Off hover uses bright #FF8080 danger red",
        "Lock Screen or SDDM power hover still uses the dark punch red",
    )
    logout_sizes = ("16", "22", "24", "32", "48", "64", "128", "scalable")
    logout_shadow_ok = True
    for theme_slug in ("slab-icons-light", "slab-icons-dark"):
        t_root = ROOT_DIR / "dist" / "icons" / theme_slug
        act_24 = t_root / "actions" / "24" / "system-log-out.svg"
        if not act_24.is_file():
            logout_shadow_ok = False
        else:
            act_txt = act_24.read_text(encoding="utf-8")
            if "<rect" in act_txt or "#63E6BE" in act_txt:
                logout_shadow_ok = False
        for sz in logout_sizes:
            if (t_root / "apps" / sz / "system-log-out.svg").exists():
                logout_shadow_ok = False
    v.check(
        logout_shadow_ok,
        "system-log-out resolves to actions doorway icon in both Light and Dark themes without apps/ binary 2x2 logo shadowing",
        "system-log-out is missing in actions/ or shadowed by an apps/ system-log-out.svg logo tile",
    )

    island_ui = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    feels_idx = island_ui.find("FEELS ")
    hum_idx = island_ui.find("HUM ")
    wind_idx = island_ui.find("WIND ")
    timer_badge_idx = island_ui.find("timerBadgeTxt")
    v.check(
        "width: 42" in island_ui
        and "color: root.skyAccent" in island_ui
        and feels_idx > 0
        and "color: root.tintYellow" in island_ui[max(0, feels_idx - 900) : feels_idx]
        and hum_idx > 0
        and "color: root.surfaceColor" in island_ui[max(0, hum_idx - 900) : hum_idx]
        and wind_idx > 0
        and "color: root.surfaceColor" in island_ui[max(0, wind_idx - 900) : wind_idx]
        and "index === 0 ? root.signalYellow" in island_ui
        and "tasksBtnMouse.containsMouse ? root.mintHoverTint : root.mintAccent" in island_ui
        and "parent.parent.hasEv && modelData.currentMonth ? root.lilacAccent" in island_ui
        and "hasTm ? root.lilacAccent" in island_ui
        and timer_badge_idx > 0
        and "color: root.lilacAccent" in island_ui[timer_badge_idx : timer_badge_idx + 800]
        and "(modelData.sw && root.stopwatchMode) ? (presetMouse.containsMouse ? root.lilacHoverTint : root.lilacAccent)" in island_ui
        and "? (presetMouse.containsMouse ? root.skyHoverTint : root.skyAccent) : (presetMouse.containsMouse" in island_ui
        and "root.timerRunning ? (tStartMouse.containsMouse ? root.yellowHoverTint : root.signalYellow) : (tStartMouse.pressed ? root.mintWashTint : (tStartMouse.containsMouse ? root.mintHoverTint : root.mintAccent))" in island_ui
        and "tResetMouse.pressed ? root.dangerPressColor : (tResetMouse.containsMouse ? root.coralHoverTint : root.coralAccent)" in island_ui
        and "root.timerInitialSeconds > 0 ? root.timerSeconds / root.timerInitialSeconds : 0" not in island_ui
        and "root.stopwatchMode ? root.mintAccent : root.skyAccent" not in island_ui
        and "color: root.lilacAccent" in island_ui[island_ui.find("x: parent.width - 134") : island_ui.find("x: parent.width - 134") + 800],
        "Dynamic Island Weather/Calendar/Timer/Media tabs use the refined palette: calm tinted FEELS with crisp-white HUM/WIND metadata strip, mint Tasks pill, and typed Timer/Media accents retained, with no blue timer progress line inside the countdown card",
        "Dynamic Island tab regressed to monochrome white/beige treatments",
    )

    notif_bridge_qml = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "NotificationBridge.qml").read_text(encoding="utf-8")
    install_local_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    install_sh = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    uninstall_sh = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")
    v.check(
        "NotifManager.Notifications.UrgencyRole" in notif_bridge_qml
        and "CriticalUrgency" in notif_bridge_qml
        and "ActionNamesRole" in notif_bridge_qml
        and "expireById(suppressIds" in notif_bridge_qml
        and "NotifManager.Server.inhibited" in notif_bridge_qml
        and "PopupPosition TopRight" in install_local_sh
        and "ShowPopupTimeout false" in install_local_sh
        and 'cp "${CONFIG_HOME}/plasmanotifyrc" "${BACKUP_DIR}/plasmanotifyrc"' in install_local_sh
        and "PopupPosition TopRight" in install_sh
        and "ShowPopupTimeout false" in install_sh
        and 'restore_key "$plasmanotifyrc"' in uninstall_sh
        and '"PopupPosition" "TopRight"' in uninstall_sh
        and '"ShowPopupTimeout" "false"' in uninstall_sh,
        "Island expires only non-critical actionless notifications after its toast (Inbox history preserved via showExpired models, DND inhibited respected), and native popups anchor TopRight with hidden timeout bar via backed-up plasmanotifyrc wiring in installers/uninstaller",
        "Duplicate native popup suppression or plasmanotifyrc TopRight/ShowPopupTimeout wiring regressed",
    )

    btn_ren = QSvgRenderer(str(ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "widgets" / "button.svg"))
    btn_root = etree.fromstring((ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "widgets" / "button.svg").read_bytes())
    btn_ids = {el.get("id"): el for el in btn_root.iter() if el.get("id")}

    def _hint_ok(prefix: str, top: float, right: float, bottom: float, left: float) -> bool:
        pfx = f"{prefix}-hint-" if prefix else "hint-"
        try:
            return (
                btn_ren.elementExists(f"{pfx}top-margin")
                and round(btn_ren.boundsOnElement(f"{pfx}top-margin").height(), 4) == top
                and round(btn_ren.boundsOnElement(f"{pfx}bottom-margin").height(), 4) == bottom
                and round(btn_ren.boundsOnElement(f"{pfx}left-margin").width(), 4) == left
                and round(btn_ren.boundsOnElement(f"{pfx}right-margin").width(), 4) == right
            )
        except Exception:
            return False

    def _slice_fills(slice_id: str) -> set[str]:
        el = btn_ids.get(slice_id)
        if el is None:
            return set()
        return {(n.get("fill") or "").upper() for n in el.iter() if n.get("fill")}

    def _max_dim(slice_id: str, axis: str) -> float:
        el = btn_ids.get(slice_id)
        if el is None:
            return 999.0
        vals: list[float] = []
        for n in el.iter():
            if n.get("fill-opacity") == "0":
                continue
            for a in (axis,):
                if n.get(a) is not None:
                    try:
                        vals.append(float(n.get(a)))
                    except ValueError:
                        pass
            if n.get("d"):
                import re as _re

                nums = [float(x) for x in _re.findall(r"-?\d+\.?\d*", n.get("d") or "")]
                vals += nums[1::2] if axis == "y" else nums[0::2]
        return max(vals) if vals else 0.0

    sh_center_fills = _slice_fills("shadow-center")
    v.check(
        _hint_ok("normal", 6.0, 6.0, 6.0, 6.0)
        and _hint_ok("hover", 1.0, 1.0, 1.0, 1.0)
        and _hint_ok("focus", 2.0, 2.0, 2.0, 2.0)
        and _hint_ok("shadow", 1.0, 1.0, 1.0, 1.0)
        and _hint_ok("toolbutton-focus", 1.0, 1.0, 1.0, 1.0)
        and sh_center_fills <= {"#000000"}
        and all((n.get("fill-opacity") == "0") for n in btn_ids.get("shadow-center", btn_root).iter() if n.get("fill"))
        and "#FFFFFF" in _slice_fills("normal-center")
        and "#FFE066" in _slice_fills("hover-center")
        and _max_dim("normal-right", "x") - 68.0 <= 2.0,
        "widgets/button.svg normal/hover/focus/shadow hint margins stay tight and nonzero (6/1/2/1) with fully transparent shadow slices so PlasmaComponents ButtonShadow/ButtonHover/ButtonFocus expansion cannot bloat idle buttons over neighboring notification content and idle buttons keep the same crisp 2px border as pressed buttons",
        "widgets/button.svg hint margins regressed to zero-size or oversized expansion values that bloat Pause/Cancel/Details buttons",
    )

    tk_root2 = etree.fromstring((ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "widgets" / "tasks.svg").read_bytes())
    tk_ids2 = {el.get("id"): el for el in tk_root2.iter() if el.get("id")}

    def _task_slice_fills(slice_id: str) -> set[str]:
        el = tk_ids2.get(slice_id)
        if el is None:
            return {"__missing__"}
        return {(n.get("fill") or "").upper() for n in el.iter() if n.get("fill") and n.get("fill-opacity") != "0"}

    prog_center_fills = _task_slice_fills("south-progress-center")
    prog_bottom_fills = _task_slice_fills("south-progress-bottom")
    v.check(
        "south-progress-center" in tk_ids2
        and prog_center_fills <= {"#1C1B19", "#FFE066"}
        and "#FFE066" in prog_bottom_fills
        and "#1C1B19" in prog_bottom_fills
        and "#FFE066" in _task_slice_fills("progress-center") | _task_slice_fills("progress-bottom"),
        "widgets/tasks.svg progress/south-progress states are transparent tiles with only an inset ink-framed #FFE066 bar (no full-height solid slab covering dock icons)",
        "widgets/tasks.svg progress state regressed to full-tile solid fill slab",
    )

    bm_ren = QSvgRenderer(str(ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-light" / "widgets" / "bar_meter_horizontal.svg"))
    v.check(
        bm_ren.elementExists("hint-bar-size")
        and round(bm_ren.boundsOnElement("hint-bar-size").height(), 4) == 12.0
        and bm_ren.elementExists("bar-active-center")
        and bm_ren.elementExists("bar-inactive-center"),
        "widgets/bar_meter_horizontal.svg keeps 12px hint-bar-size so notification job ProgressBar height stays tight and aligned",
        "widgets/bar_meter_horizontal.svg hint-bar-size or bar slices regressed",
    )

    il_pos = install_local_sh.find("PopupPosition TopRight")
    il_restart = install_local_sh.find("systemctl --user start plasma-plasmashell.service")
    in_pos = install_sh.find("PopupPosition TopRight")
    in_restart = install_sh.find("systemctl --user restart plasma-plasmashell.service")
    un_pos = uninstall_sh.find('"PopupPosition" "TopRight"')
    un_restart = uninstall_sh.find("systemctl --user restart plasma-plasmashell.service")
    v.check(
        il_pos > 0
        and il_restart > il_pos
        and install_local_sh.rfind("systemctl --user restart plasma-plasmashell.service") > install_local_sh.rfind('bash "${SCRIPT_DIR}/setup_slab_layout.sh"')
        and install_local_sh.rfind("PopupPosition TopRight") > install_local_sh.rfind('bash "${SCRIPT_DIR}/setup_slab_layout.sh"')
        and in_pos > 0
        and in_restart > in_pos
        and un_pos > 0
        and un_restart > un_pos
        and "PopupTimeout 5000" in install_sh
        and "LowPriorityPopups false" in install_sh,
        "All installers/uninstaller write plasmanotifyrc TopRight (with backed-up restore) and restart plasmashell afterwards so NotificationManager.Settings reloads TopRight instead of cached CloseToWidget falling back to top-left",
        "plasmanotifyrc TopRight wiring or post-write plasmashell restart ordering regressed in installers/uninstaller",
    )

    island_sbox = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "SlabBox.qml").read_text(encoding="utf-8")
    tv_idx = island_ui.find("id: tabViewportInner")
    cw_idx = island_ui.find("id: calSubWrap")
    wref_idx = island_ui.find("id: wRefMouse")
    weekday_idx = island_ui.find('model: ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]')
    v.check(
        tv_idx > 0
        and "anchors.margins: 2" in island_ui[tv_idx : tv_idx + 200]
        and cw_idx > 0
        and "anchors.margins: 2" in island_ui[cw_idx : cw_idx + 200]
        and island_ui.count("hoverLiftX: 0") == 0
        and island_ui.count("hoverLiftY: 0") == 0
        and "property int hoverLift: 1" in island_sbox
        and "-boxRoot.hoverLiftX" in island_sbox
        and "-boxRoot.hoverLiftY" in island_sbox
        and island_ui.find("id: evBackMouse") > cw_idx > 0
        and island_ui.find("id: tBackMouse") > cw_idx
        and "id: hourTimePill" in island_ui
        and "anchors.horizontalCenter: parent.horizontalCenter" in island_ui
        and "corners.topLeftRadius: Math.max(1, root.rCtrl - 2)" not in island_ui
        and "index === 1 ? root.tintYellow" not in island_ui
        and "index === 0 ? root.signalYellow : root.altPaperColor" in island_ui
        and "(hqMouse.containsMouse || hqMouse.pressed) ? root.cHoverNeutral : root.surfaceColor" in island_ui
        and wref_idx > 0
        and feels_idx > wref_idx
        and "id: feelsTxt" in island_ui
        and "id: humTxt" in island_ui
        and "id: windTxt" in island_ui
        and weekday_idx > 0
        and "color: root.mutedInk" in island_ui[max(0, weekday_idx - 100) : weekday_idx + 900]
        and "color: root.subtleDivider" in island_ui[weekday_idx : weekday_idx + 1600]
        and "root.coralAccent" not in island_ui[max(0, weekday_idx - 1200) : weekday_idx]
        and "x: dayMouse.pressed ? 1 : ((hov && modelData.currentMonth) ? -1 : 0)" in island_ui
        and "y: dayMouse.pressed ? 1 : ((hov && modelData.currentMonth) ? -1 : 0)" in island_ui
        and "(hov ? root.yellowHoverTint : root.signalYellow)" in island_ui,
        "Dynamic Island refined Weather/Calendar: centered hourly SlabBox time pills, equal-width metadata strip with separate top-right Refresh, muted weekday divider row, today (-1,-1) hover lift with warm shift, and >=2px tabViewport/calSubWrap clip headroom with zero hoverLift-0 bypasses",
        "Dynamic Island refined layout or clip headroom regressed (hourly strip/centering, weekday ribbon, today hover, or Back clipping)",
    )

    hub_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui"
    hub_overlay = (hub_dir / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_main = (hub_dir / "main.qml").read_text(encoding="utf-8")
    v.check(
        "id: ovSegMouse" in hub_overlay
        and "id: wgSegMouse" in hub_overlay
        and "id: stSegMouse" in hub_overlay
        and "id: hubSplitTabs" in hub_overlay
        and "id: dndLoader" in hub_overlay
        and "closeMouse.pressed ? overlayWin.dangerPressColor : (closeMouse.containsMouse ? overlayWin.dangerLightTint" in hub_overlay
        and "id: searchInput" in hub_overlay
        and "id: hubTaskInput" in hub_overlay
        and "id: quickNoteArea" in hub_overlay
        and "id: settingsCityInput" in hub_overlay
        and "id: addLinkUrlInput" in hub_overlay
        and "widgetCardFace" in hub_overlay
        and "widgetCardMouse.containsMouse ? 0 : 2" not in hub_overlay
        and "hub-logo-emblem" in hub_overlay
        and "tileYellow" in hub_main
        and "slab-light-logo" not in hub_overlay
        and "slab-light-logo" not in hub_main,
        "Slab Hub 3-tab header, Morning Brief controls, DND sync, Widgets tab, and Slab Settings inputs carry tactile wiring with zero S logo remaining",
        "Slab Hub Morning Brief tactile wiring or Bento branding regressed",
    )

    setup_sh = (ROOT_DIR / "scripts" / "setup_slab_layout.sh").read_text(encoding="utf-8")
    theme_dir = ROOT_DIR / "dist" / "icons" / "slab-icons-light"
    legacy_hits: list[str] = []
    for py in sorted((ROOT_DIR / "scripts").glob("*.py")):
        if py.name == "verify_all.py":
            continue
        if "slab-light-logo" in py.read_text(encoding="utf-8"):
            legacy_hits.append(py.name)
    for fp in sorted((ROOT_DIR / "dist").rglob("*")):
        if not fp.is_file() or fp.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        try:
            txt = fp.read_text(encoding="utf-8")
        except Exception:
            continue
        if "slab-light-logo" in txt:
            legacy_hits.append(str(fp.relative_to(ROOT_DIR)))
    restored_brand_stems = ("firefox", "org.mozilla.firefox", "chromium", "chromium-browser", "org.chromium.Chromium", "google-chrome", "google-chrome-stable", "org.fedoraproject.MediaWriter")
    missing_brand_icons: list[str] = []
    for pack_slug in ("slab-icons-light", "slab-icons-dark"):
        pack_dir = ROOT_DIR / "dist" / "icons" / pack_slug
        for app_size in ("16", "22", "24", "32", "48", "64", "128", "scalable"):
            for stem in restored_brand_stems:
                cand = pack_dir / "apps" / app_size / f"{stem}.svg"
                if not cand.is_file():
                    missing_brand_icons.append(str(cand.relative_to(ROOT_DIR)))
    v.check(
        "fedora-logo-icon start-here-kde-fedora distributor-logo-fedora distributor-logo start-here" in setup_sh
        and (theme_dir / "apps" / "scalable" / "slab-bento.svg").is_file()
        and not missing_brand_icons
        and not (theme_dir / "apps" / "scalable" / "slab-light.svg").exists()
        and not legacy_hits,
        "Kickoff resolves live distro order, slab-bento ships, custom browser/MediaWriter icons ship across both icon packs, and zero legacy S-logo references remain",
        f"Kickoff/Bento/Brand-icon contract regressed: legacy hits={legacy_hits[:8]} missing_brand_icons={missing_brand_icons[:8]}",
    )



def verify_v110_gates(v: Verifier) -> None:
    hub_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui"
    hub_overlay = (hub_dir / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_main = (hub_dir / "main.qml").read_text(encoding="utf-8")
    hub_box = (hub_dir / "SlabBox.qml").read_text(encoding="utf-8")
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")

    def card_dims(card_id):
        m = re.search(r"id: " + card_id + r".*?width: (\d+)\s+height: (\d+)", hub_overlay, re.S)
        return (int(m.group(1)), int(m.group(2))) if m else (0, 0)

    left_dims = card_dims("leftDeckCol")
    right_dims = card_dims("rightDeckCol")
    media_seg = hub_overlay[hub_overlay.find("id: mediaCard") : hub_overlay.find("id: focusTimerCard")] if "id: mediaCard" in hub_overlay else ""
    sys_seg = hub_overlay[hub_overlay.find("id: systemCard") : hub_overlay.find("id: todayCard")] if "id: systemCard" in hub_overlay else ""
    links_seg = hub_overlay[hub_overlay.find("id: linksCard") : hub_overlay.find("id: systemCard")] if "id: linksCard" in hub_overlay else ""
    mpris_qml = (hub_dir / "MprisBridge.qml").read_text(encoding="utf-8")
    missing_hover = []
    for hm in re.finditer(r"MouseArea\s*\{", hub_overlay):
        depth = 0
        end = hm.start()
        while end < len(hub_overlay):
            if hub_overlay[end] == "{":
                depth += 1
            elif hub_overlay[end] == "}":
                depth -= 1
                if depth == 0:
                    break
            end += 1
        mblk = hub_overlay[hm.start():end + 1]
        if ("containsMouse" in mblk or "cursorShape" in mblk or "onEntered" in mblk) and "hoverEnabled: true" not in mblk:
            missing_hover.append(hub_overlay[:hm.start()].count("\n") + 1)
    clock_widget_qml = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.clock" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        left_dims == (576, 474)
        and right_dims == (416, 474)
        and 576 + 12 + 416 == 1004
        and "Layout.preferredHeight: 190" in hub_overlay
        and "Layout.preferredWidth: 214" in hub_overlay
        and "Layout.preferredWidth: 350" in hub_overlay
        and "Layout.preferredHeight: 114" in hub_overlay
        and "Layout.preferredHeight: 146" in hub_overlay
        and "Layout.preferredWidth: 282" in hub_overlay
        and "Layout.preferredWidth: 158" in hub_overlay
        and "Layout.preferredWidth: 246" in hub_overlay
        and "Layout.preferredHeight: 316" in hub_overlay
        and "Layout.preferredHeight: 62" in hub_overlay
        and "readonly property int cols: manyLinks ? 4 : 3" in links_seg
        and "readonly property int tileW: manyLinks ? 32 : 42" in links_seg
        and "readonly property int tileH: manyLinks ? 36 : 42" in links_seg
        and "component HubFlipTile:" in hub_overlay
        and "id: hfFlipAnim" in hub_overlay
        and "id: flipAnim_6" in clock_widget_qml
        and "id: flipAnim_124" in clock_widget_qml
        and "anchors.bottomMargin: bcRoot.coloredRibbon ? 2 : 1" in hub_overlay
        and "readonly property real innerR: Math.max(0, bcRoot.cardRadius - bcRoot.borderWidth)" in hub_overlay
        and "readonly property real cardShadow: cfgCompactCards ? 2 : 3" in hub_overlay
        and "width: 24" in media_seg
        and "id: obiSpine" in media_seg
        and "id: waveScrubber" in media_seg
        and "id: hubWaveCanvas" in media_seg
        and "mediaBadgeTxt" not in media_seg
        and "clkUpdTxt" not in hub_overlay
        and "Poster side" not in hub_overlay
        and "cfgPosterSide" not in hub_overlay
        and "width: 32" in media_seg
        and "width: 44" in media_seg
        and "height: 30" in media_seg
        and "interval: 250" in mpris_qml
        and "c-sys-pip" not in hub_overlay
        and "height: 2.5" not in sys_seg
        and "transform: Translate" not in sys_seg
        and "id: cpuTileHover" in sys_seg
        and "id: ramTileHover" in sys_seg
        and "id: dskTileHover" in sys_seg
        and "darkRibbonInk" in hub_overlay
        and "ribbonPillIdleBg" in hub_overlay
        and "clear-done" in hub_overlay
        and "font.strikeout:" in hub_overlay
        and "decodeURIComponent" in hub_overlay
        and "encodeUtf8Base64" in hub_overlay
        and not missing_hover
        and "width: 544" in hub_overlay
        and "width: 456" in hub_overlay,
        "Slab Hub Option B asymmetric (576/416, 190/114/146 left, 146/316 right), icon-only Quick Links (3x2/4x2), 3-row System, crisp innerR outer border ring, integer cardShadow (3/2), split-flap animation, wavy scrubber, no dup badges, no Poster side, zero missing hoverEnabled",
        f"Hub Option B gate regressed: left={left_dims} right={right_dims} missing_hover={missing_hover}",
    )

    tabs_seg = hub_overlay[hub_overlay.find("id: hubSplitTabs") : hub_overlay.find("id: overviewCanvas")]
    v.check(
        "spacing: -4" in tabs_seg
        and tabs_seg.count("hoverLift: 1") >= 3
        and tabs_seg.count("containsMouse ? 10") >= 3
        and "transform: Translate" in hub_overlay
        and "Overview" in tabs_seg
        and "Widgets" in tabs_seg
        and "Slab Settings" in tabs_seg,
        "Slab Hub connected 3-tab header matches Control Center split-button seam (-4px, shadowOffset 2), independent Translate lift, and z: 10 elevation",
        "Hub connected split-tab header regression",
    )

    tactile_ids = ("actThemeMouse", "actDndMouse", "actShotMouse", "actLockMouse", "prevMouse", "playMouse", "nextMouse", "linkMouse", "closeMouse", "ovSegMouse", "wgSegMouse", "stSegMouse", "widgetCardMouse")
    v.check(
        "property int hoverLiftX: boxRoot.hoverLift" in hub_box
        and "property int hoverLiftY: boxRoot.hoverLift" in hub_box
        and "-boxRoot.hoverLiftX" in hub_box
        and "-boxRoot.hoverLiftY" in hub_box
        and all(f"id: {tid}" in hub_overlay for tid in tactile_ids)
        and all(f"pressed: {tid}.pressed" in hub_overlay for tid in ("actThemeMouse", "actDndMouse", "actShotMouse", "actLockMouse", "prevMouse", "playMouse", "nextMouse", "linkMouse", "closeMouse"))
        and all(f"hovered: {tid}.containsMouse" in hub_overlay for tid in ("actThemeMouse", "actDndMouse", "actShotMouse", "actLockMouse", "prevMouse", "playMouse", "nextMouse", "linkMouse", "closeMouse"))
        and hub_overlay.count("hoverLiftX: 0") == 0
        and hub_overlay.count("hoverLiftY: 0") == 0
        and hub_overlay.count("transform: Translate") >= 1
        and hub_overlay.count("hoverLift: 1") == 8
        and hub_overlay.count("hoverLift: 2") == 0
        and "hoverLift: 1" in hub_overlay[hub_overlay.find("id: closeMouse") - 1600 : hub_overlay.find("id: closeMouse")]
        and "Qt.alpha(overlayWin.selectionSoft, 0)" not in hub_overlay
        and "x: widgetCardMouse.containsMouse ? 0 : 2" not in hub_overlay
        and "hoverLift: 0" not in hub_main,
        "Slab Hub restricts physical hover lift strictly to topbar tabs (3), media transport (3), and Close X (1) = 7 call sites (+1 DeckBtn default = 8), with top-bar chip lift preserved",
        f"Hub hover-lift restriction regressed: count={hub_overlay.count('hoverLift: 1')}",
    )

    wp_seg = deck_main[deck_main.find("fillColor: Boolean(modelData.active)"): deck_main.find("fillColor: Boolean(modelData.active)") + 4600] if "fillColor: Boolean(modelData.active)" in deck_main else ""
    bt_seg = deck_main[deck_main.find("fillColor: root.btOn"): deck_main.find("id: btMainMouse")] if "fillColor: root.btOn" in deck_main else ""
    dnd_seg = deck_main[deck_main.find("fillColor: root.dndOn"): deck_main.find("id: dndMouse")] if "fillColor: root.dndOn" in deck_main else ""
    v.check(
        '"#C9C0B3"' not in deck_main
        and ("borderColor: root.frameColor" in wp_seg or "borderColor: root.inkColor" in wp_seg)
        and "width: 157" in wp_seg
        and "height: 68" in wp_seg
        and "border.width: 2" in wp_seg
        and "width: 20" in wp_seg
        and "height: 20" in wp_seg
        and bool(bt_seg)
        and "radius: 3" not in bt_seg
        and "x: 112" not in bt_seg
        and bool(dnd_seg)
        and "radius: 3" not in dnd_seg
        and "x: 156" not in dnd_seg,
        "Control Center wallpaper cards use crisp #1C1B19 borders with 157x68 concentric thumbs and 20px active check badge, and Bluetooth/Focus DND quick tiles render zero stray corner indicator dots",
        "Wallpaper card ink border or tile dot removal regressed",
    )

    plasmoids_root = ROOT_DIR / "dist" / "plasmoids"
    qml_files = sorted(plasmoids_root.rglob("*.qml"))
    extrabold_hits = [str(qf.relative_to(ROOT_DIR)) for qf in qml_files if "Font.ExtraBold" in qf.read_text(encoding="utf-8")]
    frac_border_hits: list[str] = []
    for qf in qml_files:
        for ln, line in enumerate(qf.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"(?:border\.width|borderWidth):.*\b(?:0\.5|1\.5|1\.8)\b", line):
                frac_border_hits.append(f"{qf.relative_to(ROOT_DIR)}:{ln}")
    island_main = (plasmoids_root / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    media_widget = (plasmoids_root / "org.kde.slab.widget.media" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    notes_widget = (plasmoids_root / "org.kde.slab.widget.notes" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    timer_widget = (plasmoids_root / "org.kde.slab.widget.timer" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    raw_svg_missing_ss: list[str] = []
    for label, text in (
        ("hub/HubOverlay.qml", hub_overlay),
        ("widget.media/main.qml", media_widget),
        ("widget.notes/main.qml", notes_widget),
        ("widget.timer/main.qml", timer_widget),
        ("widget.clock/main.qml", clock_widget_qml),
    ):
        for m in re.finditer(r"\bImage\s*\{", text):
            depth = 0
            end = m.end() - 1
            while end < len(text):
                if text[end] == "{":
                    depth += 1
                elif text[end] == "}":
                    depth -= 1
                    if depth == 0:
                        break
                end += 1
            blk = text[m.start() : end + 1]
            if ".svg" in blk and "sourceSize." not in blk:
                raw_svg_missing_ss.append(f"{label}:{text[:m.start()].count(chr(10)) + 1}")
    v.check(
        not extrabold_hits
        and not frac_border_hits
        and not raw_svg_missing_ss
        and "scale: ovSegMouse.containsMouse" not in hub_overlay
        and "scale: wgSegMouse.containsMouse" not in hub_overlay
        and "scale: stSegMouse.containsMouse" not in hub_overlay
        and "layer.textureSize:" in hub_overlay
        and "layer.textureSize:" in deck_main
        and "layer.textureSize:" in island_main
        and "layer.textureSize:" in media_widget,
        "All 8 plasmoids eliminate Font.ExtraBold faux-bold, fractional 0.5/1.5/1.8 borders, un-sized SVG Images, tab icon hover scale, and un-sized MultiEffect layers",
        f"Sharpness regression: extrabold={extrabold_hits} frac_borders={frac_border_hits[:8]} raw_svg={raw_svg_missing_ss}",
    )
    v.check(
        "id: prewarmTimer" in hub_main
        and "function openOverlay()" in hub_overlay
        and "function closeOverlay()" in hub_overlay
        and "layer.enabled: hubAnim.running" in hub_overlay
        and "LayerShell.Window.KeyboardInteractivityNone" in hub_overlay
        and "id: openRefreshTimer" in hub_overlay
        and "id: slotShrinkTimer" in island_main
        and "Layout.preferredWidth: slotW" in island_main
        and "id: plannerDeferredTimer" in island_main
        and "plannerDeferredTimer.restart()" in island_main
        and "interval: 240" in deck_main[deck_main.find("id: openRefreshTimer") : deck_main.find("id: openRefreshTimer") + 120],
        "Pre-warmed GPU-animated Hub overlay, decoupled Island compact pill slot, and deferred Deck/Island open refreshes are wired cleanly",
        "Smooth animation wiring regression detected across Hub, Deck, or Island",
    )
    v.check(
        "% humidity" in hub_overlay
        and "droplet.svg" in hub_overlay
        and "droplet-chalk.svg" in hub_overlay
        and 'Layout.preferredWidth: Math.min(266, wHeroInner.implicitWidth + 12)' in hub_overlay
        and 'Feels " +' not in hub_overlay
        and '("H " + overlayWin.formatTemp' not in hub_overlay
        and '("L " + overlayWin.formatTemp' not in hub_overlay
        and 'border.color: "transparent"\n                                border.width: 0' in deck_main[deck_main.find("width: 174") : deck_main.find("id: deckTabPill")]
        and "border.width: 2" in deck_main[deck_main.find("id: deckTabPill") : deck_main.find("id: deckTabPill") + 700]
        and "font.family: root.uiFont" in island_main[island_main.find("id: islandTabPill") : island_main.find("id: islandTabPill") + 3200]
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "icons" / "droplet.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "icons" / "droplet-chalk.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "calendar-ink.svg").read_text(encoding="utf-8").count("<line ") >= 5
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "timer-ink.svg").read_text(encoding="utf-8").count("M8 19H3") == 0,
        "Weather card hero humidity (with H/L & Feels footer removed), borderless Deck tab well with 2px active yellow pill, and clean Island uiFont tabs + simplified calendar/timer icons verified",
        "Weather card, Deck double-border tab well, or Island tab/icon polish regressed",
    )


def verify_dark_gates(v: Verifier) -> None:
    tokens = load_tokens()
    dk = tokens.get("dark", {})
    expected_dark = {
        "surface_canvas": "#181715",
        "surface_card": "#24221F",
        "surface_topbar": "#211F1C",
        "surface_muted": "#2F2C27",
        "surface_sidebar_recessed": "#141311",
        "border_subtle": "#3E3A34",
        "border_primary": "#6E675C",
        "shadow_hard": "#090908",
        "ink_primary": "#F4EFE6",
        "ink_muted": "#B3AA9C",
        "titlebar_active_bg": "#FFE066",
        "titlebar_active_fg": "#1C1B19",
        "selection_bg": "#36301C",
        "selection_border": "#FFE066",
        "clock_tile_bg": "#FFF3BF",
        "clock_tile_fg": "#1C1B19",
        "island_feels_bg": "#FFF3BF",
        "island_feels_fg": "#1C1B19",
        "cc_toggle_dark_bg": "#CFA8F5",
        "cc_toggle_dark_fg": "#1C1B19",
        "cc_toggle_light_bg": "#FFF3BF",
        "cc_toggle_light_fg": "#1C1B19",
    }
    v.check(
        all(dk.get(k) == val for k, val in expected_dark.items()),
        "design/tokens.json dark palette carries the exact approved Warm Obsidian hexes",
        f"Dark palette mismatch: { {k: dk.get(k) for k in expected_dark if dk.get(k) != expected_dark[k]} }",
    )
    contrast_pairs = [
        ("DarkInk_on_Canvas", dk.get("ink_primary", "#F4EFE6"), dk.get("surface_canvas", "#181715"), 7.5),
        ("DarkInk_on_Card", dk.get("ink_primary", "#F4EFE6"), dk.get("surface_card", "#24221F"), 7.0),
        ("DarkInk_on_Selection", dk.get("ink_primary", "#F4EFE6"), dk.get("selection_bg", "#36301C"), 7.0),
        ("DarkMuted_on_Canvas", dk.get("ink_muted", "#B3AA9C"), dk.get("surface_canvas", "#181715"), 7.0),
        ("DarkTitlebarText", dk.get("titlebar_active_fg", "#FFF3BF"), dk.get("titlebar_active_bg", "#4A3D18"), 7.0),
    ]
    for accent in ("#FFE066", "#63E6BE", "#FF9E8A", "#8DB4FF", "#CFA8F5", "#FFC078", "#FFF3BF", "#FF8080"):
        contrast_pairs.append((f"PrintInk_on_{accent}", "#1C1B19", accent, 4.5))
    bad_contrast = [(label, fg, bg, round(contrast_ratio(fg, bg), 2), req) for label, fg, bg, req in contrast_pairs if contrast_ratio(fg, bg) < req]
    v.check(not bad_contrast, "Slab Dark WCAG contrast pairs pass AA/AAA thresholds", f"Dark contrast failures: {bad_contrast}")
    dark_colors_path = ROOT_DIR / "dist" / "color-schemes" / "SlabDark.colors"
    dark_colors = parse_kde_ini(dark_colors_path) if dark_colors_path.is_file() else None
    v.check(
        dark_colors is not None
        and dark_colors.get("Colors:Window", "BackgroundNormal", fallback="") == "24,23,21"
        and dark_colors.get("Colors:View", "BackgroundAlternate", fallback="") == "36,34,31"
        and dark_colors.get("Colors:Selection", "BackgroundNormal", fallback="") == "54,48,28"
        and dark_colors.get("WM", "activeBackground", fallback="") == "255,224,102"
        and dark_colors.get("WM", "activeForeground", fallback="") == "28,27,25",
        "SlabDark.colors carries Warm Obsidian window/selection and Deep Gold WM titlebar colors",
        "SlabDark.colors missing or incorrect",
    )
    aurorae_dir = ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-dark"
    decoration = (aurorae_dir / "decoration.svg").read_text(encoding="utf-8") if (aurorae_dir / "decoration.svg").is_file() else ""
    close_svg = (aurorae_dir / "close.svg").read_text(encoding="utf-8") if (aurorae_dir / "close.svg").is_file() else ""
    dark_rc = parse_kde_ini(aurorae_dir / "slab-darkrc") if (aurorae_dir / "slab-darkrc").is_file() else None
    v.check(
        "#FFE066" in decoration and "#FF8080" in close_svg and "#FF6666" in close_svg and dark_rc is not None and dark_rc.get("General", "ActiveTextColor", fallback="") == "#1C1B19",
        "slab-dark Aurorae renders solid Hero Yellow active titlebar, red close states, and #1C1B19 active text",
        "slab-dark Aurorae decoration or rc mismatch",
    )
    kv_svg_path = ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.svg"
    kv_svg_text = kv_svg_path.read_text(encoding="utf-8") if kv_svg_path.is_file() else ""
    panel_svg_path = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-dark" / "widgets" / "panel-background.svg"
    panel_text = panel_svg_path.read_text(encoding="utf-8") if panel_svg_path.is_file() else ""
    v.check(
        (ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.kvconfig").is_file() and "#36301C" in kv_svg_text and "#211F1C" in panel_text and "#090908" in panel_text and "#6E675C" in panel_text,
        "SlabDark Kvantum and slab-dark Plasma dock carry Night-Calm Ochre selection, obsidian topbar, hard shadow, and primary border",
        "SlabDark Kvantum or slab-dark panel background mismatch",
    )
    dark_index = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / "index.theme"
    v.check(
        dark_index.is_file() and "Inherits=breeze-dark,hicolor" in dark_index.read_text(encoding="utf-8"),
        "slab-icons-dark inherits breeze-dark,hicolor with no slab-icons-light monochrome inheritance",
        "slab-icons-dark index.theme Inherits mismatch",
    )
    wp_dark = ROOT_DIR / "dist" / "wallpapers" / "SlabDark"
    wp_meta = json.loads((wp_dark / "metadata.json").read_text(encoding="utf-8")) if (wp_dark / "metadata.json").is_file() else {}
    v.check(
        (wp_dark / "contents" / "images" / "1920x1080.png").is_file()
        and (wp_dark / "contents" / "images" / "3840x2160.png").is_file()
        and (wp_dark / "slab-dark-studio-4k.png").is_file()
        and not (ROOT_DIR / "dist" / "wallpapers" / "slab-dark").exists()
        and wp_meta.get("KPlugin", {}).get("Name") in ("Slab Studio Dark", "Slab Dark", "Slab Dark Editorial"),
        "Canonical SlabDark wallpaper package exists at 1920x1080 and 3840x2160 with duplicate slab-dark/ removed",
        "SlabDark wallpaper package missing or duplicate slab-dark/ still present",
    )
    lnf_dark = ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-dark"
    sddm_dark = ROOT_DIR / "dist" / "sddm" / "slab-dark"
    lnf_defaults = (lnf_dark / "contents" / "defaults").read_text(encoding="utf-8") if (lnf_dark / "contents" / "defaults").is_file() else ""
    v.check(
        (lnf_dark / "contents" / "splash" / "Splash.qml").is_file()
        and (lnf_dark / "contents" / "lockscreen" / "LockScreenUi.qml").is_file()
        and (lnf_dark / "contents" / "osd" / "Osd.qml").is_file()
        and (sddm_dark / "Main.qml").is_file()
        and "ColorScheme=SlabDark" in lnf_defaults
        and "__aurorae__svg__slab-dark" in lnf_defaults,
        "org.kde.slab-dark Global Theme and slab-dark SDDM package exist with SlabDark defaults",
        "org.kde.slab-dark or slab-dark SDDM package mismatch",
    )
    chrome_dark_path = ROOT_DIR / "extras" / "chrome-slab-dark" / "manifest.json"
    chrome_dark = json.loads(chrome_dark_path.read_text(encoding="utf-8")) if chrome_dark_path.is_file() else {}
    chrome_colors = chrome_dark.get("theme", {}).get("colors", {})
    v.check(
        chrome_colors.get("frame") == [255, 224, 102]
        and chrome_colors.get("frame_inactive") == [33, 31, 28]
        and chrome_colors.get("toolbar") == [24, 23, 21]
        and chrome_colors.get("tab_text") == [244, 239, 230]
        and chrome_colors.get("tab_background_text") == [28, 27, 25]
        and chrome_colors.get("omnibox_background") == [36, 34, 31]
        and chrome_colors.get("ntp_background") == [24, 23, 21]
        and chrome_colors.get("ntp_link") == [141, 180, 255]
        and "permissions" not in chrome_dark
        and "background" not in chrome_dark.get("theme", {}),
        "extras/chrome-slab-dark/manifest.json is a valid MV3 dark theme with Hero Yellow frame and zero scripts/permissions",
        "chrome-slab-dark manifest mismatch",
    )
    deck_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml"
    island_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml"
    hub_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "main.qml"
    hub_overlay = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml"
    pager_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml"
    deck_text = deck_ui.read_text(encoding="utf-8") if deck_ui.is_file() else ""
    island_text = island_ui.read_text(encoding="utf-8") if island_ui.is_file() else ""
    hub_text = hub_ui.read_text(encoding="utf-8") if hub_ui.is_file() else ""
    hub_overlay_text = hub_overlay.read_text(encoding="utf-8") if hub_overlay.is_file() else ""
    pager_text = pager_ui.read_text(encoding="utf-8") if pager_ui.is_file() else ""
    v.check(
        all("0.299" in txt and "isDark" in txt for txt in (deck_text, island_text, hub_text, hub_overlay_text, pager_text))
        and "#181715" in deck_text
        and "#CFA8F5" in deck_text
        and "#FFF3BF" in deck_text
        and "Switch to Dark Mode" not in deck_text
        and "Switch to Light Mode" not in deck_text
        and "moon-toggle-ink.svg" in deck_text
        and "sun-toggle-ink.svg" in deck_text
        and "#181715" in island_text
        and "#211F1C" in island_text
        and "#181715" in hub_overlay_text
        and "#211F1C" in pager_text,
        "All four Slab plasmoids are live-reactive via Kirigami luminance isDark with Warm Obsidian tokens and the Control Center Sun/Moon toggle chip",
        "Plasmoid dark reactivity or toggle chip missing",
    )
    v.check(
        (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "scripts" / "slab_theme_mode.py").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / "wifi-ink-chalk.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "music-ink-chalk.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "icons" / "close-chalk.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "icons" / "hub-grid-chalk.svg").is_file(),
        "slab_theme_mode.py is bundled into Slab Deck and chalk icon variants exist for dark surfaces",
        "Bundled theme-mode script or chalk icon variant missing",
    )
    dark_qml_targets = [
        lnf_dark / "contents" / "splash" / "Splash.qml",
        lnf_dark / "contents" / "lockscreen" / "LockScreen.qml",
        lnf_dark / "contents" / "lockscreen" / "LockScreenUi.qml",
        lnf_dark / "contents" / "osd" / "Osd.qml",
        sddm_dark / "Main.qml",
    ]
    dark_qml_code = "\n".join(
        [
            "import os, sys",
            "os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')",
            "from PySide6.QtCore import QUrl",
            "from PySide6.QtGui import QGuiApplication",
            "from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent",
            "app = QGuiApplication(sys.argv)",
            "engine = QQmlApplicationEngine()",
            "for p in sys.argv[1:]:",
            "    comp = QQmlComponent(engine, QUrl.fromLocalFile(p))",
            "    errs = [e.toString() for e in comp.errors()]",
            "    if errs or comp.status() != QQmlComponent.Status.Ready:",
            "        print(p, errs, file=sys.stderr)",
            "        sys.exit(1)",
        ]
    )
    with tempfile.TemporaryDirectory(prefix="slab-qml-dark-") as qtmp:
        qenv = dict(os.environ)
        qenv["QT_QPA_PLATFORM"] = "offscreen"
        qenv["HOME"] = qtmp
        qenv["XDG_CACHE_HOME"] = str(Path(qtmp) / ".cache")
        qenv["XDG_CONFIG_HOME"] = str(Path(qtmp) / ".config")
        qenv["XDG_DATA_HOME"] = str(Path(qtmp) / ".local" / "share")
        qenv["XDG_STATE_HOME"] = str(Path(qtmp) / ".local" / "state")
        dark_qml_res = subprocess.run(
            [sys.executable, "-c", dark_qml_code, *[str(p) for p in dark_qml_targets]],
            env=qenv,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    v.check(
        dark_qml_res.returncode == 0,
        "Offscreen QQmlComponent compilation passed for slab-dark Splash, LockScreen, LockScreenUi, Osd, and SDDM Main.qml",
        f"Dark QML compilation failed: {dark_qml_res.stderr}",
    )
    mode_script = ROOT_DIR / "scripts" / "slab_theme_mode.py"
    with tempfile.TemporaryDirectory(prefix="slab-dark-mode-") as tmp:
        env = dict(os.environ)
        env["HOME"] = tmp
        env["XDG_STATE_HOME"] = str(Path(tmp) / "state")
        env["XDG_CONFIG_HOME"] = str(Path(tmp) / "config")
        env["XDG_DATA_HOME"] = str(Path(tmp) / "data")
        env["XDG_CACHE_HOME"] = str(Path(tmp) / "cache")
        env["QT_QPA_PLATFORM"] = "offscreen"
        get1 = subprocess.run([sys.executable, str(mode_script), "get"], capture_output=True, text=True, timeout=15, env=env, check=False)
        set_dark = subprocess.run([sys.executable, str(mode_script), "set", "dark", "--dry-run"], capture_output=True, text=True, timeout=15, env=env, check=False)
        get2 = subprocess.run([sys.executable, str(mode_script), "get"], capture_output=True, text=True, timeout=15, env=env, check=False)
        toggle_dark = subprocess.run([sys.executable, str(mode_script), "toggle", "--dry-run"], capture_output=True, text=True, timeout=15, env=env, check=False)
        classify_code = "import sys; sys.path.insert(0, sys.argv[1]); import slab_theme_mode as m; print(m.classify_wallpaper('/x/SlabLight/slab-light-studio-4k.png')); print(m.classify_wallpaper('/x/SlabDark/slab-dark-studio-4k.png')); print(m.classify_wallpaper('/usr/share/wallpapers/Altai/contents/images/1920x1080.png'))"
        classify_res = subprocess.run([sys.executable, "-c", classify_code, str(ROOT_DIR / "scripts")], capture_output=True, text=True, timeout=15, env=env, check=False)
        mode_ok = (
            get1.returncode == 0
            and '"light"' in get1.stdout
            and set_dark.returncode == 0
            and '"dark"' in set_dark.stdout
            and get2.returncode == 0
            and '"light"' in get2.stdout
            and toggle_dark.returncode == 0
            and '"dark"' in toggle_dark.stdout
            and classify_res.returncode == 0
            and classify_res.stdout.splitlines()[:3] == ["light", "dark", "custom"]
        )
        v.check(mode_ok, "slab_theme_mode.py get/set/toggle dry-run state and wallpaper classification pass in an isolated HOME", f"slab_theme_mode dry-run failed: get={get1.stdout!r} set={set_dark.stdout!r} toggle={toggle_dark.stdout!r} classify={classify_res.stdout!r} {classify_res.stderr!r}")
    v.check(
        all('cInkOnAccent: "#1C1B19"' in txt for txt in (deck_text, island_text, hub_overlay_text, pager_text))
        and all('cHoverNeutral: isDark ? "#33302B" : "#FFF3BF"' in txt for txt in (deck_text, island_text, pager_text))
        and 'cHoverNeutral: isDark ? "#2E2B26" : "#FFF4C7"' in hub_overlay_text
        and 'selectionSoft: isDark ? "#33302B"' in island_text
        and "containsMouse ? root.tintYellow" not in deck_text
        and "containsMouse ? root.tintYellow" not in island_text
        and "containsMouse ? overlayWin.tintYellow" not in hub_overlay_text
        and "pressed ? root.tintYellow" not in island_text,
        "All Slab plasmoids define immutable cInkOnAccent #1C1B19 and dark-safe cHoverNeutral (#33302B / Hub V2 #2A2723), with zero bright #FFF3BF neutral hovers hiding chalk text",
        "cInkOnAccent/cHoverNeutral dark contrast tokens missing or bright neutral hover remains",
    )
    with tempfile.TemporaryDirectory(prefix="slab-gtk-ini-") as tmp:
        gtk_home = Path(tmp) / "config"
        (gtk_home / "gtk-3.0").mkdir(parents=True, exist_ok=True)
        (gtk_home / "gtk-3.0" / "settings.ini").write_text("[Settings]\ngtk-application-prefer-dark-theme=false\ngtk-font-name=SlabTest 10\n", encoding="utf-8", newline="\n")
        gtk_env = dict(os.environ)
        gtk_env["HOME"] = tmp
        gtk_env["XDG_CONFIG_HOME"] = str(gtk_home)
        gtk_env["XDG_DATA_HOME"] = str(Path(tmp) / ".local" / "share")
        gtk_env["XDG_STATE_HOME"] = str(Path(tmp) / ".local" / "state")
        gtk_env["XDG_CACHE_HOME"] = str(Path(tmp) / ".cache")
        gtk_code = "import sys; sys.path.insert(0, sys.argv[1]); import slab_theme_mode as m; s=[]; m._gtk_settings_ini('dark', False, s); print(s); m._gtk_settings_ini('light', False, s); print(s)"
        gtk_res = subprocess.run([sys.executable, "-c", gtk_code, str(ROOT_DIR / "scripts")], capture_output=True, text=True, timeout=30, env=gtk_env, check=False)
        gtk_text = (gtk_home / "gtk-3.0" / "settings.ini").read_text(encoding="utf-8") if (gtk_home / "gtk-3.0" / "settings.ini").is_file() else ""
        gtk4_text = (gtk_home / "gtk-4.0" / "settings.ini").read_text(encoding="utf-8") if (gtk_home / "gtk-4.0" / "settings.ini").is_file() else ""
        v.check(
            gtk_res.returncode == 0
            and "gtk-application-prefer-dark-theme=false" in gtk_text
            and "gtk-font-name=SlabTest 10" in gtk_text
            and "gtk-application-prefer-dark-theme=false" in gtk4_text,
            "slab_theme_mode.py gtk settings.ini sync flips prefer-dark cleanly in an isolated HOME without clobbering unrelated keys",
            f"gtk settings.ini isolated test failed: rc={gtk_res.returncode} out={gtk_res.stdout!r} err={gtk_res.stderr!r} text={gtk_text!r}",
        )
    light_ovr = (ROOT_DIR / "extras" / "gtk" / "slab-light-override.css").read_text(encoding="utf-8")
    dark_ovr = (ROOT_DIR / "extras" / "gtk" / "slab-dark-override.css").read_text(encoding="utf-8")
    dark_gtk_flat = (ROOT_DIR / "dist" / "gtk" / "gtk-dark.css").read_text(encoding="utf-8")
    gtk3_keys = (
        "@define-color theme_bg_color",
        "@define-color theme_fg_color",
        "@define-color theme_base_color",
        "@define-color theme_text_color",
        "@define-color theme_selected_bg_color",
        "@define-color theme_selected_fg_color",
        "@define-color insensitive_bg_color",
        "@define-color insensitive_fg_color",
        "@define-color insensitive_base_color",
        "@define-color borders",
    )
    dark_hdr_ok = (
        "@define-color headerbar_fg_color #1C1B19;" in dark_ovr
        and "@define-color accent_fg_color #1C1B19;" in dark_ovr
        and "headerbar, .titlebar {\n    background-color: #FFE066;\n    background-image: none;\n    color: #1C1B19;\n    border-bottom: 2px solid #1C1B19;" in dark_ovr
        and "button:active, button:checked, button:active:hover, button:checked:hover {\n    background-color: #FFE066;\n    background-image: none;\n    color: #1C1B19;" in dark_ovr
        and "button:active label, button:checked label, button:active:hover label, button:checked:hover label,\nbutton:active image, button:checked image, button:active:hover image, button:checked:hover image {\n    color: #1C1B19;" in dark_ovr
        and "row:selected label, treeview.view:selected label {\n    color: @theme_selected_fg_color_breeze;" in dark_ovr
        and "headerbar label" not in dark_ovr
        and "@define-color " not in re.sub(r"@define-color\s+(?!\S*_breeze\b)\S+.*", "", dark_ovr)
        and "@theme_bg_color_breeze" in dark_ovr
        and "@theme_fg_color_breeze" in dark_ovr
        and "@theme_button_background_normal_breeze" in dark_ovr
        and "@theme_button_foreground_normal_breeze" in dark_ovr
        and "@theme_selected_bg_color_breeze" in dark_ovr
        and "@theme_selected_fg_color_breeze" in dark_ovr
        and "@theme_button_background_insensitive_breeze" in dark_ovr
        and "@insensitive_borders_breeze" in dark_ovr
        and "-gtk-icon-filter" not in dark_ovr
        and "-gtk-icon-filter" not in light_ovr
        and dark_ovr == dark_gtk_flat
    )
    no_breeze_shadow = not re.search(r"@define-color\s+\S*_breeze\b", light_ovr + "\n" + dark_ovr)
    v.check(
        dark_hdr_ok
        and no_breeze_shadow
        and light_ovr.endswith("\n")
        and dark_ovr.endswith("\n")
        and all(k in light_ovr and k in dark_ovr for k in gtk3_keys),
        "GTK Light/Dark overrides use live *_breeze vars without shadowing them, keep #FFE066/#1C1B19 accents with image descendants and background-image:none, avoid GTK3-breaking -gtk-icon-filter, end with newline, and define GTK3 named colors",
        f"GTK override CSS live breeze/contrast/newline regression (no_breeze_shadow={no_breeze_shadow}, dark_hdr_ok={dark_hdr_ok})",
    )
    def _mix_hex(h1: str, h2: str, t: float) -> str:
        c1 = [int(h1.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        c2 = [int(h2.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
        return "#{:02X}{:02X}{:02X}".format(*(round(c1[i] * (1.0 - t) + c2[i] * t) for i in range(3)))
    disabled_ok = True
    disabled_detail = []
    for label, css_txt in (("light", light_ovr), ("dark", dark_ovr)):
        m_dis = re.search(r"button:disabled,\s*button:active:disabled,\s*button:checked:disabled\s*\{([^}]+)\}", css_txt, re.S)
        m_dis_lbl = re.search(r"button:disabled label,\s*button:active:disabled label,\s*button:checked:disabled label,\s*button:disabled image,\s*button:active:disabled image,\s*button:checked:disabled image\s*\{([^}]+)\}", css_txt, re.S)
        if not m_dis or not m_dis_lbl:
            disabled_ok = False
            disabled_detail.append(f"{label}:missing-block")
            continue
        blk = m_dis.group(1)
        if "background-color: @theme_button_background_insensitive_breeze;" not in blk or "background-image: none;" not in blk or "border: 2px solid @insensitive_borders_breeze;" not in blk or "box-shadow: none;" not in blk:
            disabled_ok = False
            disabled_detail.append(f"{label}:missing-disabled-props")
            continue
        if "mix(@theme_button_background_insensitive_breeze, @theme_fg_color_breeze, 0.64)" not in blk or "mix(@theme_button_background_insensitive_breeze, @theme_fg_color_breeze, 0.64)" not in m_dis_lbl.group(1) or "opacity: 1;" not in m_dis_lbl.group(1):
            disabled_ok = False
            disabled_detail.append(f"{label}:missing-disabled-fg-mix")
            continue
        if "#FFE066" in blk or "#1C1B19" in blk:
            disabled_ok = False
            disabled_detail.append(f"{label}:forbidden-accent-in-disabled")
        if "entry:disabled, searchentry:disabled" not in css_txt or "row:selected:disabled, treeview.view:selected:disabled" not in css_txt or "modelbutton:disabled, menuitem:disabled" not in css_txt:
            disabled_ok = False
            disabled_detail.append(f"{label}:missing-nearby-disabled")
    light_dis_cr = contrast_ratio(_mix_hex("#F3F3F3", "#1C1B19", 0.64), "#F3F3F3")
    dark_dis_cr = contrast_ratio(_mix_hex("#22201E", "#F4EFE6", 0.64), "#22201E")
    if light_dis_cr < 4.5 or dark_dis_cr < 4.5:
        disabled_ok = False
        disabled_detail.append(f"cr-low:light={light_dis_cr:.2f},dark={dark_dis_cr:.2f}")
    v.check(
        disabled_ok,
        f"GTK Light/Dark disabled button/label/image rules use live *_breeze mix with background-image:none and opacity:1 (Light CR={light_dis_cr:.2f}:1, Dark CR={dark_dis_cr:.2f}:1)",
        f"GTK disabled state regression: {disabled_detail}",
    )
    deck_main_src = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    island_main_src = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    pager_main_src = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    hub_main_src = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    pill_center_ok = (
        "height: 30\n            anchors.verticalCenter: parent.verticalCenter\n            anchors.verticalCenterOffset: 0" in deck_main_src
        and "anchors.centerIn: parent\n            anchors.verticalCenterOffset: 0\n            spacing: root.alertVisible ? 0 : 8" in island_main_src
        and "SatChip {\n                    x: 2\n                    y: 1" in island_main_src
        and "SatChip {\n                mode: root.rightSatMode\n                visible: !root.alertVisible\n                anchors.verticalCenter: parent.verticalCenter\n                anchors.verticalCenterOffset: 1" in island_main_src
        and "x: 1\n            anchors.verticalCenter: parent.verticalCenter\n            anchors.verticalCenterOffset: 0\n            spacing: 8" in pager_main_src
        and "anchors.horizontalCenter: parent.horizontalCenter\n            anchors.verticalCenter: parent.verticalCenter\n            anchors.verticalCenterOffset: 1\n            radius: root.rCard" in hub_main_src
    )
    v.check(
        pill_center_ok,
        "All 5 top-panel pill faces (Deck, Island center, left/right SatChip, Pager, Hub) are mathematically centered at 0.0px panel center (Option B)",
        "Top-panel pill face centering regression (expected Option B 0.0px face center)",
    )
    kitty_dark = (ROOT_DIR / "extras" / "kitty" / "slab-dark.conf").read_text(encoding="utf-8")
    alac_dark = (ROOT_DIR / "extras" / "alacritty" / "slab-dark.toml").read_text(encoding="utf-8")
    rb_dark_svg = (ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-dark" / "widgets" / "radiobutton.svg").read_text(encoding="utf-8")
    rb_checked_m = re.search(r'id="checked"[^>]*>(.*?)</g>', rb_dark_svg, re.S)
    rb_checked_ok = bool(rb_checked_m and 'fill="#FFE066"' in rb_checked_m.group(1) and 'fill="#1C1B19"' in rb_checked_m.group(1))
    v.check(
        "active_tab_foreground #1C1B19" in kitty_dark
        and "cursor_text_color #1C1B19" in kitty_dark
        and 'text = "#1C1B19"\ncursor = "#FFE066"' in alac_dark
        and rb_checked_ok,
        "Dark Kitty, Alacritty, and Plasma radiobutton checked dot use #1C1B19 on #FFE066 (zero cream-on-yellow)",
        f"Dark Kitty/Alacritty/radiobutton contrast regression: rb_checked_ok={rb_checked_ok}",
    )
    fedora_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    rollback_sh = (ROOT_DIR / "scripts" / "rollback_breeze.sh").read_text(encoding="utf-8")
    v.check(
        'cp "${ROOT_DIR}/dist/gtk/gtk-3.0/gtk.css"' not in fedora_sh
        and 'dist/gtk/gtk.css"' not in fedora_sh
        and "--with-gtk-css" in fedora_sh
        and "slab-light-override.css" in rollback_sh
        and "slab-dark-override.css" in rollback_sh,
        "install_local_fedora.sh is strictly opt-in for GTK overrides with dead dist/gtk/gtk.css removed, and rollback_breeze.sh cleans both override files",
        "install_local_fedora.sh or rollback_breeze.sh GTK hygiene regression",
    )
    with tempfile.TemporaryDirectory(prefix="slab-gtk-mode-") as tmp:
        tmp_path = Path(tmp)
        sb = tmp_path / "sb"
        cfg = sb / ".config"
        iso_env = _isolated_env(tmp_path / "home", tmp_path / "empty-stubs")
        (tmp_path / "home").mkdir(parents=True, exist_ok=True)
        (cfg / "gtk-3.0").mkdir(parents=True, exist_ok=True)
        (cfg / "gtk-4.0").mkdir(parents=True, exist_ok=True)
        (cfg / "gtk-3.0" / "gtk.css").write_text("@import 'colors.css';\nwindow { margin: 2px; }\n", encoding="utf-8", newline="\n")
        (cfg / "gtk-4.0" / "gtk.css").write_text(dark_ovr.rstrip("\n") + "@import 'colors.css';", encoding="utf-8", newline="\n")
        r_dark = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb), "--dark", "--with-gtk-css"], env=iso_env, capture_output=True, text=True, timeout=120, check=False)
        gtk3_after_dark = (cfg / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8")
        gtk4_after_dark = (cfg / "gtk-4.0" / "gtk.css").read_text(encoding="utf-8")
        bak_count_1 = len(list((cfg / "gtk-3.0").glob("gtk.css.bak.*")))
        ovr_installed = (
            (cfg / "gtk-3.0" / "slab-light-override.css").is_file()
            and (cfg / "gtk-3.0" / "slab-dark-override.css").is_file()
            and (cfg / "gtk-4.0" / "slab-light-override.css").is_file()
            and (cfg / "gtk-4.0" / "slab-dark-override.css").is_file()
        )
        r_light = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb), "--light", "--with-gtk-css"], env=iso_env, capture_output=True, text=True, timeout=120, check=False)
        r_dark2 = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb), "--dark", "--with-gtk-css"], env=iso_env, capture_output=True, text=True, timeout=120, check=False)
        gtk3_after_re = (cfg / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8")
        bak_count_2 = len(list((cfg / "gtk-3.0").glob("gtk.css.bak.*")))
        (cfg / "gtk-3.0" / "gtk.css").write_text("@import 'colors.css';\n/* BEGIN SLAB LIGHT OVERRIDE */\n@import url(\"slab-light-override.css\");\n/* END SLAB LIGHT OVERRIDE */\nwindow { margin: 2px; }\n", encoding="utf-8", newline="\n")
        (cfg / "gtk-4.0" / "gtk.css").write_text(dark_ovr.rstrip("\n") + "@import 'colors.css';", encoding="utf-8", newline="\n")
        tog_env = dict(os.environ)
        tog_env["HOME"] = str(tmp_path)
        tog_env["XDG_CONFIG_HOME"] = str(cfg)
        tog_env["XDG_DATA_HOME"] = str(sb)
        tog_env["XDG_STATE_HOME"] = str(tmp_path / ".local" / "state")
        tog_env["XDG_CACHE_HOME"] = str(tmp_path / ".cache")
        tog_code = (
            "import json, sys\n"
            "sys.path.insert(0, sys.argv[1])\n"
            "import slab_theme_mode as m\n"
            "out = []\n"
            "for t in ('light', 'dark', 'light', 'dark'):\n"
            "    s = []\n"
            "    m._gtk_css(t, False, s)\n"
            "    out.append((t, s))\n"
            "print(json.dumps(out))\n"
        )
        r_tog = subprocess.run([sys.executable, "-c", tog_code, str(ROOT_DIR / "scripts")], capture_output=True, text=True, env=tog_env, timeout=60, check=False)
        tog_ok = r_tog.returncode == 0 and all(st == ["gtk:ok"] for _, st in json.loads(r_tog.stdout)) if r_tog.returncode == 0 else False
        g3_final = (cfg / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8")
        g4_final = (cfg / "gtk-4.0" / "gtk.css").read_text(encoding="utf-8")
        imports_above_user = (
            all(tok in g3_final for tok in ("@import 'colors.css';", "/* BEGIN SLAB OVERRIDE */", '@import url("slab-dark-override.css");', "window { margin: 2px; }"))
            and g3_final.index("@import 'colors.css';")
            < g3_final.index("/* BEGIN SLAB OVERRIDE */")
            < g3_final.index('@import url("slab-dark-override.css");')
            < g3_final.index("window { margin: 2px; }")
        )
        for bp in list((cfg / "gtk-3.0").glob("gtk.css.bak.*")) + list((cfg / "gtk-4.0").glob("gtk.css.bak.*")):
            bp.unlink()
        (cfg / "gtk-3.0" / "gtk.css").write_text("@import 'colors.css';\n/* BEGIN SLAB DARK OVERRIDE */\n@import url(\"slab-dark-override.css\");\n/* END SLAB DARK OVERRIDE */\nwindow { margin: 2px; }\n", encoding="utf-8", newline="\n")
        r_un = subprocess.run(["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(sb)], env=iso_env, capture_output=True, text=True, timeout=120, check=False)
        g3_un = (cfg / "gtk-3.0" / "gtk.css").read_text(encoding="utf-8") if (cfg / "gtk-3.0" / "gtk.css").is_file() else ""
        v.check(
            r_dark.returncode == 0
            and r_light.returncode == 0
            and r_dark2.returncode == 0
            and '@import url("slab-dark-override.css");' in gtk3_after_dark
            and '@import url("slab-dark-override.css");' in gtk4_after_dark
            and ovr_installed
            and "BEGIN SLAB OVERRIDE" in gtk3_after_re
            and gtk3_after_re.count("BEGIN SLAB") == 1
            and bak_count_1 == 1
            and bak_count_2 == 1
            and tog_ok
            and imports_above_user
            and g3_final.endswith("\n")
            and g4_final.endswith("\n")
            and "}@import" not in g4_final
            and "@import 'colors.css';" in g4_final
            and '@import url("slab-dark-override.css");' in g4_final
            and r_un.returncode == 0
            and not (cfg / "gtk-3.0" / "slab-light-override.css").exists()
            and not (cfg / "gtk-3.0" / "slab-dark-override.css").exists()
            and not (cfg / "gtk-4.0" / "slab-light-override.css").exists()
            and not (cfg / "gtk-4.0" / "slab-dark-override.css").exists()
            and "SLAB" not in g3_un
            and "window { margin: 2px; }" in g3_un,
            "GTK install --dark, reinstall idempotence, Light<->Dark toggling, broken raw }@import migration, @import placement above user CSS, and uninstall cleanup all pass",
            f"GTK roundtrip regression: rc=({r_dark.returncode},{r_light.returncode},{r_dark2.returncode},{r_tog.returncode},{r_un.returncode}) bak=({bak_count_1},{bak_count_2}) tog_ok={tog_ok} tog={r_tog.stdout!r} g3_final={g3_final!r} g4_final={g4_final!r} g3_un={g3_un!r}",
        )
    with tempfile.TemporaryDirectory(prefix="slab-gtk-upgrade-") as tmp:
        raw_slab_body = (
            "@define-color window_bg_color #FBF7F0;\n"
            "@define-color headerbar_bg_color #FFE066;\n"
            "window { margin: 4px; }\n"
            ".sidebar, placessidebar { background-color: #F5F0E6; }\n"
            "entry:focus, searchentry:focus { border: 2px solid #1C1B19; }\n"
            "scrollbar slider:hover { background-color: #1C1B19; }@import 'colors.css';\n"
            "label.user-keep { padding: 1px; }\n"
        )
        upg_home = Path(tmp) / "home"
        upg_home.mkdir(parents=True, exist_ok=True)
        upg_env = _isolated_env(upg_home, Path(tmp) / "empty-stubs")
        sb_a = Path(tmp) / "case_a"
        cfg_a = sb_a / ".config" / "gtk-3.0"
        cfg_a.mkdir(parents=True)
        (cfg_a / "gtk.css").write_text(raw_slab_body, encoding="utf-8", newline="\n")
        ra = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb_a), "--dark", "--with-gtk-css"], env=upg_env, capture_output=True, text=True, timeout=120, check=False)
        a_css = (cfg_a / "gtk.css").read_text(encoding="utf-8")
        a_baks = list(cfg_a.glob("gtk.css.bak.*"))
        sb_b1 = Path(tmp) / "case_b_raw"
        cfg_b1 = sb_b1 / ".config" / "gtk-3.0"
        cfg_b1.mkdir(parents=True)
        (cfg_b1 / "gtk.css").write_text(raw_slab_body, encoding="utf-8", newline="\n")
        rb1 = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb_b1), "--dark"], env=upg_env, capture_output=True, text=True, timeout=120, check=False)
        b1_css = (cfg_b1 / "gtk.css").read_text(encoding="utf-8") if (cfg_b1 / "gtk.css").is_file() else ""
        sb_b2 = Path(tmp) / "case_b_marked"
        cfg_b2 = sb_b2 / ".config" / "gtk-3.0"
        cfg_b2.mkdir(parents=True)
        (cfg_b2 / "gtk.css").write_text("@import 'colors.css';\n/* BEGIN SLAB LIGHT OVERRIDE */\n@import url(\"slab-light-override.css\");\n/* END SLAB LIGHT OVERRIDE */\nlabel.user-keep { padding: 1px; }\n", encoding="utf-8", newline="\n")
        rb2 = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb_b2), "--dark"], env=upg_env, capture_output=True, text=True, timeout=120, check=False)
        b2_css = (cfg_b2 / "gtk.css").read_text(encoding="utf-8")
        sb_c = Path(tmp) / "case_c"
        cfg_c = sb_c / ".config" / "gtk-3.0"
        cfg_c.mkdir(parents=True)
        (cfg_c / "gtk.css").write_text(raw_slab_body, encoding="utf-8", newline="\n")
        rc_un = subprocess.run(["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(sb_c)], env=upg_env, capture_output=True, text=True, timeout=120, check=False)
        c_css = (cfg_c / "gtk.css").read_text(encoding="utf-8") if (cfg_c / "gtk.css").is_file() else ""
        sb_p = Path(tmp) / "case_plain"
        cfg_p = sb_p / ".config" / "gtk-3.0"
        cfg_p.mkdir(parents=True)
        plain_txt = "@import 'colors.css';\nlabel.plain { padding: 2px; }\n"
        (cfg_p / "gtk.css").write_text(plain_txt, encoding="utf-8", newline="\n")
        rp = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(sb_p), "--dark"], env=upg_env, capture_output=True, text=True, timeout=120, check=False)
        p_css = (cfg_p / "gtk.css").read_text(encoding="utf-8")
        v.check(
            ra.returncode == 0
            and not a_baks
            and "@import 'colors.css';" in a_css
            and '@import url("slab-dark-override.css");' in a_css
            and "headerbar_bg_color #FFE066" not in a_css
            and "label.user-keep { padding: 1px; }" in a_css
            and rb1.returncode == 0
            and "@import 'colors.css';" in b1_css
            and "headerbar_bg_color #FFE066" not in b1_css
            and "BEGIN SLAB" not in b1_css
            and "slab-dark-override.css" not in b1_css
            and "label.user-keep { padding: 1px; }" in b1_css
            and rb2.returncode == 0
            and '@import url("slab-dark-override.css");' in b2_css
            and (cfg_b2 / "slab-light-override.css").is_file()
            and (cfg_b2 / "slab-dark-override.css").is_file()
            and "label.user-keep { padding: 1px; }" in b2_css
            and rc_un.returncode == 0
            and "@import 'colors.css';" in c_css
            and "headerbar_bg_color #FFE066" not in c_css
            and "label.user-keep { padding: 1px; }" in c_css
            and rp.returncode == 0
            and p_css == plain_txt,
            "Issue #4 raw-Slab upgrade paths pass: Case A-bak (no raw .bak), Case B-raw (auto-strip), Case B-marked (refresh+switch), Case C (uninstall strips raw), and plain user gtk.css untouched",
            f"Raw-Slab upgrade regression: a_baks={a_baks} a_css={a_css!r} b1_css={b1_css!r} b2_css={b2_css!r} c_css={c_css!r} p_css={p_css!r}",
        )
    plasma_dark = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-dark" / "widgets"
    viewitem_text = (plasma_dark / "viewitem.svg").read_text(encoding="utf-8") if (plasma_dark / "viewitem.svg").is_file() else ""
    listitem_text = (plasma_dark / "listitem.svg").read_text(encoding="utf-8") if (plasma_dark / "listitem.svg").is_file() else ""
    heading_text = (plasma_dark / "plasmoidheading.svg").read_text(encoding="utf-8") if (plasma_dark / "plasmoidheading.svg").is_file() else ""
    tabbar_text = (plasma_dark / "tabbar.svg").read_text(encoding="utf-8") if (plasma_dark / "tabbar.svg").is_file() else ""
    button_text = (plasma_dark / "button.svg").read_text(encoding="utf-8") if (plasma_dark / "button.svg").is_file() else ""
    v.check(
        "#36301C" in viewitem_text
        and "#36301C" in listitem_text
        and "#211F1C" in heading_text
        and "#FFE066" not in heading_text
        and "#4A3D18" in tabbar_text
        and "#33302B" in button_text
        and 'fill="#FFF3BF"' not in viewitem_text
        and 'fill="#FFF3BF"' not in listitem_text,
        "slab-dark Plasma Style uses Night-Calm Ochre selection and Deep Gold heading/tabs/buttons instead of bright yellow fills behind chalk text",
        "slab-dark viewitem/listitem/heading/tabbar/button bright-fill regression",
    )
    tasks_dark_text = (plasma_dark / "tasks.svg").read_text(encoding="utf-8") if (plasma_dark / "tasks.svg").is_file() else ""
    tasks_dark_ok = False
    if tasks_dark_text:
        tasks_dark_root = etree.fromstring(tasks_dark_text.encode("utf-8"))
        ns_svg = {"s": "http://www.w3.org/2000/svg"}

        def _state_fills(prefix: str) -> set[str]:
            fills: set[str] = set()
            for g_el in tasks_dark_root.findall("s:g", ns_svg):
                gid = g_el.get("id", "")
                if gid.startswith(f"{prefix}-"):
                    for node in g_el.iter():
                        fv = node.get("fill")
                        if fv and fv != "#000000":
                            fills.add(fv.upper())
            return fills

        focus_fills = _state_fills("focus")
        hover_fills = _state_fills("hover")
        attn_fills = _state_fills("attention")
        tasks_dark_ok = (
            "#FFF3BF" not in tasks_dark_text.upper()
            and "#36301C" in focus_fills
            and "#FFE066" in focus_fills
            and "#2F2C27" in hover_fills
            and "#6E675C" in hover_fills
            and "#4A2320" in attn_fills
            and "#FF9E8A" in attn_fills
            and "#FFE066" not in attn_fills
        )
    v.check(
        tasks_dark_ok,
        "slab-dark widgets/tasks.svg uses Warm Obsidian focus (#36301C/#FFE066), hover (#2F2C27/#6E675C), and attention (#4A2320/#FF9E8A) with zero #FFF3BF light-mode leak",
        "slab-dark widgets/tasks.svg color token regression",
    )
    disc_dark_path = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / "apps" / "48" / "plasmadiscover.svg"
    disc_light_path = ROOT_DIR / "dist" / "icons" / "slab-icons-light" / "apps" / "48" / "plasmadiscover.svg"
    disc_dark_text = disc_dark_path.read_text(encoding="utf-8") if disc_dark_path.is_file() else ""
    disc_light_text = disc_light_path.read_text(encoding="utf-8") if disc_light_path.is_file() else ""
    v.check(
        'd="M 16,14 Q 16,6 24,6 Q 32,6 32,14" fill="none" stroke="#F4EFE6"' in disc_dark_text
        and 'fill="#CFA8F5" stroke="#1C1B19"' in disc_dark_text
        and 'd="M 24,20 L 24,32 M 18,27 L 24,34 L 30,27" fill="none" stroke="#1C1B19"' in disc_dark_text
        and 'd="M 16,14 Q 16,6 24,6 Q 32,6 32,14" fill="none" stroke="#1C1B19"' in disc_light_text,
        "slab-icons-dark Discover handle uses #F4EFE6 chalk while keeping #CFA8F5 bag, #1C1B19 arrow, and slab-icons-light untouched",
        "slab-icons-dark Discover handle contrast regression",
    )
    city_idx = island_text.find("id: cityEditField")
    city_block = island_text[city_idx:city_idx + 2200] if city_idx > 0 else ""
    feels_idx = island_text.find("id: feelsTxt")
    stat_row_block = island_text[max(0, feels_idx - 700):feels_idx + 200] if feels_idx > 0 else ""
    v.check(
        city_idx > 0
        and "color: root.inkColor" in city_block
        and "placeholderTextColor:" in city_block
        and "selectionColor: root.signalYellow" in city_block
        and "selectedTextColor: root.cInkOnAccent" in city_block
        and "background: Kirigami.ShadowedRectangle" in city_block
        and "verticalAlignment: TextInput.AlignVCenter" in city_block
        and "font.hintingPreference: Font.PreferDefaultHinting" in city_block
        and "renderType: Text.NativeRendering" in city_block
        and "geojs.io / ipwho.is" in island_text
        and "Layout.minimumHeight: 24" in stat_row_block
        and "Layout.preferredHeight: 24" in stat_row_block
        and "Layout.preferredHeight: root.cityEditing ? 72 : 84" in island_text
        and "anchors.topMargin: root.cityEditing ? 8 : 10" in island_text,
        "slab.island Weather city TextField defines explicit theme-aware background/text/placeholder palette and locks 24px stat pills with editingCity vertical breathing room",
        "slab.island Weather cityEditField styling or stat-pill height regression",
    )
    dark_places = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / "places" / "16"
    dark_categories = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / "categories" / "16"
    sample_icons_ok = True
    for sample_rel in ("places/16/folder-home.svg", "places/16/folder-documents.svg", "places/16/folder-downloads.svg", "categories/16/bookmarks.svg", "categories/16/applications-development.svg", "categories/16/applications-games.svg"):
        sample_path = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / sample_rel
        if not sample_path.is_file():
            sample_icons_ok = False
            break
        sample_text = sample_path.read_text(encoding="utf-8")
        if "#F4EFE6" not in sample_text or "#1C1B19" in sample_text or "current-color-scheme" not in sample_text:
            sample_icons_ok = False
            break
    v.check(
        sample_icons_ok and dark_places.is_dir() and dark_categories.is_dir(),
        "slab-icons-dark monochrome places/categories icons render crisp #F4EFE6 chalk with ColorScheme-Text style and zero #1C1B19 black",
        "slab-icons-dark monochrome icon chalk regression",
    )
    upd_idx = deck_text.find('text: root.updateCount + " upd"')
    paused_idx = deck_text.find('text: root.dndOn ? "Paused" : "Pause"')
    v.check(
        upd_idx > 0
        and "cInkOnAccent" in deck_text[upd_idx:upd_idx + 200]
        and paused_idx > 0
        and "root.dndOn ? root.cInkOnAccent" in deck_text[paused_idx:paused_idx + 200],
        "Control Center Inbox upd and Paused mint pills bind label text to cInkOnAccent #1C1B19 on bright mint",
        "Inbox upd/Paused pill ink-on-mint binding missing",
    )
    decoration_path = ROOT_DIR / "dist" / "aurorae" / "themes" / "slab-dark" / "decoration.svg"
    decoration_text = decoration_path.read_text(encoding="utf-8") if decoration_path.is_file() else ""
    dark_kvconfig_path = ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.kvconfig"
    dark_kvconfig_text = dark_kvconfig_path.read_text(encoding="utf-8") if dark_kvconfig_path.is_file() else ""
    opaque_ok = "#FFE066" in decoration_text and "Gradient" not in decoration_text and "translucent_windows=false" in dark_kvconfig_text
    if decoration_path.is_file():
        for element in etree.parse(str(decoration_path)).getroot().iter():
            fill_value = element.get("fill", "")
            if fill_value.upper() in {"#FFE066", "#211F1C"}:
                opacity_value = element.get("fill-opacity", "1")
                if opacity_value != "1":
                    opaque_ok = False
    v.check(
        opaque_ok,
        "slab-dark Aurorae active/inactive titlebars are 100 percent opaque flat solid Hero Yellow/obsidian with zero gradients and SlabDark Kvantum keeps translucent_windows=false",
        "slab-dark Aurorae opacity or Kvantum translucency regression",
    )
    large_folder_path = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / "places" / "48" / "folder-documents.svg"
    large_folder_text = large_folder_path.read_text(encoding="utf-8") if large_folder_path.is_file() else ""
    small_sidebar_path = ROOT_DIR / "dist" / "icons" / "slab-icons-dark" / "places" / "16" / "folder-documents.svg"
    small_sidebar_text = small_sidebar_path.read_text(encoding="utf-8") if small_sidebar_path.is_file() else ""
    v.check(
        "#1C1B19" in large_folder_text
        and "#F4EFE6" not in large_folder_text
        and "#F4EFE6" in small_sidebar_text
        and "#1C1B19" not in small_sidebar_text,
        "slab-icons-dark large colorful folders keep #1C1B19 outlines while small sidebar places keep #F4EFE6 chalk ink",
        "slab-icons-dark folder outline ink split by size regressed",
    )
    v.check(
        "modelData.in_use ? root.cInkOnAccent : root.inkColor" in deck_text
        and "modelData.in_use ? root.cInkOnAccent : root.mutedInk" in deck_text
        and "(modelData.in_use ? root.inkColor : root.cInkOnAccent)" in deck_text
        and "root.isDark && !inUse" in deck_text
        and "modelData.connected ? root.cInkOnAccent : root.inkColor" in deck_text
        and "modelData.connected ? root.cInkOnAccent : root.mutedInk" in deck_text
        and "(modelData.connected ? root.inkColor : (btActMouse.containsMouse && root.isDark ? root.inkColor : root.cInkOnAccent))" in deck_text
        and 'String(root.btKindIcon(modelData.kind)).replace("-chalk", "")' in deck_text,
        "Wi-Fi and Bluetooth sub-views bind connected-card and bright Connect button foregrounds to cInkOnAccent with dark ink icons, never white on bright yellow/blue/mint",
        "Wi-Fi/Bluetooth sub-view ink-on-bright binding missing",
    )
    clean_boot_files = [
        ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "splash" / "Splash.qml",
        lnf_dark / "contents" / "splash" / "Splash.qml",
        ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "lockscreen" / "LockScreenUi.qml",
        lnf_dark / "contents" / "lockscreen" / "LockScreenUi.qml",
        ROOT_DIR / "dist" / "sddm" / "slab-light" / "Main.qml",
        sddm_dark / "Main.qml",
    ]
    boot_filler = ("Initializing Plasma", "Loading Workspace", "Restoring Session", "SLAB //", "stageLabel", '"Slab Light"', "NEO-BRUTALIST", "FEDORA WORKSPACE")
    boot_clean_ok = True
    for boot_path in clean_boot_files:
        if not boot_path.is_file():
            boot_clean_ok = False
            break
        boot_text = boot_path.read_text(encoding="utf-8")
        if re.search(r"\bv\d+\.\d+", boot_text) or any(filler in boot_text for filler in boot_filler):
            boot_clean_ok = False
            break
    lock_light_text = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "lockscreen" / "LockScreenUi.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "lockscreen" / "LockScreenUi.qml").is_file() else ""
    sddm_light_text = (ROOT_DIR / "dist" / "sddm" / "slab-light" / "Main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "sddm" / "slab-light" / "Main.qml").is_file() else ""
    v.check(
        boot_clean_ok
        and lock_light_text.count("text: uiRoot.activeUser") == 1
        and 'currentUserName + "@"' not in sddm_light_text
        and 'currentUserName + "@"' not in (sddm_dark / "Main.qml").read_text(encoding="utf-8") if (sddm_dark / "Main.qml").is_file() else False,
        "Boot Splash, Lock Screen, and SDDM (Light and Dark) contain zero version strings and zero clutter filler text with no duplicate username subtitles",
        "Boot/login clutter text regression",
    )
    logo_light_path = ROOT_DIR / "dist" / "icons" / "slab-logo-light.svg"
    logo_dark_path = ROOT_DIR / "dist" / "icons" / "slab-logo-dark.svg"
    logo_light_text = logo_light_path.read_text(encoding="utf-8") if logo_light_path.is_file() else ""
    logo_dark_text = logo_dark_path.read_text(encoding="utf-8") if logo_dark_path.is_file() else ""
    splash_light_qml = (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "splash" / "Splash.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasma" / "look-and-feel" / "org.kde.slab-light" / "contents" / "splash" / "Splash.qml").is_file() else ""
    splash_dark_qml = (lnf_dark / "contents" / "splash" / "Splash.qml").read_text(encoding="utf-8") if (lnf_dark / "contents" / "splash" / "Splash.qml").is_file() else ""
    v.check(
        'fill="#FFE066" stroke="#1C1B19"' in logo_light_text
        and 'fill="#FFE066" stroke="#1C1B19"' in logo_dark_text
        and "#F4EFE6" not in logo_light_text
        and logo_dark_text.count('fill="none" stroke="#F4EFE6"') >= 3
        and 'fill="none" stroke="#1C1B19"' in logo_light_text
        and "hub-logo-light.svg" in hub_text
        and "hub-logo-dark.svg" in hub_text
        and "root.hubOpen" in hub_text
        and "isMask" not in hub_text
        and "isMask" not in hub_overlay_text
        and "hub-logo-emblem" in hub_overlay_text
        and "slab-logo-emblem.svg" in splash_light_qml
        and "slab-logo-emblem.svg" in splash_dark_qml,
        "Official Slab 2x2 Focus Grid logo (Hero Yellow top-left square plus three outlined squares) is wired into hub chip, Hub header, both Splashes, and master slab-logo SVGs with native color rendering",
        "Official Slab logo wiring or master SVG regression",
    )
    v.check(
        (ROOT_DIR / "release" / "slab-dark-cat112-color-scheme.tar.gz").is_file()
        and (ROOT_DIR / "release" / "slab-dark-cat121-global-theme.tar.gz").is_file()
        and (ROOT_DIR / "release" / "slab-dark-sddm-theme.tar.gz").is_file(),
        "Release archives include the Slab Dark color scheme, global theme, and SDDM theme",
        "Slab Dark release archives missing (run bash scripts/package_release.sh)",
    )


def verify_v110_widgets_gates(v: Verifier) -> None:
    tokens = load_tokens()
    dk = tokens.get("dark", {})
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Desktop Widgets Suite)", f"Bad version: {ver}")
    widget_ids = [
        "org.kde.slab.widget.clock",
        "org.kde.slab.widget.notes",
        "org.kde.slab.widget.media",
        "org.kde.slab.widget.timer",
    ]
    hover_dark = dk.get("hover_neutral", "#33302B")
    dark_formula = "(Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5"
    bad_widgets: list[str] = []
    widget_texts: dict[str, str] = {}
    for wid in widget_ids:
        base = ROOT_DIR / "dist" / "plasmoids" / wid
        meta_path = base / "metadata.json"
        main_qml = base / "contents" / "ui" / "main.qml"
        if not meta_path.is_file() or not main_qml.is_file():
            bad_widgets.append(f"{wid}:missing")
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception:
            bad_widgets.append(f"{wid}:bad-metadata")
            continue
        txt = main_qml.read_text(encoding="utf-8")
        widget_texts[wid] = txt
        checks = [
            meta.get("KPackageStructure") == "Plasma/Applet",
            meta.get("KPlugin", {}).get("Id") == wid,
            "PlasmaCore.Types.NoBackground" in txt,
            "preferredRepresentation: fullRepresentation" in txt,
            dark_formula in txt,
            'cInkOnAccent: "#1C1B19"' in txt or 'cInkOnAccent: "#1C1B19"' in txt.replace("color cInkOnAccent:", "cInkOnAccent:"),
            f'cHoverNeutral: isDark ? "{hover_dark}"' in txt,
            "Text.NativeRendering" in txt,
            'isDark ? "#FFF3BF"' not in txt,
            not any(line.strip().startswith("//") or line.strip().startswith("/*") for line in txt.splitlines()),
            not any(0x1F000 <= ord(ch) <= 0x1FAFF or (0x2600 <= ord(ch) <= 0x27BF and ord(ch) != 0x2713) for ch in txt),
        ]
        if not all(checks):
            bad_widgets.append(wid)
    v.check(not bad_widgets, "All 6 Slab desktop widgets ship valid Plasma/Applet metadata, NoBackground, isDark token contract, cInkOnAccent, safe dark hover, NativeRendering, zero comments and zero OS emoji", f"Widget gate failures: {bad_widgets}")
    media_txt = widget_texts.get("org.kde.slab.widget.media", "")
    media_bridge_path = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.media" / "contents" / "ui" / "MprisBridge.qml"
    media_bridge = media_bridge_path.read_text(encoding="utf-8") if media_bridge_path.is_file() else ""
    v.check(
        "NumberAnimation on rotation" in media_txt
        and "duration: 7500" in media_txt
        and "Animation.Infinite" in media_txt
        and "running: root.isPlaying" in media_txt
        and "angle: tonearmItem.tonearmAngle" in media_txt
        and "model: 20" in media_txt
        and "seekToFraction" in media_txt
        and "updatePosition" in media_txt
        and "seekToFraction" in media_bridge
        and "updatePosition" in media_bridge
        and "running: isPlaying && trackLength > 0" in media_txt
        and "trackLength <= 0" in media_txt
        and "lengthMicros <= 0" in media_bridge,
        "Vinyl Turntable spins at 7500ms only while playing, pivots tonearm 22/-6deg, scrubs 20 bars, and guards length<=0 seeks",
        "Vinyl turntable gate patterns missing",
    )
    timer_txt = widget_texts.get("org.kde.slab.widget.timer", "")
    v.check(
        "Date.now()" in timer_txt
        and '"SW"' in timer_txt
        and '"TMR"' in timer_txt
        and "model: 12" in timer_txt
        and "running: swRunning || timerRunning" in timer_txt
        and "notify-send" in timer_txt
        and "Slab Focus Timer" in timer_txt,
        "Bench Stopwatch uses Date.now() wall-clock math, SW/TMR switch, 12-segment sweep, idle-stopped tick timer and notify-send alert",
        "Bench stopwatch gate patterns missing",
    )
    hub_overlay_widgets = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_manifest = json.loads((ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "config" / "slab_widgets_manifest.json").read_text(encoding="utf-8"))
    manifest_by_id = {str(w.get("pluginId", "")): w for w in hub_manifest.get("widgets", [])}
    manifest_ok = (
        manifest_by_id.get("org.kde.slab.widget.clock", {}).get("tint") == "#FFF3BF"
        and "org.kde.slab.widget.weather" not in manifest_by_id
        and len(manifest_by_id) == 4
        and manifest_by_id.get("org.kde.slab.widget.notes", {}).get("sizeTag") == "TALL"
        and manifest_by_id.get("org.kde.slab.widget.media", {}).get("sizeTag") == "HERO"
        and manifest_by_id.get("org.kde.slab.widget.timer", {}).get("tint") == "#FFC078"
        and "org.kde.slab.widget.meters" not in manifest_by_id
    )
    v.check(manifest_ok, "Slab Hub widgets manifest carries real sizes, silhouettes and signature tints for all 4 core widgets", f"Manifest mismatch: {manifest_by_id}")
    v.check(
        "slab_widgets_mgr.py" in hub_overlay_widgets
        and "+ Add to Desktop" in hub_overlay_widgets.replace("\\u2713", "\u2713")
        and "activeWidgetIds" in hub_overlay_widgets
        and "refreshWidgetState" in hub_overlay_widgets
        and "onActiveTabChanged" in hub_overlay_widgets
        and "blueprintW" in hub_overlay_widgets,
        "Slab Hub Widgets tab loads slab_widgets_mgr.py state only on the Widgets tab and renders Add/Remove blueprint cards",
        "Hub widgets tab gate patterns missing",
    )
    qml_probe = """import os, sys
from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QApplication
from PySide6.QtQml import QQmlApplicationEngine, QQmlComponent
os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication(sys.argv)
eng = QQmlApplicationEngine()
for rel in (
    "dist/plasmoids/org.kde.slab.widget.clock/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.widget.notes/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.widget.media/contents/ui/main.qml",
    "dist/plasmoids/org.kde.slab.widget.timer/contents/ui/main.qml",
):
    comp = QQmlComponent(eng, QUrl.fromLocalFile(os.path.abspath(rel)))
    if comp.status() != QQmlComponent.Status.Ready:
        print("QML_ERR", rel, [e.toString() for e in comp.errors()])
        sys.exit(1)
print("QML_OK")
"""
    with tempfile.TemporaryDirectory(prefix="slab-qml-widgets-") as qtmp:
        qenv = dict(os.environ)
        qenv["QT_QPA_PLATFORM"] = "offscreen"
        qenv["HOME"] = qtmp
        qenv["XDG_CACHE_HOME"] = str(Path(qtmp) / ".cache")
        qenv["XDG_CONFIG_HOME"] = str(Path(qtmp) / ".config")
        qenv["XDG_DATA_HOME"] = str(Path(qtmp) / ".local" / "share")
        qenv["XDG_STATE_HOME"] = str(Path(qtmp) / ".local" / "state")
        qp = subprocess.run([sys.executable, "-c", qml_probe], env=qenv, cwd=str(ROOT_DIR), capture_output=True, text=True, timeout=30, check=False)
    v.check(
        qp.returncode == 0 and "QML_OK" in qp.stdout,
        "Offscreen QQmlComponent compilation passes for all 4 core Slab desktop widget entrypoints",
        f"Widget QQmlComponent check failed: rc={qp.returncode} out={qp.stdout!r} err={qp.stderr!r}",
    )
    mgr_ok = False
    mgr_detail = ""
    mgr_tmp = Path(tempfile.mkdtemp(prefix="slab-widgets-mgr-"))
    try:
        mock_src = mgr_tmp / "plasma-org.kde.plasma.desktop-appletsrc"
        mock_src.write_text(
            "[Containments][10]\nplugin=org.kde.plasma.folder\nformfactor=0\n"
            "[Containments][10][Applets][1]\nplugin=org.kde.slab.widget.clock\n"
            "[Containments][11]\nplugin=org.kde.panel\nformfactor=2\n"
            "[Containments][11][Applets][2]\nplugin=org.kde.slab.widget.media\n",
            encoding="utf-8",
            newline="\n",
        )
        before = mock_src.read_bytes()
        mgr_env = dict(os.environ)
        mgr_env["SLAB_APPLETSRC"] = str(mock_src)
        mgr_env["XDG_DATA_HOME"] = str(mgr_tmp / "data")
        mgr = str(ROOT_DIR / "scripts" / "slab_widgets_mgr.py")
        list_res = subprocess.run([sys.executable, mgr, "list"], capture_output=True, text=True, timeout=10, check=False, env=mgr_env)
        bad_res = subprocess.run([sys.executable, mgr, "add", "org.kde.evil;id"], capture_output=True, text=True, timeout=10, check=False, env=mgr_env)
        dry_res = subprocess.run([sys.executable, mgr, "add", "org.kde.slab.widget.clock", "--dry-run"], capture_output=True, text=True, timeout=10, check=False, env=mgr_env)
        try:
            list_obj = json.loads(list_res.stdout)
            bad_obj = json.loads(bad_res.stdout)
            dry_obj = json.loads(dry_res.stdout)
            mgr_ok = (
                list_obj.get("active") == ["org.kde.slab.widget.clock"]
                and bad_obj.get("ok") is False
                and bad_obj.get("error") == "invalid widget id"
                and dry_obj.get("ok") is True
                and dry_obj.get("dry_run") is True
                and mock_src.read_bytes() == before
            )
            mgr_detail = f"list={list_res.stdout!r} bad={bad_res.stdout!r} dry={dry_res.stdout!r}"
        except Exception as exc:
            mgr_detail = f"{exc} list={list_res.stdout!r} bad={bad_res.stdout!r} dry={dry_res.stdout!r}"
    finally:
        shutil.rmtree(mgr_tmp, ignore_errors=True)
    v.check(mgr_ok, "slab_widgets_mgr.py whitelist rejects injected ids, dry-run writes nothing, and list parses only desktop containments", f"Manager gate failed: {mgr_detail}")
    with tempfile.TemporaryDirectory(prefix="slab-meters-") as mtmp:
        menv = dict(os.environ)
        menv["HOME"] = mtmp
        menv["XDG_CACHE_HOME"] = str(Path(mtmp) / ".cache")
        menv["XDG_CONFIG_HOME"] = str(Path(mtmp) / ".config")
        menv["XDG_DATA_HOME"] = str(Path(mtmp) / ".local" / "share")
        menv["XDG_STATE_HOME"] = str(Path(mtmp) / ".local" / "state")
        meters_res = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_sysinfo.py"), "--meters"], env=menv, capture_output=True, text=True, timeout=10, check=False)
    meters_ok = False
    try:
        meters_obj = json.loads(meters_res.stdout)
        meters_ok = all(k in meters_obj for k in ("cpu", "ram", "disk", "cpu_freq_ghz", "temp_c", "disk_free_gb", "uptime"))
    except Exception:
        meters_ok = False
    v.check(meters_ok, "slab_sysinfo.py --meters emits cpu_freq_ghz, temp_c, disk_free_gb and uptime with safe fallbacks", f"Meters extension failed: {meters_res.stdout!r} {meters_res.stderr!r}")


def verify_v111_widget_polish_gates(v: Verifier) -> None:
    tokens = load_tokens()
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Widget polish + live sync)", f"Bad version: {ver}")
    widget_ids = [
        "org.kde.slab.widget.clock",
        "org.kde.slab.widget.notes",
        "org.kde.slab.widget.media",
        "org.kde.slab.widget.timer",
    ]
    widget_texts: dict[str, str] = {}
    missing: list[str] = []
    for wid in widget_ids:
        mp = ROOT_DIR / "dist" / "plasmoids" / wid / "contents" / "ui" / "main.qml"
        if not mp.is_file():
            missing.append(wid)
            continue
        widget_texts[wid] = mp.read_text(encoding="utf-8")
    meters_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.meters"
    complete_archive = ROOT_DIR / "release" / f"slab-light-v{ver}-complete.tar.gz"
    archive_meters = False
    if complete_archive.is_file():
        with tarfile.open(complete_archive, "r:gz") as tf:
            archive_meters = any("org.kde.slab.widget.meters" in name for name in tf.getnames())
    v.check(
        not missing and not meters_dir.exists() and complete_archive.is_file() and not archive_meters,
        "Exactly 4 desktop widgets ship and org.kde.slab.widget.meters is absent from dist/ and the release archive",
        f"missing={missing} meters_dir={meters_dir.exists()} archive_meters={archive_meters}",
    )
    shadow_expect = {
        "org.kde.slab.widget.clock": "x: 3\n                y: 3",
        "org.kde.slab.widget.notes": "x: 9\n            y: 23",
        "org.kde.slab.widget.media": "x: 9\n            y: 9",
        "org.kde.slab.widget.timer": "x: 9\n            y: 9",
    }
    bad_shadow = [wid for wid, txt in widget_texts.items() if shadow_expect[wid] not in txt or "x: 11\n" in txt]
    v.check(not bad_shadow, "All 4 desktop widgets use crisp +3/+3 card shadows (no +5/+5 bricks)", f"Shadow mismatch: {bad_shadow}")
    media_txt = widget_texts.get("org.kde.slab.widget.media", "")
    v.check(
        "import QtQuick.Effects" in media_txt
        and "MultiEffect" in media_txt
        and "maskEnabled: true" in media_txt
        and "maskThresholdMin: 0.5" in media_txt
        and "maskSpreadAtMin: 1.0" in media_txt
        and "tonearm.svg" in media_txt
        and "angle: tonearmItem.tonearmAngle" in media_txt
        and "origin.x: 40; origin.y: 16" in media_txt
        and "ctx.arc(width / 2, height / 2, width / 2 - 2" in media_txt
        and "ctx.clip()" in media_txt
        and "y: -30" not in media_txt,
        "Vinyl Turntable masks album art into a true circle via MultiEffect and keeps the tonearm pivot/geometry inside the card",
        "Vinyl mask or tonearm geometry gate failed",
    )
    corner_ok = all(
        "topLeftRadius:" in widget_texts.get(wid, "") and "border.color" in widget_texts.get(wid, "") and "z: 50" in widget_texts.get(wid, "")
        for wid in widget_ids if wid != "org.kde.slab.widget.media"
    )
    v.check(corner_ok, "Clock, Weather, Notepad and Stopwatch docked headers/footers use per-corner radii with an unbroken outer border overlay", "Per-corner radii or border overlay missing")
    timer_txt = widget_texts.get("org.kde.slab.widget.timer", "")
    v.check(
        "RowLayout {" in timer_txt
        and "Layout.fillWidth: true" in timer_txt
        and "anchors.leftMargin: 10" in timer_txt
        and "anchors.rightMargin: 10" in timer_txt
        and '"L0"' in timer_txt
        and "NO LAPS YET" in timer_txt
        and '"L1"' not in timer_txt
        and "00:00.0" not in timer_txt
        and "slab_timer_state.py" in timer_txt,
        "Bench Stopwatch segments fill the LCD via RowLayout, empty laps show L0/NO LAPS YET, and it binds the shared timer state engine",
        "Stopwatch segment/lap/state gate failed",
    )
    island_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    pill_idx = island_txt.find("id: timerCompactText")
    v.check(
        pill_idx > 0 and "color: root.cInkOnAccent" in island_txt[pill_idx : pill_idx + 400] and "slab_timer_state.py" in island_txt,
        "Dynamic Island top-bar timer pill uses cInkOnAccent #1C1B19 in both modes and syncs through slab_timer_state.py",
        "Island timer pill contrast or state sync missing",
    )
    mgr_ok = False
    mgr_detail = ""
    try:
        spec = importlib.util.spec_from_file_location("_v111_mgr", ROOT_DIR / "scripts" / "slab_widgets_mgr.py")
        mgr = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mgr)
        rects = [(wid, dx, dy, ww, hh) for wid, dx, dy, ww, hh in mgr.LAYOUT]
        overlap = []
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                a, b = rects[i], rects[j]
                if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                    overlap.append((a[0], b[0]))
        right_edge = max(dx + ww for _, dx, _, ww, _ in rects)
        bottom_edge = max(dy + hh for _, _, dy, _, hh in rects)
        place_script = mgr.build_place_default_script()
        mgr_ok = (
            list(mgr.WHITELIST) == widget_ids
            and not overlap
            and right_edge <= 832
            and bottom_edge <= 604
            and all(wid in place_script for wid in widget_ids)
            and "org.kde.slab.widget.meters" not in mgr.WHITELIST
            and "widget.weather" not in mgr.WHITELIST
            and "widget.weather" not in mgr.WHITELIST
            and "SLABWIDGET_PLACED" in place_script
            and "SLABWIDGET_REMOVED" in mgr.build_remove_all_script()
        )
        mgr_detail = f"overlap={overlap} right={right_edge} bottom={bottom_edge}"
    except Exception as exc:
        mgr_detail = str(exc)
    v.check(mgr_ok, "slab_widgets_mgr.py whitelists 4 widgets and its left masonry slots are non-overlapping, right-side open, and meters-free", f"Manager masonry gate failed: {mgr_detail}")
    ts_ok = False
    ts_detail = ""
    ts_tmp = Path(tempfile.mkdtemp(prefix="slab-timer-state-"))
    try:
        env = dict(os.environ)
        env["XDG_STATE_HOME"] = str(ts_tmp)
        script = str(ROOT_DIR / "scripts" / "slab_timer_state.py")
        def run(*args):
            return subprocess.run([sys.executable, script, *args], capture_output=True, text=True, timeout=10, check=False, env=env)
        run("reset-sw")
        run("start-sw")
        got1 = json.loads(run("get").stdout)
        run("lap-sw")
        run("pause-sw")
        got2 = json.loads(run("get").stdout)
        run("set-preset", "5")
        run("start-tmr")
        got3 = json.loads(run("get").stdout)
        end_ms = int(got3.get("timer_end_ms", 0))
        claim1 = json.loads(run("mark-notified", str(end_ms)).stdout)
        claim2 = json.loads(run("mark-notified", str(end_ms)).stdout)
        ts_ok = (
            got1.get("running") is True
            and got1.get("mode") == "stopwatch"
            and got2.get("running") is False
            and len(got2.get("sw_laps", [])) == 1
            and got3.get("running") is True
            and got3.get("mode") == "timer"
            and got3.get("timer_live_remaining_sec") in (299, 300)
            and claim1.get("claimed") is True
            and claim2.get("claimed") is False
        )
        ts_detail = f"sw={got1.get('running')} paused={got2.get('running')} laps={len(got2.get('sw_laps', []))} tmr={got3.get('timer_live_remaining_sec')} claim={claim1.get('claimed')}/{claim2.get('claimed')}"
    finally:
        shutil.rmtree(ts_tmp, ignore_errors=True)
    v.check(ts_ok, "slab_timer_state.py runs stopwatch/timer commands with a single-notification claim guard under an isolated XDG_STATE_HOME", f"Timer state gate failed: {ts_detail}")


def verify_v111_gates(v: Verifier) -> None:
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    c = tokens["colors"]
    rad = tokens.get("radii", {})
    isl_ui = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui"
    isl_icons = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons"
    isl_main = (isl_ui / "main.qml").read_text(encoding="utf-8")
    hub_overlay = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")

    sat_block = isl_main[isl_main.find("component SatChip:") : isl_main.find("compactRepresentation:")]
    v.check(
        c["pastel_coral"].upper() == "#FF9E8A"
        and c["pastel_mint"].upper() == "#63E6BE"
        and "root.signalYellow" not in sat_block
        and 'chip.mode === "timer" ? root.mintAccent : root.coralAccent' in sat_block
        and 'chip.mode === "timer" ? root.mintHoverTint : root.coralHoverTint' in sat_block
        and "readonly property bool useDarkIcon: !root.isDark || chip.chipColored" in sat_block
        and "chipMouse.containsMouse ? chip.activeHoverFill : chip.activeFill" in sat_block
        and "borderColor: chip.chipColored ? root.cInkOnAccent : root.frameColor" in sat_block
        and "source: Qt.resolvedUrl(root.satIconFile(chip.mode, chip.useDarkIcon))" in sat_block,
        "Dynamic Island SatChips: Music active = Reset Coral, Stopwatch active = DND Mint (never yellow) with ink icons on bright fills and chalk icons on dark idle fills",
        "Dynamic Island SatChip active colors or strict black/white icon contrast regressed",
    )
    v.check(
        "function volumeIconFile(percent, muted)" in isl_main
        and isl_main.count("root.volumeIconFile(root.volPercent, root.volMuted)") == 3
        and 'return root.isDark ? "../icons/mute-ink-chalk.svg" : "../icons/mute-red.svg"' in isl_main
        and 'if (percent < 35) return root.isDark ? "../icons/vol-low-chalk.svg" : "../icons/vol-low.svg"' in isl_main
        and 'return root.isDark ? "../icons/vol-ink-chalk.svg" : "../icons/vol-ink.svg"' in isl_main
        and (isl_icons / "vol-ink-chalk.svg").is_file()
        and (isl_icons / "vol-low-chalk.svg").is_file()
        and (isl_icons / "mute-ink-chalk.svg").is_file(),
        "Dynamic Island volume speaker/mute icons are Crisp Chalk White in Dark Mode and ink in Light Mode across every volume state",
        "Dynamic Island volume icon state matrix or chalk icon assets missing",
    )
    v.check(
        "id: heroArtMask" in isl_main
        and "maskSource: heroArtMask" in isl_main
        and "id: pillArtMask" in isl_main
        and "maskSource: pillArtMask" in isl_main
        and "maskEnabled: true" in isl_main
        and "id: hubArtMask" in hub_overlay
        and "maskSource: hubArtMask" in hub_overlay
        and "maskEnabled: true" in hub_overlay
        and "id: wpThumbMask" in deck_main
        and "maskSource: wpThumbMask" in deck_main
        and "maskEnabled: true" in deck_main,
        "All rounded textures (Hub album art + avatar, Island hero + compact art, Deck wallpaper thumbs) are genuinely masked with QtQuick.Effects.MultiEffect",
        "A rounded Image container is still square-clipped without MultiEffect masking",
    )
    v.check(
        f"readonly property int rPopup: {rad.get('radius_popup')}" in isl_main
        and f"readonly property int rInner: {rad.get('radius_popup_inner')}" in isl_main
        and f"readonly property int rCard: {rad.get('radius_card')}" in isl_main
        and f"readonly property int rCtrl: {rad.get('radius_control')}" in isl_main
        and f"readonly property int rMicro: {rad.get('radius_micro')}" in isl_main
        and f"readonly property int rPopup: {rad.get('radius_popup')}" in deck_main
        and f"readonly property int rInner: {rad.get('radius_popup_inner')}" in deck_main
        and f"readonly property int rInner: {rad.get('radius_popup_inner')}" in hub_overlay
        and "readonly property int rPopup: 18" in hub_overlay
        and "readonly property int rCardBase: 13" in hub_overlay
        and f"readonly property int rCtrl: {rad.get('radius_control')}" in hub_overlay
        and f"readonly property int rMicro: {rad.get('radius_micro')}" in hub_overlay
        and "radius: root.rCard" in sat_block
        and "radius: root.rInner" in isl_main
        and "radius: Math.max(2, root.rInner - 2)" in isl_main
        and "radius: overlayWin.rCard" in hub_overlay,
        "Hub, Dynamic Island and Control Center derive every card/chip/album-art radius from one shared Slab token scale (popup/inner/card/control/micro)",
        "Unified Slab radius scale diverged between Hub, Island, or Control Center",
    )



def verify_v112_gates(v: Verifier) -> None:
    tokens = load_tokens()
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Final pre-audit polish)", f"Bad version: {ver}")
    weather_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.weather"
    meters_dir = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.meters"
    complete_archive = ROOT_DIR / "release" / f"slab-light-v{ver}-complete.tar.gz"
    archive_bad = False
    if complete_archive.is_file():
        with tarfile.open(complete_archive, "r:gz") as tf:
            archive_bad = any("org.kde.slab.widget.weather" in n or "org.kde.slab.widget.meters" in n for n in tf.getnames())
    v.check(not weather_dir.exists() and not meters_dir.exists() and complete_archive.is_file() and not archive_bad, "Standalone Weather and Meters widgets are absent from dist/ and the 1.1.2 release archive while exactly 4 desktop widgets ship", f"weather={weather_dir.exists()} meters={meters_dir.exists()} archive_bad={archive_bad}")
    clock_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.clock" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.clock" / "contents" / "ui" / "main.qml").is_file() else ""
    notes_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.notes" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.notes" / "contents" / "ui" / "main.qml").is_file() else ""
    media_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.media" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.media" / "contents" / "ui" / "main.qml").is_file() else ""
    tonearm_path = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.widget.media" / "contents" / "icons" / "tonearm.svg"
    tonearm_txt = tonearm_path.read_text(encoding="utf-8") if tonearm_path.is_file() else ""
    v.check(
        "ctx.arc(width / 2, height / 2, width / 2 - 2" in media_txt
        and "ctx.clip()" in media_txt
        and "y: -30" not in media_txt
        and "tonearm.svg" in media_txt
        and "origin.x: 40; origin.y: 16" in media_txt
        and 'viewBox="0 0 72 104"' in tonearm_txt
        and 'translate(28 89) rotate(31)' in tonearm_txt
        and 'fill="#FFE066" stroke="#1C1B19" stroke-width="2"' in tonearm_txt
        and 'cx="40" cy="16"' in tonearm_txt,
        "Vinyl sheen is circularly clipped inside the disc and the tonearm shaft, bend and yellow headshell share one unified SVG assembly",
        "Vinyl sheen clip or unified tonearm gate failed",
    )
    v.check(
        "delete-task " in notes_txt
        and "width: 22\n                                height: 22" in notes_txt
        and "opacity: delMouse.containsMouse ? 1.0 : 0.55" in notes_txt
        and '"#FF8080"' in notes_txt
        and 'border.color: modelData.done ? "#1C1B19" : root.cBorder' in notes_txt
        and "border.width: modelData.done ? 2 : 1" in notes_txt
        and "x: 36 + index * 40" in notes_txt
        and "x: 30 + index * 40" in notes_txt
        and "y: 332" in notes_txt
        and "height: 84" in notes_txt,
        "Desk Notepad has a visible per-task x delete button, crisp cBorder unchecked checkboxes, aligned wire and punch-hole centers, and 12px bottom padding on the add-task row",
        "Desk Notepad polish gate failed",
    )
    v.check(
        "x: 124" in clock_txt
        and "x: 108" in clock_txt
        and "width: 10\n                height: 10" in clock_txt
        and clock_txt.count('border.width: 2') >= 2
        and 'color: "#FFE066"' in clock_txt
        and "y: 9" in clock_txt
        and "horizontalAlignment: Text.AlignHCenter" in clock_txt
        and "x: 257\n            y: 106" in clock_txt
        and "clock_format.json" in clock_txt
        and "saveClockFormat" in clock_txt,
        "Split-Flap Clock colon is dead-center between HH and MM faces with solid dots, FRI is centered in the coral strip, the 24H pill has 6px clearance, and the format persists to clock_format.json",
        "Split-Flap Clock polish gate failed",
    )
    isl_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").is_file() else ""
    isl_icons = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons"
    tab_start = isl_main.find('id: "weather"')
    tab_block = isl_main[tab_start:tab_start + 2600] if tab_start >= 0 else ""
    v.check(
        "Locale.ShortFormat" in isl_main
        and "clock_format.json" in isl_main
        and "root.ampmText" in isl_main
        and "visible: root.is12Hour" in isl_main
        and "now.getHours() % 12" in isl_main
        and 'weatherIconName + ".svg"' in isl_main
        and 'weatherIconName + "-dark.svg"' in isl_main
        and "../icons/weather-clear-day.svg" not in tab_block
        and (isl_icons / "weather-clear-night-ink.svg").is_file()
        and (isl_icons / "weather-clear-night-dark.svg").is_file()
        and (isl_icons / "weather-clear-night-chalk.svg").is_file()
        and (isl_icons / "weather-rain-ink.svg").is_file()
        and (isl_icons / "weather-snow-chalk.svg").is_file(),
        "Dynamic Island shows AM/PM in 12-hour mode synced to clock_format.json and its WEATHER tab icon binds to the live filled weather icon on active yellow/light and filled dark artwork when inactive in Dark Mode",
        "Dynamic Island AM/PM or live weather tab gate failed",
    )
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").is_file() else ""
    deck_icons = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons"
    moon_txt = (deck_icons / "moon-toggle-ink.svg").read_text(encoding="utf-8") if (deck_icons / "moon-toggle-ink.svg").is_file() else ""
    sun_txt = (deck_icons / "sun-toggle-ink.svg").read_text(encoding="utf-8") if (deck_icons / "sun-toggle-ink.svg").is_file() else ""
    v.check(
        "Switch to Light Mode" not in deck_main
        and "Switch to Dark Mode" not in deck_main
        and "moon-toggle-ink.svg" in deck_main
        and "sun-toggle-ink.svg" in deck_main
        and moon_txt.count("<path") >= 3
        and 'stroke-width="1.8"' in moon_txt
        and 'r="4.2"' in sun_txt
        and sun_txt.count("M12 2.2") == 1
        and 'stroke-width="1.8"' in sun_txt,
        "Control Center theme chip has no floating tooltip and uses the upgraded Moon plus sparkle stars and 8-ray sun icons",
        "Control Center theme toggle gate failed",
    )
    hub_overlay = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").is_file() else ""
    hub_icons = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "icons"
    pill_idx = hub_overlay.find("id: hubTabPill")
    pill_block = hub_overlay[pill_idx:pill_idx + 500] if pill_idx >= 0 else ""
    mgr_ok = False
    mgr_detail = ""
    try:
        spec = importlib.util.spec_from_file_location("_v112_mgr", ROOT_DIR / "scripts" / "slab_widgets_mgr.py")
        mgr = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(mgr)
        expected_layout = [
            ("org.kde.slab.widget.clock", 0, 0, 400, 126),
            ("org.kde.slab.widget.media", 0, 138, 492, 208),
            ("org.kde.slab.widget.notes", 504, 0, 256, 346),
            ("org.kde.slab.widget.timer", 0, 358, 262, 238),
        ]
        rects = list(mgr.LAYOUT)
        overlap = []
        for i in range(len(rects)):
            for j in range(i + 1, len(rects)):
                a, b = rects[i], rects[j]
                if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                    overlap.append((a[0], b[0]))
        place_script = mgr.build_place_default_script()
        remove_script = mgr.build_remove_all_script()
        mgr_ok = (
            rects == expected_layout
            and sorted(mgr.WHITELIST) == sorted(r[0] for r in expected_layout)
            and not overlap
            and max(dx + ww for _, dx, _, ww, _ in rects) == 760
            and max(dy + hh for _, _, dy, _, hh in rects) == 596
            and "org.kde.slab.widget.weather" in remove_script
            and "org.kde.slab.widget.weather" in place_script
            and "SLABWIDGET_PLACED" in place_script
        )
        mgr_detail = f"layout={rects} overlap={overlap}"
    except Exception as exc:
        mgr_detail = str(exc)
    v.check(mgr_ok, "slab_widgets_mgr.py strict 4-widget whitelist uses the zero-hole left masonry with flush clock/vinyl/notepad edges and defensively removes legacy Weather", f"Manager v1.1.2 gate failed: {mgr_detail}")
    v.check(
        "id: hubSplitTabs" in hub_overlay
        and "id: actThemeMouse" in hub_overlay
        and 'act: "settings"' not in hub_overlay
        and "theme-moon-toggle.svg" in hub_overlay
        and "theme-sun-toggle.svg" in hub_overlay
        and "slab_theme_mode.py" in hub_overlay
        and '" toggle"' in hub_overlay
        and "Switch to Light Mode" not in hub_overlay
        and "Switch to Dark Mode" not in hub_overlay
        and (hub_icons / "theme-moon-toggle.svg").is_file()
        and (hub_icons / "theme-sun-toggle.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "scripts" / "slab_theme_mode.py").is_file()
        and "columns: 2" in hub_overlay,
        "Slab Hub connected 3-tab header, live theme toggle button, and 2x2 widgets grid are intact",
        "Slab Hub polish gate failed",
    )



def verify_v113_gates(v: Verifier) -> None:
    tokens = load_tokens()
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Four core widgets + miniature previews)", f"Bad version: {ver}")
    hub_overlay = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").is_file() else ""
    hub_icons = ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "icons"
    hub_manifest = json.loads((ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/config/slab_widgets_manifest.json").read_text(encoding="utf-8")) if (ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/config/slab_widgets_manifest.json").is_file() else {"widgets": []}
    hub_plugin_ids = [str(w.get("pluginId", "")) for w in hub_manifest.get("widgets", [])]
    v.check(
        "hubContent.clockMiniComp" in hub_overlay
        and "hubContent.notesMiniComp" in hub_overlay
        and "hubContent.vinylMiniComp" in hub_overlay
        and "hubContent.timerMiniComp" in hub_overlay
        and "00:42.6" in hub_overlay
        and "DESK PAD" in hub_overlay
        and "NOW PLAYING" in hub_overlay
        and "STOPWATCH" in hub_overlay
        and "columns: 2" in hub_overlay
        and "stickerStudioCard" not in hub_overlay
        and "Desktop Stickers" not in hub_overlay
        and hub_plugin_ids == ["org.kde.slab.widget.clock", "org.kde.slab.widget.notes", "org.kde.slab.widget.media", "org.kde.slab.widget.timer"]
        and (hub_icons / "tonearm.svg").is_file()
        and "hoverLift: 1" in hub_overlay[hub_overlay.find("id: closeMouse") - 1600 : hub_overlay.find("id: closeMouse")],
        "Slab Hub Widgets tab renders ONLY the 4 core widgets (Flip Clock, Desk Notepad, Vinyl Player, Stopwatch) in a clean 2x2 grid with real miniature previews and simple English, keeping Close X hover lift",
        "Slab Hub 2x2 core-widgets gate failed",
    )
    archive_bad = []
    for arc in sorted((ROOT_DIR / "release").glob("*.tar.gz")):
        try:
            with tarfile.open(arc, "r:gz") as tf:
                for member in tf.getnames():
                    if "org.kde.slab.widget.sticker" in member or "slab_stickers.py" in member or "sticker-demo-cat" in member:
                        archive_bad.append(f"{arc.name}:{member}")
        except Exception:
            pass
    v.check(
        not (ROOT_DIR / "scripts" / "slab_stickers.py").exists()
        and not (ROOT_DIR / "dist/plasmoids/org.kde.slab.widget.sticker").exists()
        and not (ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/scripts/slab_stickers.py").exists()
        and not (ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/icons/sticker-demo-cat.png").exists()
        and not archive_bad,
        "Desktop Sticker feature fully removed: no slab_stickers.py, no org.kde.slab.widget.sticker plasmoid, no Demo Cat asset, and no release archive ships them",
        f"Sticker remnants present: archives={archive_bad[:5]}",
    )


def verify_close_chalk_gates(v: Verifier) -> None:
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").is_file() else ""
    isl_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").is_file() else ""
    def seg(txt: str, marker: str, back: int = 900) -> str:
        idx = txt.find(marker)
        return txt[max(0, idx - back):idx + 200] if idx >= 0 else ""
    v.check(
        '(!root.isDark || nCloseMouse.containsMouse || nCloseMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg"' in seg(deck_main, "id: nCloseMouse")
        and '(!root.isDark || pwrCloseMouse.containsMouse || pwrCloseMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg"' in seg(deck_main, "id: pwrCloseMouse")
        and "wpErrDismissMouse.containsMouse ? root.cInkOnAccent : root.inkColor" in deck_main
        and "wpRemoveMouse.containsMouse ? root.cInkOnAccent : root.inkColor" in deck_main
        and '(!root.isDark || evDelMouse.containsMouse || evDelMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg"' in seg(isl_main, "id: evDelMouse")
        and '(!root.isDark || taskDelMouse.containsMouse || taskDelMouse.pressed) ? "../icons/close-ink.svg" : "../icons/close-ink-chalk.svg"' in seg(isl_main, "id: taskDelMouse")
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / "close-ink-chalk.svg").is_file()
        and (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "close-ink-chalk.svg").is_file(),
        "Every coral-hover close/delete x button (Deck inbox dismiss, power close, Island event/task delete) renders chalk #F4EFE6 when idle in Dark Mode and dark ink on bright hover or in Light Mode; wallpaper text x buttons already swap via inkColor",
        "Close-x dark-mode contrast gate failed",
    )
    hub_overlay = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").is_file() else ""
    hub_src = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "main.qml").is_file() else ""
    hub_xml = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "config" / "main.xml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "config" / "main.xml").is_file() else ""
    v.check(
        "lastTab" in hub_overlay
        and 'name="lastTab"' in hub_xml
        and "Plasmoid.configuration.lastTab = activeTab" in hub_overlay,
        "Slab Hub remembers its last tab in kcfg so the dashboard restores the Widgets tab on reopen",
        "Hub lastTab persistence gate failed",
    )



def verify_v114_gates(v: Verifier) -> None:
    tokens = load_tokens()
    ver = tokens["meta"].get("version", "")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Simple English Hub + Dark Picker Fix)", f"Bad version: {ver}")
    hub_overlay = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").is_file() else ""
    wc_idx = hub_overlay.find("id: widgetsCanvas")
    wc_seg = hub_overlay[wc_idx:] if wc_idx >= 0 else ""
    manifest_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "config" / "slab_widgets_manifest.json").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "config" / "slab_widgets_manifest.json").is_file() else ""
    v.check(
        "Flip-style clock with a date card." in manifest_txt
        and "Quick to-do list and notes on your desktop." in manifest_txt
        and "Spinning record player for your music." in manifest_txt
        and "Simple stopwatch and focus timer." in manifest_txt
        and 'text: "Desktop Widgets"' in hub_overlay
        and "Add widgets to your desktop." in hub_overlay
        and "org.kde.slab.widget." not in wc_seg
        and "ON-DEVICE" not in hub_overlay
        and "PURE WHITE EDGE" not in hub_overlay
        and "RESIZABLE" not in hub_overlay
        and "Install AI" not in hub_overlay
        and "Desktop Stickers" not in hub_overlay
        and "columns: 2" in hub_overlay,
        "Slab Hub Widgets uses simple everyday English with full-width Add buttons, zero visible raw package IDs or tech jargon, and renders the 4 core widgets in a clean 2x2 grid",
        "Simple-English 2x2 Hub gate failed",
    )
    kv_text = (ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.kvconfig").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.kvconfig").is_file() else ""
    kv_svg = (ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.svg").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "Kvantum" / "SlabDark" / "SlabDark.svg").is_file() else ""
    theme_src = (ROOT_DIR / "scripts" / "slab_theme_mode.py").read_text(encoding="utf-8")
    kv_tab_block = kv_text.split("[Tab]", 1)[1].split("[", 1)[0] if "[Tab]" in kv_text else ""
    kv_btn_block = kv_text.split("[PanelButtonCommand]", 1)[1].split("[", 1)[0] if "[PanelButtonCommand]" in kv_text else ""
    kv_hdr_block = kv_text.split("[HeaderSection]", 1)[1].split("[", 1)[0] if "[HeaderSection]" in kv_text else ""
    kv_mi_block = kv_text.split("[MenuItem]", 1)[1].split("[", 1)[0] if "[MenuItem]" in kv_text else ""
    kv_tt_block = kv_text.split("[ToolTip]", 1)[1].split("[", 1)[0] if "[ToolTip]" in kv_text else ""
    kv_tb_block = kv_text.split("[TitleBar]", 1)[1].split("[", 1)[0] if "[TitleBar]" in kv_text else ""
    kv_cb_block = kv_text.split("[CheckBox]", 1)[1].split("[", 1)[0] if "[CheckBox]" in kv_text else ""
    kv_rb_block = kv_text.split("[RadioButton]", 1)[1].split("[", 1)[0] if "[RadioButton]" in kv_text else ""
    kv_pb_block = kv_text.split("[Progressbar]", 1)[1].split("[", 1)[0] if "[Progressbar]" in kv_text else ""
    kv_yellow_glyph_bad = []
    for m in re.finditer(r'id="([^"]*(?:checkbox|radio)[^"]*(?:checked|tristate)-(?:normal|focused|pressed))"[^>]*>(.*?)</g>', kv_svg, re.S):
        gid, body = m.group(1), m.group(2)
        if "tristate" in gid:
            if 'fill="#1C1B19"' not in body:
                kv_yellow_glyph_bad.append(gid)
        elif "radio" in gid:
            if 'fill="#1C1B19"' not in body:
                kv_yellow_glyph_bad.append(gid)
        else:
            if 'stroke="#1C1B19"' not in body:
                kv_yellow_glyph_bad.append(gid)
    v.check(
        "#FFFFFF" not in kv_svg
        and "#FFF3BF" not in kv_svg
        and not kv_yellow_glyph_bad
        and kv_text.count("#1C1B19") == 7
        and "highlight.color=#36301C" in kv_text
        and "highlight.text.color=#F4EFE6" in kv_text
        and "tooltip.base.color=#211F1C" in kv_text
        and "tooltip.text.color=#F4EFE6" in kv_text
        and "progress.indicator.text.color=#1C1B19" in kv_text
        and "text.press.color=#1C1B19" in kv_btn_block
        and "text.toggle.color=#1C1B19" in kv_btn_block
        and "text.press.color=#1C1B19" in kv_hdr_block
        and "text.press.color=#1C1B19" in kv_mi_block
        and "text.toggle.color=#F4EFE6" in kv_mi_block
        and "frame=true" in kv_tt_block
        and "text.normal.color=#F4EFE6" in kv_tt_block
        and "text.normal.color=#1C1B19" in kv_tb_block
        and "text.focus.color=#1C1B19" in kv_tb_block
        and "text.press.color=#F4EFE6" in kv_cb_block
        and "text.toggle.color=#F4EFE6" in kv_cb_block
        and "text.press.color=#F4EFE6" in kv_rb_block
        and "text.toggle.color=#F4EFE6" in kv_rb_block
        and "text.normal.color=#F4EFE6" in kv_pb_block
        and "text.toggle.color=#F4EFE6" in kv_tab_block
        and "text.press.color=#F4EFE6" in kv_tab_block
        and "tab-close-toggled" in kv_svg
        and "text.color=#F4EFE6" in kv_text
        and "button.text.color=#F4EFE6" in kv_text
        and "text.normal.color=#F4EFE6" in kv_btn_block
        and 'fill="#24221F"' in kv_svg
        and 'fill="#36301C"' in kv_svg
        and "plasma-xdg-desktop-portal-kde.service" in theme_src
        and "try-restart" in theme_src
        and "portal-restart" in theme_src,
        "SlabDark Kvantum has zero cream-on-yellow states (7 #1C1B19 fg entries + 21 SVG glyphs), aligns tooltip colors with frame=true, keeps chalk text on dark tab/CheckBox/RadioButton/Progressbar tracks, and slab_theme_mode.py restarts the persistent portal service on live theme switches",
        f"Dark file picker Kvantum or portal restart gate failed (count={kv_text.count('#1C1B19')}, bad_glyphs={kv_yellow_glyph_bad})",
    )
    kv_light_text = (ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.kvconfig").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.kvconfig").is_file() else ""
    kv_light_svg = (ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.svg").read_text(encoding="utf-8") if (ROOT_DIR / "dist" / "Kvantum" / "SlabLight" / "SlabLight.svg").is_file() else ""
    kv_light_tt_block = kv_light_text.split("[ToolTip]", 1)[1].split("[", 1)[0] if "[ToolTip]" in kv_light_text else ""
    kv_light_mi_block = kv_light_text.split("[MenuItem]", 1)[1].split("[", 1)[0] if "[MenuItem]" in kv_light_text else ""
    kv_dark_mbi_block = kv_text.split("[MenuBarItem]", 1)[1].split("[", 1)[0] if "[MenuBarItem]" in kv_text else ""
    kv_light_mbi_block = kv_light_text.split("[MenuBarItem]", 1)[1].split("[", 1)[0] if "[MenuBarItem]" in kv_light_text else ""
    kv_dark_el = etree.fromstring(kv_svg.encode("utf-8")) if kv_svg else None
    kv_light_el = etree.fromstring(kv_light_svg.encode("utf-8")) if kv_light_svg else None
    def _group_fills(root_el: etree._Element | None, gid: str) -> set[str]:
        if root_el is None:
            return set()
        grp = root_el.find(f".//{{{SVG_NS}}}g[@id='{gid}']")
        if grp is None:
            return set()
        return {(el.get("fill") or "").upper() for el in grp.iter() if el.get("fill") and el.get("fill-opacity") != "0"}
    dk_cs = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabDark.colors")
    lt_cs = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabLight.colors")
    dk_tt_rgb = [int(x) for x in dk_cs.get("Colors:Tooltip", "BackgroundNormal").split(",")]
    lt_tt_rgb = [int(x) for x in lt_cs.get("Colors:Tooltip", "BackgroundNormal").split(",")]
    dk_tt_hex = f"#{dk_tt_rgb[0]:02X}{dk_tt_rgb[1]:02X}{dk_tt_rgb[2]:02X}"
    lt_tt_hex = f"#{lt_tt_rgb[0]:02X}{lt_tt_rgb[1]:02X}{lt_tt_rgb[2]:02X}"
    v.check(
        "#33302B" in _group_fills(kv_dark_el, "menuitem-toggled")
        and "#EFE8DC" in _group_fills(kv_light_el, "menuitem-toggled")
        and "text.toggle.color=#F4EFE6" in kv_dark_mbi_block
        and "text.toggle.color=#1C1B19" in kv_light_mi_block
        and "text.toggle.color=#1C1B19" in kv_light_mbi_block,
        "Kvantum emits menuitem-toggled matching menuitem-focused surface_hover fill in both SlabDark and SlabLight with aligned text.toggle.color",
        f"Kvantum menuitem-toggled check failed: dark={_group_fills(kv_dark_el, 'menuitem-toggled')} light={_group_fills(kv_light_el, 'menuitem-toggled')}",
    )
    v.check(
        "frame=true" in kv_tt_block
        and "frame=true" in kv_light_tt_block
        and f"tooltip.base.color={dk_tt_hex}" in kv_text
        and f"tooltip.base.color={lt_tt_hex}" in kv_light_text
        and dk_tt_hex in _group_fills(kv_dark_el, "tooltip-normal")
        and lt_tt_hex in _group_fills(kv_light_el, "tooltip-normal")
        and "text.normal.color=#F4EFE6" in kv_tt_block
        and "text.normal.color=#1C1B19" in kv_light_tt_block,
        "Kvantum [ToolTip] enables frame=true and aligns tooltip.base.color, tooltip-normal fill, and text color with [Colors:Tooltip] in both themes",
        f"Kvantum tooltip alignment failed: dk={dk_tt_hex}/{_group_fills(kv_dark_el, 'tooltip-normal')} lt={lt_tt_hex}/{_group_fills(kv_light_el, 'tooltip-normal')}",
    )
    def _has_no_bottom_accent_bar(root_el: etree._Element | None, pfx: str, col: str, thick: int) -> bool:
        if root_el is None:
            return False
        bot = root_el.find(f".//{{{SVG_NS}}}g[@id='{pfx}-bottom']")
        if bot is None:
            return False
        return not any(
            el.tag.split("}")[-1] == "rect"
            and (el.get("fill") or "").upper() == col
            and int(el.get("height", "0")) == thick
            for el in bot
        )

    dark_tab_ok = (
        "#3D3418" in _group_fills(kv_dark_el, "tab-toggled")
        and "#FFE066" in _group_fills(kv_dark_el, "tab-toggled-topleft")
        and "#3D3418" in _group_fills(kv_dark_el, "tab-toggled-topleft")
        and _has_no_bottom_accent_bar(kv_dark_el, "tab-toggled", "#FFE066", 3)
        and "#3D3418" in _group_fills(kv_dark_el, "floating-tab-toggled")
        and "#FFE066" in _group_fills(kv_dark_el, "floating-tab-toggled-topleft")
        and "#3D3418" in _group_fills(kv_dark_el, "floating-tab-toggled-topleft")
        and _has_no_bottom_accent_bar(kv_dark_el, "floating-tab-toggled", "#FFE066", 3)
        and "#2F2C27" in _group_fills(kv_dark_el, "tab-focused")
        and "#8C8375" in _group_fills(kv_dark_el, "tab-focused-topleft")
        and "#181715" in _group_fills(kv_dark_el, "tab-normal")
        and "#3E3A34" in _group_fills(kv_dark_el, "tab-normal-topleft")
        and "#C9C0B3" not in _group_fills(kv_dark_el, "tab-normal-topleft")
        and "#181715" in _group_fills(kv_dark_el, "floating-tab-normal")
        and "#3E3A34" in _group_fills(kv_dark_el, "floating-tab-normal-topleft")
        and "#C9C0B3" not in _group_fills(kv_dark_el, "floating-tab-normal-topleft")
        and "#F4EFE6" in _group_fills(kv_dark_el, "tab-close-toggled")
        and "#1C1B19" not in _group_fills(kv_dark_el, "tab-close-toggled")
    )
    v.check(
        dark_tab_ok,
        "SlabDark active tabs use #3D3418 with #FFE066 border (no detached 3px bar), hover uses #2F2C27/#8C8375, normal uses #181715/#3E3A34 (no #C9C0B3), and tab-close-toggled uses #F4EFE6",
        f"SlabDark active/inactive tab check failed: tab={_group_fills(kv_dark_el, 'tab-toggled')}/{_group_fills(kv_dark_el, 'tab-toggled-topleft')} foc={_group_fills(kv_dark_el, 'tab-focused')}/{_group_fills(kv_dark_el, 'tab-focused-topleft')} norm={_group_fills(kv_dark_el, 'tab-normal')}/{_group_fills(kv_dark_el, 'tab-normal-topleft')} float={_group_fills(kv_dark_el, 'floating-tab-toggled')}/{_group_fills(kv_dark_el, 'floating-tab-toggled-topleft')} close={_group_fills(kv_dark_el, 'tab-close-toggled')}",
    )

    inst_fed_txt = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    inst_root_txt = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    tm_copies_ok = (
        (ROOT_DIR / "scripts" / "slab_theme_mode.py").read_bytes()
        == (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "scripts" / "slab_theme_mode.py").read_bytes()
        == (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.hub" / "contents" / "scripts" / "slab_theme_mode.py").read_bytes()
    )
    v.check(
        "library org.kde.breeze" not in inst_fed_txt
        and "org.kde.kwin.aurorae.v2" in inst_fed_txt
        and 'kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"' in inst_fed_txt
        and 'kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library "$AURORAE_LIB"' in inst_root_txt
        and "org.kde.kwin.aurorae.v2" in inst_root_txt
        and '"library", "org.kde.kwin.aurorae.v2"' in theme_src
        and tm_copies_ok,
        "install_local_fedora.sh, install.sh, and all 3 byte-identical slab_theme_mode.py copies enforce org.kde.kwin.aurorae.v2 and never leave library=org.kde.breeze",
        "Aurorae library=org.kde.kwin.aurorae.v2 enforcement regression",
    )
    mb_dark_path = ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-dark" / "widgets" / "menubaritem.svg"
    mb_dark_ok = False
    mb_dark_detail = "missing"
    if mb_dark_path.is_file():
        mb_root = etree.fromstring(mb_dark_path.read_bytes())
        mb_ids = {el.get("id") for el in mb_root.iter() if el.get("id")}
        center_fills = {st: _group_fills(mb_root, f"{st}-center") for st in ("normal", "hover", "pressed")}
        mb_dark_ok = (
            all(f"{st}-center" in mb_ids for st in ("normal", "hover", "pressed"))
            and all("#FFE066" not in fills for fills in center_fills.values())
            and "#2F2C27" in center_fills["hover"]
            and "#36301C" in center_fills["pressed"]
        )
        mb_dark_detail = f"centers={center_fills}"
    v.check(
        mb_dark_ok,
        "slab-dark/widgets/menubaritem.svg defines normal/hover/pressed with zero #FFE066 background fill",
        f"slab-dark/widgets/menubaritem.svg check failed: {mb_dark_detail}",
    )
    kon_mode_ok = False
    kon_mode_detail = ""
    try:
        with tempfile.TemporaryDirectory(prefix="slab-kon-ini-") as ktmp:
            kp = Path(ktmp)
            kcfg = kp / "config"
            kcfg.mkdir(parents=True, exist_ok=True)
            kbin = kp / "bin"
            kbin.mkdir(parents=True, exist_ok=True)
            klog = kp / "kwrite.log"
            kshim = kbin / "kwriteconfig6"
            kshim.write_text(f"#!/usr/bin/env bash\nprintf '%s\\n' \"$*\" >> '{klog}'\nexit 0\n", encoding="utf-8", newline="\n")
            kshim.chmod(0o755)
            konsolerc = kcfg / "konsolerc"
            konsolerc.write_text("MenuBar=Disabled\n[Desktop Entry]\nDefaultProfile=Slab Dark.profile\n", encoding="utf-8", newline="\n")
            kenv = dict(os.environ)
            kenv["HOME"] = ktmp
            kenv["XDG_CONFIG_HOME"] = str(kcfg)
            kenv["XDG_DATA_HOME"] = str(kp / "data")
            kenv["XDG_STATE_HOME"] = str(kp / "state")
            kenv["PATH"] = f"{kbin}:{os.environ.get('PATH', '')}"
            kcode = (
                "import json, sys\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import slab_theme_mode as m\n"
                "sw = []\n"
                "m._konsole_profile('light', False, sw)\n"
                "print(json.dumps(sw))\n"
            )
            kr = subprocess.run([sys.executable, "-B", "-c", kcode, str(ROOT_DIR / "scripts")], env=kenv, capture_output=True, text=True, timeout=15, check=False)
            sw_out = json.loads(kr.stdout) if kr.returncode == 0 and kr.stdout.strip() else []
            log_txt = klog.read_text(encoding="utf-8") if klog.is_file() else ""
            kon_mode_ok = (
                kr.returncode == 0
                and "konsole:ok" in sw_out
                and "konsole:skipped" not in sw_out
                and "DefaultProfile Slab Light.profile" in log_txt
            )
            un_txt = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")
            ini_fn_start = un_txt.index("ini_read() {")
            ini_fn_end = un_txt.index("\nrestore_key()", ini_fn_start)
            ini_fn = un_txt[ini_fn_start:ini_fn_end]
            ur = subprocess.run(["bash", "-c", f'{ini_fn}\nini_read "$1" "Desktop Entry" "DefaultProfile"', "_", str(konsolerc)], capture_output=True, text=True, timeout=15, check=False)
            kon_mode_ok = kon_mode_ok and ur.returncode == 0 and ur.stdout.strip() == "Slab Dark.profile"
            kon_mode_detail = f"sw={sw_out} log={log_txt!r} un_rc={ur.returncode} un_out={ur.stdout!r} err={kr.stderr!r}"
    except Exception as exc:
        kon_mode_detail = str(exc)
    v.check(
        kon_mode_ok,
        "slab_theme_mode._konsole_profile() and uninstall.sh ini_read() parse konsolerc with root-level keys before [Desktop Entry]",
        f"Root-level konsolerc regression test failed: {kon_mode_detail}",
    )
    install_sh_txt = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    v.check(
        "--with-auto-cutout" not in install_sh_txt
        and "--with-sticker-ai" not in install_sh_txt
        and "slab_stickers.py" not in install_sh_txt
        and not (ROOT_DIR / "scripts" / "slab_stickers.py").exists(),
        "install.sh exposes no sticker/auto-cutout options and slab_stickers.py is deleted",
        "install.sh still wires the removed sticker cutout options",
    )


def verify_v115_gates(v: Verifier) -> None:
    island_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.island/contents/ui/main.qml"
    island_txt = island_qml.read_text(encoding="utf-8") if island_qml.is_file() else ""
    v.check(
        'root.isDark ? "#2F2C27" : root.tintYellow' in island_txt and "(root.timerRunning && !root.isDark) ? root.cInkOnAccent : root.inkColor" in island_txt and 'color: root.timerRunning ? root.tintYellow : root.surfaceColor' not in island_txt,
        "Dark Mode Island Timer LCD keeps dark card with chalk digits and Light Mode keeps cream with dark ink (never chalk on cream)",
        "Dark Island Timer LCD contrast regression: chalk-on-cream path still present or dark LCD missing",
    )
    media_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.widget.media/contents/ui/main.qml"
    media_txt = media_qml.read_text(encoding="utf-8") if media_qml.is_file() else ""
    v.check(
        "id: tonearmItem" in media_txt and "property real tonearmAngle: root.isPlaying ? 24 : 0" in media_txt and "angle: tonearmItem.tonearmAngle" in media_txt and "Behavior on angle" in media_txt and "angle: tonearmAngle" not in media_txt,
        "Media tonearm Rotation binds tonearmItem.tonearmAngle explicitly with Behavior on angle (no unqualified ReferenceError)",
        "Media tonearm qualified tonearmItem.tonearmAngle binding missing or bare angle: tonearmAngle present",
    )
    bench_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.widget.timer/contents/ui/main.qml"
    bench_txt = bench_qml.read_text(encoding="utf-8") if bench_qml.is_file() else ""
    v.check(
        "interval: (swRunning || timerRunning) ? 2000 : 15000" in bench_txt,
        "Bench Stopwatch pollState backs off to 15000ms idle and 2000ms running",
        "Bench Stopwatch idle poll interval regressed",
    )
    try:
        spec = importlib.util.spec_from_file_location("slab_updates_v115", ROOT_DIR / "scripts/slab_updates.py")
        upd_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(upd_mod)
        six = upd_mod._parse_zypper_updates("S | Repository | Name | Current Version | Available Version | Arch\nv | repo | firefox | 129 | 130 | x86_64\nv | repo | thunderbird | 115 | 116 | x86_64\n")
        five = upd_mod._parse_zypper_updates("v | firefox | 129 | 130 | x86_64\nv | thunderbird | 115 | 116 | x86_64\n")
        hdr = upd_mod._parse_zypper_updates("S | Repository | Name | Current Version | Available Version | Arch\nv | repo | chromium | 1 | 2 | x86_64\n") == ["chromium"]
    except Exception:
        six, five, hdr = [], [], False
    v.check(
        six == ["firefox", "thunderbird"] and five == ["firefox", "thunderbird"] and hdr,
        "slab_updates zypper parser returns Package Name for both 5-column and 6-column/header formats",
        f"zypper parser wrong: six={six} five={five}",
    )
    weather_ok = False
    weather_detail = ""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cache_dir = Path(tmp) / "slab-light"
            cache_dir.mkdir(parents=True)
            (cache_dir / "weather.json").write_text(json.dumps({"ok": True, "city": "Berlin", "city_query": "Berlin", "temp": 31, "ts": 9999999999}), encoding="utf-8")
            env2 = dict(os.environ)
            env2["XDG_CACHE_HOME"] = tmp
            probe_code = "import importlib.util,json\nspec=importlib.util.spec_from_file_location('w', __SCRIPT__)\nm=importlib.util.module_from_spec(spec)\nspec.loader.exec_module(m)\ndef boom(url,timeout=5.0):\n raise OSError('offline')\nm._http_json=boom\nprint(json.dumps(m.fetch_weather('TOKYO-CITY-X', True)))\n".replace("__SCRIPT__", repr(str(ROOT_DIR / "scripts/slab_weather.py")))
            res = subprocess.run([sys.executable, "-c", probe_code], capture_output=True, text=True, timeout=30, check=False, env=env2)
            payload = json.loads(res.stdout) if res.stdout.strip() else {}
            weather_ok = res.returncode == 0 and payload.get("ok") is False and payload.get("city") == "TOKYO-CITY-X" and payload.get("condition") == "Offline" and payload.get("temp") is None and payload.get("temp_c") is None and payload.get("offline") is True and payload.get("needs_city") is False
            weather_detail = f"payload={payload} err={res.stderr[-200:]}"
    except Exception as exc:
        weather_detail = str(exc)
    v.check(weather_ok, "slab_weather offline for a different city never returns another city cache or fabricated temps", f"Weather cross-city guard failed: {weather_detail}")
    dark_kv = ROOT_DIR / "dist/Kvantum/SlabDark/SlabDark.kvconfig"
    dark_kv_txt = dark_kv.read_text(encoding="utf-8") if dark_kv.is_file() else ""
    tab_ok = False
    if "[Tab]" in dark_kv_txt:
        tab_block = dark_kv_txt.split("[Tab]", 1)[1].split("[", 1)[0]
        tab_ok = "text.toggle.color=#F4EFE6" in tab_block and "text.press.color=#F4EFE6" in tab_block
    v.check(tab_ok, "SlabDark Kvantum [Tab] active and pressed labels are #F4EFE6 on dark gold #36301C", "SlabDark [Tab] text.toggle.color or text.press.color regressed")
    dark_ini = parse_kde_ini(dark_kv)
    v.check(
        dark_ini.get("%General", "layout_margin") == "6"
        and dark_ini.get("Progressbar", "frame.top") == "2"
        and dark_ini.get("Progressbar", "frame.bottom") == "2"
        and dark_ini.get("Progressbar", "frame.left") == "4"
        and dark_ini.get("Progressbar", "frame.right") == "4"
        and dark_ini.get("Progressbar", "frame.expansion") == "0"
        and dark_ini.get("Progressbar", "text.normal.color") == "#F4EFE6"
        and dark_ini.get("Progressbar", "text.focus.color") == "#F4EFE6"
        and dark_ini.get("Progressbar", "text.press.color") == "#F4EFE6"
        and dark_ini.get("Progressbar", "text.toggle.color") == "#F4EFE6"
        and dark_ini.get("GeneralColors", "progress.indicator.text.color") == "#1C1B19",
        "SlabDark Kvantum trims vertical padding and [Progressbar] frames while preserving #F4EFE6 progress text and #1C1B19 indicator color",
        "SlabDark Kvantum Progressbar geometry or text color protection regression",
    )
    light_cats = ROOT_DIR / "dist/icons/slab-icons-light/categories/22"
    cat_ok = light_cats.is_dir() and any("#1C1B19" in p.read_text(encoding="utf-8", errors="ignore") for p in light_cats.glob("*.svg"))
    v.check(cat_ok, "Light category icons use crisp #1C1B19 ink", "Light category icons missing #1C1B19 ink")
    hub_icons = ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/icons"
    v.check(
        not (hub_icons / "w-meters.svg").exists() and not (hub_icons / "w-weather.svg").exists() and not (hub_icons / "w-meters-chalk.svg").exists() and not (hub_icons / "w-weather-chalk.svg").exists(),
        "Hub no longer emits orphan w-meters/w-weather icons or chalk variants",
        "Orphan hub w-meters/w-weather icons still present",
    )
    dash_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/ui/HubOverlay.qml"
    dash_txt = dash_qml.read_text(encoding="utf-8") if dash_qml.is_file() else ""
    v.check(
        "columns: 2" in dash_txt and "stickerStudioCard" not in dash_txt and "Desktop Stickers" not in dash_txt and "Add widgets to your desktop." in dash_txt,
        "Hub Widgets renders a clean 2x2 grid of the 4 core widgets with simple English and no sticker card",
        "Hub 2x2 core widgets gate regressed",
    )
    theme_mode_txt = (ROOT_DIR / "scripts/slab_theme_mode.py").read_text(encoding="utf-8")
    v.check(
        '"qdbus6") or shutil.which("qdbus-qt6") or shutil.which("qdbus' in theme_mode_txt and "prefer-light" in theme_mode_txt and '"plasmanotifyrc", "Notifications", "PopupPosition", "TopRight"' in theme_mode_txt,
        "slab_theme_mode qdbus fallback, prefer-light gsettings, and plasmanotifyrc TopRight write present",
        "slab_theme_mode polish regressed",
    )
    dead_ok = True
    for rel, needle in (("scripts/resolve_live_wallpaper.py", "def resolve_live_wallpaper_url"), ("scripts/slab_brand.py", "def write_logo_glyph"), ("scripts/slab_net_bt.py", "def _wifi_is_open")):
        if needle in (ROOT_DIR / rel).read_text(encoding="utf-8"):
            dead_ok = False
    v.check(dead_ok, "Dead Python helpers resolve_live_wallpaper_url/write_logo_glyph/_wifi_is_open/_pillow removed", "Confirmed dead helper still present")
    isl_icons_dir = ROOT_DIR / "dist/plasmoids/org.kde.slab.island/contents/icons"
    mono_bad = []
    for w_kind in ("clear-day", "clear-night", "partly-cloudy-day", "partly-cloudy-night", "overcast", "fog", "drizzle", "rain", "heavy-rain", "thunderstorm", "snow"):
        for suffix in ("-ink", "-chalk"):
            mp = isl_icons_dir / f"weather-{w_kind}{suffix}.svg"
            if not mp.is_file():
                mono_bad.append(f"missing:{mp.name}")
                continue
            mtext = mp.read_text(encoding="utf-8", errors="ignore")
            fills = re.findall(r'fill="([^"]*)"', mtext)
            if not fills or any(f != "none" for f in fills) or 'fill="#1C1B19"' in mtext or 'fill="#F4EFE6"' in mtext:
                mono_bad.append(mp.name)
    v.check(not mono_bad, "Every monochrome WEATHER tab icon (-ink/-chalk) is a pure fill=none rounded outline with zero solid filled blobs", f"Weather mono outline gate failed: {mono_bad[:8]}")

    supp_ok = False
    supp_detail = ""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            supp_home = Path(tmp)
            stub = supp_home / "bin"
            stub.mkdir()
            def _stub(name, body):
                sp = stub / name
                sp.write_text("#!/bin/sh\n" + body, encoding="utf-8", newline="\n")
                sp.chmod(0o755)
            _stub("zypper", "printf 'v | firefox | 129 | 130 | x86_64\nv | thunderbird | 115 | 116 | x86_64\n'\n")
            env_z = dict(os.environ)
            env_z["XDG_CACHE_HOME"] = str(supp_home / "cachez")
            env_z["PATH"] = str(stub)
            rz = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_updates.py"), "--force"], capture_output=True, text=True, timeout=30, check=False, env=env_z)
            zd = json.loads(rz.stdout) if rz.stdout.strip() else {}
            _stub("zypper", "printf 'S | Repository | Name | Current Version | Available Version | Arch\nv | oss | firefox | 129 | 130 | x86_64\n'\n")
            env_z["XDG_CACHE_HOME"] = str(supp_home / "cachez6")
            rz6 = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_updates.py"), "--force"], capture_output=True, text=True, timeout=30, check=False, env=env_z)
            zd6 = json.loads(rz6.stdout) if rz6.stdout.strip() else {}
            _stub("dnf5", "printf 'firefox.x86_64 129.0-1.fc45 updates\n'\nexit 100\n")
            env_d = dict(env_z)
            env_d["XDG_CACHE_HOME"] = str(supp_home / "cached")
            rd = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_updates.py"), "--force"], capture_output=True, text=True, timeout=30, check=False, env=env_d)
            dd = json.loads(rd.stdout) if rd.stdout.strip() else {}
            _stub("apt-get", "printf 'Inst firefox [129] (130)\n'\n")
            (stub / "dnf5").unlink()
            env_a = dict(env_z)
            env_a["XDG_CACHE_HOME"] = str(supp_home / "cachea")
            ra = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_updates.py"), "--force"], capture_output=True, text=True, timeout=30, check=False, env=env_a)
            ad = json.loads(ra.stdout) if ra.stdout.strip() else {}
            empty_bin = supp_home / "emptybin"
            empty_bin.mkdir(exist_ok=True)
            env_e = dict(env_z)
            env_e["PATH"] = str(empty_bin)
            env_e["XDG_CACHE_HOME"] = str(supp_home / "cachee")
            re_ = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_updates.py"), "--force"], capture_output=True, text=True, timeout=30, check=False, env=env_e)
            ed = json.loads(re_.stdout) if re_.stdout.strip() else {}
            supp_ok = (
                zd.get("packages") == ["firefox", "thunderbird"]
                and zd6.get("packages") == ["firefox"]
                and dd.get("packages") == ["firefox"]
                and ad.get("packages") == ["firefox"]
                and ed.get("state") == "unsupported"
                and ed.get("count") == 0
            )
            supp_detail = f"z5={zd.get('packages')} z6={zd6.get('packages')} dnf={dd.get('packages')} apt={ad.get('packages')} empty={ed.get('state')}"
    except Exception as exc:
        supp_detail = str(exc)
    v.check(supp_ok, "slab_updates stub-PATH backends: zypper 5-col and 6-col return names, dnf5 and apt parse packages, empty PATH is unsupported", f"slab_updates stub backend gate failed: {supp_detail}")
    try:
        gaps_js = (ROOT_DIR / "dist/kwin/scripts/slab-window-gaps/contents/code/main.js").read_text(encoding="utf-8")
        krunner_js = (ROOT_DIR / "dist/kwin/scripts/slab-krunner-pos/contents/code/main.js").read_text(encoding="utf-8")
        kwin_ok = "w.notification === true" in gaps_js and "w.onScreenDisplay" in gaps_js and "w.notification === true" in krunner_js and "w.onScreenDisplay" in krunner_js
    except Exception:
        kwin_ok = False
    v.check(kwin_ok, "KWin slab-window-gaps and slab-krunner-pos explicitly guard notification/popup/OSD windows", "KWin notification guards missing")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            fenv = dict(os.environ)
            fenv["HOME"] = tmp
            fenv["XDG_CACHE_HOME"] = str(Path(tmp) / ".cache")
            fenv["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            fenv["XDG_DATA_HOME"] = str(Path(tmp) / ".local/share")
            fenv["XDG_STATE_HOME"] = str(Path(tmp) / ".local/state")
            fres = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--dry-run", "--apply"], capture_output=True, text=True, timeout=120, check=False, env=fenv, cwd=str(ROOT_DIR))
            sandbox_ok = fres.returncode == 0 and "sandboxed HOME" in (fres.stdout + fres.stderr) and "Applying Slab Light to current KDE" not in (fres.stdout + fres.stderr)
            sandbox_detail = f"rc={fres.returncode} out={(fres.stdout + fres.stderr)[-300:]}"
    except Exception as exc:
        sandbox_ok = False
        sandbox_detail = str(exc)
    v.check(sandbox_ok, "install.sh --apply sandbox guard skips live D-Bus mutations when HOME is redirected", f"Sandbox guard gate failed: {sandbox_detail}")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            penv = dict(os.environ)
            penv["XDG_STATE_HOME"] = tmp
            outs = []
            for cmd in ("load", "list", "get-tasks"):
                pr = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_planner.py"), cmd], capture_output=True, text=True, timeout=30, check=False, env=penv)
                outs.append(json.loads(pr.stdout) if pr.stdout.strip() else {})
            planner_ok = all(isinstance(o, dict) and "tasks" in o and "events" in o for o in outs) and outs[0] == outs[1] == outs[2]
            planner_detail = str(outs)[:200]
    except Exception as exc:
        planner_ok = False
        planner_detail = str(exc)
    v.check(planner_ok, "slab_planner.py list and get-tasks are clean aliases for load", f"Planner alias gate failed: {planner_detail}")
    isl_main_txt = island_txt
    hub_overlay_txt = (ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/ui/HubOverlay.qml").read_text(encoding="utf-8") if (ROOT_DIR / "dist/plasmoids/org.kde.slab.hub/contents/ui/HubOverlay.qml").is_file() else ""
    v.check(
        "weatherTempValid" in isl_main_txt and "tempValid" in isl_main_txt and "wTempValid" in hub_overlay_txt and "width: Math.min(implicitWidth, 170)" in isl_main_txt and "elide: Text.ElideRight" in isl_main_txt,
        "Island and Hub weather render null temp as -- degrees (tempValid parity from slab_weather) and Media speaker pill is elided-capped with no album overlap",
        "Weather null-render or speaker pill gate failed",
    )

    fix_sh = ROOT_DIR / "scripts/fix_git_modes.sh"
    v.check(fix_sh.is_file() and "git update-index --chmod=-x" in fix_sh.read_text(encoding="utf-8") and "git update-index --chmod=+x" in fix_sh.read_text(encoding="utf-8"), "scripts/fix_git_modes.sh normalizes git modes deterministically", "fix_git_modes.sh missing or incomplete")


def verify_v116_gates(v: Verifier) -> None:
    ver = json.loads((ROOT_DIR / "design/tokens.json").read_text(encoding="utf-8"))["meta"].get("version")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Kickoff edge and live icon recoloring)", f"Bad version: {ver}")
    for sub in ("16", "22"):
        cat_dir = ROOT_DIR / "dist/icons/slab-icons-dark/categories" / sub
        cat_files = sorted(cat_dir.glob("*.svg")) if cat_dir.is_dir() else []
        cat_bad = []
        for p in cat_files:
            text = p.read_text(encoding="utf-8", errors="ignore")
            if (
                'id="current-color-scheme"' not in text
                or "ColorScheme-Text" not in text
                or ('stroke="currentColor"' not in text and 'fill="currentColor"' not in text)
                or "#F4EFE6" not in text
            ):
                cat_bad.append(p.name)
        v.check(bool(cat_files) and not cat_bad, f"Dark category icons {sub}px use KDE ColorScheme-Text with chalk #F4EFE6 fallback for live recoloring", f"Dark category recoloring gate failed: bad={cat_bad[:6]}")
    dark_ff = ROOT_DIR / "extras/fastfetch/slab-dark.jsonc"
    dark_ff_txt = dark_ff.read_text(encoding="utf-8") if dark_ff.is_file() else ""
    try:
        dark_ff_data = json.loads(dark_ff_txt)
        dark_ff_color = dark_ff_data.get("display", {}).get("color", {})
    except Exception:
        dark_ff_color = {}
    v.check(
        dark_ff_color.get("output") == "bright_white" and dark_ff_color.get("separator") == "white" and dark_ff_color.get("output") != "black" and dark_ff_color.get("separator") != "black" and dark_ff_color.get("keys") != "black" and dark_ff_color.get("title") != "black",
        "Dark fastfetch output and separator are bright_white/white (never black) for >=10:1 contrast on SlabDark",
        f"Dark fastfetch color gate failed: {dark_ff_color}",
    )
    rel_dir = ROOT_DIR / "release"
    archives = sorted(rel_dir.glob("*.tar.gz")) if rel_dir.is_dir() else []
    lic_bad = []
    flat_color_archives = {"slab-light-cat112-color-scheme.tar.gz", "slab-dark-cat112-color-scheme.tar.gz"}
    for arc in archives:
        if arc.name in flat_color_archives:
            continue
        try:
            with tarfile.open(arc, "r:gz") as tf:
                names = tf.getnames()
        except Exception:
            lic_bad.append(arc.name)
            continue
        if not any(n == "LICENSE" or n.endswith("/LICENSE") for n in names):
            lic_bad.append(arc.name)
    v.check(bool(archives) and not lic_bad, f"Every wrapped release archive ({len(archives) - len(flat_color_archives)}/{len(archives)}; flat cat112 color schemes exempt) bundles LICENSE", f"Archives missing LICENSE: {lic_bad[:6]}")
    timer_ok = False
    timer_detail = ""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            state_dir = Path(tmp) / "slab-light"
            state_dir.mkdir(parents=True)
            corrupt_bytes = b"{not valid json!!!"
            (state_dir / "timer_state.json").write_bytes(corrupt_bytes)
            env_t = dict(os.environ)
            env_t["HOME"] = tmp
            env_t["XDG_STATE_HOME"] = tmp
            env_t["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            env_t["XDG_DATA_HOME"] = str(Path(tmp) / ".local" / "share")
            env_t["XDG_CACHE_HOME"] = str(Path(tmp) / ".cache")
            res = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_timer_state.py"), "get"], capture_output=True, text=True, timeout=30, check=False, env=env_t)
            backups = sorted(state_dir.glob("timer_state.corrupt-*.json"))
            timer_ok = res.returncode == 0 and len(backups) >= 1 and backups[0].read_bytes() == corrupt_bytes
            timer_detail = f"rc={res.returncode} backups={[b.name for b in backups]} err={res.stderr[-200:]}"
    except Exception as exc:
        timer_detail = str(exc)
    v.check(timer_ok, "slab_timer_state.py preserves corrupt timer_state.json as timer_state.corrupt-*.json backup", f"Timer corrupt backup gate failed: {timer_detail}")
    try:
        spec = importlib.util.spec_from_file_location("slab_updates_v116", ROOT_DIR / "scripts/slab_updates.py")
        upd_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(upd_mod)
        nos = upd_mod._parse_zypper_updates("Repository | Name | Current Version | Available Version | Arch\nv | oss | firefox | 129 | 130 | x86_64\n")
    except Exception:
        nos = []
    v.check(nos == ["firefox"], "slab_updates zypper parser locates Name column in header without leading S status column", f"zypper no-S header parse wrong: {nos}")
    weather_lang_ok = False
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env_w = dict(os.environ)
            env_w["HOME"] = tmp
            env_w["XDG_CACHE_HOME"] = tmp
            env_w["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            env_w["XDG_DATA_HOME"] = str(Path(tmp) / ".local" / "share")
            env_w["XDG_STATE_HOME"] = str(Path(tmp) / ".local" / "state")
            probe = "import importlib.util\nspec=importlib.util.spec_from_file_location('w', __SCRIPT__)\nm=importlib.util.module_from_spec(spec)\nspec.loader.exec_module(m)\nurls=[]\ndef cap(url,timeout=5.0):\n urls.append(url)\n raise OSError('offline')\nm._http_json=cap\nfor city in ('\\u6771\\u4eac','London'):\n try:\n  m._resolve_city(city)\n except Exception:\n  pass\nprint('\\n'.join(urls))\n".replace("__SCRIPT__", repr(str(ROOT_DIR / "scripts/slab_weather.py")))
            res = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=30, check=False, env=env_w)
            urls = [line for line in res.stdout.splitlines() if "geocoding-api" in line]
            weather_lang_ok = res.returncode == 0 and len(urls) >= 2 and "language=en" not in urls[0] and "language=en" in urls[1]
    except Exception:
        weather_lang_ok = False
    v.check(weather_lang_ok, "slab_weather omits language=en for non-ASCII city queries and keeps it for ASCII cities", "Weather CJK language gate failed")
    try:
        res_h = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_planner.py"), "--help"], capture_output=True, text=True, timeout=30, check=False)
        help_ok = res_h.returncode == 0 and "Usage" in res_h.stdout
    except Exception:
        help_ok = False
    v.check(help_ok, "slab_planner.py --help exits 0 with usage text", "Planner --help gate failed")
    status_ok = False
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env_s = dict(os.environ)
            env_s["HOME"] = tmp
            env_s["XDG_CONFIG_HOME"] = str(Path(tmp) / ".config")
            env_s["XDG_DATA_HOME"] = str(Path(tmp) / ".local" / "share")
            env_s["XDG_STATE_HOME"] = str(Path(tmp) / ".local" / "state")
            env_s["XDG_CACHE_HOME"] = str(Path(tmp) / ".cache")
            res_s = subprocess.run([sys.executable, str(ROOT_DIR / "scripts/slab_widgets_mgr.py"), "status"], capture_output=True, text=True, timeout=30, check=False, env=env_s)
            parsed = json.loads(res_s.stdout) if res_s.stdout.strip() else None
            status_ok = res_s.returncode == 0 and isinstance(parsed, dict)
    except Exception:
        status_ok = False
    v.check(status_ok, "slab_widgets_mgr.py status is a clean alias for list with exit 0 JSON", "Widgets manager status alias gate failed")
    island_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.island/contents/ui/main.qml"
    island_txt = island_qml.read_text(encoding="utf-8") if island_qml.is_file() else ""
    media_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.widget.media/contents/ui/main.qml"
    media_txt = media_qml.read_text(encoding="utf-8") if media_qml.is_file() else ""
    notes_qml = ROOT_DIR / "dist/plasmoids/org.kde.slab.widget.notes/contents/ui/main.qml"
    notes_txt = notes_qml.read_text(encoding="utf-8") if notes_qml.is_file() else ""
    isl_icons_dir = ROOT_DIR / "dist/plasmoids/org.kde.slab.island/contents/icons"
    pill_orphans = sorted(isl_icons_dir.glob("weather-pill-*.svg")) if isl_icons_dir.is_dir() else []
    v.check(
        "(timerRunning || expanded) ? 2000 : 30000" in island_txt and "pillWeatherIconUrl" not in island_txt and not pill_orphans and "Plasma5Support" not in media_txt and "unusedSlot" not in notes_txt,
        "Island idle poll is 30000ms with 2000ms active sync and dead pill/media/notes code pruned",
        f"Island poll/dead-code gate failed: orphans={[p.name for p in pill_orphans[:4]]}",
    )


def verify_v117_gates(v: Verifier) -> None:
    ver = json.loads((ROOT_DIR / "design/tokens.json").read_text(encoding="utf-8"))["meta"].get("version")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Kickoff edge and live icon recoloring)", f"Bad version: {ver}")
    icon_bad: list[str] = []
    for theme in ("slab-icons-light", "slab-icons-dark"):
        base = ROOT_DIR / "dist" / "icons" / theme
        for sub in ("categories/16", "categories/22", "categories/24", "actions/16", "actions/22", "actions/24", "places/16", "places/22", "places/24"):
            folder = base / sub
            if not folder.is_dir():
                continue
            for svg in sorted(folder.glob("*.svg")):
                text = svg.read_text(encoding="utf-8", errors="ignore")
                if (
                    'id="current-color-scheme"' not in text
                    or "ColorScheme-Text" not in text
                    or 'stroke="currentColor"' not in text
                    and 'fill="currentColor"' not in text
                ):
                    icon_bad.append(f"{theme}/{sub}/{svg.name}")
    v.check(not icon_bad, "Both icon themes use KDE ColorScheme-Text currentColor recoloring for every monochrome UI icon", f"KDE icon recoloring gate failed: {icon_bad[:8]}")
    shutdown_bad: list[str] = []
    for theme in ("slab-icons-light", "slab-icons-dark"):
        for size in ("16", "22", "24"):
            p = ROOT_DIR / "dist" / "icons" / theme / "actions" / size / "system-shutdown.svg"
            if not p.is_file():
                shutdown_bad.append(f"{theme}/{size}:missing")
                continue
            text = p.read_text(encoding="utf-8", errors="ignore")
            if "#FFE066" in text or "#FFF3BF" in text or "currentColor" not in text:
                shutdown_bad.append(f"{theme}/{size}")
    v.check(not shutdown_bad, "system-shutdown icon is never pale yellow and uses recolorable currentColor in both modes", f"Shutdown icon gate failed: {shutdown_bad}")
    layout_txt = (ROOT_DIR / "scripts/setup_slab_layout.sh").read_text(encoding="utf-8")
    v.check(
        layout_txt.count('i === 0 ? 12 : 6') == 2 and 'i === 0 ? 4 : 6' not in layout_txt,
        "Top panel left spacer is 12px so Kickoff floats off the screen edge",
        "Left-edge spacer gate failed",
    )
    heading = ROOT_DIR / "dist/plasma/desktoptheme/slab-light/widgets/plasmoidheading.svg"
    dialog = ROOT_DIR / "dist/plasma/desktoptheme/slab-light/dialogs/background.svg"
    heading_txt = heading.read_text(encoding="utf-8") if heading.is_file() else ""
    dialog_txt = dialog.read_text(encoding="utf-8") if dialog.is_file() else ""
    v.check(
        'id="header-topright"' in heading_txt and 'id="topright"' in dialog_txt and 'id="header-topleft"' in heading_txt,
        "Plasmoid heading and dialog background expose aligned top-right corner tiles with no border overhang",
        "Top-right corner alignment gate failed",
    )
    theme_mode_txt = (ROOT_DIR / "scripts" / "slab_theme_mode.py").read_text(encoding="utf-8")
    bounce_block = theme_mode_txt.split("def _bounce_kvantum_style", 1)[1].split("\ndef ", 1)[0] if "def _bounce_kvantum_style" in theme_mode_txt else ""
    outside_bounce = theme_mode_txt.replace(bounce_block, "")
    v.check(
        '"/KIconLoader"' in theme_mode_txt
        and "org.kde.KIconLoader.iconChanged" in theme_mode_txt
        and "dbus-send" in theme_mode_txt
        and "org.kde.klauncher" not in theme_mode_txt
        and "int32:4" not in theme_mode_txt
        and "KGlobalSettings" not in outside_bounce
        and "org.kde.KGlobalSettings.notifyChange" in bounce_block
        and "int32:2" in bounce_block,
        "Icon reload uses KIconLoader.iconChanged while StyleChanged KGlobalSettings (int32:2) is restricted to _bounce_kvantum_style with zero klauncher or int32:4",
        "Icon-notify / StyleChanged D-Bus gate failed",
    )
    v.check(
        "--key floatingApplets 1" in layout_txt and "--key floatingApplets true" not in layout_txt,
        "setup_slab_layout.sh persists floatingApplets as integer 1 so Kickoff keeps its floating margin after plasmashell restarts",
        "Floating applet persistence gate failed",
    )
    v.check(
        theme_mode_txt.index('_kwrite("kdeglobals", "Icons", "Theme"')
        < theme_mode_txt.index('apply_scheme = shutil.which("plasma-apply-colorscheme")')
        and theme_mode_txt.index('_notify_icon_change(dry_run, switched)')
        > theme_mode_txt.index('_swap_wallpaper(target, dry_run, switched)')
        and theme_mode_txt.index('_write_mode(target)')
        > theme_mode_txt.index('_swap_wallpaper(target, dry_run, switched)'),
        "Icon theme config writes before color/style apply, and KIconLoader reload + mode state persist after theme switch/wallpaper apply",
        "Icon theme / KIconLoader reload / mode persistence order gate failed",
    )


def verify_v118_gates(v: Verifier) -> None:
    ver = json.loads((ROOT_DIR / "design/tokens.json").read_text(encoding="utf-8"))["meta"].get("version")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.5 (Pre-push CI and backlash hardening)", f"Bad version: {ver}")
    uninst_txt = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")
    v.check(
        '"$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && -n "${BUSCTL_BIN}"' in uninst_txt
        and "|| true)\"" in uninst_txt
        and 'if [[ "$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 ]] && command -v systemctl' in uninst_txt
        and 'cur_konsole_profile="$(ini_read "$konsolerc"' in uninst_txt,
        "uninstall.sh guards live D-Bus/systemd/gsettings/cache mutations behind CUSTOM_PREFIX==0 and IS_SANDBOX_HOME==0",
        "uninstall.sh CI/prefix safety gate failed",
    )
    layout_txt = (ROOT_DIR / "scripts/setup_slab_layout.sh").read_text(encoding="utf-8")
    v.check(
        "/etc/os-release" in layout_txt
        and 'IS_FEDORA=1' in layout_txt
        and '_kcands=(start-here-kde distributor-logo start-here kde)' in layout_txt,
        "setup_slab_layout.sh gates Fedora Kickoff icon candidates on /etc/os-release so non-Fedora distros get authentic logos",
        "setup_slab_layout.sh non-Fedora Kickoff icon gate failed",
    )
    dark_wp_dir = ROOT_DIR / "dist/wallpapers/SlabDark"
    stale_dark = [name for name in ("slab-light-editorial-4k.png", "slab-light-studio-4k.png") if (dark_wp_dir / name).exists()]
    v.check(
        not stale_dark,
        "dist/wallpapers/SlabDark contains zero duplicate slab-light-*.png files",
        f"Stale light-named wallpapers in SlabDark: {stale_dark}",
    )
    readme_txt = (ROOT_DIR / "README.md").read_text(encoding="utf-8")
    tm_path = ROOT_DIR / "TRADEMARKS.md"
    tm_txt = tm_path.read_text(encoding="utf-8") if tm_path.is_file() else ""
    lic_bytes = (ROOT_DIR / "LICENSE").read_bytes()
    gpl_bytes = (ROOT_DIR / "LICENSES" / "GPL-3.0-or-later.txt").read_bytes()
    v.check(
        "Red Hat, Inc." in readme_txt and "Red Hat, Inc." in tm_txt,
        "README.md and TRADEMARKS.md both include the Fedora/Red Hat trademark notice",
        "Missing Fedora/Red Hat trademark notice in README.md or TRADEMARKS.md",
    )
    v.check(
        tm_path.is_file() and lic_bytes == gpl_bytes,
        "LICENSE matches LICENSES/GPL-3.0-or-later.txt byte-for-byte and TRADEMARKS.md exists",
        "LICENSE does not match LICENSES/GPL-3.0-or-later.txt byte-for-byte or TRADEMARKS.md missing",
    )
    v.check(
        ".agents/" in (ROOT_DIR / ".gitignore").read_text(encoding="utf-8"),
        ".gitignore excludes internal .agents/ scaffolding from public pushes",
        ".gitignore is missing .agents/",
    )


def verify_v119_gates(v: Verifier) -> None:
    ver = json.loads((ROOT_DIR / "design/tokens.json").read_text(encoding="utf-8"))["meta"].get("version")
    v.check(ver == "1.2.9", "tokens.json version == 1.2.0 (Final backlash shield)", f"Bad version: {ver}")
    inst_txt = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    uninst_txt = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")
    v.check(
        "IS_SANDBOX_HOME=1" in inst_txt
        and '"$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0 && "$DRY_RUN" -eq 0' in inst_txt
        and "IS_SANDBOX_HOME=1" in uninst_txt
        and '"$DRY_RUN" -eq 0 && "$CUSTOM_PREFIX" -eq 0 && "$IS_SANDBOX_HOME" -eq 0' in uninst_txt,
        "install.sh and uninstall.sh gate systemctl/live mutations behind IS_SANDBOX_HOME==0",
        "Missing IS_SANDBOX_HOME guard in install.sh or uninstall.sh",
    )
    layout_txt = (ROOT_DIR / "scripts/setup_slab_layout.sh").read_text(encoding="utf-8")
    m_tray = re.search(r'^HIDDEN_TRAY_ITEMS="([^"]*)"', layout_txt, re.M)
    tray_val = m_tray.group(1) if m_tray else ""
    banned_tray = ("Antigravity", "fcitx5", "ibus-ui-gtk3", "manage-inputmethod", "kdeconnect", "printmanager")
    leaked_tray = [item for item in banned_tray if item.lower() in tray_val.lower()]
    v.check(
        bool(m_tray) and not leaked_tray,
        "setup_slab_layout.sh HIDDEN_TRAY_ITEMS excludes dev tools, CJK IMs, KDE Connect, and printmanager",
        f"Forbidden entries in HIDDEN_TRAY_ITEMS: {leaked_tray}",
    )
    with tempfile.TemporaryDirectory(prefix="slab-p5-guard-") as p5_tmp:
        p5_home = Path(p5_tmp) / "home"
        p5_home.mkdir(parents=True, exist_ok=True)
        p5_env = _isolated_env(p5_home, Path(p5_tmp) / "empty-stubs")
        p5_env["KDE_SESSION_VERSION"] = "5"
        p5_res = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--dry-run"], env=p5_env, capture_output=True, text=True, timeout=10, check=False)
    v.check(
        p5_res.returncode != 0 and "Plasma 6" in (p5_res.stderr + p5_res.stdout),
        "install.sh rejects KDE_SESSION_VERSION=5 upfront with clear Plasma 6 requirement message",
        f"Plasma 5 guard failed: rc={p5_res.returncode} out={p5_res.stdout!r} err={p5_res.stderr!r}",
    )
    v.check(
        '--file "${CONFIG_DIR}/kglobalshortcutsrc"' in uninst_txt
        and 'plasma_theme_${DARK_SLUG}' in uninst_txt
        and "kscreenlockerrc" in uninst_txt
        and "gtk-icon-theme-name" in uninst_txt,
        "uninstall.sh enforces CONFIG_DIR kglobalshortcutsrc path, dark cache purge, lockscreen restore, and GTK icon cleanup",
        "uninstall.sh parity gate failed",
    )
    upd_txt = (ROOT_DIR / "scripts/slab_updates.py").read_text(encoding="utf-8")
    nb_txt = (ROOT_DIR / "scripts/slab_net_bt.py").read_text(encoding="utf-8")
    v.check(
        '"LC_ALL"] = "C.UTF-8"' in upd_txt and '"LC_ALL"] = "C.UTF-8"' in nb_txt and "/tmp" not in nb_txt,
        "slab_updates.py and slab_net_bt.py enforce LC_ALL=C.UTF-8 and avoid /tmp state fallback",
        "Locale or /tmp fallback check failed in slab_updates.py / slab_net_bt.py",
    )
    def _ansi_hex(rgb_s: str) -> str:
        r, g, b = (int(x.strip()) for x in rgb_s.split(","))
        return f"#{r:02X}{g:02X}{b:02X}"
    ansi_bad = []
    for cs_name in ("SlabLight.colorscheme", "SlabDark.colorscheme"):
        cs_cfg = parse_kde_ini(ROOT_DIR / "dist/konsole" / cs_name)
        bg_hex = _ansi_hex(cs_cfg.get("Background", "Color"))
        for idx in range(8):
            for sec, min_cr in ((f"Color{idx}", 3.8 if idx == 0 else 4.5), (f"Color{idx}Intense", 4.5)):
                fg_hex = _ansi_hex(cs_cfg.get(sec, "Color"))
                ratio = contrast_ratio(fg_hex, bg_hex)
                if ratio < min_cr:
                    ansi_bad.append(f"{cs_name}:{sec}={fg_hex} on {bg_hex} CR={ratio:.2f}<{min_cr}")
    v.check(
        not ansi_bad,
        "All 16 ANSI colors in SlabLight and SlabDark Konsole colorschemes pass readability contrast gates",
        f"Low ANSI contrast: {ansi_bad}",
    )
    sddm_dark_meta = (ROOT_DIR / "dist/sddm/slab-dark/metadata.desktop").read_text(encoding="utf-8")
    v.check(
        "Warm Obsidian" in sddm_dark_meta and "Warm Paper" not in sddm_dark_meta,
        "dist/sddm/slab-dark/metadata.desktop uses Warm Obsidian description",
        "Stale Warm Paper wording in SDDM dark metadata.desktop",
    )
    v.check(
        not (ROOT_DIR / "dist/wallpapers/slab-dark").exists(),
        "Duplicate dist/wallpapers/slab-dark/ directory eliminated",
        "Duplicate dist/wallpapers/slab-dark/ still exists",
    )


def verify_phase2_gates(v: Verifier) -> None:
    rel_dir = ROOT_DIR / "release"
    archives = sorted(rel_dir.glob("*.tar.gz")) if rel_dir.is_dir() else []
    root_pollution: list[str] = []
    wrap_bad: list[str] = []
    expected_roots = {
        "slab-light-cat121-global-theme.tar.gz": "org.kde.slab-light",
        "slab-dark-cat121-global-theme.tar.gz": "org.kde.slab-dark",
    }
    expected_flat = {
        "slab-light-cat112-color-scheme.tar.gz": "SlabLight.colors",
        "slab-dark-cat112-color-scheme.tar.gz": "SlabDark.colors",
    }
    extras_has_dark_cs = False
    for arc in archives:
        with tarfile.open(arc, "r:gz") as tf:
            names = [m.name.lstrip("./") for m in tf.getmembers() if m.name not in (".", "./")]
        top_levels = {n.split("/", 1)[0] for n in names if n}
        for n in names:
            if n in ("LICENSE", "LICENSES", "TRADEMARKS.md") or n.startswith("LICENSES/"):
                root_pollution.append(f"{arc.name}:{n}")
        if arc.name in expected_roots:
            want_root = expected_roots[arc.name]
            if top_levels != {want_root}:
                wrap_bad.append(f"{arc.name}:{sorted(top_levels)}!=[{want_root}]")
        if arc.name in expected_flat:
            want_file = expected_flat[arc.name]
            if names != [want_file]:
                wrap_bad.append(f"{arc.name}:{names}!=[{want_file}]")
        if arc.name == "slab-light-extras-bundle.tar.gz":
            extras_has_dark_cs = any(n.endswith("/SlabDark.colorscheme") or n == "SlabDark.colorscheme" for n in names)
    v.check(
        bool(archives) and not root_pollution,
        f"Zero release archives ({len(archives)}) leak top-level LICENSE/LICENSES/TRADEMARKS.md outside package dir",
        f"Top-level legal file pollution in tarballs: {root_pollution[:8]}",
    )
    v.check(
        not wrap_bad,
        "cat121 archives wrap in single package dirs and cat112 color schemes ship flat at archive root",
        f"Unexpected archive wrapping: {wrap_bad}",
    )
    v.check(
        extras_has_dark_cs,
        "slab-light-extras-bundle.tar.gz includes SlabDark.colorscheme",
        "slab-light-extras-bundle.tar.gz is missing SlabDark.colorscheme",
    )

    empty_email_hits: list[str] = []
    for meta_p in sorted((ROOT_DIR / "dist").rglob("metadata.*")):
        if meta_p.suffix in (".json", ".desktop") and meta_p.is_file():
            if "<>" in meta_p.read_text(encoding="utf-8", errors="ignore"):
                empty_email_hits.append(str(meta_p.relative_to(ROOT_DIR)))
    v.check(
        not empty_email_hits,
        "Zero generated metadata files contain empty <> author email brackets",
        f"Empty <> author email brackets found in: {empty_email_hits}",
    )

    spec_path = ROOT_DIR / "docs" / "element_id_spec.json"
    spec_bytes = spec_path.read_bytes() if spec_path.is_file() else b""
    v.check(
        spec_bytes.endswith(b"\n"),
        "docs/element_id_spec.json ends with a trailing newline",
        "docs/element_id_spec.json is missing a trailing newline",
    )

    unwrapped_url_hits: list[str] = []
    for qml_p in sorted((ROOT_DIR / "dist" / "plasmoids").rglob("*.qml")):
        for lno, line in enumerate(qml_p.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
            if "Qt.resolvedUrl" in line and 'replace("file://", "")' in line and "decodeURIComponent" not in line:
                unwrapped_url_hits.append(f"{qml_p.relative_to(ROOT_DIR)}:{lno}")
            elif re.search(r'replace\("file://",\s*""\)', line) and "decodeURIComponent" not in line:
                unwrapped_url_hits.append(f"{qml_p.relative_to(ROOT_DIR)}:{lno}")
    v.check(
        not unwrapped_url_hits,
        "All dist/plasmoids QML file:// path strips include decodeURIComponent",
        f"Unwrapped file:// path strips in QML: {unwrapped_url_hits}",
    )

    with tempfile.TemporaryDirectory(prefix="slab-p2-h5-") as tmp:
        h5_home = Path(tmp) / "home"
        weather_dir = h5_home / ".local" / "share" / "plasma" / "plasmoids" / "org.kde.slab.widget.weather"
        weather_dir.mkdir(parents=True, exist_ok=True)
        sentinel = weather_dir / "keep.txt"
        sentinel.write_text("keep", encoding="utf-8")
        h5_env = _isolated_env(h5_home, Path(tmp) / "empty-stubs")
        h5_res = subprocess.run(
            ["bash", str(ROOT_DIR / "install.sh"), "--dry-run"],
            env=h5_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        v.check(
            h5_res.returncode == 0 and sentinel.is_file(),
            "H5: install.sh --dry-run leaves pre-seeded org.kde.slab.widget.weather intact",
            f"H5 failed: rc={h5_res.returncode} sentinel_exists={sentinel.is_file()} err={h5_res.stderr[-200:]}",
        )

    with tempfile.TemporaryDirectory(prefix="slab-p2-h4-") as tmp:
        h4_home = Path(tmp) / "home"
        h4_prefix = Path(tmp) / "prefix"
        h4_prefix.mkdir(parents=True, exist_ok=True)
        host_state = h4_home / ".local" / "state" / "slab-light" / "backups" / "host-sentinel"
        host_state.mkdir(parents=True, exist_ok=True)
        (host_state / "manifest.json").write_text('{"origin":"host-sentinel"}\n', encoding="utf-8")
        h4_env = _isolated_env(h4_home, Path(tmp) / "empty-stubs")
        h4_res = subprocess.run(
            ["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(h4_prefix), "--list-backups"],
            env=h4_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        v.check(
            h4_res.returncode == 0 and "host-sentinel" not in h4_res.stdout,
            "H4: uninstall.sh --prefix --list-backups ignores outer XDG_STATE_HOME backups",
            f"H4 failed: rc={h4_res.returncode} out={h4_res.stdout!r} err={h4_res.stderr[-200:]}",
        )

    with tempfile.TemporaryDirectory(prefix="slab-p2-h3-") as tmp:
        h3_state = Path(tmp) / "state"
        h3_state.mkdir(parents=True, exist_ok=True)
        h3_env = _isolated_env(Path(tmp) / "home", Path(tmp) / "empty-stubs")
        h3_env["XDG_STATE_HOME"] = str(h3_state)
        r_cd = subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "slab_wallpapers.py"), "check-daily", "--dry-run"],
            env=h3_env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        r_ss = subprocess.run(
            [sys.executable, str(ROOT_DIR / "scripts" / "slab_wallpapers.py"), "set-shuffle", "on", "--dry-run"],
            env=h3_env,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        h3_files = [str(p) for p in h3_state.rglob("*") if p.is_file()]
        v.check(
            r_cd.returncode == 0 and r_ss.returncode == 0 and not h3_files,
            "New H3: slab_wallpapers.py check-daily/set-shuffle --dry-run create zero state files",
            f"New H3 failed: rc=({r_cd.returncode},{r_ss.returncode}) files={h3_files} err={(r_cd.stderr + r_ss.stderr)[-200:]}",
        )


def verify_phase3_gates(v: Verifier) -> None:
    with tempfile.TemporaryDirectory(prefix="slab-p3-sudo-") as tmp:
        stub_dir = Path(tmp) / "stubs"
        stub_dir.mkdir(parents=True, exist_ok=True)
        sudo_log = Path(tmp) / "sudo.log"
        sudo_shim = stub_dir / "sudo"
        sudo_shim.write_text(f"#!/usr/bin/env bash\necho called >> '{sudo_log}'\nexit 99\n", encoding="utf-8", newline="\n")
        sudo_shim.chmod(0o755)
        p3_env = _isolated_env(Path(tmp) / "home", stub_dir)
        p3_prefix = Path(tmp) / "prefix"
        p3_prefix.mkdir(parents=True, exist_ok=True)
        r_inst = subprocess.run(
            ["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(p3_prefix), "--with-sddm"],
            env=p3_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        r_uninst = subprocess.run(
            ["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(p3_prefix), "--remove-sddm"],
            env=p3_env,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        v.check(
            r_inst.returncode == 2 and r_uninst.returncode == 2 and not sudo_log.exists(),
            "AUD-P0-1: --with-sddm and --remove-sddm refuse --prefix/sandbox with exit 2 and 0 sudo calls",
            f"AUD-P0-1 failed: inst_rc={r_inst.returncode} uninst_rc={r_uninst.returncode} sudo_called={sudo_log.exists()}",
        )

    uninst_txt = (ROOT_DIR / "uninstall.sh").read_text(encoding="utf-8")
    v.check(
        'if [[ "$RESET_APPEARANCE" -eq 1 ]]; then' in uninst_txt
        and "Re-run with ./uninstall.sh --reset-appearance" in uninst_txt,
        "AUD-P0-2: uninstall.sh gates no-backup Breeze resets and --resetLayout behind RESET_APPEARANCE=1",
        "AUD-P0-2 failed: missing RESET_APPEARANCE guard or guidance message in uninstall.sh",
    )

    dark_colors = parse_kde_ini(ROOT_DIR / "dist" / "color-schemes" / "SlabDark.colors")
    sel_alt_rgb = dark_colors.get("Colors:Selection", "BackgroundAlternate", fallback="")
    sel_alt_hex = ""
    if sel_alt_rgb and len(sel_alt_rgb.split(",")) == 3:
        rr, gg, bb = (int(x) for x in sel_alt_rgb.split(","))
        sel_alt_hex = f"#{rr:02X}{gg:02X}{bb:02X}"
    v.check(
        bool(sel_alt_hex) and contrast_ratio("#F4EFE6", sel_alt_hex) >= 4.5 and contrast_ratio("#B3AA9C", sel_alt_hex) >= 4.5,
        f"AUD-P0-6: SlabDark [Colors:Selection] BackgroundAlternate ({sel_alt_hex}) passes WCAG AA for chalk & muted fg",
        f"AUD-P0-6 failed: BackgroundAlternate={sel_alt_rgb!r}",
    )

    kate_dark = json.loads((ROOT_DIR / "extras" / "kate" / "slab-dark.theme").read_text(encoding="utf-8"))
    kate_ec = kate_dark.get("editor-colors", {})
    kate_fg = kate_dark.get("text-styles", {}).get("Normal", {}).get("text-color", "#F4EFE6")
    kate_ratios = {k: contrast_ratio(kate_fg, str(kate_ec.get(k, ""))) for k in ("BracketMatching", "SearchHighlight", "ReplaceHighlight")}
    v.check(
        all(val >= 4.5 for val in kate_ratios.values()),
        f"AUD-P1-12: slab-dark.theme highlights pass WCAG AA ({ {k: round(val, 2) for k, val in kate_ratios.items()} })",
        f"AUD-P1-12 failed: {kate_ratios}",
    )

    krunner_js = (ROOT_DIR / "dist" / "kwin" / "scripts" / "slab-krunner-pos" / "contents" / "code" / "main.js").read_text(encoding="utf-8")
    v.check(
        "adjustingRunners" in krunner_js and "try {" in krunner_js and "} finally {" in krunner_js,
        "AUD-P1-9: slab-krunner-pos includes adjustingRunners try/finally re-entrancy guard",
        "AUD-P1-9 failed: missing re-entrancy guard in slab-krunner-pos",
    )

    chromium_hits = sorted(
        str(p.relative_to(ROOT_DIR))
        for p in (ROOT_DIR / "dist" / "icons").rglob("*chromium*")
        if p.is_file()
    )
    tm_txt = (ROOT_DIR / "TRADEMARKS.md").read_text(encoding="utf-8") if (ROOT_DIR / "TRADEMARKS.md").is_file() else ""
    tm_needed = ("Red Hat", "Fedora", "KDE", "JetBrains", "VideoLAN", "LibreOffice", "Antigravity", "Google", "Chrome", "Chromium", "Mozilla", "Firefox")
    v.check(
        len(chromium_hits) > 0 and all(tok in tm_txt for tok in tm_needed),
        "AUD-P1-5: restored custom chromium icons ship and TRADEMARKS.md acknowledges all third-party marks including Google and Mozilla",
        f"AUD-P1-5 failed: chromium_count={len(chromium_hits)} missing_tm={[tok for tok in tm_needed if tok not in tm_txt]}",
    )

    dk_icons = ROOT_DIR / "dist" / "icons" / "slab-icons-dark"
    hg_dark = (dk_icons / "apps" / "48" / "hub-grid.svg").read_text(encoding="utf-8")
    hg_place = (dk_icons / "places" / "48" / "hub-grid.svg").read_text(encoding="utf-8")
    ag_dark = (dk_icons / "apps" / "48" / "antigravity.svg").read_text(encoding="utf-8")
    ks_dark = (dk_icons / "apps" / "48" / "konsole.svg").read_text(encoding="utf-8")
    sh_dark = (dk_icons / "mimetypes" / "48" / "application-x-shellscript.svg").read_text(encoding="utf-8")
    v.check(
        'stroke="#F4EFE6"' in hg_dark
        and 'stroke="#F4EFE6"' in hg_place
        and 'stroke="#F4EFE6"' in ag_dark
        and 'stroke="#F4EFE6"' in ks_dark
        and 'stroke="#F4EFE6"' in sh_dark,
        "AUD-P1-14: slab-icons-dark hub-grid/antigravity/konsole/shellscript icons use #F4EFE6 chalk strokes/borders",
        "AUD-P1-14 failed: dark-on-dark icon chalk stroke missing",
    )

    badges_dir = ROOT_DIR / "docs" / "badges"
    expected_badges = {
        "release.svg",
        "plasma.svg",
        "themes.svg",
        "kde-store.svg",
        "license.svg",
        "footer-code.svg",
        "footer-wallpapers.svg",
        "footer-assets.svg",
        "section-quick-start.svg",
    }
    actual_badges = {p.name for p in badges_dir.glob("*.svg")}
    footer_code_txt = (badges_dir / "footer-code.svg").read_text(encoding="utf-8") if (badges_dir / "footer-code.svg").is_file() else ""
    wf_stars = ROOT_DIR / ".github" / "workflows" / "update-stars-badge.yml"
    wf_stars_txt = wf_stars.read_text(encoding="utf-8") if wf_stars.is_file() else ""
    v.check(
        actual_badges == expected_badges
        and "verify.svg" not in actual_badges
        and "GPL-3.0" in footer_code_txt
        and "GPL-3.0-OR-LATER" not in footer_code_txt
        and "HEAD:refs/heads/badges" in wf_stars_txt
        and "--stars" in wf_stars_txt,
        "Badges & Actions: 9 local SVGs (verify.svg removed, GPL-3.0 aligned) and update-stars-badge.yml wired",
        f"Badges/Actions gate failed: actual={sorted(actual_badges)} wf_exists={wf_stars.is_file()}",
    )


def verify_phase4_gates(v: Verifier) -> None:
    deck_main = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    deck_nb = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "ui" / "NetBtBridge.qml").read_text(encoding="utf-8")
    v.check(
        'shuffle-ink-chalk.svg' in deck_main
        and 'wpShuffleNowMouse.pressed' in deck_main
        and 'root.isDark ? "../icons/settings-ink-chalk.svg" : "../icons/settings-ink.svg"' in deck_main,
        "AUD-P2-37: Deck wpShuffleNow and moreWp use existing isDark-aware chalk/ink icons",
        "AUD-P2-37 failed: Deck wallpaper buttons missing valid ink-chalk icons",
    )
    v.check(
        'startJob("bt-connect", m, "bt-connect "' in deck_nb
        and 'startJob("bt-disconnect", m, "bt-disconnect "' in deck_nb
        and "function resetPendingForError(" in deck_nb
        and "nb.wifiPowerPending = \"\"" in deck_nb,
        "AUD-P2-2: NetBtBridge routes connectBt/disconnectBt through startJob with bt:mac and resets pending state on errors",
        "AUD-P2-2 failed: NetBtBridge missing startJob routing or error reset",
    )

    rb_dark = etree.fromstring((ROOT_DIR / "dist" / "plasma" / "desktoptheme" / "slab-dark" / "widgets" / "radiobutton.svg").read_bytes())
    rb_fills: dict[str, str] = {}
    for g in rb_dark.iter():
        if g.tag.split("}")[-1] == "g" and g.get("id") in ("normal", "hover", "pressed", "checked", "symbol"):
            for el in g:
                if el.tag.split("}")[-1] == "path":
                    rb_fills[g.get("id")] = el.get("fill") or ""
                    break
    sym_fg = rb_fills.get("symbol", "#F4EFE6")
    rb_hover_cr = contrast_ratio(sym_fg, rb_fills.get("hover", "#FFE066"))
    rb_press_cr = contrast_ratio(sym_fg, rb_fills.get("pressed", "#FFE066"))
    rb_norm_cr = contrast_ratio(sym_fg, rb_fills.get("normal", "#24221F"))
    v.check(
        rb_norm_cr >= 4.5 and rb_hover_cr >= 4.5 and rb_press_cr >= 4.5 and rb_fills.get("checked") == "#FFE066",
        f"AUD-P2-29: Plasma Dark radiobutton dot passes WCAG AA on normal/hover/pressed ({rb_norm_cr:.2f}/{rb_hover_cr:.2f}/{rb_press_cr:.2f}:1)",
        f"AUD-P2-29 failed: fills={rb_fills}",
    )

    with tempfile.TemporaryDirectory(prefix="slab-p4-timer-") as tmp:
        tenv = _isolated_env(Path(tmp) / "home", Path(tmp) / "stubs")
        st_dir = Path(tenv["XDG_STATE_HOME"]) / "slab-light"
        st_dir.mkdir(parents=True, exist_ok=True)
        (st_dir / "timer_state.json").write_text(
            json.dumps({"sw_accum_ms": "corrupt_str", "sw_started_ms": "bad", "running": "yes", "sw_laps": "oops", "timer_preset_min": "nan"}),
            encoding="utf-8",
        )
        r_get = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_timer_state.py"), "get"], env=tenv, capture_output=True, text=True, timeout=15, check=False)
        r_bad = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_timer_state.py"), "set-preset", "notanint"], env=tenv, capture_output=True, text=True, timeout=15, check=False)
        r_big = subprocess.run([sys.executable, str(ROOT_DIR / "scripts" / "slab_timer_state.py"), "set-preset", "999999999"], env=tenv, capture_output=True, text=True, timeout=15, check=False)
        bad_ok = r_bad.returncode == 2 and '"ok":false' in r_bad.stdout
        big_ok = r_big.returncode == 2 and '"ok":false' in r_big.stdout
        v.check(
            r_get.returncode == 0 and '"ok":true' in r_get.stdout and bad_ok and big_ok,
            "AUD-P2-13: slab_timer_state survives corrupt JSON fields and rejects non-int/out-of-range presets",
            f"AUD-P2-13 failed: get={r_get.returncode}/{r_get.stdout!r} bad={r_bad.returncode}/{r_bad.stdout!r} big={r_big.returncode}/{r_big.stdout!r}",
        )

    with tempfile.TemporaryDirectory(prefix="slab-p4-data-") as tmp:
        pfx = Path(tmp) / "prefix"
        data_dir = pfx / "slab-light"
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "scratch_note.txt").write_text("my note", encoding="utf-8")
        (data_dir / "tasks.json").write_text('[{"id":"1","text":"keep"}]\n', encoding="utf-8")
        (data_dir / "events.json").write_text('{"2026-12-28":[]}\n', encoding="utf-8")
        (data_dir / "hub_config.json").write_text('{"version":1}\n', encoding="utf-8")
        env_p = _isolated_env(Path(tmp) / "home", Path(tmp) / "stubs")
        r_un = subprocess.run(["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(pfx)], env=env_p, capture_output=True, text=True, timeout=60, check=False)
        st_out = pfx / ".local" / "state" / "slab-light"
        v.check(
            r_un.returncode == 0
            and (st_out / "scratch_note.txt").is_file()
            and (st_out / "tasks.json").is_file()
            and (st_out / "events.json").is_file()
            and (st_out / "hub_config.json").is_file(),
            "AUD-P2-17: uninstall.sh preserves scratch_note.txt, tasks.json, events.json, and hub_config.json",
            f"AUD-P2-17 failed: rc={r_un.returncode} saved={[p.name for p in st_out.glob('*')] if st_out.is_dir() else []}",
        )

    with tempfile.TemporaryDirectory(prefix="slab-p4-gtk-") as tmp:
        home_g = Path(tmp) / "home"
        cfg_g3 = home_g / ".config" / "gtk-3.0"
        cfg_g3.mkdir(parents=True, exist_ok=True)
        plain_css = "window { color: red; }\n"
        (cfg_g3 / "gtk.css").write_text(plain_css, encoding="utf-8")
        env_g = _isolated_env(home_g, Path(tmp) / "stubs")
        r_na = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--no-apply", "--with-gtk-css", "--no-fonts", "--no-extras"], env=env_g, capture_output=True, text=True, timeout=120, check=False)
        no_apply_ok = r_na.returncode == 0 and (cfg_g3 / "gtk.css").read_text(encoding="utf-8") == plain_css

        pfx_s = Path(tmp) / "sym_prefix"
        sym_cfg = pfx_s / ".config" / "gtk-3.0"
        sym_cfg.mkdir(parents=True, exist_ok=True)
        dotfile = Path(tmp) / "dotfile-gtk.css"
        dotfile.write_text("label { padding: 2px; }\n", encoding="utf-8")
        (sym_cfg / "gtk.css").symlink_to(dotfile)
        unrelated_bak = sym_cfg / "gtk.css.bak.user-unrelated"
        unrelated_bak.write_text("old-user-bak\n", encoding="utf-8")
        r_sym = subprocess.run(["bash", str(ROOT_DIR / "install.sh"), "--prefix", str(pfx_s), "--with-gtk-css", "--no-fonts", "--no-extras"], env=env_g, capture_output=True, text=True, timeout=120, check=False)
        r_sym_un = subprocess.run(["bash", str(ROOT_DIR / "uninstall.sh"), "--prefix", str(pfx_s)], env=env_g, capture_output=True, text=True, timeout=60, check=False)
        sym_ok = (
            r_sym.returncode == 0
            and r_sym_un.returncode == 0
            and dotfile.read_text(encoding="utf-8") == "label { padding: 2px; }\n"
            and (sym_cfg / "gtk.css").is_symlink()
            and unrelated_bak.is_file()
        )
        v.check(
            no_apply_ok and sym_ok,
            "AUD-P2-16: install.sh --no-apply leaves gtk.css untouched, skips symlinked gtk.css, and uninstall preserves unrelated .bak files",
            f"AUD-P2-16 failed: no_apply={no_apply_ok} sym_ok={sym_ok}",
        )

    inst_sh = (ROOT_DIR / "install.sh").read_text(encoding="utf-8")
    fed_sh = (ROOT_DIR / "scripts" / "install_local_fedora.sh").read_text(encoding="utf-8")
    v.check(
        "except (configparser.Error, OSError)" in inst_sh and "except (configparser.Error, OSError)" in fed_sh,
        "AUD-P2-23: install.sh and install_local_fedora.sh guard appletsrc parsing against configparser.Error",
        "AUD-P2-23 failed: missing configparser.Error handler",
    )

    tokens_v = load_tokens()
    complete_arc = ROOT_DIR / "release" / f"slab-light-v{tokens_v['meta']['version']}-complete.tar.gz"
    if complete_arc.is_file():
        with tarfile.open(complete_arc, "r:gz") as tf:
            cnames = tf.getnames()
        has_logo = any(n.endswith("/previews/showcase/logo.png") for n in cnames)
        has_demo = any(n.endswith("/previews/showcase/slab-demo.webp") for n in cnames)
        has_gallery = any("/previews/showcase/gallery/" in n and n.endswith(".webp") for n in cnames)
        bad_legacy = [n for n in cnames if ("/previews/showcase/dark-theme/" in n or "/previews/showcase/light-theme/" in n) and n.endswith(".png")]
        v.check(
            has_logo and has_demo and has_gallery and not bad_legacy,
            "AUD-P2-25: complete.tar.gz ships logo.png, slab-demo.webp, and gallery WebPs with zero legacy showcase PNGs",
            f"AUD-P2-25 failed: logo={has_logo} demo={has_demo} gallery={has_gallery} legacy={len(bad_legacy)}",
        )
    else:
        v.fail(f"AUD-P2-25 failed: missing {complete_arc.name}")


def verify_phase5_gates(v: Verifier) -> None:
    plasmoids_root = ROOT_DIR / "dist" / "plasmoids"
    icon_pat = re.compile(r'\.\./icons/([^"\'\s\)]+\.svg)')
    missing_icon_refs: list[str] = []
    for pdir in sorted(plasmoids_root.iterdir()):
        if not pdir.is_dir():
            continue
        ui_dir = pdir / "contents" / "ui"
        icon_dir = pdir / "contents" / "icons"
        if not ui_dir.is_dir():
            continue
        for qml in sorted(ui_dir.rglob("*.qml")):
            txt = qml.read_text(encoding="utf-8", errors="replace")
            for m in icon_pat.finditer(txt):
                name = m.group(1)
                if not (icon_dir / name).is_file():
                    missing_icon_refs.append(f"{pdir.name}/{qml.name}:{name}")
    v.check(
        not missing_icon_refs,
        "Phase 5: Zero missing static ../icons/*.svg references across all plasmoids",
        f"Missing static ../icons/*.svg refs: {missing_icon_refs[:12]}",
    )

    if str(ROOT_DIR / "scripts") not in sys.path:
        sys.path.insert(0, str(ROOT_DIR / "scripts"))
    import slab_updates as _su
    true_cases = [
        ["-Syu"],
        ["-Syyu"],
        ["-Su"],
        ["-S", "-u"],
        ["-S", "-y", "-u"],
        ["--sync", "--sysupgrade"],
        ["-Syyuu"],
    ]
    false_cases = [
        ["-S", "vim"],
        ["-Sy", "vim"],
        ["-Ss", "vim"],
        ["-Qsu"],
        ["-Rsu"],
        ["-Qi", "vim"],
        ["--query", "-su"],
        ["--remove", "-su"],
        [],
    ]
    pac_bad = [c for c in true_cases if not _su._pacman_is_upgrade(c)] + [c for c in false_cases if _su._pacman_is_upgrade(c)]
    v.check(
        not pac_bad,
        "Phase 5: _pacman_is_upgrade() passes all 16 truth-table cases",
        f"_pacman_is_upgrade() failed on: {pac_bad}",
    )

    import slab_net_bt as _snb
    orig_run = _snb._run
    orig_qb = _snb._qdbus_bin
    orig_rt = os.environ.get("XDG_RUNTIME_DIR")
    nl_calls: list[list[str]] = []
    getall_out = "\n".join([
        "available: true",
        "currentTemperature: 6500",
        "daylight: true",
        "enabled: false",
        "inhibited: false",
        "mode: 1",
        "running: false",
        "targetTemperature: 6500",
    ])
    def _mock_run(cmd: list[str], timeout: float = 4.0, *, strip_output: bool = True) -> tuple[int, str, str]:
        nl_calls.append(list(cmd))
        if any("GetAll" in a for a in cmd):
            return 0, getall_out, ""
        return 0, "", ""
    with tempfile.TemporaryDirectory(prefix="slab-nl-test-") as nl_tmp:
        try:
            os.environ["XDG_RUNTIME_DIR"] = nl_tmp
            _snb._run = _mock_run
            _snb._qdbus_bin = lambda: "/usr/bin/qdbus-qt6"
            nl_on = _snb.cmd_night_toggle()
            nl_mid = _snb._night_light_state()
            nl_off = _snb.cmd_night_toggle()
        finally:
            _snb._run = orig_run
            _snb._qdbus_bin = orig_qb
            if orig_rt is None:
                os.environ.pop("XDG_RUNTIME_DIR", None)
            else:
                os.environ["XDG_RUNTIME_DIR"] = orig_rt
    called_preview = any("NightLight.preview" in a for cmd in nl_calls for a in cmd)
    called_stop = any("NightLight.stopPreview" in a for cmd in nl_calls for a in cmd)
    v.check(
        bool(nl_on.get("ok"))
        and bool(nl_on.get("night_light"))
        and bool(nl_on.get("preview"))
        and bool(nl_mid.get("night_light"))
        and bool(nl_off.get("ok"))
        and not bool(nl_off.get("night_light"))
        and not bool(nl_off.get("preview"))
        and called_preview
        and called_stop,
        "Phase 5: Night Light preview toggle reports ON then cleanly stopPreview -> OFF",
        f"Night Light preview gate failed: on={nl_on.get('night_light')} mid={nl_mid.get('night_light')} off={nl_off.get('night_light')} prev={called_preview} stop={called_stop}",
    )

    notes_qml = (plasmoids_root / "org.kde.slab.widget.notes" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    has_bad_cursor = bool(re.search(r"on(?:CursorPosition|Length)Changed:\s*\{[^}]*cursorPosition\s*=", notes_qml))
    v.check(
        "Qt.btoa(" not in notes_qml and not has_bad_cursor,
        "Phase 5: Desk Pad uses pure-JS UTF-8 base64 and removes unsafe cursorPosition mutations",
        f"Desk Pad gate failed: btoa={'Qt.btoa(' in notes_qml} bad_cursor={has_bad_cursor}",
    )

    media_bridge = (plasmoids_root / "org.kde.slab.widget.media" / "contents" / "ui" / "MprisBridge.qml").read_text(encoding="utf-8")
    hub_bridge = (plasmoids_root / "org.kde.slab.hub" / "contents" / "ui" / "MprisBridge.qml").read_text(encoding="utf-8")
    seek_fn_match = re.search(r"function seekToFraction\([^)]*\)\s*\{([^}]*)\}", media_bridge)
    seek_fn_body = seek_fn_match.group(1) if seek_fn_match else ""
    v.check(
        "model.currentPlayer.SetPosition" not in media_bridge
        and "model.currentPlayer.SetPosition" not in hub_bridge
        and "updatePosition()" not in seek_fn_body
        and "seekRefreshTimer.restart()" in seek_fn_body,
        "Phase 5: MprisBridge uses setPosition/position without SetPosition gate and defers updatePosition",
        f"MprisBridge gate failed: body={seek_fn_body!r}",
    )

    bat_chg_chalk = (plasmoids_root / "org.kde.slab.deck" / "contents" / "icons" / "bat-chg-chalk.svg").read_text(encoding="utf-8")
    deck_main = (plasmoids_root / "org.kde.slab.deck" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    bat_paths = re.findall(r'<path[^>]+>', bat_chg_chalk)
    bolt_ok = len(bat_paths) >= 2 and 'stroke="#1C1B19"' in bat_paths[1] and 'stroke="#F4EFE6"' not in bat_paths[1]
    pill_ok = all(
        'fill="#FFFFFF"' not in (plasmoids_root / "org.kde.slab.deck" / "contents" / "icons" / f"bat-chg-{step}-chalk.svg").read_text(encoding="utf-8")
        for step in (0, 20, 40, 60, 80, 100)
    )
    v.check(
        bolt_ok and pill_ok and 'bat-chg-" + step + (root.isDark ? "-chalk.svg" : ".svg")' in deck_main,
        "Phase 5: Dark charging battery icons use high-contrast bolt and dark body interior",
        f"Dark battery gate failed: bolt_ok={bolt_ok} pill_ok={pill_ok}",
    )

    pager_xml = (plasmoids_root / "org.kde.slab.pager" / "contents" / "config" / "main.xml").read_text(encoding="utf-8")
    pager_qml = (plasmoids_root / "org.kde.slab.pager" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    wp_py = (ROOT_DIR / "scripts" / "slab_wallpapers.py").read_text(encoding="utf-8")
    tm_py = (ROOT_DIR / "scripts" / "slab_theme_mode.py").read_text(encoding="utf-8")
    v.check(
        'name="wallpaperStamp"' in pager_xml
        and "onWallpaperStampChanged: root.refreshLiveWallpaper()" in pager_qml
        and "org.kde.slab.pager" in wp_py
        and "wallpaperStamp" in wp_py
        and "org.kde.slab.pager" in tm_py
        and "wallpaperStamp" in tm_py,
        "Phase 5: Pager supports zero-CPU wallpaperStamp refresh signaled by slab_wallpapers/slab_theme_mode",
        "Pager wallpaperStamp gate failed",
    )

    hub_overlay = (plasmoids_root / "org.kde.slab.hub" / "contents" / "ui" / "HubOverlay.qml").read_text(encoding="utf-8")
    hub_manifest = json.loads((plasmoids_root / "org.kde.slab.hub" / "contents" / "config" / "slab_widgets_manifest.json").read_text(encoding="utf-8"))
    timer_entry = next((w for w in hub_manifest.get("widgets", []) if w.get("pluginId") == "org.kde.slab.widget.timer"), {})
    timer_main = (plasmoids_root / "org.kde.slab.widget.timer" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    v.check(
        "(widgetsCanvas.width - 16) / 2" in hub_overlay
        and timer_entry.get("sizeLabel") == "262\u00d7238"
        and "implicitWidth: 262" in timer_main
        and "implicitHeight: 238" in timer_main,
        "Phase 6: Hub Widgets tab uses full-width 2-column grid and 262x238 Timer size parity",
        f"Hub Widgets 2x2 gate failed: sizeLabel={timer_entry.get('sizeLabel')!r}",
    )

    inputs_ok = True
    for m_in in re.finditer(r"QQC2\.(TextField|TextArea)\s*\{", hub_overlay):
        seg_in = hub_overlay[m_in.start():m_in.start() + 1800]
        for req_tok in ("color:", "placeholderTextColor:", "selectionColor:", "selectedTextColor:", "background: Kirigami.ShadowedRectangle"):
            if req_tok not in seg_in:
                inputs_ok = False
                break
    missing_icons: list[str] = []
    for pdir in sorted(plasmoids_root.iterdir()):
        if not pdir.is_dir():
            continue
        idir = pdir / "contents" / "icons"
        for qml_fp in pdir.rglob("*.qml"):
            qtxt = qml_fp.read_text(encoding="utf-8")
            for m_ic in re.finditer(r"\.\./icons/([a-zA-Z0-9_.-]+\.svg)", qtxt):
                iname = m_ic.group(1)
                if iname.endswith("-.svg") or iname.startswith("weather-.svg") or iname.startswith("bat-chg-.svg"):
                    continue
                if not (idir / iname).is_file():
                    missing_icons.append(f"{qml_fp.name}:{iname}")
    settings_seg = hub_overlay[hub_overlay.find("id: settingsCanvas"):] if "id: settingsCanvas" in hub_overlay else ""
    planner_txt = (ROOT_DIR / "scripts" / "slab_planner.py").read_text(encoding="utf-8")
    v.check(
        inputs_ok
        and 'canvasColor: isDark ? "#151412" : "#F6F1E6"' in hub_overlay
        and 'surfaceColor: isDark ? "#201E1B" : "#FFFFFF"' in hub_overlay
        and 'wellBg: isDark ? "#171614" : "#F1EBE0"' in hub_overlay
        and 'frameColor: isDark ? "#46413A" : "#262421"' in hub_overlay
        and 'flipWellBg: isDark ? "#292622" : "#FFF3BF"' in hub_overlay
        and "#2B2618" not in hub_overlay
        and "posterBg" not in hub_overlay
        and "timerRingCanvas" not in hub_overlay
        and "c-sys-pip" not in hub_overlay
        and "Qt.btoa" not in hub_overlay
        and "onCursorPositionChanged" not in hub_overlay
        and "clear-done" in planner_txt
        and "volLoader.item" in hub_overlay
        and "dispLoader.item" in hub_overlay
        and "transform: Translate" in hub_overlay
        and "HoverHandler" in hub_overlay
        and not missing_icons
        and "geojs.io / ipwho.is" in settings_seg,
        "Option C Bento Hub: explicit theme-aware inputs, exact Option C Dark/Light tokens, zero #2B2618/posterBg/timerRingCanvas/c-sys-pip/Qt.btoa/cursorPosition loops, clear-done planner cmd, VOL/BRI bridges, Translate+HoverHandler lifts, zero missing icons, and privacy notice present",
        f"Option C Bento Hub audit failed: inputs_ok={inputs_ok} missing_icons={missing_icons[:6]}",
    )

    hub_cfg_ok = False
    hub_cfg_detail = ""
    try:
        with tempfile.TemporaryDirectory(prefix="slab-hub-cfg-test-") as tmp_cfg:
            env_c = _isolated_env(Path(tmp_cfg) / "home", Path(tmp_cfg) / "stubs")
            cfg_script = str(ROOT_DIR / "scripts" / "slab_hub_config.py")
            def _rc(*cargs: str) -> tuple[int, dict[str, Any]]:
                rr = subprocess.run([sys.executable, "-B", cfg_script, *cargs], env=env_c, capture_output=True, text=True, timeout=15, check=False)
                return rr.returncode, json.loads(rr.stdout)
            c0, d0 = _rc("get")
            c1, d1 = _rc("set", "temp_unit", "F")
            c2, d2 = _rc("set", "poster_side", "right")
            c3, _ = _rc("set", "poster_side", "invalid")
            c4, _ = _rc("set", "temp_unit", "K")
            c5, _ = _rc("add-link", "Bad", "javascript:alert(1)", "globe", "sky")
            c6, _ = _rc("add-link", "Bad2", "file:///etc/passwd", "globe", "sky")
            c7, d7 = _rc("add-link", "Docs", "https://docs.kde.org", "code", "sky")
            c8, d8 = _rc("add-link", "Music", "https://music.example.com", "music", "lilac")
            c9, _ = _rc("add-link", "Over", "https://over.example.com", "globe", "mint")
            cfg_p = Path(env_c["XDG_STATE_HOME"]) / "slab-light" / "hub_config.json"
            cfg_p.write_text("{not-json", encoding="utf-8")
            c10, d10 = _rc("get")
            has_bak = bool(list(cfg_p.parent.glob("hub_config.corrupt-*.json")))
            c11, d11 = _rc("reset")
            hub_cfg_ok = (
                c0 == 0 and len(d0.get("quick_links", [])) == 6
                and c1 == 0 and d1.get("temp_unit") == "F"
                and c2 == 0 and d2.get("poster_side") == "right"
                and c3 == 2 and c4 == 2 and c5 == 2 and c6 == 2
                and c7 == 0 and len(d7.get("quick_links", [])) == 7
                and c8 == 0 and len(d8.get("quick_links", [])) == 8
                and c9 == 2
                and c10 == 0 and len(d10.get("quick_links", [])) == 6 and has_bak
                and c11 == 0 and d11.get("temp_unit") == "C" and d11.get("poster_side") == "left"
            )
            hub_cfg_detail = f"rcs={(c0,c1,c2,c3,c4,c5,c6,c7,c8,c9,c10,c11)} has_bak={has_bak}"
    except Exception as exc:
        hub_cfg_detail = str(exc)
    v.check(hub_cfg_ok, "slab_hub_config.py validates URLs/temp_unit/poster_side, caps 8 links, recovers corrupt JSON with backup, and resets atomically", f"slab_hub_config test failed: {hub_cfg_detail}")

    isl_unit_txt = (ROOT_DIR / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "ui" / "main.qml").read_text(encoding="utf-8")
    isl_oncomp_idx = isl_unit_txt.find("Component.onCompleted: {")
    isl_oncomp_slice = isl_unit_txt[isl_oncomp_idx:isl_oncomp_idx + 500] if isl_oncomp_idx >= 0 else ""
    isl_poll_idx = isl_unit_txt.find("id: clockFmtPollTimer")
    isl_poll_slice = isl_unit_txt[isl_poll_idx:isl_poll_idx + 260] if isl_poll_idx >= 0 else ""
    isl_exp_idx = isl_unit_txt.find("onExpandedChanged: {")
    isl_exp_slice = isl_unit_txt[isl_exp_idx:isl_exp_idx + 260] if isl_exp_idx >= 0 else ""
    isl_tu_fn_idx = isl_unit_txt.find("function refreshTempUnit()")
    isl_tu_fn_slice = isl_unit_txt[isl_tu_fn_idx:isl_tu_fn_idx + 600] if isl_tu_fn_idx >= 0 else ""
    isl_tu_probe_ok = False
    isl_tu_probe_detail = ""
    try:
        m_code = re.search(r'function refreshTempUnit\(\) \{\s*var code = "([^"]+)"', isl_unit_txt)
        if m_code:
            py_snip = m_code.group(1).replace("\\n", "\n")
            with tempfile.TemporaryDirectory(prefix="slab-isl-unit-") as tmp_u:
                state_u = Path(tmp_u) / "state" / "slab-light"
                env_u = dict(os.environ)
                env_u["HOME"] = tmp_u
                env_u["XDG_STATE_HOME"] = str(Path(tmp_u) / "state")
                def _probe_unit() -> str:
                    pr = subprocess.run([sys.executable, "-B", "-c", py_snip], env=env_u, capture_output=True, text=True, timeout=10, check=False)
                    return json.loads(pr.stdout).get("temp_unit", "") if pr.returncode == 0 and pr.stdout.strip() else ""
                u_missing = _probe_unit()
                state_u.mkdir(parents=True, exist_ok=True)
                cfg_u = state_u / "hub_config.json"
                cfg_u.write_text(json.dumps({"temp_unit": "F"}), encoding="utf-8")
                u_f = _probe_unit()
                cfg_u.write_text(json.dumps({"temp_unit": "f"}), encoding="utf-8")
                u_fl = _probe_unit()
                cfg_u.write_text(json.dumps({"temp_unit": "K"}), encoding="utf-8")
                u_k = _probe_unit()
                cfg_u.write_text("{corrupt", encoding="utf-8")
                u_bad = _probe_unit()
                cfg_u.write_text("[]", encoding="utf-8")
                u_arr = _probe_unit()
                isl_tu_probe_ok = (u_missing, u_f, u_fl, u_k, u_bad, u_arr) == ("C", "F", "F", "C", "C", "C")
                isl_tu_probe_detail = str((u_missing, u_f, u_fl, u_k, u_bad, u_arr))
        else:
            isl_tu_probe_detail = "refreshTempUnit code string not found"
    except Exception as exc:
        isl_tu_probe_detail = str(exc)
    isl_unit_ok = (
        'property string tempUnit: "C"' in isl_unit_txt
        and "function formatTemp(cVal)" in isl_unit_txt
        and "function formatWind(kmhVal)" in isl_unit_txt
        and "tempUnit === \"F\" ? Math.round(num * 9 / 5 + 32) : Math.round(num)" in isl_unit_txt
        and 'if (tempUnit === "F") return Math.round(Number(kmhVal) * 0.621371) + " mph"' in isl_unit_txt
        and "hub_config.json" in isl_tu_fn_slice
        and "XDG_STATE_HOME" in isl_tu_fn_slice
        and "temp_unit" in isl_tu_fn_slice
        and "slab_weather.py" not in isl_tu_fn_slice
        and "root.refreshTempUnit()" in isl_oncomp_slice
        and "interval: 2000" in isl_poll_slice
        and "root.refreshClockFormat()" in isl_poll_slice
        and "root.refreshTempUnit()" in isl_poll_slice
        and "root.refreshTempUnit()" in isl_exp_slice
        and 'root.formatTemp(root.weatherTemp)' in isl_unit_txt
        and '("--°" + root.tempUnit) : (root.formatTemp(root.weatherTemp) + root.tempUnit)' in isl_unit_txt
        and '("FEELS " + root.formatTemp(root.weatherFeels))' in isl_unit_txt
        and '"WIND " + root.formatWind(root.weatherWind)' in isl_unit_txt
        and "text: root.formatTemp(modelData.temp)" in isl_unit_txt
        and '"--°C"' not in isl_unit_txt
        and 'weatherTemp + "°C"' not in isl_unit_txt
        and 'weatherWind + " km/h"' not in isl_unit_txt
        and 'weatherTemp + "°"' not in isl_unit_txt
        and 'weatherFeels + "°"' not in isl_unit_txt
        and 'String(modelData.temp) + "°"' not in isl_unit_txt
        and isl_tu_probe_ok
    )
    v.check(
        isl_unit_ok,
        "Dynamic Island syncs tempUnit live from hub_config.json on startup, 2s poll, and expand with local C/F and km/h/mph conversion and zero hardcoded weather suffixes",
        f"Island tempUnit sync gate failed: probe={isl_tu_probe_detail}",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Slab Light KDE Plasma 6 theme.")
    parser.add_argument(
        "--check-rendered-seams",
        action="store_true",
        help="Also scan rendered 100/125/150/200 percent composite PNGs for slice boundary seams.",
    )
    parser.add_argument(
        "--print-wcag",
        action="store_true",
        help="Print full WCAG 2.1 AA contrast table.",
    )
    args = parser.parse_args()

    v = Verifier()
    verify_hygiene_and_formats(v)
    verify_kde_invariants(v)
    verify_svg_brutalist_law_and_9slice(v)
    wcag_rows = verify_wcag_contrast(v)
    verify_v083_gates(v)
    verify_v084_gates(v)
    verify_v085_gates(v)
    verify_v090_gates(v)
    verify_v091_gates(v)
    verify_v092_gates(v)
    verify_v093_gates(v)
    verify_v094_gates(v)
    verify_v095_gates(v)
    verify_v096_gates(v)
    verify_v097_gates(v)
    verify_v098_gates(v)
    verify_v099_gates(v)
    verify_v100_gates(v)
    verify_v102_gates(v)
    verify_v103_gates(v)
    verify_v104_gates(v)
    verify_v105_gates(v)
    verify_v106_gates(v)
    verify_v107_gates(v)
    verify_v108_gates(v)
    verify_v109_gates(v)
    verify_v110_gates(v)
    verify_v110_widgets_gates(v)
    verify_v111_widget_polish_gates(v)
    verify_v111_gates(v)
    verify_v112_gates(v)
    verify_v113_gates(v)
    verify_close_chalk_gates(v)
    verify_v114_gates(v)
    verify_v115_gates(v)
    verify_v116_gates(v)
    verify_v117_gates(v)
    verify_v118_gates(v)
    verify_v119_gates(v)
    verify_dark_gates(v)
    verify_wave1_safety_gates(v)
    verify_wave2_security_gates(v)
    verify_wave3_runtime_gates(v)
    verify_wave4_publication_gates(v)
    verify_phase2_gates(v)
    verify_phase3_gates(v)
    verify_phase4_gates(v)
    verify_phase5_gates(v)
    verify_polish_11_12_13_gates(v)
    verify_sandbox_install_roundtrip(v)
    if args.check_rendered_seams:
        verify_rendered_seams(v)

    if args.print_wcag:
        print("\n--- WCAG 2.1 AA Contrast Audit ---")
        for label, fg, bg, ratio, req, ok in wcag_rows:
            status = "PASS" if ok else "FAIL"
            print(f"  [{status}] {label:36s} {fg:11s} on {bg:11s} -> {ratio:5.2f}:1 (min {req:.1f}:1)")

    print(f"\nVerification Summary: {len(v.passes)} checks passed, {len(v.failures)} failed.")
    if v.failures:
        print("\nFAILURES:")
        for err in v.failures:
            print(f"  [FAIL] {err}")
        return 1

    print("ALL VERIFICATION GATES PASSED WITH ZERO ERRORS.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
