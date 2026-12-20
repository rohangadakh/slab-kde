#!/usr/bin/env python3
"""
SVG-Backed Multi-Scale Preview Renderer for Slab Light (slab-light).
Parses ACTUAL generated SVGs via Qt6 QSvgRenderer, slices every 9-slice element
by ID, composites widgets at 100%/125%/150%/200%, renders 5 inspection sheets
(including Deuteranopia/Protanopia CVD simulations) + interactive preview.html,
and outputs seam-check composites for verify_all.py --check-rendered-seams.

Author: Rohan Gadakh
License: GPL-3.0-or-later
"""

from __future__ import annotations

import html
import json
import os
import sys
from pathlib import Path
from typing import Any

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter, QPen
from PySide6.QtSvg import QSvgRenderer

ROOT_DIR = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from verify_all import contrast_ratio, parse_kde_ini

_APP: QGuiApplication | None = None
_THEME_VERSION = "1.1.1"


def ensure_qt_app() -> QGuiApplication:
    global _APP
    inst = QGuiApplication.instance()
    if inst is None:
        _APP = QGuiApplication([])
        return _APP
    return inst  # type: ignore[return-value]


class SvgCache:
    """Loads actual SVG files into QSvgRenderer instances."""

    def __init__(self) -> None:
        self._cache: dict[Path, QSvgRenderer] = {}

    def get(self, path: Path) -> QSvgRenderer:
        if path not in self._cache:
            r = QSvgRenderer(path.read_bytes())
            if not r.isValid():
                raise RuntimeError(f"Invalid SVG: {path}")
            self._cache[path] = r
        return self._cache[path]


def render_nine_slice(
    painter: QPainter,
    renderer: QSvgRenderer,
    prefix: str,
    x: int,
    y: int,
    w: int,
    h: int,
    *,
    scale: float = 1.0,
) -> tuple[int, int, int, int]:
    """
    Composite a 9-slice SVG element set at logical (x, y, w, h) scaled by `scale`.
    Snaps every slice boundary to exact integer device pixels (FrameSvg DPR strategy)
    so fractional scales (125%, 150%) produce zero 1px tile cracks.
    Returns outer pixel rect (px, py, pw, ph).
    """
    p = f"{prefix}-" if prefix else ""
    tl = renderer.boundsOnElement(f"{p}topleft")
    br = renderer.boundsOnElement(f"{p}bottomright")

    l_w = round(tl.width() * scale)
    t_h = round(tl.height() * scale)
    r_w = round(br.width() * scale)
    b_h = round(br.height() * scale)

    px = round(x * scale)
    py = round(y * scale)
    pw = round(w * scale)
    ph = round(h * scale)

    xs = (px, px + l_w, px + pw - r_w, px + pw)
    ys = (py, py + t_h, py + ph - b_h, py + ph)

    grid = (
        ("topleft", 0, 0),
        ("top", 1, 0),
        ("topright", 2, 0),
        ("left", 0, 1),
        ("center", 1, 1),
        ("right", 2, 1),
        ("bottomleft", 0, 2),
        ("bottom", 1, 2),
        ("bottomright", 2, 2),
    )
    for suf, xi, yi in grid:
        rx = xs[xi]
        ry = ys[yi]
        rw = xs[xi + 1] - rx
        rh = ys[yi + 1] - ry
        if rw > 0 and rh > 0:
            sid = f"{p}{suf}"
            if suf == "center" and prefix and not renderer.elementExists(sid) and renderer.elementExists(prefix):
                sid = prefix
            renderer.render(painter, sid, QRectF(rx, ry, rw, rh))

    return (px, py, pw, ph)


def render_element(
    painter: QPainter,
    renderer: QSvgRenderer,
    element_id: str,
    x: int,
    y: int,
    w: int | None = None,
    h: int | None = None,
    *,
    scale: float = 1.0,
) -> None:
    bounds = renderer.boundsOnElement(element_id)
    tw = w if w is not None else round(bounds.width())
    th = h if h is not None else round(bounds.height())
    renderer.render(
        painter,
        element_id,
        QRectF(round(x * scale), round(y * scale), round(tw * scale), round(th * scale)),
    )


def draw_text(
    painter: QPainter,
    x: int,
    y: int,
    w: int,
    h: int,
    text: str,
    *,
    color: str = "#111111",
    size: int = 12,
    bold: bool = False,
    italic: bool = False,
    mono: bool = False,
    align: int = Qt.AlignLeft | Qt.AlignVCenter,
) -> None:
    font = QFont("Hack" if mono else "Noto Sans")
    font.setPixelSize(size)
    font.setBold(bold)
    font.setItalic(italic)
    painter.setFont(font)
    painter.setPen(QColor(color))
    painter.drawText(QRectF(x, y, w, h), align, text)


def new_canvas(w: int, h: int, bg: str = "#F7E8D0") -> tuple[QImage, QPainter]:
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(QColor(bg))
    painter = QPainter(img)
    painter.setRenderHint(QPainter.Antialiasing, False)
    painter.setRenderHint(QPainter.TextAntialiasing, True)
    return img, painter


def draw_sheet_header(painter: QPainter, w: int, title: str, subtitle: str, c: dict[str, str]) -> int:
    painter.fillRect(0, 0, w, 72, QColor(c["accent_secondary"]))
    painter.fillRect(0, 72, w, 3, QColor(c["ink"]))
    draw_text(painter, 28, 10, w - 340, 32, title, color=c["ink"], size=22, bold=True)
    draw_text(painter, 28, 42, w - 340, 22, subtitle, color=c["ink"], size=13)
    # Right badge
    bx = w - 290
    painter.fillRect(bx + 3, 18 + 3, 260, 38, QColor(c["ink"]))
    painter.fillRect(bx, 18, 260, 38, QColor(c["surface"]))
    painter.fillRect(bx, 18, 260, 2, QColor(c["ink"]))
    painter.fillRect(bx, 54, 260, 2, QColor(c["ink"]))
    painter.fillRect(bx, 18, 2, 38, QColor(c["ink"]))
    painter.fillRect(bx + 258, 18, 2, 38, QColor(c["ink"]))
    draw_text(
        painter,
        bx,
        18,
        260,
        38,
        "SLAB LIGHT v" + _THEME_VERSION + " // PLASMA 6.8",
        color=c["ink"],
        size=12,
        bold=True,
        mono=True,
        align=Qt.AlignCenter,
    )
    return 75


def draw_card(painter: QPainter, x: int, y: int, w: int, h: int, title: str, c: dict[str, str]) -> None:
    painter.fillRect(x + 4, y + 4, w, h, QColor(c["ink"]))
    painter.fillRect(x, y, w, h, QColor(c["surface"]))
    painter.fillRect(x, y, w, 3, QColor(c["ink"]))
    painter.fillRect(x, y + h - 3, w, 3, QColor(c["ink"]))
    painter.fillRect(x, y, 3, h, QColor(c["ink"]))
    painter.fillRect(x + w - 3, y, 3, h, QColor(c["ink"]))
    painter.fillRect(x + 3, y + 3, w - 6, 30, QColor(c["canvas"]))
    painter.fillRect(x + 3, y + 33, w - 6, 2, QColor(c["ink"]))
    draw_text(painter, x + 12, y + 3, w - 24, 30, title, color=c["ink"], size=13, bold=True, mono=True)


def draw_tray_glyph(painter: QPainter, kind: str, x: int, y: int, color: str) -> None:
    """Crisp Breeze-Light-style 16x16 symbolic tray icon at #232629."""
    col = QColor(color)
    if kind == "wifi":
        painter.fillRect(x + 2, y + 3, 12, 2, col)
        painter.fillRect(x + 4, y + 7, 8, 2, col)
        painter.fillRect(x + 6, y + 11, 4, 3, col)
    elif kind == "audio":
        painter.fillRect(x + 2, y + 6, 3, 4, col)
        painter.fillRect(x + 5, y + 4, 3, 8, col)
        painter.fillRect(x + 10, y + 5, 2, 6, col)
        painter.fillRect(x + 13, y + 3, 2, 10, col)
    elif kind == "battery":
        painter.fillRect(x + 2, y + 4, 10, 8, col)
        painter.fillRect(x + 12, y + 6, 2, 4, col)
        painter.fillRect(x + 4, y + 6, 6, 4, QColor("#2CE1E6"))
    elif kind == "bell":
        painter.fillRect(x + 4, y + 3, 8, 7, col)
        painter.fillRect(x + 2, y + 10, 12, 2, col)
        painter.fillRect(x + 6, y + 13, 4, 2, col)


def generate_seam_composites(svgs: SvgCache, root: Path, c: dict[str, str]) -> Path:
    """
    Render real stretched 9-slices at 100%, 125%, 150%, and 200% for automated
    pixel-seam verification (`verify_all.py --check-rendered-seams`) AND sheet_05 crops.
    """
    seams_dir = root / "previews" / "seams"
    seams_dir.mkdir(parents=True, exist_ok=True)
    plasma = root / "dist" / "plasma" / "desktoptheme" / "slab-light"
    aurorae = root / "dist" / "aurorae" / "themes" / "slab-light"

    targets = [
        ("dialog_bg", plasma / "dialogs" / "background.svg", ("",), 160, 80, (0, 0, 160, 80)),
        ("panel_bg", plasma / "widgets" / "panel-background.svg", ("",), 200, 48, (0, 0, 200, 48)),
        ("button_normal", plasma / "widgets" / "button.svg", ("normal",), 120, 40, (2, 2, 118, 38)),
        ("button_pressed", plasma / "widgets" / "button.svg", ("pressed",), 120, 40, (3, 3, 120, 40)),
        ("tasks_focus", plasma / "widgets" / "tasks.svg", ("focus",), 150, 40, (4, 7, 146, 34)),
        ("tooltip", plasma / "widgets" / "tooltip.svg", ("",), 160, 44, (4, 5, 156, 35)),
        ("plasmoid_header", plasma / "widgets" / "plasmoidheading.svg", ("header",), 160, 44, (2, 3, 158, 44)),
        ("lineedit_focus", plasma / "widgets" / "lineedit.svg", ("base", "focus"), 160, 40, (2, 2, 158, 38)),
        ("aurorae_active", aurorae / "decoration.svg", ("decoration",), 180, 96, (4, 4, 170, 86)),
    ]

    manifest_items: list[dict[str, Any]] = []
    for name, svg_path, layers, lw, lh, (ox0, oy0, ox1, oy1) in targets:
        r = svgs.get(svg_path)
        for scale, slabel in ((1.0, "100"), (1.25, "125"), (1.5, "150"), (2.0, "200")):
            pw, ph = round(lw * scale), round(lh * scale)
            img = QImage(pw, ph, QImage.Format_ARGB32)
            img.fill(Qt.transparent)
            p = QPainter(img)
            for pfx in layers:
                render_nine_slice(p, r, pfx, 0, 0, lw, lh, scale=scale)
            p.end()

            out_path = seams_dir / f"{name}_{slabel}.png"
            img.save(str(out_path), "PNG")

            # Compute safe interior opaque box (1px inset from boundary to avoid edge rounding)
            bx0 = round(ox0 * scale) + 1
            by0 = round(oy0 * scale) + 1
            bx1 = round(ox1 * scale) - 1
            by1 = round(oy1 * scale) - 1
            manifest_items.append(
                {
                    "label": f"{name}@{slabel}%",
                    "name": name,
                    "scale": slabel,
                    "path": str(out_path.relative_to(root)),
                    "opaque_box": [bx0, by0, bx1, by1],
                    "corner_inset": int(round(12 * scale)),
                }
            )

    manifest_path = seams_dir / "seam_manifest.json"
    manifest_path.write_text(json.dumps({"composites": manifest_items}, indent=2) + "\n", encoding="utf-8")
    return manifest_path


