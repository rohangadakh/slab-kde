#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
from typing import Any

from lxml import etree
import slab_brand
from hugeicons_loader import emit_hugeicon
from svg_engine import INKSCAPE_NS, SVG_NS

NSMAP = {None: SVG_NS, "inkscape": INKSCAPE_NS}

FEDORA_LOGO_PATH_D = (
    "m 485.715,334.64487 c -61.82861,0 -111.95344,50.10083 -112.00071,111.92352 v 86.67493 c 0.0345,14.03211 11.41584,25.4016 25.46197,25.4016 0.0345,0 0.0884,-0.004 0.12061,-0.004 v 0.004 h 86.45644 c 61.83556,-0.0287 111.96098,-50.15677 111.96098,-111.99853 0,-61.85567 -50.14414,-112.00003 -112.00066,-112.00003 z m 22.70425,46.08278 v 0.001 c 18.80882,0 36.57088,14.4221 36.57088,34.28534 0,1.8426 -0.023,3.67429 -0.31475,5.77024 -0.52037,5.28284 -5.34562,9.06896 -10.60244,8.32281 -5.26205,-0.75356 -8.83525,-5.73641 -7.85746,-10.95803 0.0827,-0.58866 0.12061,-1.52762 0.12061,-3.13502 0,-11.25997 -9.19876,-15.61269 -17.91799,-15.61269 -8.71406,0 -16.56894,7.30849 -16.59875,15.59149 v 28.67287 l 16.16746,-0.11774 c 12.62149,-0.26478 12.75066,18.76213 0.12923,18.67264 l -16.29657,0.0885 -0.11775,26.74819 c -1.95029,20.99351 -19.82389,37.78387 -41.29613,37.78387 -22.75835,0 -41.533,-18.61757 -41.533,-41.43191 0.68521,-23.46952 19.43924,-41.92437 42.99842,-41.7033 l 13.12319,-0.0884 v 18.64438 l -13.23243,0.11775 c -12.95094,0.38252 -24.02424,9.16487 -24.23635,23.03214 0,12.64251 10.21848,22.75956 22.88729,22.75956 12.65658,0 22.76099,-9.20698 22.76099,-22.73251 v -70.52647 c 0.006,-1.3069 0.0678,-2.3547 0.21768,-3.79847 2.12726,-17.25599 17.55632,-30.40594 35.02459,-30.40594 z"
)


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)


def _new_svg(width: int, height: int, vb_w: int | None = None, vb_h: int | None = None) -> etree._Element:
    vw = vb_w if vb_w is not None else width
    vh = vb_h if vb_h is not None else height
    return etree.Element(
        f"{{{SVG_NS}}}svg",
        nsmap=NSMAP,
        attrib={
            "version": "1.1",
            "width": str(width),
            "height": str(height),
            "viewBox": f"0 0 {vw} {vh}",
        },
    )


def _to_bytes(root: etree._Element) -> bytes:
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", pretty_print=True)


def _sub_path(
    parent: etree._Element,
    d: str,
    *,
    fill: str = "none",
    stroke: str | None = None,
    sw: str = "1.75",
    cap: str = "round",
    join: str = "round",
    transform: str | None = None,
    opacity: str | None = None,
) -> etree._Element:
    attrib: dict[str, str] = {"d": d, "fill": fill}
    if stroke is not None:
        attrib["stroke"] = stroke
        attrib["stroke-width"] = sw
        attrib["stroke-linecap"] = cap
        attrib["stroke-linejoin"] = join
    if transform:
        attrib["transform"] = transform
    if opacity:
        attrib["fill-opacity"] = opacity
    return etree.SubElement(parent, f"{{{SVG_NS}}}path", attrib=attrib)


def _sub_rect(
    parent: etree._Element,
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    rx: float = 0,
    fill: str = "none",
    stroke: str | None = None,
    sw: str = "1.75",
    opacity: str | None = None,
) -> etree._Element:
    attrib: dict[str, str] = {
        "x": str(x),
        "y": str(y),
        "width": str(w),
        "height": str(h),
        "rx": str(rx),
        "ry": str(rx),
        "fill": fill,
    }
    if stroke is not None:
        attrib["stroke"] = stroke
        attrib["stroke-width"] = sw
        attrib["stroke-linecap"] = "round"
        attrib["stroke-linejoin"] = "round"
    if opacity:
        attrib["fill-opacity"] = opacity
    return etree.SubElement(parent, f"{{{SVG_NS}}}rect", attrib=attrib)


def _sub_circle(
    parent: etree._Element,
    cx: float,
    cy: float,
    r: float,
    *,
    fill: str = "none",
    stroke: str | None = None,
    sw: str = "1.75",
    transform: str | None = None,
) -> etree._Element:
    attrib: dict[str, str] = {"cx": str(cx), "cy": str(cy), "r": str(r), "fill": fill}
    if stroke is not None:
        attrib["stroke"] = stroke
        attrib["stroke-width"] = sw
    if transform:
        attrib["transform"] = transform
    return etree.SubElement(parent, f"{{{SVG_NS}}}circle", attrib=attrib)


def _die_cut_shape(
    root: etree._Element,
    d: str,
    fill: str,
    c: dict[str, str],
    *,
    dx: int = 2,
    dy: int = 2,
) -> None:
    _sub_path(root, d, fill=c["ink"], transform=f"translate({dx},{dy})")
    _sub_path(root, d, fill=fill, stroke=c["ink"], sw="2", cap="round", join="round")


def _die_cut_circle(root: etree._Element, cx: int, cy: int, r: int, fill: str, c: dict[str, str]) -> None:
    _sub_circle(root, cx + 2, cy + 2, r, fill=c["ink"])
    _sub_circle(root, cx, cy, r, fill=fill, stroke=c["ink"], sw="2")


def _draw_silhouette_48(root: etree._Element, kind: str, c: dict[str, str], accent: str = "") -> None:
    ink = c["ink"]
    fill = accent or c["accent_secondary"]
    if kind == "folder":
        d_tab = "M 6,12 L 6,9 Q 6,7 8,7 L 19,7 Q 21,7 22,9 L 24,12 L 38,12 Q 40,12 40,14 L 40,17 L 6,17 Z"
        d_body = "M 5,14 L 41,14 Q 43,14 43,16 L 43,37 Q 43,39 41,39 L 7,39 Q 5,39 5,37 Z"
        _sub_path(root, d_body, fill=ink, transform="translate(2,2)")
        _sub_path(root, d_tab, fill=c["canvas_alt"], stroke=ink, sw="2")
        _sub_path(root, d_body, fill=fill, stroke=ink, sw="2")
    elif kind == "folder_home":
        _draw_silhouette_48(root, "folder", c, fill)
        _sub_path(root, "M 16,27 L 24,20 L 32,27 L 30,27 L 30,34 L 26,34 L 26,29 L 22,29 L 22,34 L 18,34 L 18,27 Z", fill=ink)
    elif kind == "folder_dl":
        _draw_silhouette_48(root, "folder", c, c["accent_tertiary_fill"])
        _sub_path(root, "M 24,20 L 24,31 M 19,27 L 24,33 L 29,27", fill="none", stroke=ink, sw="3")
    elif kind == "folder_docs":
        _draw_silhouette_48(root, "folder", c, c["surface"])
        for ly in (22, 27, 32):
            _sub_path(root, f"M 14,{ly} L 34,{ly}", stroke=ink, sw="2.5")
    elif kind == "folder_pics":
        _draw_silhouette_48(root, "folder", c, c["accent_indigo"])
        _sub_path(root, "M 15,34 L 21,24 L 26,30 L 30,26 L 34,34 Z", fill=c["surface"], stroke=ink, sw="1.75")
    elif kind == "folder_music":
        _draw_silhouette_48(root, "folder", c, c["accent_primary"])
        _sub_circle(root, 20, 32, 3, fill=ink)
        _sub_circle(root, 29, 30, 3, fill=ink)
        _sub_path(root, "M 22,32 L 22,22 L 31,20 L 31,30", stroke=ink, sw="2.5")
    elif kind == "folder_video":
        _draw_silhouette_48(root, "folder", c, c["accent_secondary"])
        _sub_path(root, "M 20,21 L 32,27 L 20,33 Z", fill=ink)
    elif kind == "folder_git":
        _draw_silhouette_48(root, "folder", c, c["surface"])
        _sub_path(root, "M 18,21 L 18,34 M 18,28 L 28,28 L 28,23", stroke=ink, sw="2.5")
        _sub_circle(root, 18, 21, 3, fill=c["accent_primary"], stroke=ink, sw="1.5")
        _sub_circle(root, 28, 23, 3, fill=c["accent_mint"], stroke=ink, sw="1.5")
    elif kind == "trash":
        d_can = "M 12,13 L 36,13 L 34,40 Q 34,42 32,42 L 16,42 Q 14,42 14,40 Z"
        _sub_path(root, d_can, fill=ink, transform="translate(2,2)")
        _sub_rect(root, 18, 6, 12, 5, rx=2, fill=c["canvas_alt"], stroke=ink, sw="2")
        _sub_rect(root, 9, 10, 30, 5, rx=2, fill=fill, stroke=ink, sw="2")
        _sub_path(root, d_can, fill=fill, stroke=ink, sw="2")
        for gx in (19, 24, 29):
            _sub_path(root, f"M {gx},19 L {gx},36", stroke=ink, sw="2.5")
    elif kind == "launcher":
        emit_hugeicon(root, "Layers01Icon", stroke=ink, stroke_width=1.8, fill=c["accent_secondary"], tx=6, ty=6, scale=1.5)
        _sub_circle(root, 24, 15, 3.2, fill=c["accent_primary"], stroke=ink, sw="1.5")
    elif kind == "dolphin":
        d_win = "M 5,11 Q 5,8 8,8 L 21,8 L 25,13 L 40,13 Q 43,13 43,16 L 43,38 Q 43,41 40,41 L 8,41 Q 5,41 5,38 Z"
        _die_cut_shape(root, d_win, c["accent_secondary"], c)
        _sub_rect(root, 9, 17, 30, 19, rx=3, fill=c["surface"], stroke=ink, sw="2")
        _sub_path(root, "M 9,23 L 39,23", stroke=ink, sw="2")
        _sub_rect(root, 13, 27, 10, 4, rx=1, fill=c["accent_primary"])
    elif kind == "terminal":
        d_term = "M 5,10 Q 5,7 8,7 L 40,7 Q 43,7 43,10 L 43,38 Q 43,41 40,41 L 8,41 Q 5,41 5,38 Z"
        _die_cut_shape(root, d_term, ink, c)
        _sub_path(root, "M 6,15 L 42,15", stroke=c["accent_secondary"], sw="4")
        _sub_path(root, "M 13,22 L 19,27 L 13,32", stroke=c["accent_secondary"], sw="3")
        _sub_path(root, "M 23,32 L 33,32", stroke=c["accent_primary"], sw="3")
    elif kind in {"doc", "doc_code", "doc_md", "doc_pdf", "doc_web", "calc_sheet"}:
        d_page = "M 9,5 Q 9,3 11,3 L 29,3 L 39,13 L 39,41 Q 39,43 37,43 L 11,43 Q 9,43 9,41 Z"
        _die_cut_shape(root, d_page, fill if accent else c["surface"], c)
        _sub_path(root, "M 29,3 L 29,13 L 39,13", fill=c["canvas_alt"], stroke=ink, sw="2")
        if kind == "doc_md":
            _sub_path(root, "M 15,20 L 31,20", stroke=c["accent_primary"], sw="3")
            _sub_path(root, "M 15,27 L 33,27 M 15,34 L 27,34", stroke=ink, sw="2.5")
        elif kind == "doc_pdf":
            _sub_rect(root, 14, 18, 20, 8, rx=2, fill=c["accent_primary"], stroke=ink, sw="1.5")
            _sub_path(root, "M 14,32 L 34,32 M 14,37 L 26,37", stroke=ink, sw="2.5")
        elif kind == "doc_code":
            _sub_path(root, "M 18,22 L 13,27 L 18,32 M 30,22 L 35,27 L 30,32 M 26,20 L 22,34", stroke=ink, sw="2.5")
        elif kind == "calc_sheet":
            _sub_rect(root, 14, 18, 20, 18, rx=2, fill=c["accent_mint"], stroke=ink, sw="1.5")
            _sub_path(root, "M 14,24 L 34,24 M 14,30 L 34,30 M 24,18 L 24,36", stroke=ink, sw="1.5")
        else:
            _sub_path(root, "M 15,21 L 31,21 M 15,28 L 33,28 M 15,35 L 25,35", stroke=ink, sw="2.5")
    elif kind == "settings":
        d_gear = "M 20,4 L 28,4 L 30,10 L 36,8 L 41,13 L 39,19 L 44,21 L 44,27 L 39,29 L 41,35 L 36,40 L 30,38 L 28,44 L 20,44 L 18,38 L 12,40 L 7,35 L 9,29 L 4,27 L 4,21 L 9,19 L 7,13 L 12,8 L 18,10 Z"
        _die_cut_shape(root, d_gear, fill if accent else c["accent_indigo"], c)
        _sub_circle(root, 24, 24, 7, fill=c["accent_secondary"], stroke=ink, sw="2")
    elif kind == "discover":
        _sub_path(root, "M 16,14 Q 16,6 24,6 Q 32,6 32,14", stroke=ink, sw="3")
        d_bag = "M 8,14 Q 8,12 10,12 L 38,12 Q 40,12 40,14 L 42,40 Q 42,43 39,43 L 9,43 Q 6,43 6,40 Z"
        _die_cut_shape(root, d_bag, c["accent_tertiary_fill"], c)
        _sub_path(root, "M 24,20 L 24,32 M 18,27 L 24,34 L 30,27", stroke=c["accent_primary"], sw="3.5")
    elif kind == "spectacle":
        d_cam = "M 5,15 Q 5,12 8,12 L 15,12 L 18,7 L 30,7 L 33,12 L 40,12 Q 43,12 43,15 L 43,37 Q 43,40 40,40 L 8,40 Q 5,40 5,37 Z"
        _die_cut_shape(root, d_cam, c["accent_secondary"], c)
        _sub_circle(root, 24, 26, 9, fill=c["surface"], stroke=ink, sw="2")
        _sub_circle(root, 24, 26, 4, fill=c["accent_tertiary_fill"], stroke=ink, sw="1.5")
        _sub_circle(root, 36, 18, 2.5, fill=c["accent_primary"])
    elif kind == "monitor":
        d_scr = "M 5,9 Q 5,6 8,6 L 40,6 Q 43,6 43,9 L 43,35 Q 43,38 40,38 L 8,38 Q 5,38 5,35 Z"
        _die_cut_shape(root, d_scr, c["surface"], c)
        _sub_rect(root, 11, 23, 5, 10, rx=1, fill=ink)
        _sub_rect(root, 18, 16, 5, 17, rx=1, fill=c["accent_primary"])
        _sub_rect(root, 25, 12, 5, 21, rx=1, fill=c["accent_mint"])
        _sub_rect(root, 32, 20, 5, 13, rx=1, fill=c["accent_secondary"])
    elif kind == "firefox":
        _die_cut_circle(root, 24, 25, 18, c["accent_primary"], c)
        _sub_path(root, "M 12,11 C 20,5 32,7 37,15 C 31,12 24,13 21,17 Z", fill=c["accent_secondary"], stroke=ink, sw="2")
        _sub_circle(root, 25, 27, 10, fill=c["accent_indigo"], stroke=ink, sw="2")
        _sub_path(root, "M 15,27 C 19,22 25,22 29,28 C 32,33 36,34 40,30", stroke=c["accent_secondary"], sw="3")
    elif kind == "chrome":
        _die_cut_circle(root, 24, 24, 19, c["surface"], c)
        _sub_path(root, "M 24,24 L 8,16 A 18,18 0 0 1 40,16 Z", fill=c["chrome_red"], stroke=ink, sw="1.5")
        _sub_path(root, "M 24,24 L 40,16 A 18,18 0 0 1 24,42 Z", fill=c["chrome_yellow"], stroke=ink, sw="1.5")
        _sub_path(root, "M 24,24 L 24,42 A 18,18 0 0 1 8,16 Z", fill=c["chrome_green"], stroke=ink, sw="1.5")
        _sub_circle(root, 24, 24, 10, fill=c["surface"], stroke=ink, sw="2")
        _sub_circle(root, 24, 24, 6, fill=c["chrome_blue"], stroke=ink, sw="1.5")
    elif kind == "fedora":
        grp = etree.SubElement(root, f"{{{SVG_NS}}}g", attrib={"transform": "translate(3,3) scale(0.1875) translate(-373.71429,-334.64487)"})
        _sub_path(grp, FEDORA_LOGO_PATH_D, fill="#51A2DA")
    elif kind == "browser":
        _die_cut_circle(root, 24, 24, 19, fill if accent else c["accent_primary"], c)
        _sub_circle(root, 24, 24, 11, fill=c["surface"], stroke=ink, sw="2")
        _sub_circle(root, 24, 24, 5, fill=c["accent_secondary"], stroke=ink, sw="2")
    elif kind == "code":
        d_shield = "M 7,10 Q 7,7 10,7 L 38,7 Q 41,7 41,10 L 41,38 Q 41,41 38,41 L 10,41 Q 7,41 7,38 Z"
        _die_cut_shape(root, d_shield, c["accent_tertiary_fill"], c)
        _sub_path(root, "M 18,17 L 12,24 L 18,31 M 30,17 L 36,24 L 30,31", stroke=ink, sw="3")
        _sub_path(root, "M 26,15 L 22,33", stroke=c["accent_primary"], sw="2.5")
    elif kind == "antigravity":
        d_tri = "M 24,5 L 43,41 L 33,41 L 24,23 L 15,41 L 5,41 Z"
        _die_cut_shape(root, d_tri, ink, c)
        _sub_rect(root, 14, 28, 20, 6, rx=2, fill=c["accent_primary"], stroke=ink, sw="1.5")
    elif kind == "binary":
        d_chip = "M 9,9 Q 9,6 12,6 L 36,6 Q 39,6 39,9 L 39,37 Q 39,40 36,40 L 12,40 Q 9,40 9,37 Z"
        _die_cut_shape(root, d_chip, c["canvas"], c)
        _sub_rect(root, 14, 13, 8, 8, rx=2, fill=c["accent_primary"], stroke=ink, sw="1.5")
        _sub_rect(root, 26, 13, 8, 8, rx=2, fill=c["accent_secondary"], stroke=ink, sw="1.5")
        _sub_rect(root, 14, 25, 8, 8, rx=2, fill=c["accent_mint"], stroke=ink, sw="1.5")
        _sub_rect(root, 26, 25, 8, 8, rx=2, fill=ink)
    elif kind == "archive":
        d_crate = "M 8,7 Q 8,5 10,5 L 38,5 Q 40,5 40,7 L 40,39 Q 40,41 38,41 L 10,41 Q 8,41 8,39 Z"
        _die_cut_shape(root, d_crate, c["accent_secondary"], c)
        _sub_rect(root, 20, 7, 8, 32, rx=1, fill=c["surface"], stroke=ink, sw="1.5")
        for idx, zy in enumerate((10, 16, 22, 28, 34)):
            zx = 21 if idx % 2 == 0 else 23
            _sub_rect(root, zx, zy, 4, 3, rx=0, fill=c["accent_primary"] if idx == 4 else ink)
    elif kind == "pkg":
        d_hex = "M 24,4 L 42,13 L 42,35 L 24,44 L 6,35 L 6,13 Z"
        _die_cut_shape(root, d_hex, fill if accent else c["accent_primary"], c)
        _sub_path(root, "M 6,13 L 24,23 L 42,13 M 24,23 L 24,44", stroke=ink, sw="2.5")
        _sub_rect(root, 19, 10, 10, 5, rx=1, fill=c["accent_secondary"], stroke=ink, sw="1.5")
    elif kind == "calc":
        d_calc = "M 10,5 Q 10,3 12,3 L 36,3 Q 38,3 38,5 L 38,41 Q 38,43 36,43 L 12,43 Q 10,43 10,41 Z"
        _die_cut_shape(root, d_calc, c["surface"], c)
        _sub_rect(root, 14, 8, 20, 9, rx=2, fill=c["accent_secondary"], stroke=ink, sw="1.5")
        for bx in (14, 22, 30):
            for by in (22, 31):
                _sub_rect(root, bx, by, 5, 5, rx=1, fill=c["accent_primary"] if (bx == 30 and by == 31) else ink)
    elif kind == "image":
        d_img = "M 6,9 Q 6,6 9,6 L 39,6 Q 42,6 42,9 L 42,37 Q 42,40 39,40 L 9,40 Q 6,40 6,37 Z"
        _die_cut_shape(root, d_img, c["accent_indigo"], c)
        _sub_rect(root, 10, 10, 28, 25, rx=2, fill=c["surface"], stroke=ink, sw="1.5")
        _sub_path(root, "M 11,33 L 19,21 L 26,29 L 31,24 L 37,33 Z", fill=c["accent_mint"], stroke=ink, sw="1.5")
        _sub_circle(root, 17, 16, 3, fill=c["accent_secondary"], stroke=ink, sw="1.5")
    elif kind == "vlc":
        d_cone = "M 19,7 L 29,7 L 38,36 L 42,36 L 42,41 L 6,41 L 6,36 L 10,36 Z"
        _die_cut_shape(root, d_cone, c["accent_primary"], c)
        _sub_path(root, "M 15,21 L 33,21 L 35,28 L 13,28 Z", fill=c["surface"], stroke=ink, sw="1.5")
    elif kind == "media_audio":
        _die_cut_circle(root, 24, 24, 18, c["accent_secondary"], c)
        _sub_circle(root, 24, 24, 6, fill=c["accent_primary"], stroke=ink, sw="2")
    elif kind == "media_video":
        d_film = "M 6,10 Q 6,7 9,7 L 39,7 Q 42,7 42,10 L 42,38 Q 42,41 39,41 L 9,41 Q 6,41 6,38 Z"
        _die_cut_shape(root, d_film, c["accent_primary"], c)
        _sub_path(root, "M 19,16 L 33,24 L 19,32 Z", fill=c["surface"], stroke=ink, sw="2")
    elif kind == "kontact":
        d_env = "M 5,11 Q 5,8 8,8 L 40,8 Q 43,8 43,11 L 43,36 Q 43,39 40,39 L 8,39 Q 5,39 5,36 Z"
        _die_cut_shape(root, d_env, c["accent_secondary"], c)
        _sub_path(root, "M 6,10 L 24,25 L 42,10", stroke=ink, sw="2.5")
    else:
        _die_cut_circle(root, 24, 24, 17, fill if accent else c["canvas"], c)
        _sub_rect(root, 18, 18, 12, 12, rx=2, fill=c["accent_secondary"], stroke=ink, sw="2")