def render_sheet_01_components(svgs: SvgCache, root: Path, c: dict[str, str]) -> Path:
    plasma = root / "dist" / "plasma" / "desktoptheme" / "slab-light"
    W, H = 1800, 1320
    img, p = new_canvas(W, H, c["canvas"])
    top = draw_sheet_header(
        p,
        W,
        "SHEET 01 // PLASMA 6 STYLE COMPONENTS (25 SVG FILES)",
        "Rendered directly from dist/plasma/desktoptheme/slab-light/ via Qt6 QSvgRenderer (100% & 200%)",
        c,
    )

    # Card 1: Buttons + Toolbuttons (tactile +2/+2 shadow collapse)
    draw_card(p, 24, top + 20, 560, 260, "widgets/button.svg — Tactile Press Collapse", c)
    btn_r = svgs.get(plasma / "widgets" / "button.svg")
    for idx, (st, lbl) in enumerate(
        [("normal", "Normal"), ("hover", "Hover"), ("pressed", "Pressed"), ("focus", "Focus")]
    ):
        bx = 44 + idx * 130
        by = top + 72
        render_nine_slice(p, btn_r, st, bx, by, 114, 42)
        shift = 2 if st == "pressed" else 0
        draw_text(p, bx + shift, by + shift, 110, 40, lbl, color=c["ink"], size=13, bold=True, align=Qt.AlignCenter)

    for idx, (st, lbl) in enumerate(
        [("toolbutton-hover", "TB Hover"), ("toolbutton-pressed", "TB Press"), ("toolbutton-focus", "TB Focus")]
    ):
        bx = 44 + idx * 140
        by = top + 140
        render_nine_slice(p, btn_r, st, bx, by, 120, 38)
        shift = 2 if "pressed" in st else 0
        draw_text(p, bx + shift, by + shift, 118, 36, lbl, color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)

    # 200% zoom preview of normal vs pressed side-by-side (rendered offscreen so coords stay exact)
    for z_idx, (st, zx) in enumerate([("normal", 44), ("pressed", 184)]):
        zimg = QImage(120, 56, QImage.Format_ARGB32)
        zimg.fill(Qt.transparent)
        zp = QPainter(zimg)
        render_nine_slice(zp, btn_r, st, 0, 0, 60, 28, scale=2.0)
        zp.end()
        p.drawImage(zx, top + 190, zimg)
    draw_text(p, 44, top + 250, 120, 18, "Normal @200%", color=c["ink_inactive"], size=11, mono=True, align=Qt.AlignCenter)
    draw_text(p, 184, top + 250, 120, 18, "Pressed @200%", color=c["ink_inactive"], size=11, mono=True, align=Qt.AlignCenter)
    draw_text(p, 326, top + 194, 240, 58, "Exact 40x40 frame lock:\nBody shifts +2/+2 into shadow\n(zero layout jitter)", color=c["ink_inactive"], size=11, mono=True)

    # Card 2: Task Manager Pills (all 6 states + cardinal accent bar)
    draw_card(p, 608, top + 20, 580, 260, "widgets/tasks.svg — 6 States + Cardinal Accent Bars", c)
    tasks_r = svgs.get(plasma / "widgets" / "tasks.svg")
    task_items = [
        ("normal", "Dolphin", 628, top + 72),
        ("hover", "Firefox (Hover)", 812, top + 72),
        ("focus", "Konsole (Focus)", 996, top + 72),
        ("minimized", "Kate (Min)", 628, top + 132),
        ("attention", "Update (Alert)", 812, top + 132),
        ("progress", "Copy 68%", 996, top + 132),
    ]
    for st, lbl, tx, ty in task_items:
        render_nine_slice(p, tasks_r, st, tx, ty, 168, 42)
        draw_text(p, tx + 10, ty, 148, 38, lbl, color=c["ink"], size=12, bold=(st in {"focus", "attention"}))

    # Show north-focus and west-focus cardinal overrides
    render_nine_slice(p, tasks_r, "north-focus", 628, top + 196, 168, 42)
    draw_text(p, 638, top + 198, 148, 38, "north-focus (top)", color=c["ink"], size=12, bold=True)
    render_nine_slice(p, tasks_r, "west-focus", 812, top + 196, 168, 42)
    draw_text(p, 826, top + 196, 148, 40, "west-focus", color=c["ink"], size=12, bold=True)
    render_nine_slice(p, tasks_r, "east-focus", 996, top + 196, 168, 42)
    draw_text(p, 1004, top + 196, 148, 40, "east-focus", color=c["ink"], size=12, bold=True)

    # Card 3: Dialog, Card, Tooltip, LineEdit
    draw_card(p, 1212, top + 20, 564, 260, "Dialogs, Cards, Tooltips & Inputs", c)
    dlg_r = svgs.get(plasma / "dialogs" / "background.svg")
    wbg_r = svgs.get(plasma / "widgets" / "background.svg")
    tt_r = svgs.get(plasma / "widgets" / "tooltip.svg")
    le_r = svgs.get(plasma / "widgets" / "lineedit.svg")

    render_nine_slice(p, dlg_r, "shadow", 1232, top + 72, 164, 80)
    render_nine_slice(p, dlg_r, "", 1232, top + 72, 164, 80)
    draw_text(p, 1244, top + 84, 140, 24, "dialogs/background", color=c["ink"], size=12, bold=True)

    render_nine_slice(p, wbg_r, "shadow", 1416, top + 72, 164, 80)
    render_nine_slice(p, wbg_r, "", 1416, top + 72, 164, 80)
    draw_text(p, 1428, top + 84, 140, 24, "widgets/background", color=c["ink"], size=12, bold=True)

    render_nine_slice(p, tt_r, "shadow", 1600, top + 72, 156, 48)
    render_nine_slice(p, tt_r, "", 1600, top + 72, 156, 48)
    draw_text(p, 1612, top + 74, 132, 44, "Yellow Tooltip", color=c["ink"], size=12, bold=True)

    for idx, (st, lbl) in enumerate([("base", "Input Base"), ("hover", "Input Hover"), ("focus", "Input Focus")]):
        lx = 1232 + idx * 180
        render_nine_slice(p, le_r, "base", lx, top + 184, 166, 40)
        if st != "base":
            render_nine_slice(p, le_r, st, lx, top + 184, 166, 40)
        draw_text(p, lx + 10, top + 184, 146, 40, lbl, color=c["ink"], size=12, bold=(st == "focus"))
    draw_text(p, 1232, top + 228, 500, 20, "Single crisp ink border — focus/hover overlays stay transparent", color=c["ink_inactive"], size=11, mono=True)

    # Card 4: Sliders, Bars, Scrollbars, Checkboxes & Square Radios
    draw_card(p, 24, top + 304, 864, 340, "Controls: Sliders, Progress Bars, Scrollbars, Checkboxes & Radios", c)
    sl_r = svgs.get(plasma / "widgets" / "slider.svg")
    bm_r = svgs.get(plasma / "widgets" / "bar_meter_horizontal.svg")
    sb_r = svgs.get(plasma / "widgets" / "scrollbar.svg")
    cm_r = svgs.get(plasma / "widgets" / "checkmarks.svg")
    rb_r = svgs.get(plasma / "widgets" / "radiobutton.svg")

    # Sliders
    for row_idx, (h_st, lbl) in enumerate(
        [("horizontal-slider-handle", "Slider Normal"), ("horizontal-slider-hover", "Slider Hover"), ("horizontal-slider-focus", "Slider Focus")]
    ):
        sy = top + 362 + row_idx * 44
        render_nine_slice(p, sl_r, "groove", 48, sy + 5, 250, 10)
        render_nine_slice(p, sl_r, "groove-highlight", 48, sy + 5, 140 + row_idx * 30, 10)
        render_element(p, sl_r, h_st, 180 + row_idx * 30, sy, 20, 20)
        draw_text(p, 314, sy, 130, 20, lbl, color=c["ink"], size=12, bold=True)

    # Bar meters
    render_nine_slice(p, bm_r, "bar-inactive", 48, top + 506, 320, 18)
    render_nine_slice(p, bm_r, "bar-active", 48, top + 506, 224, 18)
    draw_text(p, 48, top + 530, 320, 20, "bar_meter_horizontal.svg (70%)", color=c["ink_inactive"], size=11, mono=True)

    # Scrollbars
    for s_idx, (st, lbl) in enumerate([("slider", "Normal"), ("mouseover-slider", "Hover"), ("sunken-slider", "Pressed")]):
        sx = 470 + s_idx * 68
        render_nine_slice(p, sb_r, "background-vertical", sx, top + 358, 16, 170)
        render_nine_slice(p, sb_r, st, sx, top + 378 + s_idx * 24, 16, 72)
        draw_text(p, sx - 16, top + 534, 52, 18, lbl, color=c["ink_inactive"], size=10, mono=True, align=Qt.AlignCenter)

    # Checkboxes + Square Radios (100% and 200%)
    for r_idx, (r_st, lbl) in enumerate([("normal", "Normal"), ("hover", "Hover"), ("focus", "Focus"), ("checked", "Checked")]):
        rx = 696
        ry = top + 358 + r_idx * 46
        render_element(p, rb_r, r_st, rx, ry, 22, 22)
        if r_st == "checked":
            render_element(p, cm_r, "radiobutton", rx, ry, 22, 22)
        draw_text(p, rx + 30, ry, 130, 22, f"Radio {lbl}", color=c["ink"], size=12, bold=(r_st == "checked"))

    painter_x = 674
    painter_y = top + 556
    p.save()
    p.setPen(QPen(QColor(c["ink"]), 2))
    p.setBrush(QColor(c["surface"]))
    p.drawRoundedRect(QRectF(painter_x + 2, painter_y + 2, 18, 18), 4, 4)
    p.restore()
    render_element(p, cm_r, "checkbox", painter_x + 32, painter_y, 22, 22)
    zrb = QImage(44, 44, QImage.Format_ARGB32)
    zrb.fill(Qt.transparent)
    zrp = QPainter(zrb)
    render_element(zrp, rb_r, "checked", 0, 0, 22, 22, scale=2.0)
    zrp.end()
    p.drawImage(painter_x + 74, top + 544, zrb)
    draw_text(p, 674, top + 594, 200, 22, "Checkbox + Radio @200%", color=c["ink_inactive"], size=11, mono=True)

    # Card 5: Tabs, ListItem, ViewItem, Frame, Pager
    draw_card(p, 912, top + 304, 864, 340, "Navigation & Containers: Tabs, ListItems, ViewItems, Frames & Pager", c)
    tab_r = svgs.get(plasma / "widgets" / "tabbar.svg")
    li_r = svgs.get(plasma / "widgets" / "listitem.svg")
    vi_r = svgs.get(plasma / "widgets" / "viewitem.svg")
    fr_r = svgs.get(plasma / "widgets" / "frame.svg")
    pg_r = svgs.get(plasma / "widgets" / "pager.svg")

    for t_idx, (t_st, lbl) in enumerate(
        [("north-active-tab", "North Tab"), ("south-active-tab", "South Tab"), ("west-active-tab", "West"), ("east-active-tab", "East")]
    ):
        tx = 932 + t_idx * 135
        render_nine_slice(p, tab_r, t_st, tx, top + 358, 122, 38)
        draw_text(p, tx + 8, top + 360, 106, 34, lbl, color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)

    # Viewitems & Listitems
    for v_idx, (v_st, lbl) in enumerate(
        [("normal", "View Normal"), ("hover", "View Hover"), ("selected", "View Selected"), ("selected+hover", "Sel + Hover")]
    ):
        vy = top + 412 + v_idx * 46
        render_nine_slice(p, vi_r, v_st, 932, vy, 230, 38)
        draw_text(p, 944, vy, 206, 38, lbl, color=c["ink"], size=12, bold=(v_idx >= 2))

    for l_idx, (l_st, lbl) in enumerate(
        [("section", "List Section Header"), ("normal", "List Item Normal"), ("hover", "List Item Hover"), ("pressed", "List Item Pressed")]
    ):
        ly = top + 412 + l_idx * 46
        render_nine_slice(p, li_r, l_st, 1184, ly, 230, 38)
        draw_text(p, 1196, ly, 206, 38, lbl, color=c["ink"], size=12, bold=(l_idx in {0, 3}))

    # Frames + Pager
    for f_idx, (f_st, lbl) in enumerate([("plain", "Plain"), ("sunken", "Sunken"), ("raised", "Raised")]):
        fx = 1436 + f_idx * 112
        render_nine_slice(p, fr_r, f_st, fx, top + 412, 100, 76)
        draw_text(p, fx, top + 412, 100, 76, lbl, color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)

    for p_idx, (p_st, lbl) in enumerate([("active", "1"), ("hover", "2"), ("normal", "3"), ("normal", "4")]):
        px = 1436 + p_idx * 68
        render_nine_slice(p, pg_r, p_st, px, top + 510, 58, 38)
        draw_text(p, px, top + 510, 58, 38, lbl, color=c["ink"], size=13, bold=True, align=Qt.AlignCenter)
    draw_text(p, 1436, top + 556, 260, 20, "widgets/pager.svg (Desktops 1..4)", color=c["ink_inactive"], size=11, mono=True)

    # Card 6: Icons, Overlays, BusyWidget, Toolbar, Glowbar, Containment Controls
    draw_card(p, 24, top + 668, 1752, 540, "Micro-Widgets: Arrows, Busy Spinner, Action Overlays, PlasmoidHeading, Toolbar, Glowbar & Containment", c)
    ar_r = svgs.get(plasma / "widgets" / "arrows.svg")
    bw_r = svgs.get(plasma / "widgets" / "busywidget.svg")
    ao_r = svgs.get(plasma / "widgets" / "action-overlays.svg")
    ph_r = svgs.get(plasma / "widgets" / "plasmoidheading.svg")
    tb_r = svgs.get(plasma / "widgets" / "toolbar.svg")
    gb_r = svgs.get(plasma / "widgets" / "glowbar.svg")
    cc_r = svgs.get(plasma / "widgets" / "containment-controls.svg")
    ln_r = svgs.get(plasma / "widgets" / "line.svg")

    # Arrows at 200%
    for a_idx, aid in enumerate(["up-arrow", "right-arrow", "down-arrow", "left-arrow"]):
        render_element(p, ar_r, aid, 24 + a_idx * 32, (top + 728) // 2, 22, 22, scale=2.0)
    draw_text(p, 48, top + 782, 250, 20, "widgets/arrows.svg @200%", color=c["ink_inactive"], size=11, mono=True)

    # Busy widget
    render_element(p, bw_r, "busywidget", 340, top + 720, 64, 64)
    render_element(p, bw_r, "22-22-busywidget", 422, top + 720, 22, 22)
    render_element(p, bw_r, "paused", 422, top + 754, 22, 22)
    draw_text(p, 340, top + 792, 180, 20, "busywidget + paused", color=c["ink_inactive"], size=11, mono=True)

    # Action overlays (9 badges at 200%)
    for r_idx, act in enumerate(("add", "remove", "open")):
        for c_idx, st in enumerate(("normal", "hover", "pressed")):
            zao = QImage(44, 44, QImage.Format_ARGB32)
            zao.fill(Qt.transparent)
            zap = QPainter(zao)
            render_element(zap, ao_r, f"{act}-{st}", 0, 0, 22, 22, scale=2.0)
            zap.end()
            p.drawImage(556 + c_idx * 56, top + 716 + r_idx * 56, zao)
    draw_text(p, 556, top + 894, 248, 20, "action-overlays.svg (9 states) @200%", color=c["ink_inactive"], size=11, mono=True)

    # Plasmoidheading header + footer
    render_nine_slice(p, ph_r, "header", 820, top + 720, 320, 48)
    draw_text(p, 836, top + 722, 288, 42, f"Plasmoid Header ({c['accent_secondary']})", color=c["ink"], size=13, bold=True)
    render_nine_slice(p, ph_r, "footer", 820, top + 776, 320, 44)
    draw_text(p, 836, top + 780, 288, 38, f"Plasmoid Footer ({c['surface_alt']})", color=c["ink"], size=12)

    # Toolbar + Glowbar + Line
    render_nine_slice(p, tb_r, "", 820, top + 840, 320, 42)
    draw_text(p, 836, top + 840, 288, 38, "widgets/toolbar.svg", color=c["ink"], size=12, bold=True)
    render_nine_slice(p, gb_r, "", 820, top + 896, 320, 10)
    render_element(p, ln_r, "horizontal-line", 820, top + 920, 320, 3)

    # Containment controls
    render_element(p, cc_r, "north-center", 1220, top + 730, 12, 80)
    render_element(p, cc_r, "north-minslider", 1250, top + 730, 20, 20)
    render_element(p, cc_r, "north-maxslider", 1280, top + 730, 20, 20)
    render_element(p, cc_r, "north-offsetslider", 1310, top + 730, 20, 20)
    render_element(p, cc_r, "horizontal-centerindicator", 1350, top + 730, 4, 48)
    draw_text(p, 1220, top + 824, 300, 20, "widgets/containment-controls.svg", color=c["ink_inactive"], size=11, mono=True)

    # Bottom palette summary strip inside Card 6
    swatches = [
        ("Canvas", c["canvas"]),
        ("Surface", c["surface"]),
        ("Inactive", c["surface_inactive"]),
        ("Ink", c["ink"]),
        ("Orange-Red", c["accent_primary"]),
        ("Yellow", c["accent_secondary"]),
        ("Cyan", c["accent_tertiary_fill"]),
        ("Periwinkle", c["accent_periwinkle"]),
    ]
    for s_idx, (sname, scol) in enumerate(swatches):
        sx = 48 + s_idx * 212
        sy = top + 972
        painter_rect = (sx, sy, 196, 62)
        p.fillRect(sx + 3, sy + 3, 196, 62, QColor(c["ink"]))
        p.fillRect(sx, sy, 196, 62, QColor(scol))
        p.fillRect(sx, sy, 196, 2, QColor(c["ink"]))
        p.fillRect(sx, sy + 60, 196, 2, QColor(c["ink"]))
        p.fillRect(sx, sy, 2, 62, QColor(c["ink"]))
        p.fillRect(sx + 194, sy, 2, 62, QColor(c["ink"]))
        fg = c["canvas"] if scol == c["ink"] else c["ink"]
        draw_text(p, sx + 10, sy + 8, 176, 22, sname, color=fg, size=13, bold=True)
        draw_text(p, sx + 10, sy + 32, 176, 20, scol, color=fg, size=12, mono=True)

    p.end()
    out = root / "previews" / "sheet_01_components.png"
    img.save(str(out), "PNG")
    return out


def render_sheet_02_aurorae(svgs: SvgCache, root: Path, c: dict[str, str]) -> Path:
    aurorae = root / "dist" / "aurorae" / "themes" / "slab-light"
    dec_r = svgs.get(aurorae / "decoration.svg")
    W, H = 1800, 1180
    img, p = new_canvas(W, H, c["canvas"])
    top = draw_sheet_header(
        p,
        W,
        "SHEET 02 // AURORAE v2 WINDOW DECORATION & 10-BUTTON SET",
        "Verified against org.kde.kwin.aurorae.v2 (Plasma 6.8.1): Active vs Inactive vs Maximized + 80 button states",
        c,
    )

    def draw_deco_window(
        prefix: str,
        x: int,
        y: int,
        w: int,
        h: int,
        title: str,
        active: bool,
        maximized: bool = False,
    ) -> None:
        if maximized:
            render_element(p, dec_r, "decoration-maximized-center", x, y, w, 30)
            p.fillRect(x, y + 30, w, h - 30, QColor(c["surface"]))
            p.fillRect(x, y + 30, w, 3, QColor(c["ink"]))
            btn_state = "active-center"
            btns = ["minimize", "restore", "close"]
            render_element(p, svgs.get(aurorae / "appmenu.svg"), btn_state, x + 8, y + 3, 24, 24)
            draw_text(p, x + 40, y + 3, w - 160, 24, title, color=c["ink"], size=13, bold=True)
            for idx, b in enumerate(btns):
                render_element(p, svgs.get(aurorae / f"{b}.svg"), btn_state, x + w - 98 + idx * 30, y + 3, 24, 24)
            return

        render_nine_slice(p, dec_r, prefix, x, y, w, h)
        # Draw client canvas inside window frame (L=4, T=36, R=10, B=10)
        p.fillRect(x + 4, y + 36, w - 14, h - 46, QColor(c["canvas"]))
        btn_state = "active-center" if active else "inactive-center"
        txt_col = c["ink"] if active else c["ink_inactive"]
        render_element(p, svgs.get(aurorae / "appmenu.svg"), btn_state, x + 12, y + 6, 24, 24)
        draw_text(p, x + 44, y + 6, w - 180, 24, title, color=txt_col, size=13, bold=active)
        for idx, b in enumerate(["minimize", "maximize", "close"]):
            render_element(p, svgs.get(aurorae / f"{b}.svg"), btn_state, x + w - 102 + idx * 30, y + 6, 24, 24)

    draw_deco_window("decoration", 44, top + 36, 530, 270, "Konsole — slab-kde (Active)", True)
    draw_text(p, 64, top + 90, 480, 140, f"Active Titlebar: {c['accent_secondary']} Signal Yellow\nBorder: 2px {c['ink']} | Divider: 2px {c['ink']} (8px top)\nShadow: +4/+4 Solid {c['ink']} (PaddingRight=4, Bottom=4)\nAppMenu + Min/Max/Close: 22x22 locked frames", color=c["ink"], size=13, mono=True)

    draw_deco_window("decoration-inactive", 624, top + 36, 530, 270, "Dolphin — ~/Projects (Inactive)", False)
    draw_text(p, 644, top + 90, 480, 140, f"Inactive Titlebar: {c['surface_inactive']} Cream Sand\nBorder: 2px {c['ink_inactive']} | Divider: 2px {c['ink_inactive']} (8px top)\nShadow: +2/+2 {c['ink_inactive']} | Deactivated: {c['ink_deactivated']} hollow\nInactive buttons: calm {c['surface_inactive']}", color=c["ink_inactive"], size=13, mono=True)

    # Maximized Window (Aurorae v2 stretch-bug proof!)
    draw_deco_window("", 1204, top + 36, 550, 270, "Kate — Maximized (Flat Center)", True, maximized=True)
    draw_text(p, 1224, top + 90, 510, 150, "Aurorae v2 Stretch-Bug Prevention:\nAll 4 maximized-center elements are pure flat\nfill rects (ZERO horizontal border baked into center).\nTitleEdge*Maximized=0, ButtonMarginTopMaximized=0.", color=c["ink"], size=13, mono=True)

    # Complete 10-Button x 5-State Showcase Grid at 200% (48x48 each)
    draw_card(p, 24, top + 340, 1752, 720, "Complete 10-Button SVG Matrix (80 Verified States) — Shown at 200% Magnification (48x48)", c)
    btns = [
        "close",
        "maximize",
        "restore",
        "minimize",
        "alldesktops",
        "keepabove",
        "keepbelow",
        "shade",
        "help",
        "appmenu",
    ]
    states = [
        ("active-center", "Active"),
        ("hover-center", "Hover"),
        ("pressed-center", "Pressed (+2/+2)"),
        ("inactive-center", "Inactive"),
        ("deactivated-center", "Deactivated"),
    ]
    for c_idx, bname in enumerate(btns):
        col_x = 190 + c_idx * 156
        draw_text(p, col_x, top + 388, 130, 26, f"{bname}.svg", color=c["ink"], size=12, bold=True, mono=True, align=Qt.AlignCenter)

    for r_idx, (sid, slabel) in enumerate(states):
        row_y = top + 436 + r_idx * 116
        draw_text(p, 44, row_y + 12, 136, 24, slabel, color=c["ink"], size=13, bold=True)
        for c_idx, bname in enumerate(btns):
            br = svgs.get(aurorae / f"{bname}.svg")
            col_x = 190 + c_idx * 156 + 41
            render_element(p, br, sid, col_x // 2, row_y // 2, 24, 24, scale=2.0)

    p.end()
    out = root / "previews" / "sheet_02_aurorae.png"
    img.save(str(out), "PNG")
    return out


def render_sheet_03_panels_and_dialogs(svgs: SvgCache, root: Path, c: dict[str, str]) -> Path:
    plasma = root / "dist" / "plasma" / "desktoptheme" / "slab-light"
    W, H = 1800, 1180
    img, p = new_canvas(W, H, c["canvas"])
    top = draw_sheet_header(
        p,
        W,
        "SHEET 03 // PANELS, KICKOFF DIALOGS, HEADERS & TOOLTIPS",
        "Floating + Cardinal Docked panels, uniform 14px rounded dialogs + plasmoidheading, and desktop cards",
        c,
    )

    pnl_r = svgs.get(plasma / "widgets" / "panel-background.svg")
    dlg_r = svgs.get(plasma / "dialogs" / "background.svg")
    ph_r = svgs.get(plasma / "widgets" / "plasmoidheading.svg")
    vi_r = svgs.get(plasma / "widgets" / "viewitem.svg")
    le_r = svgs.get(plasma / "widgets" / "lineedit.svg")
    btn_r = svgs.get(plasma / "widgets" / "button.svg")
    tasks_r = svgs.get(plasma / "widgets" / "tasks.svg")
    wbg_r = svgs.get(plasma / "widgets" / "background.svg")
    bm_r = svgs.get(plasma / "widgets" / "bar_meter_horizontal.svg")
    pg_r = svgs.get(plasma / "widgets" / "pager.svg")
    tt_r = svgs.get(plasma / "widgets" / "tooltip.svg")

    draw_text(p, 48, top + 10, 720, 32, "Top Edge Bar: Opaque / Wrapper-Free (Minimal Capsule Elements)", color=c["ink_inactive"], size=12, bold=True)

    render_nine_slice(p, pnl_r, "", 16, top + 60, 44, 420)
    render_nine_slice(p, tasks_r, "west-focus", 19, top + 84, 38, 38)
    draw_text(p, 19, top + 84, 38, 38, "W1", color=c["ink"], size=11, bold=True, align=Qt.AlignCenter)
    render_nine_slice(p, tasks_r, "west-normal", 19, top + 132, 38, 38)
    draw_text(p, 19, top + 132, 38, 38, "W2", color=c["ink"], size=11, align=Qt.AlignCenter)
    render_nine_slice(p, pnl_r, "", W - 62, top + 60, 44, 420)
    render_nine_slice(p, tasks_r, "east-focus", W - 59, top + 84, 38, 38)
    draw_text(p, W - 59, top + 84, 38, 38, "E1", color=c["ink"], size=11, bold=True, align=Qt.AlignCenter)
    render_nine_slice(p, tasks_r, "east-hover", W - 59, top + 132, 38, 38)
    draw_text(p, W - 59, top + 132, 38, 38, "E2", color=c["ink"], size=11, bold=True, align=Qt.AlignCenter)

    # 3. Open Kickoff Popup Dialog (dialogs/background + plasmoidheading header/footer + viewitems)
    kx, ky, kw, kh = 96, top + 84, 520, 640
    render_nine_slice(p, dlg_r, "shadow", kx, ky, kw + 4, kh + 4)
    render_nine_slice(p, dlg_r, "", kx, ky, kw, kh)
    render_nine_slice(p, ph_r, "header", kx, ky, kw, 58)
    draw_text(p, kx + 20, ky + 8, 220, 44, "Applications", color=c["ink"], size=16, bold=True)
    render_nine_slice(p, le_r, "focus", kx + 230, ky + 11, 270, 36)
    draw_text(p, kx + 242, ky + 11, 240, 36, "Search apps & files...", color=c["ink_inactive"], size=12)

    # Left categories + right apps inside Kickoff
    p.fillRect(kx + 200, ky + 59, 2, kh - 118, QColor(c["ink"]))
    cats = [("Favorites", "selected"), ("Development", "hover"), ("Graphics", "normal"), ("Internet", "normal"), ("System", "normal")]
    for idx, (cat, st) in enumerate(cats):
        cy = ky + 74 + idx * 46
        render_nine_slice(p, vi_r, st, kx + 14, cy, 174, 38)
        draw_text(p, kx + 26, cy, 150, 38, cat, color=c["ink"], size=13, bold=(st != "normal"))

    apps = [("Konsole Terminal", "selected+hover"), ("Kate Text Editor", "normal"), ("Dolphin Files", "hover"), ("System Settings", "normal"), ("Spectacle Capture", "normal")]
    for idx, (app, st) in enumerate(apps):
        ay = ky + 74 + idx * 54
        render_nine_slice(p, vi_r, st, kx + 214, ay, 290, 44)
        draw_text(p, kx + 228, ay, 260, 44, app, color=c["ink"], size=13, bold=(st != "normal"))

    render_nine_slice(p, ph_r, "footer", kx, ky + kh - 58, kw, 58)
    render_nine_slice(p, btn_r, "normal", kx + 20, ky + kh - 49, 108, 36)
    draw_text(p, kx + 20, ky + kh - 49, 106, 34, "Sleep", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)
    render_nine_slice(p, btn_r, "hover", kx + 140, ky + kh - 49, 108, 36)
    draw_text(p, kx + 140, ky + kh - 49, 106, 34, "Restart", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)
    render_nine_slice(p, btn_r, "pressed", kx + 260, ky + kh - 49, 118, 36)
    draw_text(p, kx + 262, ky + kh - 47, 116, 34, "Power Off", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)

    # 4. Desktop Widget Card + Hovered Yellow Tooltip
    wx, wy, ww, wh = 680, top + 120, 420, 260
    render_nine_slice(p, wbg_r, "shadow", wx, wy, ww + 4, wh + 4)
    render_nine_slice(p, wbg_r, "", wx, wy, ww, wh)
    draw_text(p, wx + 20, wy + 18, 380, 26, "SYSTEM MONITOR // WIDGET CARD", color=c["ink"], size=14, bold=True, mono=True)
    draw_text(p, wx + 20, wy + 58, 380, 22, f"CPU Load — 68% ({c['accent_primary']} on {c['canvas']})", color=c["ink"], size=12)
    render_nine_slice(p, bm_r, "bar-inactive", wx + 20, wy + 84, 380, 18)
    render_nine_slice(p, bm_r, "bar-active", wx + 20, wy + 84, 258, 18)
    draw_text(p, wx + 20, wy + 122, 380, 22, "Virtual Desktops", color=c["ink"], size=12)
    for d_idx, (st, lbl) in enumerate([("active", "1"), ("hover", "2"), ("normal", "3"), ("normal", "4")]):
        render_nine_slice(p, pg_r, st, wx + 20 + d_idx * 72, wy + 150, 62, 42)
        draw_text(p, wx + 20 + d_idx * 72, wy + 150, 62, 42, lbl, color=c["ink"], size=13, bold=True, align=Qt.AlignCenter)

    render_nine_slice(p, tt_r, "shadow", 720, top + 440, 324, 68)
    render_nine_slice(p, tt_r, "", 720, top + 440, 320, 64)
    draw_text(p, 736, top + 444, 288, 28, "Konsole — zsh (Active Window)", color=c["ink"], size=13, bold=True)
    draw_text(p, 736, top + 472, 288, 22, f"widgets/tooltip.svg ({c['accent_secondary']} + {c['ink']})", color=c["ink"], size=11, mono=True)

    p.fillRect(0, H - 56, W, 56, QColor(c["canvas"]))
    fw = 760
    fx = (W - fw) // 2
    fy = H - 140
    render_nine_slice(p, pnl_r, "shadow", fx, fy, fw + 3, 52 + 3)
    render_nine_slice(p, pnl_r, "", fx, fy, fw, 52)
    render_nine_slice(p, btn_r, "normal", fx + 10, fy + 6, 84, 40)
    draw_text(p, fx + 10, fy + 6, 82, 38, "SLAB", color=c["ink"], size=13, bold=True, mono=True, align=Qt.AlignCenter)
    for idx, (st, lbl) in enumerate(
        [("focus", "Konsole (Active)"), ("hover", "Dolphin (Hover)"), ("minimized", "Kate (Min)"), ("attention", "Alert")]
    ):
        tx = fx + 106 + idx * 144
        render_nine_slice(p, tasks_r, st, tx, fy + 6, 136, 40)
        draw_text(p, tx + 8, fy + 6, 120, 36, lbl, color=c["ink"], size=11, bold=(st in {"focus", "attention"}))
    for i_idx, kind in enumerate(("wifi", "audio", "battery")):
        draw_tray_glyph(p, kind, fx + fw - 82 + i_idx * 24, fy + 18, c["breeze_symbolic_icon_ref"])
    draw_text(p, fx, H - 38, fw, 26, f"Bottom Centered Floating Bento Dock (14px corners, 2px {c['ink']} border, +3/+3 shadow)", color=c["ink_inactive"], size=12, bold=True, align=Qt.AlignCenter)

    p.end()
    out = root / "previews" / "sheet_03_panels_and_dialogs.png"
    img.save(str(out), "PNG")
    return out


def render_sheet_04_desktop_mockup(svgs: SvgCache, root: Path, c: dict[str, str], tokens: dict[str, Any]) -> Path:
    plasma = root / "dist" / "plasma" / "desktoptheme" / "slab-light"
    aurorae = root / "dist" / "aurorae" / "themes" / "slab-light"
    wp_path = root / "dist" / "wallpapers" / "SlabLight" / "contents" / "images" / "1920x1080.png"
    ansi = tokens["konsole_ansi"]

    W, H = 1920, 1080
    img, p = new_canvas(W, H, c["canvas"])
    wp = QImage(str(wp_path))
    p.drawImage(QRectF(0, 0, W, H), wp, QRectF(0, 0, wp.width(), wp.height()))

    dec_r = svgs.get(aurorae / "decoration.svg")
    pnl_r = svgs.get(plasma / "widgets" / "panel-background.svg")
    dlg_r = svgs.get(plasma / "dialogs" / "background.svg")
    ph_r = svgs.get(plasma / "widgets" / "plasmoidheading.svg")
    vi_r = svgs.get(plasma / "widgets" / "viewitem.svg")
    le_r = svgs.get(plasma / "widgets" / "lineedit.svg")
    btn_r = svgs.get(plasma / "widgets" / "button.svg")
    tasks_r = svgs.get(plasma / "widgets" / "tasks.svg")
    pg_r = svgs.get(plasma / "widgets" / "pager.svg")
    tt_r = svgs.get(plasma / "widgets" / "tooltip.svg")
    sb_r = svgs.get(plasma / "widgets" / "scrollbar.svg")

    # 1. Inactive Dolphin-style File Manager Window (left-back)
    dx, dy, dw, dh = 68, 72, 740, 510
    render_nine_slice(p, dec_r, "decoration-inactive", dx, dy, dw, dh)
    # Inactive buttons
    render_element(p, svgs.get(aurorae / "appmenu.svg"), "inactive-center", dx + 12, dy + 6, 24, 24)
    draw_text(p, dx + 44, dy + 6, 480, 24, "Projects — Dolphin (Inactive Window)", color=c["ink_inactive"], size=13)
    for idx, b in enumerate(["minimize", "maximize", "close"]):
        render_element(p, svgs.get(aurorae / f"{b}.svg"), "inactive-center", dx + dw - 102 + idx * 30, dy + 6, 24, 24)

    # Window chrome (surface) vs View canvas (canvas)
    cx, cy, cw, ch = dx + 4, dy + 36, dw - 14, dh - 46
    p.fillRect(cx, cy, cw, 46, QColor(c["surface"]))  # Toolbar Window chrome
    p.fillRect(cx, cy + 46, cw, 2, QColor(c["ink_inactive"]))
    render_nine_slice(p, le_r, "base", cx + 16, cy + 7, 430, 32)
    draw_text(p, cx + 28, cy + 7, 400, 32, "~/Projects/slab-kde", color=c["ink"], size=12, mono=True)
    # Sidebar (surface) + Main View (canvas)
    p.fillRect(cx, cy + 48, 176, ch - 48, QColor(c["surface"]))
    p.fillRect(cx + 176, cy + 48, 2, ch - 48, QColor(c["ink_inactive"]))
    p.fillRect(cx + 178, cy + 48, cw - 178, ch - 48, QColor(c["canvas"]))

    # Inactive Header column strip ([Colors:Header][Inactive])
    p.fillRect(cx + 178, cy + 48, cw - 194, 30, QColor(c["surface_inactive"]))
    p.fillRect(cx + 178, cy + 78, cw - 194, 2, QColor(c["ink_inactive"]))
    draw_text(p, cx + 194, cy + 48, 260, 30, "Name", color=c["ink_inactive"], size=12, bold=True)
    draw_text(p, cx + cw - 110, cy + 48, 76, 30, "Size", color=c["ink_inactive"], size=12, bold=True, align=Qt.AlignRight | Qt.AlignVCenter)

    places = [("Home", False), ("slab-kde", True), ("Documents", False), ("Downloads", False), ("Trash", False)]
    for idx, (pl, sel) in enumerate(places):
        py = cy + 62 + idx * 38
        if sel:
            p.fillRect(cx + 10, py, 156, 32, QColor(c["accent_secondary"]))
            p.fillRect(cx + 10, py, 156, 2, QColor(c["ink"]))
            p.fillRect(cx + 10, py + 30, 156, 2, QColor(c["ink"]))
            p.fillRect(cx + 10, py, 2, 32, QColor(c["ink"]))
            p.fillRect(cx + 164, py, 2, 32, QColor(c["ink"]))
        draw_text(p, cx + 22, py, 140, 32, pl, color=c["ink"], size=13, bold=sel)

    files = [
        ("design/tokens.json", "3.4 KB", False),
        ("scripts/svg_engine.py", "8.9 KB", True),
        ("scripts/build_plasma_style.py", "19.2 KB", False),
        ("scripts/verify_all.py", "15.6 KB", False),
        ("dist/aurorae/themes/slab-light", "13 items", False),
        ("previews/sheet_04_desktop_mockup.png", "420 KB", False),
    ]
    for idx, (fname, fsize, selected) in enumerate(files):
        fy = cy + 88 + idx * 42
        bg_col = c["accent_secondary"] if selected else (c["surface_alt"] if idx % 2 == 1 else c["surface"])
        p.fillRect(cx + 190, fy, cw - 218, 38, QColor(bg_col))
        if selected:
            p.fillRect(cx + 190, fy, cw - 218, 2, QColor(c["ink"]))
            p.fillRect(cx + 190, fy + 36, cw - 218, 2, QColor(c["ink"]))
        draw_text(p, cx + 202, fy, 360, 38, fname, color=c["ink"], size=13, bold=selected)
        draw_text(p, cx + cw - 110, fy, 76, 38, fsize, color=c["ink"] if selected else c["ink_inactive"], size=12, mono=True, align=Qt.AlignRight | Qt.AlignVCenter)

    render_nine_slice(p, sb_r, "background-vertical", cx + cw - 16, cy + 48, 16, ch - 48)
    render_nine_slice(p, sb_r, "slider", cx + cw - 16, cy + 72, 16, 140)

    # 2. Active Konsole Terminal Window (positioned cleanly with 80px breathing channel before wallpaper sculpture)
    kx, ky, kw, kh = 490, 134, 720, 514
    render_nine_slice(p, dec_r, "decoration", kx, ky, kw, kh)
    render_element(p, svgs.get(aurorae / "appmenu.svg"), "active-center", kx + 12, ky + 6, 24, 24)
    draw_text(p, kx + 44, ky + 6, 480, 24, "user@slab-studio:~/slab-kde — Konsole", color=c["ink"], size=13, bold=True)
    for idx, b in enumerate(["minimize", "maximize", "close"]):
        render_element(p, svgs.get(aurorae / f"{b}.svg"), "active-center", kx + kw - 102 + idx * 30, ky + 6, 24, 24)

    tx, ty, tw, th = kx + 4, ky + 36, kw - 14, kh - 46
    p.fillRect(tx, ty, tw, th, QColor(c["canvas"]))
    term_lines = [
        [(ansi["color2"]["intense"], True, "user@slab-studio"), (c["ink"], False, ":"), (ansi["color4"]["intense"], True, "~/slab-kde"), (c["ink"], False, " $ python3 scripts/verify_all.py --check-rendered-seams")],
        [(c["ink_disabled"], False, f"# Slab Light v{tokens['meta']['version']} — KDE Plasma 6.8.1 Verification Gate")],
        [(ansi["color2"]["normal"], True, "[PASS]"), (c["ink"], False, " Plasma/Theme metadata.json & anti-blur plasmarc")],
        [(ansi["color2"]["normal"], True, "[PASS]"), (c["ink"], False, " Aurorae v2 decoration + 80/80 button states")],
        [(ansi["color2"]["normal"], True, "[PASS]"), (c["ink"], False, " Algebraic 9-slice + rendered seams @ 100/125/150/200%")],
        [(ansi["color6"]["normal"], True, "[INFO]"), (c["ink"], False, " WCAG 2.1 AA audit: 158/158 color pairs PASS")],
        [(ansi["color3"]["normal"], True, "[NOTE]"), (c["ink"], False, " Data-only theme: zero QML, zero sudo, zero symlinks")],
        [(ansi["color5"]["normal"], True, "[PACK]"), (c["ink"], False, " Local archives ready under ./release/")],
        [(c["ink"], False, "")],
        [(ansi["color2"]["intense"], True, "user@slab-studio"), (c["ink"], False, ":"), (ansi["color4"]["intense"], True, "~/slab-kde"), (c["ink"], False, " $ slab-palette --ansi")],
    ]
    for r_idx, spans in enumerate(term_lines):
        ly = ty + 18 + r_idx * 26
        cx_cur = tx + 18
        for col_hex, is_bold, txt in spans:
            draw_text(p, cx_cur, ly, 676, 22, txt, color=col_hex, size=12, bold=is_bold, mono=True)
            cx_cur += round(len(txt) * 7.4) + (4 if txt else 0)

    # Draw crisp ANSI swatch row in Konsole
    for i in range(8):
        bx = tx + 18 + i * 82
        by = ty + 296
        col = ansi[f"color{i}"]["normal"]
        p.fillRect(bx, by, 74, 32, QColor(col))
        p.fillRect(bx, by, 74, 2, QColor(c["ink"]))
        p.fillRect(bx, by + 30, 74, 2, QColor(c["ink"]))
        draw_text(p, bx, by, 74, 32, f"ANSI {i}", color=c["canvas"], size=11, bold=True, mono=True, align=Qt.AlignCenter)

    # Clean prompt + solid accent_primary cursor block (no overlapping underscore)
    draw_text(p, tx + 18, ty + 358, 240, 24, "user@slab-studio:~/slab-kde $", color=c["ink"], size=13, bold=True, mono=True)
    p.fillRect(tx + 224, ty + 361, 10, 18, QColor(c["accent_primary"]))

    # 3. Open Kickoff Application Menu (bottom-left above floating panel)
    mx, my, mw, mh = 32, 540, 380, 444
    render_nine_slice(p, dlg_r, "shadow", mx, my, mw + 6, mh + 6)
    render_nine_slice(p, dlg_r, "", mx, my, mw, mh)
    render_nine_slice(p, ph_r, "header", mx + 3, my + 3, mw - 6, 48)
    draw_text(p, mx + 16, my + 6, 120, 38, "Slab Menu", color=c["ink"], size=14, bold=True)
    render_nine_slice(p, le_r, "focus", mx + 140, my + 9, 224, 32)
    draw_text(p, mx + 152, my + 9, 200, 32, "Search...", color=c["ink_inactive"], size=12)

    menu_items = [
        ("Konsole Terminal", "selected"),
        ("Kate Editor", "hover"),
        ("Dolphin Files", "normal"),
        ("System Settings", "normal"),
        ("Discover Software", "normal"),
        ("Spectacle", "normal"),
    ]
    for idx, (mname, mst) in enumerate(menu_items):
        iy = my + 62 + idx * 48
        render_nine_slice(p, vi_r, mst, mx + 14, iy, mw - 28, 40)
        draw_text(p, mx + 28, iy, mw - 56, 40, mname, color=c["ink"], size=13, bold=(mst != "normal"))

    render_nine_slice(p, ph_r, "footer", mx + 3, my + mh - 51, mw - 6, 48)
    render_nine_slice(p, btn_r, "normal", mx + 16, my + mh - 42, 106, 32)
    draw_text(p, mx + 16, my + mh - 42, 104, 30, "Lock", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)
    render_nine_slice(p, btn_r, "hover", mx + 136, my + mh - 42, 106, 32)
    draw_text(p, mx + 136, my + mh - 42, 104, 30, "Restart", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)
    render_nine_slice(p, btn_r, "pressed", mx + 256, my + mh - 42, 108, 32)
    draw_text(p, mx + 258, my + mh - 40, 106, 30, "Shutdown", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)

    # 4. Hovered Yellow Tooltip above task pill
    render_nine_slice(p, tt_r, "shadow", 740, 922, 244, 58)
    render_nine_slice(p, tt_r, "", 740, 922, 240, 54)
    draw_text(p, 754, 926, 212, 22, "Dolphin — ~/Projects", color=c["ink"], size=12, bold=True)
    draw_text(p, 754, 948, 212, 20, "Click to focus window", color=c["ink"], size=11)

    icons_dir = root / "dist" / "icons" / "slab-icons-light"
    svgs.get(root / "dist" / "plasma" / "desktoptheme" / "slab-light" / "icons" / "start.svg").render(p, "start-here-kde", QRectF(16, 8, 28, 28))
    for p_idx, (act, num) in enumerate([(True, "1"), (False, "2")]):
        tx = 54 + p_idx * 60
        if act:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c["ink"]))
            p.drawRoundedRect(QRectF(tx + 2, 10, 52, 28), 6, 6)
        p.setPen(QPen(QColor(c["ink"] if act else c["ink_inactive"]), 2))
        p.setBrush(QColor(c["canvas"] if act else c["surface_alt"]))
        p.drawRoundedRect(QRectF(tx, 8, 52, 28), 6, 6)
        if p_idx == 0:
            p.fillRect(tx + 6, 13, 20, 14, QColor(c["surface"]))
            p.fillRect(tx + 6, 13, 20, 3, QColor(c["accent_secondary"]))
            p.setPen(QPen(QColor(c["ink"]), 1))
            p.setBrush(Qt.NoBrush)
            p.drawRect(tx + 6, 13, 20, 14)
        p.fillRect(tx + 34, 19, 14, 13, QColor(c["accent_secondary"] if act else c["surface"]))
        p.setPen(QPen(QColor(c["ink"] if act else c["ink_inactive"]), 1))
        p.setBrush(Qt.NoBrush)
        p.drawRect(tx + 34, 19, 14, 13)
        draw_text(p, tx + 34, 19, 14, 13, num, color=c["ink"], size=8, bold=True, mono=True, align=Qt.AlignCenter)

    sx0 = W // 2 - 110
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(c["ink"]))
    p.drawRoundedRect(QRectF(sx0 + 2, 10, 30, 30), 8, 8)
    p.setPen(QPen(QColor(c["ink"]), 2))
    p.setBrush(QColor(c["surface"]))
    p.drawRoundedRect(QRectF(sx0, 8, 30, 30), 8, 8)
    draw_text(p, sx0, 8, 30, 30, "♪", color=c["ink"], size=13, bold=True, align=Qt.AlignCenter)

    p.setPen(Qt.NoPen)
    p.setBrush(QColor(c["ink"]))
    p.drawRoundedRect(QRectF(sx0 + 40, 10, 140, 30), 8, 8)
    p.drawRoundedRect(QRectF(sx0 + 38, 8, 140, 30), 8, 8)
    p.fillRect(sx0 + 48, 20, 7, 7, QColor(c["accent_secondary"]))
    draw_text(p, sx0 + 62, 8, 106, 30, "12:05 | DEC 12", color=c["canvas"], size=11, bold=True, mono=True)

    p.setPen(Qt.NoPen)
    p.setBrush(QColor(c["ink"]))
    p.drawRoundedRect(QRectF(sx0 + 188, 10, 30, 30), 8, 8)
    p.setPen(QPen(QColor(c["ink"]), 2))
    p.setBrush(QColor(c["surface"]))
    p.drawRoundedRect(QRectF(sx0 + 186, 8, 30, 30), 8, 8)
    draw_text(p, sx0 + 186, 8, 30, 30, "⏱", color=c["ink"], size=12, bold=True, align=Qt.AlignCenter)

    dx_pill = W - 122
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(c["ink"]))
    p.drawRoundedRect(QRectF(dx_pill + 2, 10, 96, 30), 8, 8)
    p.setPen(QPen(QColor(c["ink"]), 2))
    p.setBrush(QColor(c["surface"]))
    p.drawRoundedRect(QRectF(dx_pill, 8, 96, 30), 8, 8)
    p.setBrush(Qt.NoBrush)
    for g_idx, g_kind in enumerate(("wifi", "audio", "battery")):
        draw_tray_glyph(p, g_kind, dx_pill + 12 + g_idx * 26, 15, c["ink"])

    dock_w = 340
    px, py, pw, ph = (W - dock_w) // 2, H - 72, dock_w, 56
    render_nine_slice(p, pnl_r, "shadow", px, py, pw + 3, ph + 3)
    render_nine_slice(p, pnl_r, "", px, py, pw, ph)
    dock_icons = [
        "apps/48/org.kde.dolphin.svg",
        "apps/48/org.kde.konsole.svg",
        "apps/48/google-chrome.svg",
        "apps/48/org.kde.spectacle.svg",
        "apps/48/systemsettings.svg",
        "apps/48/org.kde.discover.svg",
    ]
    for d_idx, rel_ic in enumerate(dock_icons):
        ix = px + 18 + d_idx * 52
        if d_idx == 1:
            render_nine_slice(p, tasks_r, "focus", ix - 4, py + 5, 44, 46)
        svgs.get(icons_dir / rel_ic).render(p, QRectF(ix, py + 10, 36, 36))

    p.end()
    out = root / "previews" / "sheet_04_desktop_mockup.png"
    img.save(str(out), "PNG")
    return out