def _draw_24_glyph(
    parent: etree._Element,
    ox: int,
    oy: int,
    kind: str,
    c: dict[str, str],
    *,
    scale: float = 1.0,
    urgent: bool = False,
    sw: float = 1.5,
) -> None:
    ink = c["ink"]
    grp = etree.SubElement(parent, f"{{{SVG_NS}}}g")
    if ox != 0 or oy != 0 or abs(scale - 1.0) > 1e-6:
        grp.set("transform", f"translate({ox},{oy}) scale({scale:.4f})")

    if kind == "wifi_100":
        emit_hugeicon(grp, "Wifi01Icon", stroke=ink, stroke_width=sw)
    elif kind in {"wifi_75", "wifi_50", "wifi_25"}:
        emit_hugeicon(grp, "WifiConnected01Icon", stroke=ink, stroke_width=sw)
        if kind == "wifi_25":
            _sub_circle(grp, 12, 18, 2.0, fill=c["accent_primary"], stroke=ink, sw="1.2")
    elif kind == "wifi_off":
        emit_hugeicon(grp, "WifiDisconnected01Icon", stroke=c["accent_primary"], stroke_width=sw)
    elif kind == "wired":
        emit_hugeicon(grp, "ComputerIcon", stroke=ink, stroke_width=sw)
        _sub_circle(grp, 18, 17, 2.2, fill=c["accent_mint"], stroke=ink, sw="1.2")
    elif kind == "airplane":
        emit_hugeicon(grp, "Airplane01Icon", stroke=c["accent_primary"] if urgent else ink, stroke_width=sw)
    elif kind == "vol_3":
        emit_hugeicon(grp, "VolumeHighIcon", stroke=ink, stroke_width=sw)
    elif kind in {"vol_2", "vol_1"}:
        emit_hugeicon(grp, "VolumeLowIcon", stroke=ink, stroke_width=sw)
    elif kind == "vol_0":
        _sub_path(grp, "M 3 9 H 7 L 12 5 V 19 L 7 15 H 3 Z", fill=ink)
        _sub_path(grp, "M 15 8 L 22 15 M 22 8 L 15 15", stroke=c["accent_primary"], sw="2.6", cap="square", join="miter")
    elif kind == "mic":
        emit_hugeicon(grp, "MicOff01Icon" if urgent else "Mic01Icon", stroke=c["accent_primary"] if urgent else ink, stroke_width=sw)
    elif kind.startswith("bat"):
        if "chg" in kind:
            emit_hugeicon(grp, "BatteryCharging01Icon", stroke=ink, stroke_width=sw)
            _sub_rect(grp, 5, 9.5, 6, 5, rx=1, fill=c["accent_mint"])
        elif "000" in kind:
            emit_hugeicon(grp, "BatteryEmptyIcon", stroke=c["accent_primary"], stroke_width=sw)
        elif "020" in kind:
            emit_hugeicon(grp, "BatteryLowIcon", stroke=c["accent_primary"], stroke_width=sw)
        elif "040" in kind or "060" in kind:
            emit_hugeicon(grp, "BatteryMedium01Icon", stroke=ink, stroke_width=sw)
        else:
            emit_hugeicon(grp, "BatteryFullIcon", stroke=ink, stroke_width=sw)
    elif kind == "notif":
        emit_hugeicon(grp, "Notification01Icon", stroke=ink, stroke_width=sw)
        if urgent:
            _sub_circle(grp, 18.5, 5.5, 3, fill=c["accent_primary"], stroke=ink, sw="1.2")
    elif kind == "notif_off":
        emit_hugeicon(grp, "NotificationOff01Icon", stroke=c["ink_inactive"], stroke_width=sw)
    elif kind == "bt":
        emit_hugeicon(grp, "BluetoothIcon", stroke=ink, stroke_width=sw)
    elif kind == "klipper":
        emit_hugeicon(grp, "ClipboardIcon", stroke=ink, stroke_width=sw)
    elif kind == "bright":
        _sub_circle(grp, 12, 12, 4.5, fill=c["accent_secondary"])
        emit_hugeicon(grp, "Sun03Icon", stroke=ink, stroke_width=1.5)
    elif kind == "night":
        emit_hugeicon(grp, "Moon02Icon", stroke=c["accent_primary"] if urgent else ink, stroke_width=sw)
    elif kind == "usb":
        emit_hugeicon(grp, "UsbIcon", stroke=ink, stroke_width=sw)
    elif kind == "update":
        emit_hugeicon(grp, "Download04Icon", stroke=c["accent_primary"] if urgent else ink, stroke_width=sw)
    elif kind == "kdeconnect":
        emit_hugeicon(grp, "SmartPhone01Icon", stroke=ink, stroke_width=sw)
    elif kind == "keyboard":
        emit_hugeicon(grp, "KeyboardIcon", stroke=ink, stroke_width=sw)
    elif kind == "launcher_22":
        emit_hugeicon(grp, "Layers01Icon", stroke=ink, stroke_width=1.5, fill=c["accent_secondary"], tx=1, ty=1, scale=0.92)
        _sub_circle(grp, 12, 6.8, 2.2, fill=c["accent_primary"], stroke=ink, sw="1.2")
    elif kind == "configure":
        emit_hugeicon(grp, "Settings01Icon", stroke=ink, stroke_width=sw)
    elif kind == "go_up":
        emit_hugeicon(grp, "ArrowUp01Icon", stroke=ink, stroke_width=sw)
    elif kind == "go_down":
        emit_hugeicon(grp, "ArrowDown01Icon", stroke=ink, stroke_width=sw)
    elif kind == "go_prev":
        emit_hugeicon(grp, "ArrowLeft01Icon", stroke=ink, stroke_width=sw)
    elif kind == "go_next":
        emit_hugeicon(grp, "ArrowRight01Icon", stroke=ink, stroke_width=sw)
    elif kind == "search":
        emit_hugeicon(grp, "Search01Icon", stroke=ink, stroke_width=sw)
    elif kind == "menu":
        emit_hugeicon(grp, "Menu01Icon", stroke=ink, stroke_width=sw)
    elif kind == "view_icons":
        emit_hugeicon(grp, "GridViewIcon", stroke=ink, stroke_width=sw)
    elif kind == "view_details":
        emit_hugeicon(grp, "LeftToRightListBulletIcon", stroke=ink, stroke_width=sw)
    elif kind == "view_tree":
        emit_hugeicon(grp, "LayoutListIcon", stroke=ink, stroke_width=sw)
    elif kind == "split_lr":
        emit_hugeicon(grp, "LayoutTwoColumnIcon", stroke=ink, stroke_width=sw)
    elif kind == "split_tb":
        emit_hugeicon(grp, "LayoutTwoRowIcon", stroke=ink, stroke_width=sw)
    elif kind == "refresh":
        emit_hugeicon(grp, "RefreshIcon", stroke=ink, stroke_width=sw)
    elif kind == "folder_new":
        emit_hugeicon(grp, "FolderAddIcon", stroke=ink, stroke_width=sw)
    elif kind == "doc_new":
        emit_hugeicon(grp, "FileAddIcon", stroke=ink, stroke_width=sw)
    elif kind == "copy":
        emit_hugeicon(grp, "Copy01Icon", stroke=ink, stroke_width=sw)
    elif kind == "cut":
        emit_hugeicon(grp, "Scissor01Icon", stroke=ink, stroke_width=sw)
    elif kind == "rename":
        emit_hugeicon(grp, "Edit02Icon", stroke=ink, stroke_width=sw)
    elif kind == "sort":
        emit_hugeicon(grp, "FilterHorizontalIcon", stroke=ink, stroke_width=sw)
    elif kind == "hidden":
        emit_hugeicon(grp, "EyeIcon", stroke=ink, stroke_width=sw)
    elif kind == "zoom_in":
        emit_hugeicon(grp, "ZoomInAreaIcon", stroke=ink, stroke_width=sw)
    elif kind == "zoom_out":
        emit_hugeicon(grp, "ZoomOutAreaIcon", stroke=ink, stroke_width=sw)
    elif kind == "props":
        emit_hugeicon(grp, "InformationCircleIcon", stroke=ink, stroke_width=sw)
    elif kind == "ok":
        emit_hugeicon(grp, "Tick01Icon", stroke=ink, stroke_width=sw)
    elif kind == "tab_new":
        emit_hugeicon(grp, "Add01Icon", stroke=ink, stroke_width=sw)
    elif kind == "close":
        emit_hugeicon(grp, "Cancel01Icon", stroke=ink, stroke_width=sw)
    elif kind == "play":
        emit_hugeicon(grp, "PlayIcon", stroke=ink, stroke_width=sw)
    elif kind == "pause":
        emit_hugeicon(grp, "PauseIcon", stroke=ink, stroke_width=sw)
    elif kind == "stop":
        emit_hugeicon(grp, "StopIcon", stroke=ink, stroke_width=sw)
    elif kind == "prev":
        emit_hugeicon(grp, "PreviousIcon", stroke=ink, stroke_width=sw)
    elif kind == "next":
        emit_hugeicon(grp, "NextIcon", stroke=ink, stroke_width=sw)
    elif kind == "lock":
        emit_hugeicon(grp, "LockIcon", stroke=ink, stroke_width=sw)
    elif kind == "reboot":
        emit_hugeicon(grp, "ReloadIcon", stroke=ink, stroke_width=sw)
    elif kind == "shutdown":
        emit_hugeicon(grp, "ShutDownIcon", stroke=c["ink"], stroke_width=sw)
    elif kind == "logout":
        emit_hugeicon(grp, "Logout01Icon", stroke=ink, stroke_width=sw)
    elif kind in {"folder", "inode-directory"}:
        emit_hugeicon(grp, "Folder01Icon", stroke=ink, stroke_width=sw)
    elif kind == "home":
        emit_hugeicon(grp, "Home01Icon", stroke=ink, stroke_width=sw)
    elif kind == "desktop":
        emit_hugeicon(grp, "ComputerIcon", stroke=ink, stroke_width=sw)
    elif kind == "docs":
        emit_hugeicon(grp, "File02Icon", stroke=ink, stroke_width=sw)
    elif kind == "downloads":
        emit_hugeicon(grp, "Download04Icon", stroke=ink, stroke_width=sw)
    elif kind == "music":
        emit_hugeicon(grp, "MusicNote03Icon", stroke=ink, stroke_width=sw)
    elif kind == "pictures":
        emit_hugeicon(grp, "Image01Icon", stroke=ink, stroke_width=sw)
    elif kind == "videos":
        emit_hugeicon(grp, "Video01Icon", stroke=ink, stroke_width=sw)
    elif kind == "network":
        emit_hugeicon(grp, "Globe02Icon", stroke=ink, stroke_width=sw)
    elif kind == "recent":
        emit_hugeicon(grp, "Clock01Icon", stroke=ink, stroke_width=sw)
    elif kind == "trash":
        emit_hugeicon(grp, "Delete02Icon", stroke=ink, stroke_width=sw)
    elif kind == "disk":
        emit_hugeicon(grp, "HardDriveIcon", stroke=ink, stroke_width=sw)
    elif kind == "optical":
        emit_hugeicon(grp, "CdIcon", stroke=ink, stroke_width=sw)
    elif kind == "git":
        emit_hugeicon(grp, "GitBranchIcon", stroke=ink, stroke_width=sw)
    elif kind == "dev":
        emit_hugeicon(grp, "CodeIcon", stroke=ink, stroke_width=sw)
    elif kind == "edu":
        emit_hugeicon(grp, "BookOpen01Icon", stroke=ink, stroke_width=sw)
    elif kind == "games":
        emit_hugeicon(grp, "GameController01Icon", stroke=ink, stroke_width=sw)
    elif kind == "graphics":
        emit_hugeicon(grp, "PaintBoardIcon", stroke=ink, stroke_width=sw)
    elif kind == "help":
        emit_hugeicon(grp, "HelpCircleIcon", stroke=ink, stroke_width=sw)
    elif kind == "office":
        emit_hugeicon(grp, "File01Icon", stroke=ink, stroke_width=sw)
    elif kind == "util":
        emit_hugeicon(grp, "SlidersHorizontalIcon", stroke=ink, stroke_width=sw)
    elif kind == "bookmarks":
        emit_hugeicon(grp, "Bookmark01Icon", stroke=ink, stroke_width=sw)
    elif kind == "other":
        emit_hugeicon(grp, "CommandIcon", stroke=ink, stroke_width=sw)
    else:
        emit_hugeicon(grp, "LayoutGridIcon", stroke=ink, stroke_width=sw)


def _build_plasma_tray_icons(tokens: dict[str, Any], plasma_icons_dir: Path) -> list[Path]:
    c = tokens["colors"]
    written: list[Path] = []

    def emit_sheet(filename: str, w: int, h: int, items: list[tuple[str, int, int, str, dict[str, Any]]]) -> None:
        root = _new_svg(w, h)
        for eid, ox, oy, kind, kw in items:
            grp = etree.SubElement(root, f"{{{SVG_NS}}}g", attrib={"id": eid})
            _sub_rect(grp, ox, oy, 22, 22, fill="#000000", opacity="0")
            _draw_24_glyph(grp, ox, oy, kind, c, scale=22.0 / 24.0, **kw)
        p = plasma_icons_dir / filename
        _write_bytes(p, _to_bytes(root))
        written.append(p)

    emit_sheet(
        "audio.svg",
        240,
        64,
        [
            ("audio-volume-muted", 8, 8, "vol_0", {}),
            ("audio-volume-low", 36, 8, "vol_1", {}),
            ("audio-volume-medium", 64, 8, "vol_2", {}),
            ("audio-volume-high", 92, 8, "vol_3", {}),
            ("audio-volume-high-warning", 120, 8, "vol_3", {"urgent": True}),
            ("audio-volume-high-danger", 148, 8, "vol_3", {"urgent": True}),
            ("16-16-audio-volume-muted", 8, 36, "vol_0", {}),
            ("16-16-audio-volume-low", 36, 36, "vol_1", {}),
            ("16-16-audio-volume-medium", 64, 36, "vol_2", {}),
            ("16-16-audio-volume-high", 92, 36, "vol_3", {}),
        ],
    )

    bat_items: list[tuple[str, int, int, str, dict[str, Any]]] = [
        ("Battery", 8, 8, "bat_100", {}),
        ("22-22-Battery", 8, 36, "bat_100", {}),
        ("AcAdapter", 36, 8, "bat_chg", {}),
        ("22-22-AcAdapter", 36, 36, "bat_chg", {}),
        ("Unavailable", 64, 8, "bat_000", {}),
        ("22-22-Unavailable", 64, 36, "bat_000", {}),
        ("battery-ups", 92, 8, "bat_080", {}),
        ("22-22-battery-ups", 92, 36, "bat_080", {}),
    ]
    for idx, pct in enumerate(range(0, 101, 10)):
        ox = 120 + idx * 28
        bk = f"bat_{pct:03d}"
        bat_items.append((f"Fill{pct}", ox, 8, bk, {}))
        bat_items.append((f"22-22-Fill{pct}", ox, 36, bk, {}))
    emit_sheet("battery.svg", 440, 64, bat_items)

    emit_sheet(
        "network.svg",
        432,
        64,
        [
            ("network-wireless-100", 8, 8, "wifi_100", {}),
            ("network-wireless-80", 36, 8, "wifi_75", {}),
            ("network-wireless-60", 64, 8, "wifi_50", {}),
            ("network-wireless-40", 92, 8, "wifi_50", {}),
            ("network-wireless-20", 120, 8, "wifi_25", {}),
            ("network-wireless-0", 148, 8, "wifi_25", {}),
            ("network-wireless-connected-100", 8, 36, "wifi_100", {}),
            ("network-wireless-connected-80", 36, 36, "wifi_75", {}),
            ("network-wireless-connected-60", 64, 36, "wifi_50", {}),
            ("network-wireless-connected-40", 92, 36, "wifi_50", {}),
            ("network-wireless-connected-20", 120, 36, "wifi_25", {}),
            ("network-wireless-connected-00", 148, 36, "wifi_25", {}),
            ("network-wireless-available", 176, 8, "wifi_75", {}),
            ("network-wireless-on", 176, 36, "wifi_100", {}),
            ("network-wireless-off", 204, 8, "wifi_off", {}),
            ("network-wireless-disconnected", 204, 36, "wifi_off", {}),
            ("network-unavailable", 232, 8, "wifi_off", {}),
            ("network-wired", 260, 8, "wired", {}),
            ("network-wired-activated", 260, 36, "wired", {}),
            ("network-wired-available", 288, 8, "wired", {}),
            ("network-vpn", 316, 8, "lock", {}),
            ("network-bluetooth", 344, 8, "bt", {}),
            ("network-bluetooth-activated", 344, 36, "bt", {}),
            ("flightmode-on", 372, 8, "airplane", {"urgent": True}),
            ("network-flightmode-on", 372, 36, "airplane", {"urgent": True}),
            ("flightmode-off", 400, 8, "airplane", {"urgent": False}),
            ("network-flightmode-off", 400, 36, "airplane", {"urgent": False}),
        ],
    )

    emit_sheet(
        "notification.svg",
        240,
        64,
        [
            ("notification-inactive", 8, 8, "notif", {"urgent": False}),
            ("notification-empty", 36, 8, "notif", {"urgent": False}),
            ("notification-active", 64, 8, "notif", {"urgent": True}),
            ("notification-progress-active", 92, 8, "notif", {"urgent": True}),
            ("notification-progress-inactive", 120, 8, "notif", {"urgent": False}),
            ("notification-disabled", 148, 8, "notif_off", {}),
            ("expander-bottom", 8, 36, "go_up", {}),
            ("expander-top", 36, 36, "go_up", {}),
            ("expander-left", 64, 36, "go_up", {}),
            ("expander-right", 92, 36, "go_up", {}),
        ],
    )

    emit_sheet("klipper.svg", 80, 38, [("klipper", 8, 8, "klipper", {}), ("22-22-klipper", 36, 8, "klipper", {})])
    emit_sheet("device.svg", 104, 38, [("device-notifier", 8, 8, "usb", {}), ("22-22-device-notifier", 36, 8, "usb", {}), ("16-16-device-notifier", 64, 8, "usb", {})])
    emit_sheet("configure.svg", 104, 38, [("configure", 8, 8, "configure", {}), ("22-22-configure", 36, 8, "configure", {}), ("16-16-configure", 64, 8, "configure", {})])
    emit_sheet(
        "start.svg",
        240,
        38,
        [
            ("start-here-kde", 8, 8, "launcher_22", {}),
            ("start-here", 36, 8, "launcher_22", {}),
            ("start-here-symbolic", 64, 8, "launcher_22", {}),
            ("22-22-start-here-kde", 92, 8, "launcher_22", {}),
            ("22-22-start-here", 120, 8, "launcher_22", {}),
            ("16-16-start-here-kde", 148, 8, "launcher_22", {}),
            ("16-16-start-here", 176, 8, "launcher_22", {}),
        ],
    )
    emit_sheet(
        "system.svg",
        240,
        64,
        [
            ("system-lock-screen", 8, 8, "lock", {}),
            ("22-22-system-lock-screen", 8, 36, "lock", {}),
            ("system-suspend", 36, 8, "night", {}),
            ("22-22-system-suspend", 36, 36, "night", {}),
            ("system-reboot", 64, 8, "reboot", {}),
            ("22-22-system-reboot", 64, 36, "reboot", {}),
            ("system-shutdown", 92, 8, "shutdown", {}),
            ("22-22-system-shutdown", 92, 36, "shutdown", {}),
            ("system-log-out", 120, 8, "logout", {}),
            ("22-22-system-log-out", 120, 36, "logout", {}),
            ("system-search", 148, 8, "search", {}),
            ("22-22-system-search", 148, 36, "search", {}),
        ],
    )
    emit_sheet(
        "media.svg",
        200,
        64,
        [
            ("media-playback-playing", 8, 8, "play", {}),
            ("media-playback-paused", 36, 8, "pause", {}),
            ("media-playback-stopped", 64, 8, "stop", {}),
            ("22-22-media-playback-start", 8, 36, "play", {}),
            ("22-22-media-playback-pause", 36, 36, "pause", {}),
            ("22-22-media-playback-stop", 64, 36, "stop", {}),
            ("22-22-media-skip-backward", 92, 36, "prev", {}),
            ("22-22-media-skip-forward", 120, 36, "next", {}),
        ],
    )
    emit_sheet(
        "input.svg",
        160,
        38,
        [
            ("input-keyboard", 8, 8, "keyboard", {}),
            ("22-22-input-keyboard", 36, 8, "keyboard", {}),
            ("input-keyboard-brightness", 64, 8, "bright", {}),
            ("22-22-input-keyboard-brightness", 92, 8, "bright", {}),
            ("input-caps-on", 120, 8, "go_up", {}),
        ],
    )
    emit_sheet("kdeconnect.svg", 104, 38, [("kdeconnect", 8, 8, "kdeconnect", {}), ("22-22-kdeconnect", 36, 8, "kdeconnect", {}), ("16-16-kdeconnect", 64, 8, "kdeconnect", {})])
    upd = [
        ("software-updates-updates", 8, 8, "update", {"urgent": False}),
        ("software-updates-important", 36, 8, "update", {"urgent": True}),
        ("software-updates-security", 64, 8, "update", {"urgent": True}),
        ("software-updates-inactive", 92, 8, "update", {"urgent": False}),
    ]
    emit_sheet("software.svg", 130, 38, upd)
    emit_sheet("update.svg", 130, 38, upd + [("update-none", 8, 8, "update", {"urgent": False})])
    return written