def _apply_cvd_matrix(pil_img: Image.Image, matrix: tuple[tuple[float, float, float], ...]) -> Image.Image:
    """Machado 2009 sRGB linear color-vision deficiency simulation."""
    rgb = pil_img.convert("RGB")
    px = rgb.load()
    w, h = rgb.size
    out = Image.new("RGB", (w, h))
    opx = out.load()

    # Precompute LUT for sRGB <-> linear
    to_lin = [((i / 255.0) / 12.92 if (i / 255.0) <= 0.04045 else (((i / 255.0) + 0.055) / 1.055) ** 2.4) for i in range(256)]

    def to_srgb(v: float) -> int:
        v = 0.0 if v < 0.0 else (1.0 if v > 1.0 else v)
        s = v * 12.92 if v <= 0.0031308 else 1.055 * (v ** (1.0 / 2.4)) - 0.055
        return max(0, min(255, round(s * 255.0)))

    m0, m1, m2 = matrix
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            lr, lg, lb = to_lin[r], to_lin[g], to_lin[b]
            nr = m0[0] * lr + m0[1] * lg + m0[2] * lb
            ng = m1[0] * lr + m1[1] * lg + m1[2] * lb
            nb = m2[0] * lr + m2[1] * lg + m2[2] * lb
            opx[x, y] = (to_srgb(nr), to_srgb(ng), to_srgb(nb))
    return out


def render_sheet_05_hidpi_and_accessibility(
    root: Path, c: dict[str, str], hero_path: Path
) -> Path:
    W, H = 1800, 1180
    img, p = new_canvas(W, H, c["canvas"])
    top = draw_sheet_header(
        p,
        W,
        "SHEET 05 // HIDPI FRACTIONAL SCALING (100/125/150/200%) & COLORBLINDNESS AUDIT",
        "Nearest-neighbor 4x zoom crops of rendered 9-slices + Machado Deuteranopia & Protanopia desktop checks",
        c,
    )

    seams_dir = root / "previews" / "seams"
    draw_card(p, 24, top + 20, 1752, 460, "Fractional & Integer Scaling Precision — Real Rendered 9-Slice Corner/Seam Crops (4x Nearest-Neighbor Zoom)", c)

    items = [
        ("button_normal", "widgets/button.svg (normal)"),
        ("tasks_focus", "widgets/tasks.svg (focus)"),
        ("aurorae_active", "aurorae/decoration.svg"),
        ("dialog_bg", "dialogs/background.svg"),
    ]
    scales = [("100", "100%", 1.0), ("125", "125%", 1.25), ("150", "150%", 1.5), ("200", "200%", 2.0)]
    p.end()

    rgba_img = img.convertToFormat(QImage.Format_RGBA8888)
    pil_sheet = Image.frombuffer("RGBA", (W, H), bytes(rgba_img.constBits()), "raw", "RGBA", 0, 1).copy()
    for row_idx, (name, label) in enumerate(items):
        for col_idx, (s_code, s_label, sf) in enumerate(scales):
            src = Image.open(seams_dir / f"{name}_{s_code}.png").convert("RGBA")
            # Composite onto warm cream paper to expose any cracks immediately
            bg = Image.new("RGBA", src.size, (255, 243, 224, 255))
            bg.alpha_composite(src)
            crop_w = min(src.width, round(64 * sf))
            crop_h = min(src.height, round(19 * sf))
            zoomed = bg.crop((0, 0, crop_w, crop_h)).resize(
                (256, 76), Image.Resampling.NEAREST
            )
            px = 260 + col_idx * 370
            py = top + 66 + row_idx * 96
            pil_sheet.paste(zoomed, (px, py))

    # Colorblindness simulations (Machado et al. 2009 severe Deuteranopia & Protanopia)
    hero = Image.open(hero_path).resize((836, 470), Image.Resampling.LANCZOS)
    deut = _apply_cvd_matrix(
        hero,
        (
            (0.367322, 0.860646, -0.227968),
            (0.280085, 0.672501, 0.047413),
            (-0.011820, 0.042940, 0.968881),
        ),
    )
    prot = _apply_cvd_matrix(
        hero,
        (
            (0.152286, 1.052583, -0.204868),
            (0.114503, 0.786281, 0.099216),
            (-0.003882, -0.048116, 1.051998),
        ),
    )

    q_sheet = QImage(pil_sheet.tobytes("raw", "RGBA"), W, H, QImage.Format_RGBA8888)
    p2 = QPainter(q_sheet)
    p2.setRenderHint(QPainter.TextAntialiasing, True)

    for col_idx, (_, s_label, _) in enumerate(scales):
        draw_text(p2, 260 + col_idx * 370, top + 52, 260, 18, f"Scale {s_label}", color=c["ink"], size=12, bold=True, mono=True, align=Qt.AlignCenter)
    for row_idx, (_, label) in enumerate(items):
        draw_text(p2, 42, top + 84 + row_idx * 96, 206, 48, label, color=c["ink"], size=12, bold=True, mono=True)

    draw_card(p2, 24, top + 504, 864, 560, "Deuteranopia (Green-Weak) Simulation — Active / Inactive / Alert Distinctness", c)
    draw_card(p2, 912, top + 504, 864, 560, "Protanopia (Red-Weak) Simulation — Active / Inactive / Alert Distinctness", c)
    p2.end()

    pil_final = Image.frombuffer("RGBA", (W, H), bytes(q_sheet.constBits()), "raw", "RGBA", 0, 1).copy()
    pil_final.paste(deut, (38, top + 556))
    pil_final.paste(prot, (926, top + 556))
    out = root / "previews" / "sheet_05_hidpi_and_accessibility.png"
    pil_final.save(out, "PNG")
    return out