def build_all_icons(tokens: dict[str, Any], root: Path) -> list[Path]:
    c = tokens["colors"]
    ic = tokens["icons"]
    theme_dir = root / "dist" / "icons" / ic["theme_slug"]
    plasma_icons_dir = root / "dist" / "plasma" / "desktoptheme" / tokens["meta"]["slug"] / "icons"
    written: list[Path] = []

    index_ini = "\n".join(
        [
            "[Icon Theme]",
            f"Name={ic['theme_name']}",
            f"Comment=Die-cut Swiss Neo-Brutalist icon theme with Hugeicons Stroke Rounded for {tokens['meta']['display_name']}",
            "Inherits=breeze,hicolor",
            "Directories=places/16,devices/16,categories/16,actions/16,status/22,status/32,status/48,actions/22,categories/22,actions/24,places/48,apps/16,apps/22,apps/24,apps/32,apps/48,apps/64,apps/128,apps/scalable,mimetypes/48",
            "",
            "[places/16]",
            "Size=16",
            "Context=Places",
            "Type=Scalable",
            "MinSize=16",
            "MaxSize=24",
            "",
            "[devices/16]",
            "Size=16",
            "Context=Devices",
            "Type=Scalable",
            "MinSize=16",
            "MaxSize=24",
            "",
            "[categories/16]",
            "Size=16",
            "Context=Categories",
            "Type=Scalable",
            "MinSize=16",
            "MaxSize=24",
            "",
            "[actions/16]",
            "Size=16",
            "Context=Actions",
            "Type=Scalable",
            "MinSize=16",
            "MaxSize=24",
            "",
            "[status/22]",
            "Size=22",
            "Context=Status",
            "Type=Scalable",
            "MinSize=18",
            "MaxSize=32",
            "",
            "[status/32]",
            "Size=32",
            "Context=Status",
            "Type=Scalable",
            "MinSize=24",
            "MaxSize=48",
            "",
            "[status/48]",
            "Size=48",
            "Context=Status",
            "Type=Scalable",
            "MinSize=36",
            "MaxSize=256",
            "",
            "[actions/22]",
            "Size=22",
            "Context=Actions",
            "Type=Scalable",
            "MinSize=18",
            "MaxSize=36",
            "",
            "[categories/22]",
            "Size=22",
            "Context=Categories",
            "Type=Scalable",
            "MinSize=18",
            "MaxSize=32",
            "",
            "[actions/24]",
            "Size=24",
            "Context=Actions",
            "Type=Scalable",
            "MinSize=20",
            "MaxSize=36",
            "",
            "[places/48]",
            "Size=48",
            "Context=Places",
            "Type=Scalable",
            "MinSize=36",
            "MaxSize=256",
            "",
            "[apps/16]",
            "Size=16",
            "Context=Applications",
            "Type=Fixed",
            "",
            "[apps/22]",
            "Size=22",
            "Context=Applications",
            "Type=Fixed",
            "",
            "[apps/24]",
            "Size=24",
            "Context=Applications",
            "Type=Fixed",
            "",
            "[apps/32]",
            "Size=32",
            "Context=Applications",
            "Type=Fixed",
            "",
            "[apps/48]",
            "Size=48",
            "Context=Applications",
            "Type=Scalable",
            "MinSize=36",
            "MaxSize=256",
            "",
            "[apps/64]",
            "Size=64",
            "Context=Applications",
            "Type=Fixed",
            "",
            "[apps/128]",
            "Size=128",
            "Context=Applications",
            "Type=Fixed",
            "",
            "[apps/scalable]",
            "Size=48",
            "Context=Applications",
            "Type=Scalable",
            "MinSize=16",
            "MaxSize=256",
            "",
            "[mimetypes/48]",
            "Size=48",
            "Context=MimeTypes",
            "Type=Scalable",
            "MinSize=32",
            "MaxSize=256",
            "",
        ]
    )
    idx_path = theme_dir / "index.theme"
    _write_text(idx_path, index_ini)
    written.append(idx_path)

    def _make_recolorable(root: etree._Element) -> None:
        ink = c["ink"]
        dark_theme = "dark" in str(ic.get("theme_slug", ""))
        fallback = str(tokens.get("dark", {}).get("ink_primary", "#F4EFE6")) if dark_theme else ink
        style_el = etree.Element(
            f"{{{SVG_NS}}}style",
            attrib={"id": "current-color-scheme", "type": "text/css"},
        )
        style_el.text = f".ColorScheme-Text {{ color:{fallback}; }}"
        root.insert(0, style_el)
        for el in root.iter():
            if el is style_el:
                continue
            recolor = False
            if el.get("stroke") == ink:
                el.set("stroke", "currentColor")
                recolor = True
            if el.get("fill") == ink:
                el.set("fill", "currentColor")
                recolor = True
            if recolor:
                classes = (el.get("class") or "").split()
                if "ColorScheme-Text" not in classes:
                    classes.append("ColorScheme-Text")
                el.set("class", " ".join(classes))

    def emit_24_grid_file(rel: Path, kind: str, size: int, *, urgent: bool = False, mirror: bool = False) -> None:
        r = _new_svg(size, size, 24, 24)
        dense_16 = size <= 16 or kind.startswith(("wifi_", "bat_", "notif")) or kind in {"configure", "keyboard"}
        sw_val = 1.35 if dense_16 else 1.5
        target = r
        if mirror:
            target = etree.SubElement(r, f"{{{SVG_NS}}}g", attrib={"transform": "translate(24 0) scale(-1 1)"})
        _draw_24_glyph(target, 0, 0, kind, c, urgent=urgent, sw=sw_val)
        _make_recolorable(r)
        p = theme_dir / rel
        _write_bytes(p, _to_bytes(r))
        written.append(p)

    status_map = [
        ("network-wireless-signal-none-symbolic", "wifi_25", False),
        ("network-wireless-signal-weak-symbolic", "wifi_25", False),
        ("network-wireless-signal-ok-symbolic", "wifi_50", False),
        ("network-wireless-signal-good-symbolic", "wifi_75", False),
        ("network-wireless-signal-excellent-symbolic", "wifi_100", False),
        ("network-wireless-connected-00", "wifi_25", False),
        ("network-wireless-connected-25", "wifi_25", False),
        ("network-wireless-connected-50", "wifi_50", False),
        ("network-wireless-connected-75", "wifi_75", False),
        ("network-wireless-connected-100", "wifi_100", False),
        ("network-wireless-disconnected", "wifi_off", True),
        ("network-wired-symbolic", "wired", False),
        ("network-wired-activated", "wired", False),
        ("network-flightmode-on", "airplane", True),
        ("network-flightmode-off", "airplane", False),
        ("airplane-mode-symbolic", "airplane", True),
        ("audio-volume-muted", "vol_0", False),
        ("audio-volume-low", "vol_1", False),
        ("audio-volume-medium", "vol_2", False),
        ("audio-volume-high", "vol_3", False),
        ("audio-input-microphone-symbolic", "mic", False),
        ("microphone-sensitivity-muted", "mic", True),
        ("battery-000", "bat_000", True),
        ("battery-020", "bat_020", True),
        ("battery-040", "bat_040", False),
        ("battery-060", "bat_060", False),
        ("battery-080", "bat_080", False),
        ("battery-100", "bat_100", False),
        ("battery-000-charging", "bat_chg", False),
        ("battery-040-charging", "bat_chg", False),
        ("battery-080-charging", "bat_chg", False),
        ("battery-100-charging", "bat_chg", False),
        ("notifications", "notif", False),
        ("notifications-disabled", "notif_off", False),
        ("notification-active", "notif", True),
        ("notification-inactive", "notif", False),
        ("network-bluetooth", "bt", False),
        ("klipper", "klipper", False),
        ("brightness-high", "bright", False),
        ("brightness-medium", "bright", False),
        ("brightness-low", "bright", False),
        ("video-display-brightness", "bright", False),
        ("video-display-brightness-symbolic", "bright", False),
        ("display-brightness", "bright", False),
        ("display-brightness-symbolic", "bright", False),
        ("xfpm-brightness-lcd", "bright", False),
        ("xfpm-brightness-keyboard", "bright", False),
        ("redshift-status-on", "night", True),
        ("drive-removable-media", "usb", False),
        ("software-updates-updates", "update", False),
        ("software-updates-important", "update", True),
        ("update-none", "update", False),
        ("update-low", "update", False),
        ("update-medium", "update", True),
        ("update-high", "update", True),
        ("kdeconnect", "kdeconnect", False),
        ("input-keyboard", "keyboard", False),
    ]
    for name, kind, urg in status_map:
        emit_24_grid_file(Path("status") / "22" / f"{name}.svg", kind, 22, urgent=urg)

    for mirror in (False, True):
        suffix = "-rtl" if mirror else ""
        emit_24_grid_file(Path("status") / "22" / f"audio-volume-muted-symbolic{suffix}.svg", "vol_0", 22, mirror=mirror)
        emit_24_grid_file(Path("status") / "22" / f"audio-volume-high-symbolic{suffix}.svg", "vol_3", 22, mirror=mirror)

    actions_common = [
        ("go-up", "go_up"),
        ("go-previous", "go_prev"),
        ("go-previous-symbolic", "go_prev"),
        ("go-next", "go_next"),
        ("go-next-symbolic", "go_next"),
        ("go-home", "home"),
        ("arrow-up", "go_up"),
        ("arrow-down", "go_down"),
        ("arrow-left", "go_prev"),
        ("arrow-right", "go_next"),
        ("view-list-icons", "view_icons"),
        ("view-list-details", "view_details"),
        ("view-list-tree", "view_tree"),
        ("view-split-left-right", "split_lr"),
        ("view-split-top-bottom", "split_tb"),
        ("view-close", "close"),
        ("edit-find", "search"),
        ("search", "search"),
        ("system-search", "search"),
        ("application-menu", "menu"),
        ("open-menu", "menu"),
        ("open-menu-symbolic", "menu"),
        ("configure", "configure"),
        ("view-refresh", "refresh"),
        ("folder-new", "folder_new"),
        ("document-new", "doc_new"),
        ("edit-copy", "copy"),
        ("edit-cut", "cut"),
        ("edit-paste", "klipper"),
        ("edit-delete", "trash"),
        ("edit-rename", "rename"),
        ("view-sort", "sort"),
        ("view-hidden", "hidden"),
        ("zoom-in", "zoom_in"),
        ("zoom-out", "zoom_out"),
        ("document-properties", "props"),
        ("window-close", "close"),
        ("dialog-ok", "ok"),
        ("dialog-cancel", "close"),
        ("tab-new", "tab_new"),
        ("bookmark-new", "bookmarks"),
        ("media-playback-start", "play"),
        ("media-playback-pause", "pause"),
        ("media-playback-stop", "stop"),
        ("media-skip-backward", "prev"),
        ("media-skip-forward", "next"),
        ("system-lock-screen", "lock"),
        ("system-suspend", "night"),
        ("system-reboot", "reboot"),
        ("system-shutdown", "shutdown"),
        ("system-log-out", "logout"),
        ("start-here-kde-symbolic", "launcher_22"),
        ("start-here-symbolic", "launcher_22"),
        ("user-desktop", "desktop"),
        ("desktop", "desktop"),
    ]
    for name, kind in actions_common:
        emit_24_grid_file(Path("actions") / "16" / f"{name}.svg", kind, 16)
        emit_24_grid_file(Path("actions") / "22" / f"{name}.svg", kind, 22)
        emit_24_grid_file(Path("actions") / "24" / f"{name}.svg", kind, 24)

    brightness_names = (
        "video-display-brightness",
        "video-display-brightness-symbolic",
        "display-brightness",
        "display-brightness-symbolic",
        "brightness-high",
        "brightness-medium",
        "brightness-low",
        "xfpm-brightness-lcd",
        "xfpm-brightness-keyboard",
    )
    for bname in brightness_names:
        for sz in (16, 22, 24):
            emit_24_grid_file(Path("actions") / str(sz) / f"{bname}.svg", "bright", sz)
        for sz in (22, 32, 48):
            emit_24_grid_file(Path("status") / str(sz) / f"{bname}.svg", "bright", sz)
        emit_24_grid_file(Path("apps") / "48" / f"{bname}.svg", "bright", 48)
        emit_24_grid_file(Path("apps") / "scalable" / f"{bname}.svg", "bright", 48)

    cats = [
        ("applications-all", "all"),
        ("applications-development", "dev"),
        ("applications-education", "edu"),
        ("applications-games", "games"),
        ("applications-graphics", "graphics"),
        ("applications-internet", "network"),
        ("applications-multimedia", "videos"),
        ("applications-office", "office"),
        ("applications-other", "other"),
        ("applications-system", "configure"),
        ("applications-utilities", "util"),
        ("bookmarks", "bookmarks"),
        ("help-contents", "help"),
    ]
    for name, kind in cats:
        emit_24_grid_file(Path("categories") / "22" / f"{name}.svg", kind, 22)
        emit_24_grid_file(Path("categories") / "16" / f"{name}.svg", kind, 16)

    for name, kind in [
        ("folder", "folder"),
        ("inode-directory", "folder"),
        ("inode-directory-symbolic", "folder"),
        ("folder-home", "home"),
        ("user-home", "home"),
        ("user-desktop", "desktop"),
        ("desktop", "desktop"),
        ("folder-desktop", "desktop"),
        ("folder-documents", "docs"),
        ("folder-downloads", "downloads"),
        ("folder-music", "music"),
        ("folder-pictures", "pictures"),
        ("folder-videos", "videos"),
        ("folder-network", "network"),
        ("network-workgroup", "network"),
        ("document-open-recent", "recent"),
        ("folder-recent", "recent"),
        ("folder-development", "dev"),
        ("folder-git", "git"),
        ("user-trash", "trash"),
        ("user-trash-full", "trash"),
    ]:
        emit_24_grid_file(Path("places") / "16" / f"{name}.svg", kind, 16)

    for name, kind in [
        ("drive-harddisk", "disk"),
        ("drive-harddisk-root", "disk"),
        ("drive-removable-media", "usb"),
        ("drive-optical", "optical"),
        ("computer", "desktop"),
        ("media-flash", "usb"),
    ]:
        emit_24_grid_file(Path("devices") / "16" / f"{name}.svg", kind, 16)

    def emit_die_cut_app(size_dir: str, px_sz: int, name: str, kind: str, accent: str = "") -> None:
        r = _new_svg(px_sz, px_sz, 48, 48)
        _draw_silhouette_48(r, kind, c, accent)
        p = theme_dir / "apps" / size_dir / f"{name}.svg"
        _write_bytes(p, _to_bytes(r))
        written.append(p)

    def emit_die_cut_48(subdir: str, name: str, kind: str, accent: str = "") -> None:
        if subdir == "apps":
            for sdir, psz in (("16", 16), ("22", 22), ("24", 24), ("32", 32), ("48", 48), ("64", 64), ("128", 128), ("scalable", 48)):
                emit_die_cut_app(sdir, psz, name, kind, accent)
        else:
            r = _new_svg(48, 48)
            _draw_silhouette_48(r, kind, c, accent)
            p = theme_dir / subdir / "48" / f"{name}.svg"
            _write_bytes(p, _to_bytes(r))
            written.append(p)

    for name, kind, acc in [
        ("folder", "folder", c["accent_secondary"]),
        ("inode-directory", "folder", c["accent_secondary"]),
        ("inode-directory-symbolic", "folder", c["accent_secondary"]),
        ("folder-blue", "folder", c["accent_secondary"]),
        ("folder-root", "folder", c["accent_primary"]),
        ("folder-home", "folder_home", c["accent_secondary"]),
        ("user-desktop", "folder", c["accent_tertiary_fill"]),
        ("desktop", "folder", c["accent_tertiary_fill"]),
        ("folder-documents", "folder_docs", c["surface"]),
        ("folder-downloads", "folder_dl", c["accent_tertiary_fill"]),
        ("folder-pictures", "folder_pics", c["accent_indigo"]),
        ("folder-music", "folder_music", c["accent_primary"]),
        ("folder-videos", "folder_video", c["accent_secondary"]),
        ("folder-development", "folder_git", c["canvas"]),
        ("folder-git", "folder_git", c["surface"]),
        ("folder-network", "folder", c["accent_indigo"]),
        ("folder-remote", "folder", c["accent_indigo"]),
        ("document-open-recent", "folder_docs", c["canvas"]),
        ("drive-harddisk", "pkg", c["surface"]),
        ("drive-harddisk-root", "pkg", c["accent_secondary"]),
        ("user-trash", "trash", c["surface_alt"]),
        ("user-trash-full", "trash", c["accent_secondary"]),
    ]:
        emit_die_cut_48("places", name, kind, acc)

    apps_48 = [
        ("system-file-manager", "dolphin", ""),
        ("org.kde.dolphin", "dolphin", ""),
        ("dolphin", "dolphin", ""),
        ("utilities-terminal", "terminal", ""),
        ("org.kde.konsole", "terminal", ""),
        ("konsole", "terminal", ""),
        ("kate", "doc_md", c["surface"]),
        ("org.kde.kate", "doc_md", c["surface"]),
        ("kwrite", "doc", c["surface"]),
        ("org.kde.kwrite", "doc", c["surface"]),
        ("accessories-text-editor", "doc", c["surface"]),
        ("systemsettings", "settings", c["accent_indigo"]),
        ("preferences-system", "settings", c["accent_indigo"]),
        ("kvantum", "settings", c["accent_secondary"]),
        ("kmenuedit", "settings", c["accent_mint"]),
        ("firewall-config", "pkg", c["accent_primary"]),
        ("plasmadiscover", "discover", ""),
        ("org.kde.discover", "discover", ""),
        ("plasma-discover", "discover", ""),
        ("system-software-update", "discover", ""),
        ("update-low", "discover", ""),
        ("update-none", "discover", ""),
        ("org.kde.spectacle", "spectacle", ""),
        ("spectacle", "spectacle", ""),
        ("kamoso", "spectacle", ""),
        ("utilities-system-monitor", "monitor", ""),
        ("org.kde.plasma-systemmonitor", "monitor", ""),
        ("filelight", "monitor", ""),
        ("partitionmanager", "monitor", ""),
        ("firefox", "firefox", ""),
        ("org.mozilla.firefox", "firefox", ""),
        ("chromium", "chrome", ""),
        ("chromium-browser", "chrome", ""),
        ("google-chrome", "chrome", ""),
        ("google-chrome-stable", "chrome", ""),
        ("fedora-logo-icon", "fedora", ""),
        ("start-here-kde-fedora", "fedora", ""),
        ("distributor-logo-fedora", "fedora", ""),
        ("start-here-fedora", "fedora", ""),
        ("code", "code", ""),
        ("antigravity", "antigravity", ""),
        ("antigravity-ide", "antigravity", ""),
        ("git", "folder_git", ""),
        ("ark", "archive", ""),
        ("org.kde.ark", "archive", ""),
        ("utilities-file-archiver", "archive", ""),
        ("accessories-calculator", "calc", ""),
        ("org.kde.kalk", "calc", ""),
        ("org.kde.kcalc", "calc", ""),
        ("org.kde.gwenview", "image", ""),
        ("gwenview", "image", ""),
        ("kolourpaint", "image", ""),
        ("org.kde.okular", "doc_pdf", c["surface"]),
        ("okular", "doc_pdf", c["surface"]),
        ("vlc", "vlc", ""),
        ("dragonplayer", "media_video", ""),
        ("elisa", "media_audio", ""),
        ("kontact", "kontact", ""),
        ("org.kde.kontact", "kontact", ""),
        ("kmail", "kontact", ""),
        ("korganizer", "calc", ""),
        ("kaddressbook", "kontact", ""),
        ("help-browser", "doc_md", c["accent_secondary"]),
        ("kfind", "binary", ""),
        ("kfontview", "doc", c["canvas"]),
        ("kleopatra", "pkg", c["accent_indigo"]),
        ("kwalletmanager", "pkg", c["accent_secondary"]),
        ("kdeconnect", "binary", ""),
        ("krdc", "dolphin", ""),
        ("krfb", "dolphin", ""),
        ("krunner", "launcher", ""),
        ("skanpage", "doc", c["surface"]),
        ("printer", "doc", c["surface"]),
        ("org.fedoraproject.MediaWriter", "pkg", c["accent_primary"]),
        ("libreoffice-writer", "doc", c["accent_indigo"]),
        ("libreoffice-calc", "calc_sheet", c["surface"]),
        ("libreoffice-impress", "media_video", ""),
        ("libreoffice-draw", "image", ""),
        ("libreoffice-math", "calc", ""),
        ("libreoffice-startcenter", "launcher", ""),
        ("system-run", "binary", ""),
        ("system-log-out", "binary", ""),
    ]
    for name, kind, acc in apps_48:
        emit_die_cut_48("apps", name, kind, acc)

    mime_48 = [
        ("application-x-executable", "binary", ""),
        ("application-x-executable-symbolic", "binary", ""),
        ("application-octet-stream", "binary", ""),
        ("unknown", "doc", c["surface_alt"]),
        ("application-x-shellscript", "terminal", ""),
        ("text-x-shellscript", "terminal", ""),
        ("text-x-script", "terminal", ""),
        ("text-markdown", "doc_md", c["surface"]),
        ("text-plain", "doc", c["canvas"]),
        ("x-office-document", "doc", c["surface"]),
        ("application-json", "doc_code", c["accent_tertiary_fill"]),
        ("text-x-python", "doc_code", c["accent_secondary"]),
        ("application-x-compressed-tar", "archive", ""),
        ("application-x-tar", "archive", ""),
        ("application-gzip", "archive", ""),
        ("application-zip", "archive", ""),
        ("application-x-7z-compressed", "archive", ""),
        ("application-x-archive", "archive", ""),
        ("package-x-generic", "pkg", c["accent_secondary"]),
        ("application-x-rpm", "pkg", c["accent_primary"]),
        ("application-vnd.debian.binary-package", "pkg", c["accent_primary"]),
        ("application-x-appimage", "pkg", c["accent_tertiary_fill"]),
        ("application-pdf", "doc_pdf", c["surface"]),
        ("text-html", "doc_web", c["accent_indigo"]),
        ("text-css", "doc_code", c["accent_tertiary_fill"]),
        ("application-javascript", "doc_code", c["accent_secondary"]),
        ("image-x-generic", "image", ""),
        ("video-x-generic", "media_video", ""),
        ("audio-x-generic", "media_audio", ""),
    ]
    for name, kind, acc in mime_48:
        emit_die_cut_48("mimetypes", name, kind, acc)

    written.extend(slab_brand.emit_icon_theme(tokens, theme_dir))
    written.extend(_build_plasma_tray_icons(tokens, plasma_icons_dir))
    for logo_name, logo_dark in (("slab-logo-light.svg", False), ("slab-logo-dark.svg", True)):
        logo_path = root / "dist" / "icons" / logo_name
        _write_bytes(logo_path, slab_brand.logo_glyph_bytes(logo_dark))
        written.append(logo_path)
    return written