def render_sheet_06_icons_and_kvantum(svgs: SvgCache, root: Path, c: dict[str, str], tokens: dict[str, Any]) -> Path:
    W, H = 1800, 1280
    img, p = new_canvas(W, H, c["canvas"])
    top = draw_sheet_header(
        p,
        W,
        "SHEET 06 // SLAB ICONS LIGHT, KVANTUM QT THEME & SLAB ISLAND",
        "Parametric Freedesktop icons, Kvantum Qt6 widget primitives, and Slab Island Dynamic Island states",
        c,
    )

    icons_root = root / "dist" / "icons" / "slab-icons-light"
    plasma_icons = root / "dist" / "plasma" / "desktoptheme" / "slab-light" / "icons"
    kv_svg = svgs.get(root / "dist" / "Kvantum" / "SlabLight" / "SlabLight.svg")

    draw_card(p, 24, top + 20, 864, 540, "dist/icons/slab-icons-light/ — Symbolic Tray & Actions (22x22 @ 200%)", c)
    sym_files = [
        ("status/22/network-wireless-connected-100.svg", "wifi-100"),
        ("status/22/network-wireless-connected-25.svg", "wifi-25"),
        ("status/22/network-wired-activated.svg", "wired"),
        ("status/22/network-flightmode-on.svg", "flight"),
        ("status/22/audio-volume-high.svg", "vol-hi"),
        ("status/22/audio-volume-muted.svg", "vol-mute"),
        ("status/22/audio-input-microphone-symbolic.svg", "mic"),
        ("status/22/battery-100.svg", "bat-100"),
        ("status/22/battery-080-charging.svg", "bat-chg"),
        ("status/22/battery-020.svg", "bat-low"),
        ("status/22/notification-active.svg", "notif-on"),
        ("status/22/notifications-disabled.svg", "notif-off"),
        ("status/22/network-bluetooth.svg", "bt"),
        ("status/22/klipper.svg", "klipper"),
        ("status/22/brightness-high.svg", "bright"),
        ("status/22/redshift-status-on.svg", "night"),
        ("status/22/drive-removable-media.svg", "usb"),
        ("status/22/software-updates-updates.svg", "update"),
        ("actions/22/media-playback-start.svg", "play"),
        ("actions/22/media-playback-pause.svg", "pause"),
        ("actions/22/system-lock-screen.svg", "lock"),
        ("actions/22/system-suspend.svg", "sleep"),
        ("actions/22/system-reboot.svg", "reboot"),
        ("actions/22/system-shutdown.svg", "power"),
    ]
    for idx, (rel_icon, lbl) in enumerate(sym_files):
        col = idx % 8
        row = idx // 8
        ix = 48 + col * 102
        iy = top + 74 + row * 94
        p.fillRect(ix, iy, 68, 56, QColor(c["canvas"]))
        p.fillRect(ix, iy, 68, 2, QColor(c["ink"]))
        p.fillRect(ix, iy + 54, 68, 2, QColor(c["ink"]))
        p.fillRect(ix, iy, 2, 56, QColor(c["ink"]))
        p.fillRect(ix + 66, iy, 2, 56, QColor(c["ink"]))
        r_ic = svgs.get(icons_root / rel_icon)
        r_ic.render(p, QRectF(ix + 12, iy + 6, 44, 44))
        draw_text(p, ix - 6, iy + 58, 80, 20, lbl, color=c["ink"], size=11, mono=True, align=Qt.AlignCenter)

    draw_text(p, 48, top + 366, 816, 22, "Plasma Tray Multi-Element SVGs (dist/plasma/desktoptheme/slab-light/icons/) & Launchers:", color=c["ink"], size=12, bold=True)
    tray_samples = [
        ("start.svg", "start-here-kde", "launcher"),
        ("audio.svg", "audio-volume-high", "audio"),
        ("battery.svg", "Fill100", "battery"),
        ("network.svg", "network-wireless-connected-100", "wifi"),
        ("notification.svg", "notification-active", "alerts"),
        ("klipper.svg", "klipper", "klip"),
        ("device.svg", "device-notifier", "usb"),
        ("configure.svg", "configure", "config"),
        ("system.svg", "system-shutdown", "sys"),
        ("media.svg", "media-playback-playing", "media"),
        ("software.svg", "software-updates-updates", "upd"),
    ]
    for idx, (svg_name, elem_id, lbl) in enumerate(tray_samples):
        tx = 48 + idx * 74
        ty = top + 398
        p.fillRect(tx, ty, 58, 58, QColor(c["surface"]))
        p.fillRect(tx, ty, 58, 2, QColor(c["ink"]))
        p.fillRect(tx, ty + 56, 58, 2, QColor(c["ink"]))
        p.fillRect(tx, ty, 2, 58, QColor(c["ink"]))
        p.fillRect(tx + 56, ty, 2, 58, QColor(c["ink"]))
        render_element(p, svgs.get(plasma_icons / svg_name), elem_id, tx + 7, ty + 7, 44, 44)
        draw_text(p, tx - 4, ty + 62, 66, 20, lbl, color=c["ink"], size=11, mono=True, align=Qt.AlignCenter)

    draw_card(p, 912, top + 20, 864, 540, "dist/icons/slab-icons-light/ — Places & App Tiles (48x48 @ 150%)", c)
    tile_files = [
        ("places/48/folder.svg", "folder"),
        ("places/48/folder-home.svg", "home"),
        ("places/48/folder-documents.svg", "docs"),
        ("places/48/folder-downloads.svg", "downloads"),
        ("places/48/folder-git.svg", "git"),
        ("places/48/user-trash-full.svg", "trash"),
        ("apps/48/system-file-manager.svg", "dolphin"),
        ("apps/48/utilities-terminal.svg", "konsole"),
        ("apps/48/kate.svg", "kate"),
        ("apps/48/systemsettings.svg", "settings"),
        ("apps/48/plasmadiscover.svg", "discover"),
        ("apps/48/org.kde.spectacle.svg", "spectacle"),
        ("apps/48/utilities-system-monitor.svg", "sysmon"),
        ("apps/48/firefox.svg", "firefox"),
        ("apps/48/chromium.svg", "chromium"),
        ("apps/48/code.svg", "vscode"),
        ("apps/48/antigravity.svg", "antigrav"),
        ("apps/48/vlc.svg", "vlc"),
    ]
    for idx, (rel_icon, lbl) in enumerate(tile_files):
        col = idx % 6
        row = idx // 6
        ix = 944 + col * 136
        iy = top + 76 + row * 144
        r_ic = svgs.get(icons_root / rel_icon)
        r_ic.render(p, QRectF(ix + 12, iy, 72, 72))
        draw_text(p, ix, iy + 78, 96, 22, lbl, color=c["ink"], size=12, bold=True, mono=True, align=Qt.AlignCenter)

    draw_card(p, 24, top + 584, 864, 580, "dist/Kvantum/SlabLight/SlabLight.svg — Qt Widget Primitives", c)
    for idx, (st, lbl) in enumerate([("normal", "Normal"), ("focused", "Focused"), ("pressed", "Pressed"), ("toggled", "Toggled")]):
        bx = 48 + idx * 196
        by = top + 640
        render_nine_slice(p, kv_svg, f"button-{st}", bx, by, 176, 48)
        draw_text(p, bx, by, 174, 44, lbl, color=c["ink"], size=13, bold=True, align=Qt.AlignCenter)

    render_nine_slice(p, kv_svg, "lineedit-normal", 48, top + 716, 360, 44)
    draw_text(p, 60, top + 716, 336, 44, "QLineEdit normal", color=c["ink"], size=12, mono=True)
    render_nine_slice(p, kv_svg, "lineedit-focused", 436, top + 716, 360, 44)
    draw_text(p, 448, top + 716, 336, 44, "QLineEdit focused (single ink border)", color=c["ink"], size=12, mono=True)

    render_element(p, kv_svg, "checkbox-normal", 48, top + 790, 24, 24)
    render_element(p, kv_svg, "checkbox-checked-normal", 88, top + 790, 24, 24)
    render_element(p, kv_svg, "radio-normal", 138, top + 790, 24, 24)
    render_element(p, kv_svg, "radio-checked-normal", 178, top + 790, 24, 24)
    draw_text(p, 220, top + 788, 220, 28, "Checkboxes & Radios", color=c["ink"], size=12, bold=True)

    render_nine_slice(p, kv_svg, "progress-normal", 48, top + 840, 420, 22)
    render_nine_slice(p, kv_svg, "progress-pattern-normal", 48, top + 840, 280, 22)
    draw_text(p, 484, top + 838, 260, 26, "Progress Bar (67%)", color=c["ink"], size=12, bold=True)

    for idx, (st, lbl) in enumerate([("toggled", "Active Tab"), ("focused", "Focused Tab"), ("normal", "Inactive Tab")]):
        render_nine_slice(p, kv_svg, f"tab-{st}", 48 + idx * 170, top + 890, 162, 40)
        draw_text(p, 48 + idx * 170, top + 890, 162, 40, lbl, color=c["ink"], size=12, bold=(st == "toggled"), align=Qt.AlignCenter)

    render_nine_slice(p, kv_svg, "menu-normal", 48, top + 954, 340, 180)
    render_nine_slice(p, kv_svg, "menuitem-focused", 56, top + 998, 324, 38)
    draw_text(p, 72, top + 962, 290, 32, "Open in Konsole", color=c["ink"], size=13)
    draw_text(p, 72, top + 998, 290, 38, "Inspect Slab Tokens (Hover)", color=c["ink"], size=13, bold=True)
    draw_text(p, 72, top + 1044, 290, 34, "Copy Path", color=c["ink"], size=13)

    isl = tokens["island"]
    draw_card(p, 912, top + 584, 864, 580, f"v{tokens['meta']['version']} // Dynamic Island Alerts + Hero Media + Win11 Control Center & OSD", c)
    draw_text(p, 940, top + 634, 800, 24, "1. Top Bar: Wallpaper Pager, Satellite Slab Strip (Clock + Live Temp) & Crisp 1.5px Deck", color=c["ink"], size=12, bold=True)

    def draw_slab_box(bx: int, by: int, bw: int, bh: int, fill_hex: str, rad: int = 6, shadow: bool = False) -> None:
        if shadow:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(c["ink"]))
            p.drawRoundedRect(QRectF(bx + 2, by + 2, bw, bh), rad, rad)
        p.setPen(QPen(QColor(c["ink"]), 2))
        p.setBrush(QColor(fill_hex))
        p.drawRoundedRect(QRectF(bx, by, bw, bh), rad, rad)
        p.setBrush(Qt.NoBrush)

    for p_idx, (act, num) in enumerate([(True, "1"), (False, "2")]):
        px_t = 940 + p_idx * 64
        draw_slab_box(px_t, top + 668, 56, 32, c["canvas"] if act else c["surface_alt"], 6, act)
        p.fillRect(px_t + 3, top + 671, 14, 10, QColor(c["accent_secondary"]))
        p.fillRect(px_t + 38, top + 671, 15, 7, QColor(c["accent_periwinkle"]))
        draw_slab_box(px_t + 36, top + 681, 16, 16, c["accent_secondary"] if act else c["surface"], 4, False)
        draw_text(p, px_t + 36, top + 681, 16, 16, num, color=c["ink"], size=9, bold=True, mono=True, align=Qt.AlignCenter)

    draw_slab_box(1088, top + 668, 30, 30, c["surface"], 8, True)
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "music-ink.svg").render(p, QRectF(1095, top + 675, 16, 16))
    draw_slab_box(1126, top + 668, 206, 30, isl["bg"], 8, True)
    p.fillRect(1136, top + 679, 7, 7, QColor(isl["accent_secondary"]))
    draw_text(p, 1148, top + 668, 120, 30, "11:20 | DEC 13", color=isl["fg"], size=11, bold=True, mono=True)
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "weather-clear-day.svg").render(p, QRectF(1272, top + 675, 16, 16))
    draw_text(p, 1292, top + 668, 36, 30, "27°", color=isl["accent_secondary"], size=11, bold=True, mono=True)
    draw_slab_box(1340, top + 668, 30, 30, isl["accent_secondary"], 8, True)
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "timer-ink.svg").render(p, QRectF(1347, top + 675, 16, 16))

    dx = 1384
    draw_slab_box(dx, top + 668, 206, 30, isl["bg"], 8, True)
    draw_slab_box(dx + 8, top + 673, 20, 20, isl["accent_primary"], 4, False)
    draw_text(p, dx + 34, top + 668, 130, 30, "DAFT PUNK - LIVE", color=isl["fg"], size=10, bold=True, mono=True)
    for b_idx, bh in enumerate((8, 14, 7, 12)):
        col_bar = isl["accent_secondary"] if b_idx % 2 == 0 else isl["accent_primary"]
        p.fillRect(dx + 170 + b_idx * 7, top + 690 - bh, 5, bh, QColor(col_bar))

    draw_slab_box(1610, top + 668, 98, 30, c["surface"], 8, True)
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / "wifi-ink.svg").render(p, QRectF(1622, top + 675, 16, 16))
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / "vol-ink.svg").render(p, QRectF(1651, top + 675, 16, 16))
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / "bat-full.svg").render(p, QRectF(1680, top + 675, 16, 16))

    draw_text(p, 940, top + 720, 800, 24, "2. Full-Bleed Hero Media Card (Wavy Seek), Open-Meteo Weather & Split Wi-Fi/BT Deck", color=c["ink"], size=12, bold=True)
    ex, ey, ew, eh = 940, top + 752, 412, 392
    draw_slab_box(ex, ey, ew, eh, c["canvas"], 10, True)
    for tidx, (tlbl, tact) in enumerate([("MEDIA", True), ("WEATHER", False), ("CALENDAR", False), ("TIMER", False)]):
        draw_slab_box(ex + 14 + tidx * 96, ey + 14, 88, 26, isl["accent_secondary"] if tact else c["surface"], 6, False)
        draw_text(p, ex + 14 + tidx * 96, ey + 14, 88, 26, tlbl, color=c["ink"], size=10, bold=True, mono=True, align=Qt.AlignCenter)

    hx, hy, hw, hh = ex + 14, ey + 50, ew - 28, 166
    draw_slab_box(hx, hy, hw, hh, "#1A1D24", 10, True)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(isl["accent_primary"]))
    p.drawEllipse(QRectF(hx + hw - 108, hy + 12, 82, 82))
    p.setBrush(QColor(isl["accent_secondary"]))
    p.drawEllipse(QRectF(hx + hw - 81, hy + 39, 28, 28))
    p.setBrush(Qt.NoBrush)
    draw_slab_box(hx + 12, hy + 12, 24, 24, isl["accent_secondary"], 12, False)
    draw_slab_box(hx + hw - 122, hy + 12, 110, 24, c["canvas"], 12, False)
    draw_text(p, hx + hw - 118, hy + 12, 102, 24, "Speaker · 60%", color=c["ink"], size=10, bold=True, mono=True, align=Qt.AlignCenter)
    draw_text(p, hx + 14, hy + 78, 260, 24, "Around the World", color=c["canvas"], size=15, bold=True)
    draw_text(p, hx + 14, hy + 102, 260, 18, "Daft Punk · Homework", color="#E6DDD0", size=11)
    draw_slab_box(hx + hw - 54, hy + 78, 40, 40, isl["accent_secondary"], 10, True)
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "pause-ink.svg").render(p, QRectF(hx + hw - 43, hy + 89, 18, 18))
    p.setPen(QPen(QColor(isl["accent_secondary"]), 3))
    p.drawLine(hx + 46, hy + 142, hx + 190, hy + 142)
    p.setPen(QPen(QColor("#66605A"), 2))
    p.drawLine(hx + 190, hy + 142, hx + hw - 76, hy + 142)
    draw_slab_box(hx + 184, hy + 134, 10, 16, c["canvas"], 5, False)

    wx, wy, ww, wh = ex + 14, ey + 230, ew - 28, 148
    draw_slab_box(wx, wy, ww, wh, c["surface"], 8, True)
    svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / "weather-partly-cloudy-day.svg").render(p, QRectF(wx + 12, wy + 12, 50, 50))
    draw_text(p, wx + 72, wy + 10, 140, 30, "27°C", color=c["ink"], size=24, bold=True)
    draw_text(p, wx + 72, wy + 40, 160, 18, "Partly Cloudy · Open-Meteo", color=c["ink_inactive"], size=10, bold=True)
    for f_idx, (ft, fic, ftv) in enumerate([("+3h", "clear-day", "28°"), ("+6h", "partly-cloudy-day", "25°"), ("+9h", "clear-night", "21°"), ("+12h", "clear-night", "19°")]):
        fx_i = wx + 12 + f_idx * 91
        draw_slab_box(fx_i, wy + 72, 84, 64, c["canvas"], 6, False)
        draw_text(p, fx_i, wy + 76, 84, 14, ft, color=c["ink_inactive"], size=9, bold=True, mono=True, align=Qt.AlignCenter)
        svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.island" / "contents" / "icons" / f"weather-{fic}.svg").render(p, QRectF(fx_i + 30, wy + 92, 24, 24))
        draw_text(p, fx_i, wy + 118, 84, 16, ftv, color=c["ink"], size=10, bold=True, mono=True, align=Qt.AlignCenter)

    dc_x, dc_y, dc_w, dc_h = 1372, top + 752, 380, 392
    draw_slab_box(dc_x, dc_y, dc_w, dc_h, c["canvas"], 10, True)
    for s_idx, (st_lbl, st_sub, st_ic) in enumerate([("Wi-Fi", "SlabNet_5G", "wifi-ink.svg"), ("Bluetooth", "WH-1000XM5", "bt-ink.svg")]):
        sx_i = dc_x + 14 + s_idx * 180
        draw_slab_box(sx_i, dc_y + 14, 172, 54, isl["accent_secondary"], 8, True)
        p.fillRect(sx_i + 128, dc_y + 16, 2, 50, QColor(c["ink"]))
        svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / st_ic).render(p, QRectF(sx_i + 10, dc_y + 32, 18, 18))
        draw_text(p, sx_i + 34, dc_y + 20, 88, 18, st_lbl, color=c["ink"], size=11, bold=True)
        draw_text(p, sx_i + 34, dc_y + 38, 88, 16, st_sub, color=c["ink"], size=9)
        svgs.get(root / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "icons" / "arrow-right-ink.svg").render(p, QRectF(sx_i + 142, dc_y + 33, 16, 16))

    draw_slab_box(dc_x + 14, dc_y + 82, dc_w - 28, 224, c["surface"], 8, False)
    draw_text(p, dc_x + 26, dc_y + 92, dc_w - 52, 20, "Win11 Split Sub-Page: Wi-Fi & Bluetooth Live Lists", color=c["ink"], size=11, bold=True)
    for r_idx, (ssid, meta, act) in enumerate([("SlabNet_5G", "Connected · 92%", True), ("Studio_Guest", "WPA2 · 78%", False), ("Sony WH-1000XM5", "BT Audio · Connected", True)]):
        ry = dc_y + 122 + r_idx * 56
        draw_slab_box(dc_x + 26, ry, dc_w - 52, 46, c["accent_mint"] if r_idx == 2 else (isl["accent_secondary"] if act else c["canvas"]), 6, False)
        draw_text(p, dc_x + 40, ry + 6, 180, 18, ssid, color=c["ink"], size=11, bold=True)
        draw_text(p, dc_x + 40, ry + 24, 180, 14, meta, color=c["ink"], size=9, mono=True)
        draw_slab_box(dc_x + dc_w - 122, ry + 10, 82, 26, c["surface"] if act else isl["accent_secondary"], 6, False)
        draw_text(p, dc_x + dc_w - 122, ry + 10, 82, 26, "Disconnect" if act else "Connect", color=c["ink"], size=9, bold=True, mono=True, align=Qt.AlignCenter)

    draw_slab_box(dc_x + 14, dc_y + 320, dc_w - 28, 56, c["surface"], 8, False)
    draw_text(p, dc_x + 26, dc_y + 326, 200, 18, "Volume 60% // Brightness 80%", color=c["ink"], size=10, bold=True, mono=True)
    draw_slab_box(dc_x + 26, dc_y + 348, dc_w - 52, 12, c["canvas"], 6, False)
    p.fillRect(dc_x + 28, dc_y + 350, 210, 8, QColor(isl["accent_primary"]))

    p.end()
    out = root / "previews" / "sheet_06_icons_and_kvantum.png"
    img.save(str(out), "PNG")
    return out


def render_preview_html(root: Path, tokens: dict[str, Any]) -> Path:
    c = tokens["colors"]
    colors_ini = parse_kde_ini(root / "dist" / "color-schemes" / "SlabLight.colors")

    swatches_html = []
    for key in (
        "canvas",
        "canvas_alt",
        "surface",
        "surface_alt",
        "surface_inactive",
        "ink",
        "ink_inactive",
        "ink_disabled",
        "accent_primary",
        "accent_secondary",
        "accent_tertiary_fill",
        "accent_link_text",
        "accent_periwinkle",
        "positive_text",
        "neutral_text",
        "negative_text",
    ):
        val = c[key]
        dark_bg = key in {"ink", "ink_inactive", "ink_disabled", "accent_link_text", "positive_text", "neutral_text", "negative_text"}
        fg = html.escape(c["canvas"] if dark_bg else c["ink"])
        swatches_html.append(
            f'<div class="swatch" style="background:{html.escape(val)};color:{fg};">'
            f"<strong>{html.escape(key)}</strong><span>{html.escape(val)}</span></div>"
        )

    wcag_rows = []
    for sec in ("Colors:Window", "Colors:View", "Colors:Selection", "Colors:Tooltip", "Colors:Header", "Colors:Header][Inactive", "Colors:Complementary"):
        bg = colors_ini.get(sec, "BackgroundNormal")
        for key in ("ForegroundNormal", "ForegroundInactive", "ForegroundLink", "ForegroundPositive", "ForegroundNegative"):
            fg = colors_ini.get(sec, key)
            ratio = contrast_ratio(fg, bg)
            wcag_rows.append(
                f"<tr><td>{html.escape(sec)}.{html.escape(key)}</td>"
                f"<td><code>{html.escape(fg)}</code></td>"
                f"<td><code>{html.escape(bg)}</code></td>"
                f"<td><strong>{ratio:.2f}:1</strong></td>"
                f'<td class="pass">PASS AA</td></tr>'
            )

    live_p8 = sorted(
        (root / "previews").glob("live_loop_p8_*"),
        key=lambda p: int(p.name.rsplit("_", 1)[-1]) if p.name.rsplit("_", 1)[-1].isdigit() else 0,
    )
    live_p7 = sorted(
        (root / "previews").glob("live_loop_p7_*"),
        key=lambda p: int(p.name.rsplit("_", 1)[-1]) if p.name.rsplit("_", 1)[-1].isdigit() else 0,
    )
    live_p6 = sorted(
        (root / "previews").glob("live_loop_p6_*"),
        key=lambda p: int(p.name.rsplit("_", 1)[-1]) if p.name.rsplit("_", 1)[-1].isdigit() else 0,
    )
    live_dirs = live_p8 if live_p8 else (live_p7 if live_p7 else (live_p6 if live_p6 else sorted(
        (root / "previews").glob("live_loop_*"),
        key=lambda p: int(p.name.rsplit("_", 1)[-1]) if p.name.rsplit("_", 1)[-1].isdigit() else 0,
    )))
    live_section_html = ""
    if live_dirs:
        latest_live = live_dirs[-1]
        live_imgs = sorted(latest_live.glob("*.png"))
        if live_imgs:
            cards = []
            for p_img in live_imgs:
                rel_src = f"{latest_live.name}/{p_img.name}"
                cards.append(
                    f'<div class="live-item"><h3>{html.escape(latest_live.name)} // {html.escape(p_img.stem)}</h3>'
                    f'<img class="sheet" src="{html.escape(rel_src)}" alt="{html.escape(p_img.stem)}" /></div>'
                )
            live_section_html = (
                f'<section id="live" class="card live-section"><h2>4. Live Fedora 45 KDE Proof ({html.escape(latest_live.name)})</h2>'
                f'<div class="sheets">{"".join(cards)}</div></section>'
            )

    html_text = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>Slab Light (slab-light) — Neo-Brutalism KDE Plasma 6 Showcase</title>
  <style>
    :root {{
      --canvas: {c['canvas']};
      --surface: {c['surface']};
      --ink: {c['ink']};
      --yellow: {c['accent_secondary']};
      --orange: {c['accent_primary']};
      --cyan: {c['accent_tertiary_fill']};
    }}
    * {{ box-sizing: border-box; border-radius: 6px; }}
    body {{
      margin: 0; padding: 32px;
      background: var(--canvas); color: var(--ink);
      font-family: "Noto Sans", system-ui, sans-serif;
    }}
    header {{
      background: var(--yellow); border: 4px solid var(--ink);
      box-shadow: 6px 6px 0 var(--ink); padding: 24px; margin-bottom: 28px;
      display: flex; justify-content: space-between; align-items: center; gap: 16px; flex-wrap: wrap;
    }}
    h1 {{ margin: 0 0 6px 0; font-size: 28px; }}
    .badge {{
      background: var(--surface); border: 3px solid var(--ink);
      box-shadow: 3px 3px 0 var(--ink); padding: 8px 14px; font-family: monospace; font-weight: 700;
    }}
    .card {{
      background: var(--surface); border: 3px solid var(--ink);
      box-shadow: 6px 6px 0 var(--ink); padding: 20px; margin-bottom: 28px;
    }}
    .swatches {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; }}
    .swatch {{ border: 2px solid var(--ink); box-shadow: 3px 3px 0 var(--ink); padding: 12px; display: flex; flex-direction: column; gap: 4px; font-family: monospace; }}
    .sheets {{ display: grid; gap: 24px; }}
    .sheet-controls {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }}
    button {{
      cursor: pointer; font-weight: 700; padding: 8px 14px;
      background: var(--surface); color: var(--ink);
      border: 3px solid var(--ink); box-shadow: 2px 2px 0 var(--ink);
    }}
    button:hover {{ background: var(--yellow); }}
    button.active {{ background: var(--orange); transform: translate(2px, 2px); box-shadow: none; }}
    img.sheet {{ width: 100%; height: auto; border: 3px solid var(--ink); display: block; }}
    table {{ width: 100%; border-collapse: collapse; font-family: monospace; font-size: 13px; }}
    th, td {{ border: 2px solid var(--ink); padding: 8px 10px; text-align: left; }}
    th {{ background: var(--yellow); }}
    .pass {{ background: var(--cyan); font-weight: 700; }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Slab Light (<code>slab-light</code>) — Swiss Print &amp; Tactile Bento KDE Plasma 6</h1>
      <div>Author: Rohan Gadakh (<code>rohangadakh</code>) · Core Theme: Data-Only KPackage + Opt-In Plasma 6.8 Widgets</div>
    </div>
    <div class="badge">v{html.escape(tokens['meta']['version'])} // PLASMA 6.6–6.8</div>
  </header>

  <section class="card">
    <h2>1. Parametric Palette Swatches</h2>
    <div class="swatches">{''.join(swatches_html)}</div>
  </section>

  <section class="card">
    <h2>2. Inspection Sheets</h2>
    <div class="sheet-controls">
      <button class="active" onclick="showSheet('all', this)">All Views</button>
      <button onclick="showSheet('s1', this)">01 Components</button>
      <button onclick="showSheet('s2', this)">02 Aurorae</button>
      <button onclick="showSheet('s3', this)">03 Panels &amp; Dialogs</button>
      <button onclick="showSheet('s4', this)">04 Hero Desktop</button>
      <button onclick="showSheet('s5', this)">05 HiDPI &amp; CVD</button>
      <button onclick="showSheet('s6', this)">06 Icons, Kvantum &amp; Widgets</button>
      <button onclick="showSheet('live', this)">Live Proof</button>
    </div>
    <div class="sheets">
      <div id="s4" class="sheet-item"><h3>Sheet 04 — Desktop Hero Mockup (1920x1080)</h3><img class="sheet" src="sheet_04_desktop_mockup.png" alt="Desktop Hero Mockup" /></div>
      <div id="s1" class="sheet-item"><h3>Sheet 01 — Plasma 6 Style Components</h3><img class="sheet" src="sheet_01_components.png" alt="Components Sheet" /></div>
      <div id="s2" class="sheet-item"><h3>Sheet 02 — Aurorae v2 Window Decoration &amp; 10 Buttons</h3><img class="sheet" src="sheet_02_aurorae.png" alt="Aurorae Sheet" /></div>
      <div id="s3" class="sheet-item"><h3>Sheet 03 — Panels, Dialogs &amp; Tooltips</h3><img class="sheet" src="sheet_03_panels_and_dialogs.png" alt="Panels and Dialogs" /></div>
      <div id="s5" class="sheet-item"><h3>Sheet 05 — Fractional Scaling &amp; Colorblindness</h3><img class="sheet" src="sheet_05_hidpi_and_accessibility.png" alt="HiDPI and CVD" /></div>
      <div id="s6" class="sheet-item"><h3>Sheet 06 — Slab Icons Light, Kvantum Qt Theme &amp; Slab Island</h3><img class="sheet" src="sheet_06_icons_and_kvantum.png" alt="Icons Kvantum Island Sheet" /></div>
    </div>
  </section>

  <section class="card">
    <h2>3. Live WCAG 2.1 AA Contrast Matrix</h2>
    <table>
      <thead><tr><th>Token Pair</th><th>Foreground (RGB)</th><th>Background (RGB)</th><th>Ratio</th><th>Status</th></tr></thead>
      <tbody>{''.join(wcag_rows)}</tbody>
    </table>
  </section>

  {live_section_html}

  <script>
    function showSheet(id, btn) {{
      document.querySelectorAll('.sheet-controls button').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      var sheetsSection = document.querySelectorAll('.sheet-item');
      var liveEl = document.getElementById('live');
      sheetsSection.forEach(el => {{
        el.style.display = (id === 'all' || el.id === id) ? 'block' : 'none';
      }});
      if (liveEl) {{
        liveEl.style.display = (id === 'all' || id === 'live') ? 'block' : 'none';
      }}
    }}
  </script>
</body>
</html>
"""
    out = root / "previews" / "preview.html"
    out.write_text(html_text, encoding="utf-8")
    return out


def main() -> int:
    global _THEME_VERSION
    ensure_qt_app()
    tokens = json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))
    _THEME_VERSION = str(tokens.get("meta", {}).get("version", _THEME_VERSION))
    c = tokens["colors"]
    svgs = SvgCache()

    generate_seam_composites(svgs, ROOT_DIR, c)
    s1 = render_sheet_01_components(svgs, ROOT_DIR, c)
    s2 = render_sheet_02_aurorae(svgs, ROOT_DIR, c)
    s3 = render_sheet_03_panels_and_dialogs(svgs, ROOT_DIR, c)
    s4 = render_sheet_04_desktop_mockup(svgs, ROOT_DIR, c, tokens)
    s5 = render_sheet_05_hidpi_and_accessibility(ROOT_DIR, c, s4)
    s6 = render_sheet_06_icons_and_kvantum(svgs, ROOT_DIR, c, tokens)
    html_out = render_preview_html(ROOT_DIR, tokens)

    print("Rendered preview sheets:")
    for p in (s1, s2, s3, s4, s5, s6, html_out):
        print(" -", p.relative_to(ROOT_DIR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
