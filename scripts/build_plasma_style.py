#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lxml import etree

from svg_engine import SVG_NS, NineSliceBuilder, NineSliceSpec, SvgDocument


def write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def _slice_parts(spec: NineSliceSpec) -> list[tuple[str, int, int, int, int]]:
    x1 = spec.left
    x2 = spec.left + spec.center_w
    y1 = spec.top
    y2 = spec.top + spec.center_h
    return [
        ("topleft", 0, 0, spec.left, spec.top),
        ("top", x1, 0, spec.center_w, spec.top),
        ("topright", x2, 0, spec.right, spec.top),
        ("left", 0, y1, spec.left, spec.center_h),
        ("center", x1, y1, spec.center_w, spec.center_h),
        ("right", x2, y1, spec.right, spec.center_h),
        ("bottomleft", 0, y2, spec.left, spec.bottom),
        ("bottom", x1, y2, spec.center_w, spec.bottom),
        ("bottomright", x2, y2, spec.right, spec.bottom),
    ]


def _circle_path(cx: int, cy: int, r: int) -> str:
    return f"M {cx - r} {cy} A {r} {r} 0 1 0 {cx + r} {cy} A {r} {r} 0 1 0 {cx - r} {cy} Z"


def _emit_transparent_box(doc: SvgDocument, prefix: str, ox: int, oy: int, spec: NineSliceSpec) -> None:
    pfx = f"{prefix}-" if prefix else ""
    for suffix, sx, sy, sw, sh in _slice_parts(spec):
        grp = doc.add_group(f"{pfx}{suffix}")
        doc.add_rect(ox + sx, oy + sy, sw, sh, "#000000", fill_opacity="0", stroke_opacity="0", parent=grp)


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    payload = {
        "KPackageStructure": "Plasma/Theme",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Category": "Plasma Theme",
            "Description": (
                "Slab Dark Warm Obsidian Neo-Brutalist theme for KDE Plasma 6"
                if m["slug"] == "slab-dark"
                else "Slab Light Swiss Print and Tactile Bento theme for KDE Plasma 6"
            ),
            "Id": m["slug"],
            "License": m["license_code"],
            "Name": m["display_name"],
            "ServiceTypes": ["Plasma/Theme"],
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "ServiceTypes": ["Plasma/Theme"],
        "X-KDE-PluginInfo-Author": m["author_name"],
        "X-KDE-PluginInfo-Email": m["author_email"],
        "X-KDE-PluginInfo-Name": m["slug"],
        "X-KDE-PluginInfo-Version": m["version"],
        "X-KDE-PluginInfo-License": m["license_code"],
        "X-Plasma-API": m["plasma_api"],
        "ContrastEffect": {"enabled": False},
        "BlurBehindEffect": {"enabled": False},
        "X-Slab-Accent": c["accent_primary"],
    }
    return json.dumps(payload, indent=2) + "\n"


def build_plasmarc(tokens: dict[str, Any]) -> str:
    return "\n".join(
        [
            "[Settings]",
            "FallbackTheme=default",
            "",
            "[ContrastEffect]",
            "enabled=false",
            "",
            "[BlurBehindEffect]",
            "enabled=false",
            "",
            "[AdaptiveTransparency]",
            "enabled=true",
            "",
        ]
    )


def _add_cardinal_docked(
    doc: SvgDocument,
    prefix: str,
    ox: int,
    oy: int,
    spec: NineSliceSpec,
    *,
    fill: str,
    border_color: str,
    border_w: int,
    margin_top: int,
    margin_bottom: int,
    margin_left: int,
    margin_right: int,
) -> None:
    widths = {
        "north": (0, 0, border_w, 0),
        "south": (border_w, 0, 0, 0),
        "west": (0, border_w, 0, 0),
        "east": (0, 0, 0, border_w),
    }.get(prefix, (border_w, border_w, border_w, border_w))
    layers = NineSliceBuilder.make_box_layers(
        spec,
        fill=fill,
        border_color=border_color,
        border_widths=widths,
    )
    NineSliceBuilder.emit_from_layers(doc, prefix, ox, oy, spec, layers)
    doc.add_margins(prefix, ox + spec.total_w + 4, oy, margin_top, margin_right, margin_bottom, margin_left)


def _svg_framed_surface_with_shadow(
    *,
    fill: str,
    border_color: str,
    border_w: int,
    radius: int,
    margin_top: int,
    margin_bottom: int,
    margin_left: int,
    margin_right: int,
    shadow_dx: int,
    shadow_dy: int,
    shadow_color: str,
    include_floating_thick: bool = False,
    include_cardinals: bool = False,
    include_dialog_cardinals: bool = False,
) -> bytes:
    doc = SvgDocument(600, 720)
    corner = max(radius + border_w + 2, radius + max(shadow_dx, shadow_dy) + 2, 10)
    spec = NineSliceSpec(corner, corner, corner, corner, 32, 32)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "",
        10,
        10,
        spec,
        fill=fill,
        border_color=border_color,
        border_w=border_w,
        radius=radius,
    )
    doc.add_margins("", 100, 10, margin_top, margin_right, margin_bottom, margin_left)

    sh_left = 10 if include_dialog_cardinals else 0
    sh_top = 8 if include_dialog_cardinals else 0
    sh_air_r = 8 if include_dialog_cardinals else 0
    sh_air_b = 8 if include_dialog_cardinals else 0
    sh_spec = NineSliceSpec(
        corner + sh_left,
        corner + sh_top,
        corner + shadow_dx + sh_air_r if include_dialog_cardinals else corner,
        corner + shadow_dy + sh_air_b if include_dialog_cardinals else corner,
        32,
        32,
    )
    NineSliceBuilder.emit_rounded_box(
        doc,
        "shadow",
        10,
        85,
        sh_spec,
        fill=shadow_color,
        border_color=shadow_color,
        border_w=0,
        radius=radius,
        shift=(sh_left + shadow_dx, sh_top + shadow_dy),
        inset_sides=(0, 0, sh_air_r, sh_air_b),
    )
    doc.add_margins("shadow", 110 + sh_left, 85, sh_top, shadow_dx + sh_air_r, shadow_dy + sh_air_b, sh_left)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "mask",
        180,
        10,
        spec,
        fill="#000000",
        border_color="#000000",
        border_w=0,
        radius=radius,
    )
    doc.add_hint_stretch_borders(10, 180)

    if include_floating_thick:
        fl_spec = NineSliceSpec(corner, corner, corner + shadow_dx, corner + shadow_dy, 32, 32)
        NineSliceBuilder.emit_rounded_box(
            doc,
            "floating",
            260,
            10,
            fl_spec,
            fill=fill,
            border_color=border_color,
            border_w=border_w,
            radius=radius,
            shadow=(shadow_dx, shadow_dy, shadow_color),
        )
        doc.add_margins(
            "floating",
            345,
            10,
            margin_top,
            margin_right + shadow_dx,
            margin_bottom + shadow_dy,
            margin_left,
        )

        NineSliceBuilder.emit_rounded_box(
            doc,
            "thick",
            260,
            85,
            spec,
            fill=fill,
            border_color=border_color,
            border_w=border_w,
            radius=radius,
        )
        doc.add_margins("thick", 345, 85, margin_top, margin_right, margin_bottom, margin_left)

    if include_cardinals:
        card_spec = NineSliceSpec(8, 8, 8, 8, 32, 32)
        for idx, direction in enumerate(("north", "south", "west", "east")):
            row_y = 200 + idx * 64
            _add_cardinal_docked(
                doc,
                direction,
                10,
                row_y,
                card_spec,
                fill=fill,
                border_color=border_color,
                border_w=border_w,
                margin_top=margin_top,
                margin_bottom=margin_bottom,
                margin_left=margin_left,
                margin_right=margin_right,
            )
            _emit_transparent_box(doc, f"{direction}-shadow", 95, row_y, NineSliceSpec(4, 4, 4, 4, 24, 24))

    if include_dialog_cardinals:
        for d_idx, dpfx in enumerate(("floating", "north", "south", "west", "east")):
            dy = 250 + d_idx * 88
            NineSliceBuilder.emit_rounded_box(
                doc,
                dpfx,
                10,
                dy,
                spec,
                fill=fill,
                border_color=border_color,
                border_w=border_w,
                radius=radius,
            )
            doc.add_margins(dpfx, 85, dy, margin_top, margin_right, margin_bottom, margin_left)
            NineSliceBuilder.emit_rounded_box(
                doc,
                f"{dpfx}-shadow",
                160,
                dy,
                sh_spec,
                fill=shadow_color,
                border_color=shadow_color,
                border_w=0,
                radius=radius,
                shift=(sh_left + shadow_dx, sh_top + shadow_dy),
                inset_sides=(0, 0, sh_air_r, sh_air_b),
            )
            doc.add_margins(f"{dpfx}-shadow", 260 + sh_left, dy, sh_top, shadow_dx + sh_air_r, shadow_dy + sh_air_b, sh_left)

    return doc.to_bytes()


def _svg_transparent_panel_background() -> bytes:
    doc = SvgDocument(260, 260)
    spec = NineSliceSpec(6, 6, 6, 6, 20, 20)
    _emit_transparent_box(doc, "", 10, 10, spec)
    _emit_transparent_box(doc, "shadow", 50, 10, spec)
    _emit_transparent_box(doc, "mask", 90, 10, spec)
    _emit_transparent_box(doc, "floating", 130, 10, spec)
    _emit_transparent_box(doc, "thick", 170, 10, spec)
    for idx, direction in enumerate(("north", "south", "west", "east")):
        y = 55 + idx * 45
        _emit_transparent_box(doc, direction, 10, y, spec)
        _emit_transparent_box(doc, f"{direction}-shadow", 55, y, spec)
    doc.add_margins("", 10, 225, 4, 4, 4, 4)
    doc.add_hint_stretch_borders(10, 240)
    return doc.to_bytes()


def _svg_button(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(400, 320)
    bw = g["border_sm"]
    r = rad["radius_control"]
    dx = g["shadow_sm"]["dx"]
    dy = g["shadow_sm"]["dy"]
    sh = g["shadow_sm"]["color"]
    corner = max(r + bw + 4, r + max(dx, dy) + 4, 12)
    spec_sh = NineSliceSpec(corner, corner, corner + dx, corner + dy, 32, 32)
    spec_flat = NineSliceSpec(corner, corner, corner, corner, 32, 32)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "normal",
        10,
        10,
        spec_flat,
        fill=c["surface"],
        border_color=c.get("border_primary", c["ink"]),
        border_w=bw,
        radius=r,
    )
    doc.add_margins("normal", 85, 10, 6, 6, 6, 6)

    if "hover_neutral" in c:
        hover_fill = c["hover_neutral"]
    else:
        hover_fill = c["accent_secondary"]
    NineSliceBuilder.emit_rounded_box(
        doc,
        "hover",
        10,
        75,
        spec_flat,
        fill=hover_fill,
        border_color=c.get("border_primary", c["ink"]),
        border_w=bw,
        radius=r,
    )
    doc.add_margins("hover", 85, 75, 1, 1, 1, 1)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "focus",
        10,
        140,
        spec_flat,
        fill=c["accent_selection_soft"] if "border_primary" in c else c["tint_yellow"],
        border_color=c.get("selection_border", c.get("border_primary", c["ink"])),
        border_w=bw,
        radius=r,
    )
    doc.add_margins("focus", 85, 140, 2, 2, 2, 2)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "pressed",
        10,
        205,
        spec_sh,
        fill=c.get("titlebar_deep_gold", c["accent_primary"]) if "border_primary" in c else c["accent_primary"],
        border_color=c.get("selection_border", c.get("border_primary", c["ink"])),
        border_w=bw,
        radius=r,
        shift=(dx, dy),
    )
    doc.add_margins("pressed", 85, 205, 6 + dy, 6, 6, 6 + dx)

    _emit_transparent_box(doc, "shadow", 130, 10, spec_flat)
    doc.add_margins("shadow", 200, 10, 1, 1, 1, 1)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "mask-normal",
        130,
        75,
        spec_flat,
        fill="#000000",
        border_color="#000000",
        border_w=0,
        radius=r,
    )

    NineSliceBuilder.emit_rounded_box(
        doc,
        "toolbutton-hover",
        240,
        10,
        spec_flat,
        fill=c["surface_hover"] if "border_primary" in c else c["canvas"],
        border_color=c.get("border_primary", c["ink"]),
        border_w=bw,
        radius=r,
        inset=(2, 2),
    )
    doc.add_margins("toolbutton-hover", 315, 10, 6, 8, 6, 8)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "toolbutton-focus",
        240,
        75,
        spec_flat,
        fill=c["accent_selection_soft"] if "border_primary" in c else c["tint_yellow"],
        border_color=c.get("selection_border", c.get("border_primary", c["ink"])),
        border_w=bw,
        radius=r,
        inset=(2, 2),
    )
    doc.add_margins("toolbutton-focus", 315, 75, 1, 1, 1, 1)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "toolbutton-pressed",
        240,
        140,
        spec_flat,
        fill=c.get("titlebar_deep_gold", c["accent_primary"]) if "border_primary" in c else c["accent_primary"],
        border_color=c.get("selection_border", c.get("border_primary", c["ink"])),
        border_w=bw,
        radius=r,
        inset=(2, 2),
    )
    doc.add_margins("toolbutton-pressed", 315, 140, 6, 8, 6, 8)

    doc.add_hint_stretch_borders(10, 285)
    return doc.to_bytes()


def _emit_bar_part(
    doc: SvgDocument,
    grp: etree._Element,
    ox: int,
    oy: int,
    sx: int,
    sy: int,
    sw: int,
    sh: int,
    lx: int,
    ly: int,
    lw: int,
    lh: int,
    color: str,
    edge: str,
    rad: int,
) -> None:
    bx0, by0, bx1, by1 = lx, ly, lx + lw, ly + lh
    ix0 = max(sx, bx0)
    iy0 = max(sy, by0)
    ix1 = min(sx + sw, bx1)
    iy1 = min(sy + sh, by1)
    if ix1 <= ix0 or iy1 <= iy0:
        return
    tl_r = 0
    tr_r = 0
    br_r = 0
    bl_r = 0
    if edge == "bottom":
        if ix0 == bx0:
            tl_r = rad
        if ix1 == bx1:
            tr_r = rad
    elif edge == "top":
        if ix0 == bx0:
            bl_r = rad
        if ix1 == bx1:
            br_r = rad
    elif edge == "left":
        if iy0 == by0:
            tr_r = rad
        if iy1 == by1:
            br_r = rad
    else:
        if iy0 == by0:
            tl_r = rad
        if iy1 == by1:
            bl_r = rad
    cw = ix1 - ix0
    ch = iy1 - iy0
    tl_r = min(tl_r, cw, ch)
    tr_r = min(tr_r, cw, ch)
    br_r = min(br_r, cw, ch)
    bl_r = min(bl_r, cw, ch)
    if tl_r == 0 and tr_r == 0 and br_r == 0 and bl_r == 0:
        doc.add_rect(ox + ix0, oy + iy0, cw, ch, color, parent=grp)
        return
    ax0, ay0, ax1, ay1 = ox + ix0, oy + iy0, ox + ix1, oy + iy1
    parts = [f"M {ax0 + tl_r} {ay0}"]
    parts.append(f"L {ax1 - tr_r} {ay0}")
    if tr_r > 0:
        parts.append(f"A {tr_r} {tr_r} 0 0 1 {ax1} {ay0 + tr_r}")
    parts.append(f"L {ax1} {ay1 - br_r}")
    if br_r > 0:
        parts.append(f"A {br_r} {br_r} 0 0 1 {ax1 - br_r} {ay1}")
    parts.append(f"L {ax0 + bl_r} {ay1}")
    if bl_r > 0:
        parts.append(f"A {bl_r} {bl_r} 0 0 1 {ax0} {ay1 - bl_r}")
    parts.append(f"L {ax0} {ay0 + tl_r}")
    if tl_r > 0:
        parts.append(f"A {tl_r} {tl_r} 0 0 1 {ax0 + tl_r} {ay0}")
    parts.append("Z")
    doc.add_path(" ".join(parts), fill=color, geometric=True, parent=grp)


def _bar_rect_for_edge(spec: NineSliceSpec, bar_w: int, bar_h: int, edge: str, inset_edge: int) -> tuple[int, int, int, int]:
    tw, th = spec.total_w, spec.total_h
    if edge in ("bottom", "top"):
        bx = (tw - bar_w) // 2
        by = (th - bar_h - inset_edge) if edge == "bottom" else inset_edge
        return (bx, by, bar_w, bar_h)
    by = (th - bar_w) // 2
    bx = inset_edge if edge == "left" else (tw - bar_h - inset_edge)
    return (bx, by, bar_h, bar_w)


def _emit_task_indicator(
    doc: SvgDocument,
    prefix: str,
    ox: int,
    oy: int,
    spec: NineSliceSpec,
    *,
    bar_w: int,
    bar_h: int,
    bar_color: str,
    edge: str,
    rad: int = 3,
    bottom_gap: int = 2,
) -> None:
    lx, ly, lw, lh = _bar_rect_for_edge(spec, bar_w, bar_h, edge, bottom_gap)
    for suffix, sx, sy, sw, sh in _slice_parts(spec):
        grp = doc.add_group(f"{prefix}-{suffix}")
        doc.add_rect(ox + sx, oy + sy, sw, sh, "#000000", fill_opacity="0", parent=grp)
        _emit_bar_part(doc, grp, ox, oy, sx, sy, sw, sh, lx, ly, lw, lh, bar_color, edge, rad)


def _attach_card_bar(
    doc: SvgDocument,
    prefix: str,
    ox: int,
    oy: int,
    spec: NineSliceSpec,
    *,
    bar_w: int,
    bar_h: int,
    bar_color: str,
    edge: str,
    rad: int,
    card_inset: tuple[int, int],
    border_w: int,
) -> None:
    edge_off = (card_inset[1] if edge in ("bottom", "top") else card_inset[0]) + border_w
    lx, ly, lw, lh = _bar_rect_for_edge(spec, bar_w, bar_h, edge, edge_off)
    for suffix, sx, sy, sw, sh in _slice_parts(spec):
        grp = doc.root.find(f".//{{{SVG_NS}}}g[@id='{prefix}-{suffix}']")
        if grp is not None:
            _emit_bar_part(doc, grp, ox, oy, sx, sy, sw, sh, lx, ly, lw, lh, bar_color, edge, rad)


def _svg_tasks(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(600, 520)
    bw = g["border_sm"]
    r = rad["radius_control"]
    is_dark = "border_primary" in c
    doc.add_hint_stretch_borders(10, 10)

    def spec_for(edge: str, cap_pad: int, span: int) -> NineSliceSpec:
        if edge in ("bottom", "top"):
            return NineSliceSpec(cap_pad, 14, cap_pad, 14, span, 24)
        return NineSliceSpec(14, cap_pad, 14, cap_pad, 24, span)

    def emit_task_state(state: str, col_idx: int, row_idx: int, cardinal: str) -> None:
        ox = 10 + col_idx * 94
        oy = 28 + row_idx * 78
        pfx = state if not cardinal else f"{cardinal}-{state}"
        edge = {
            "": "bottom",
            "south": "bottom",
            "north": "top",
            "west": "left",
            "east": "right",
        }[cardinal]
        card_inset = (2, 6) if edge in ("bottom", "top") else (6, 2)

        if state == "normal":
            sp = spec_for(edge, 21, 10)
            _emit_task_indicator(doc, pfx, ox, oy, sp, bar_w=16, bar_h=4, bar_color=c["ink"], edge=edge, rad=3, bottom_gap=4)
        elif state == "minimized":
            sp = spec_for(edge, 22, 8)
            _emit_task_indicator(doc, pfx, ox, oy, sp, bar_w=12, bar_h=3, bar_color=c["ink_disabled"], edge=edge, rad=2, bottom_gap=4)
        elif state == "hover":
            sp = spec_for(edge, 19, 14)
            NineSliceBuilder.emit_rounded_box(
                doc,
                pfx,
                ox,
                oy,
                sp,
                fill=c["surface_alt"] if is_dark else c["canvas"],
                border_color=c.get("border_primary", c["ink"]),
                border_w=bw,
                radius=r,
                inset=card_inset,
            )
            _attach_card_bar(doc, pfx, ox, oy, sp, bar_w=20, bar_h=4, bar_color=c["ink"], edge=edge, rad=3, card_inset=card_inset, border_w=bw)
        elif state == "focus":
            sp = spec_for(edge, 17, 18)
            NineSliceBuilder.emit_rounded_box(
                doc,
                pfx,
                ox,
                oy,
                sp,
                fill=c["accent_selection_soft"] if is_dark else c["tint_yellow"],
                border_color=c.get("selection_border", c["accent_primary"]) if is_dark else c.get("border_primary", c["ink"]),
                border_w=bw,
                radius=r,
                inset=card_inset,
            )
            _attach_card_bar(doc, pfx, ox, oy, sp, bar_w=24, bar_h=4, bar_color=c["accent_primary"], edge=edge, rad=3, card_inset=card_inset, border_w=bw)
        elif state == "attention":
            sp = spec_for(edge, 17, 18)
            NineSliceBuilder.emit_rounded_box(
                doc,
                pfx,
                ox,
                oy,
                sp,
                fill="#4A2320" if is_dark else c["tint_coral"],
                border_color=c["tint_coral"] if is_dark else c.get("border_primary", c["ink"]),
                border_w=bw,
                radius=r,
                inset=card_inset,
            )
            _attach_card_bar(
                doc,
                pfx,
                ox,
                oy,
                sp,
                bar_w=24,
                bar_h=4,
                bar_color=c["tint_coral"] if is_dark else c["accent_primary"],
                edge=edge,
                rad=3,
                card_inset=card_inset,
                border_w=bw,
            )
            tr_grp = doc.root.find(f".//{{{SVG_NS}}}g[@id='{pfx}-topright']")
            if tr_grp is not None:
                hx = ox + sp.total_w - 11
                hy = oy + card_inset[1] + 2
                doc.add_path(f"M {hx} {hy} L {hx + 6} {hy} L {hx + 6} {hy + 6} Z", fill=c["tint_coral"] if is_dark else c["ink"], parent=tr_grp)
        else:
            sp = spec_for(edge, 8, 24)
            _emit_task_indicator(doc, pfx, ox, oy, sp, bar_w=36, bar_h=8, bar_color=c["ink"], edge=edge, rad=3, bottom_gap=4)
            lx, ly, lw, lh = _bar_rect_for_edge(sp, 32, 4, edge, 6)
            for suffix, sx, sy, sw, sh in _slice_parts(sp):
                grp = doc.root.find(f".//{{{SVG_NS}}}g[@id='{pfx}-{suffix}']")
                if grp is not None:
                    _emit_bar_part(doc, grp, ox, oy, sx, sy, sw, sh, lx, ly, lw, lh, c["accent_primary"], edge, 3)

        if edge == "bottom":
            doc.add_margins(pfx, ox + sp.total_w + 2, oy, 8, 8, 10, 8)
        elif edge == "top":
            doc.add_margins(pfx, ox + sp.total_w + 2, oy, 10, 8, 8, 8)
        elif edge == "left":
            doc.add_margins(pfx, ox + sp.total_w + 2, oy, 8, 8, 8, 10)
        else:
            doc.add_margins(pfx, ox + sp.total_w + 2, oy, 8, 10, 8, 8)

    states = ("normal", "hover", "focus", "minimized", "attention", "progress")
    cardinals = ("", "north", "south", "west", "east")
    for r_i, card in enumerate(cardinals):
        for c_i, st in enumerate(states):
            emit_task_state(st, c_i, r_i, card)

    ge_grp = doc.add_group("group-expander")
    doc.add_path("M 14 440 L 22 440 L 22 448 Z", fill=c["ink"], parent=ge_grp)
    return doc.to_bytes()


def _svg_tooltip(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(300, 220)
    bw = g["border_sm"]
    r = rad["radius_popup"]
    sh_dx = g["shadow_lg"]["dx"]
    sh_dy = g["shadow_lg"]["dy"]
    sh_col = g["shadow_lg"]["color"]
    gap_b = 8
    pad_t, pad_l, pad_r, pad_b = 10, 10, 10, 10
    spec = NineSliceSpec(18, 18, 22, 30, 32, 32)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "",
        10,
        10,
        spec,
        fill=c["canvas"],
        border_color=c.get("border_primary", c["ink"]),
        border_w=bw,
        radius=r,
        shadow=(sh_dx, sh_dy, sh_col),
        inset_sides=(0, 0, 0, gap_b),
    )
    doc.add_margins("", 100, 10, pad_t, pad_r + sh_dx, pad_b + sh_dy + gap_b, pad_l)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "mask",
        180,
        10,
        spec,
        fill="#000000",
        border_color="#000000",
        border_w=0,
        radius=r,
        shadow=(sh_dx, sh_dy, "#000000"),
        inset_sides=(0, 0, 0, gap_b),
    )
    _emit_transparent_box(doc, "shadow", 10, 110, NineSliceSpec(4, 4, 4, 4, 24, 24))
    doc.add_hint_stretch_borders(10, 180)
    return doc.to_bytes()


def _svg_pager(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(260, 180)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner = max(r + bw + 2, 10)
    spec = NineSliceSpec(corner, corner, corner, corner, 20, 8)
    spec_act = NineSliceSpec(corner, corner, corner + 1, corner + 1, 20, 8)
    doc.add_hint_stretch_borders(10, 10)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "normal",
        10,
        28,
        spec,
        fill=c["surface"],
        border_color=c["scrollbar_idle"],
        border_w=1,
        radius=r,
        inset=(2, 3),
    )
    doc.add_margins("normal", 65, 28, 3, 4, 3, 4)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "hover",
        10,
        74,
        spec,
        fill=c["canvas"],
        border_color=c.get("border_primary", c["ink"]),
        border_w=bw,
        radius=r,
        inset=(2, 3),
    )
    doc.add_margins("hover", 65, 74, 3, 4, 3, 4)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "active",
        10,
        120,
        spec_act,
        fill=c["accent_secondary"],
        border_color=c.get("border_primary", c["ink"]),
        border_w=bw,
        radius=r,
        inset=(2, 3),
        shadow=(1, 1, c["ink"]),
    )
    doc.add_margins("active", 65, 120, 3, 5, 4, 4)
    return doc.to_bytes()


def _svg_plasmoidheading(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(240, 260)
    bw = g["border_sm"]
    r_in = rad["radius_popup_inner"]
    r_head = rad["radius_popup"]
    corner = max(r_head + bw + 2, 14)
    spec = NineSliceSpec(corner, corner, corner, corner, 28, 28)
    doc.add_hint_stretch_borders(10, 10)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "header",
        10,
        24,
        spec,
        fill=c["surface_topbar"] if "border_primary" in c else c.get("titlebar_active_bg", c["accent_secondary"]),
        border_color="none",
        border_w=0,
        radius=r_head,
        inset_sides=(bw, bw, bw, 0),
        round_top=True,
        round_bottom=False,
        separator=(spec.total_h - bw, c.get("ink_on_accent", c["ink"])),
        separator_inset_x=bw,
    )
    doc.add_margins("header", 76, 24, 8, 12, 10, 12)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "merged-header",
        10,
        92,
        spec,
        fill=c["surface_topbar"] if "border_primary" in c else c.get("titlebar_active_bg", c["accent_secondary"]),
        border_color="none",
        border_w=0,
        radius=r_head,
        inset_sides=(bw, bw, bw, 0),
        round_top=True,
        round_bottom=False,
        separator=(spec.total_h - bw, c.get("ink_on_accent", c["ink"])),
        separator_inset_x=bw,
    )
    doc.add_margins("merged-header", 76, 92, 8, 12, 10, 12)

    NineSliceBuilder.emit_rounded_box(
        doc,
        "footer",
        10,
        160,
        spec,
        fill=c["surface_alt"],
        border_color="none",
        border_w=0,
        radius=r_in,
        inset_sides=(bw, 0, bw, bw),
        round_top=False,
        round_bottom=True,
        separator=(0, c.get("ink_on_accent", c["ink"])),
        separator_inset_x=bw,
    )
    doc.add_margins("footer", 76, 160, 5, 6, 5, 6)
    doc.add_margins("", 150, 24, 8, 12, 8, 12)
    return doc.to_bytes()


def _svg_arrows(c: dict[str, str]) -> bytes:
    doc = SvgDocument(120, 120)
    col = c["ink"]
    for idx, (aid, d) in enumerate(
        (
            ("up-arrow", "M 6 15 L 11 8 L 16 15"),
            ("down-arrow", "M 6 8 L 11 15 L 16 8"),
            ("left-arrow", "M 14 6 L 7 11 L 14 16"),
            ("right-arrow", "M 8 6 L 15 11 L 8 16"),
        )
    ):
        gx = (idx % 2) * 32 + 8
        gy = (idx // 2) * 32 + 8
        grp = doc.add_group(aid)
        grp.set("transform", f"translate({gx},{gy})")
        doc.add_rect(0, 0, 22, 22, "#000000", fill_opacity="0", parent=grp)
        doc.add_path(d, fill="none", stroke=col, stroke_width=2, stroke_linecap="round", stroke_linejoin="round", parent=grp)
    return doc.to_bytes()


def _svg_containment_controls(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(320, 260)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner = max(r + bw + 2, 12)
    spec = NineSliceSpec(corner, corner, corner, corner, 24, 24)
    doc.add_hint_stretch_borders(10, 10)

    for idx, pfx in enumerate(("north", "south", "west", "east")):
        y = 26 + idx * 52
        widths = {"north": (0, 0, 0, bw), "south": (0, bw, 0, 0), "west": (0, 0, bw, 0), "east": (bw, 0, 0, 0)}[pfx]
        s_card = NineSliceSpec(6, 6, 6, 6, 20, 20)
        NineSliceBuilder.emit_from_layers(
            doc,
            pfx,
            10,
            y,
            s_card,
            NineSliceBuilder.make_box_layers(s_card, fill=c["surface"], border_color=c.get("border_primary", c["ink"]), border_widths=widths),
        )
        doc.add_margins(pfx, 52, y, 4, 4, 4, 4)
        for sid, sx, fill in ((f"{pfx}-minslider", 110, c["surface"]), (f"{pfx}-maxslider", 136, c["accent_primary"]), (f"{pfx}-offsetslider", 162, c["accent_secondary"])):
            grp = doc.add_group(sid)
            grp.set("transform", f"translate({sx},{y + 4})")
            doc.add_rect(0, 0, 18, 18, c["ink"], rx=4, ry=4, parent=grp)
            doc.add_rect(bw, bw, 18 - bw * 2, 18 - bw * 2, fill, rx=2, ry=2, parent=grp)
            doc.add_path("M 6 9 L 12 9", fill="none", stroke=c["ink"], stroke_width=2, stroke_linecap="round", parent=grp)

    NineSliceBuilder.emit_rounded_box(doc, "center", 210, 26, spec, fill=c["accent_secondary"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r)

    for sid, ox, fill in (("minslider", 210, c["surface"]), ("maxslider", 236, c["accent_primary"]), ("offsetslider", 262, c["accent_secondary"])):
        grp = doc.add_group(sid)
        grp.set("transform", f"translate({ox},90)")
        doc.add_rect(0, 0, 18, 18, c["ink"], rx=4, ry=4, parent=grp)
        doc.add_rect(bw, bw, 18 - bw * 2, 18 - bw * 2, fill, rx=2, ry=2, parent=grp)

    v_ind = doc.add_group("vertical-centerindicator")
    v_ind.set("transform", "translate(210,130)")
    doc.add_rect(0, 0, 4, 32, c["accent_primary"], rx=2, ry=2, parent=v_ind)
    h_ind = doc.add_group("horizontal-centerindicator")
    h_ind.set("transform", "translate(225,130)")
    doc.add_rect(0, 0, 32, 4, c["accent_primary"], rx=2, ry=2, parent=h_ind)
    return doc.to_bytes()


def _svg_lineedit(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(240, 260)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner = max(r + bw + 2, 12)
    spec = NineSliceSpec(corner, corner, corner, corner, 28, 24)
    doc.add_hint_stretch_borders(10, 10)
    doc.add_hint_rect("hint-focus-over-base", 150, 28, 4, 4)

    NineSliceBuilder.emit_rounded_box(doc, "base", 10, 28, spec, fill=c["surface"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r)
    doc.add_margins("base", 76, 28, 6, 10, 6, 10)

    _emit_transparent_box(doc, "hover", 10, 82, spec)
    _emit_transparent_box(doc, "focus", 10, 136, spec)
    _emit_transparent_box(doc, "focusframe", 10, 190, spec)
    return doc.to_bytes()


def _svg_bar_meter(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any], *, horizontal: bool) -> bytes:
    doc = SvgDocument(160, 140)
    bw = g["border_sm"]
    r = rad["radius_micro"]
    corner = max(r + bw + 2, 9)
    spec = NineSliceSpec(corner, corner, corner, corner, 20, 12 if horizontal else 20)
    doc.add_hint_stretch_borders(10, 10)

    NineSliceBuilder.emit_rounded_box(doc, "bar-inactive", 10, 28, spec, fill=c["surface_alt"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r)
    NineSliceBuilder.emit_rounded_box(doc, "bar-active", 10, 74, spec, fill=c["accent_primary"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r)
    doc.add_hint_rect("hint-bar-size", 80, 28, 12, 12)
    doc.add_hint_rect("hint-bar-stretch", 80, 48, 8, 8)
    return doc.to_bytes()


def _svg_slider(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(240, 180)
    bw = g["border_sm"]
    r = rad["radius_micro"]
    corner = max(r + bw + 2, 9)
    spec = NineSliceSpec(corner, corner, corner, corner, 18, 8)
    doc.add_hint_stretch_borders(10, 10)

    NineSliceBuilder.emit_rounded_box(doc, "groove", 10, 28, spec, fill=c["surface_alt"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r)
    NineSliceBuilder.emit_rounded_box(doc, "groove-highlight", 10, 58, spec, fill=c["accent_primary"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r)
    doc.add_hint_rect("hint-handle-size", 80, 28, 18, 18)

    def handle(hid: str, x: int, y: int, fill: str, border: str, sh: bool = True) -> None:
        grp = doc.add_group(hid)
        grp.set("transform", f"translate({x},{y})")
        if sh:
            doc.add_rect(2, 2, 16, 16, c["ink"], rx=4, ry=4, parent=grp)
        doc.add_rect(0, 0, 16, 16, border, rx=4, ry=4, parent=grp)
        doc.add_rect(2, 2, 12, 12, fill, rx=2, ry=2, parent=grp)

    handle("horizontal-slider-handle", 10, 96, c["accent_secondary"], c["ink"])
    handle("horizontal-slider-hover", 40, 96, c["accent_primary"], c["ink"])
    handle("horizontal-slider-focus", 70, 96, c["surface"], c["accent_primary"])
    handle("horizontal-slider-shadow", 100, 96, c["ink"], c["ink"], sh=False)

    handle("vertical-slider-handle", 10, 130, c["accent_secondary"], c["ink"])
    handle("vertical-slider-hover", 40, 130, c["accent_primary"], c["ink"])
    handle("vertical-slider-focus", 70, 130, c["surface"], c["accent_primary"])
    handle("vertical-slider-shadow", 100, 130, c["ink"], c["ink"], sh=False)
    return doc.to_bytes()


def _svg_scrollbar(c: dict[str, str], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(180, 180)
    spec = NineSliceSpec(4, 4, 4, 4, 10, 10)
    doc.add_hint_stretch_borders(10, 10)

    _emit_transparent_box(doc, "background-vertical", 10, 28, spec)
    _emit_transparent_box(doc, "background-horizontal", 45, 28, spec)

    NineSliceBuilder.emit_rounded_box(doc, "slider", 10, 62, spec, fill=c["scrollbar_track_thumb"], border_color=c["scrollbar_track_thumb"], border_w=0, radius=2, inset=(2, 2))
    NineSliceBuilder.emit_rounded_box(doc, "mouseover-slider", 45, 62, spec, fill=c["ink_inactive"], border_color=c["ink_inactive"], border_w=0, radius=2, inset=(2, 2))
    NineSliceBuilder.emit_rounded_box(doc, "sunken-slider", 80, 62, spec, fill=c["ink"], border_color=c.get("border_primary", c["ink"]), border_w=0, radius=2, inset=(2, 2))

    doc.add_hint_rect("hint-scrollbar-size", 10, 105, 8, 8)
    return doc.to_bytes()


def _svg_checkmarks(c: dict[str, str]) -> bytes:
    doc = SvgDocument(80, 40)
    cb = doc.add_group("checkbox")
    cb.set("transform", "translate(8,8)")
    doc.add_rect(0, 0, 18, 18, c["ink"], rx=4, ry=4, parent=cb)
    doc.add_rect(2, 2, 14, 14, c["surface"], rx=2, ry=2, parent=cb)
    doc.add_path("M 5 9 L 8 12 L 14 6", fill="none", stroke=c["ink"], stroke_width=2, stroke_linecap="round", stroke_linejoin="round", parent=cb)

    rb = doc.add_group("radiobutton")
    rb.set("transform", "translate(40,8)")
    doc.add_rect(0, 0, 18, 18, "#000000", fill_opacity="0", parent=rb)
    doc.add_path(_circle_path(9, 9, 4), fill=c["ink"], parent=rb)
    return doc.to_bytes()


def _svg_radiobutton(c: dict[str, str], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(160, 80)
    doc.add_hint_rect("hint-size", 4, 4, 18, 18)
    is_dark = "border_primary" in c
    hover_fill = c["surface_alt"] if is_dark else c["accent_secondary"]
    hover_border = c["accent_primary"] if is_dark else c["ink"]
    pressed_fill = c["accent_selection_soft"] if is_dark else c["accent_secondary"]
    pressed_border = c["accent_primary"] if is_dark else c["ink"]

    for idx, (rid, fill, border) in enumerate(
        (
            ("normal", c["surface"], c["ink"]),
            ("hover", hover_fill, hover_border),
            ("focus", c["surface"], c["accent_primary"]),
            ("pressed", pressed_fill, pressed_border),
            ("checked", c["accent_secondary"], c["ink"]),
        )
    ):
        grp = doc.add_group(rid)
        grp.set("transform", f"translate({10 + idx * 24}, 28)")
        doc.add_path(_circle_path(9, 9, 8), fill=fill, stroke=border, stroke_width=2, parent=grp)
        if rid == "checked":
            doc.add_path(_circle_path(9, 9, 3), fill=c.get("ink_on_accent", c["ink"]), parent=grp)

    sym = doc.add_group("symbol")
    sym.set("transform", "translate(130, 28)")
    doc.add_path(_circle_path(9, 9, 4), fill=c["ink"], parent=sym)
    return doc.to_bytes()


def _svg_line(c: dict[str, str], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(60, 60)
    hg = doc.add_group("horizontal-line")
    doc.add_rect(4, 10, 32, 2, "#000000", fill_opacity="0", stroke_opacity="0", parent=hg)
    vg = doc.add_group("vertical-line")
    doc.add_rect(10, 20, 2, 32, "#000000", fill_opacity="0", stroke_opacity="0", parent=vg)
    return doc.to_bytes()


def _svg_listitem(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(200, 180)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner = max(r + bw + 2, 12)
    spec = NineSliceSpec(corner, corner, corner, corner, 24, 20)
    doc.add_hint_stretch_borders(10, 10)

    NineSliceBuilder.emit_rounded_box(doc, "normal", 10, 26, spec, fill=c["surface"], border_color=c["surface"], border_w=0, radius=r, inset=(2, 2))
    doc.add_margins("normal", 60, 26, 6, 8, 6, 8)

    is_dark = "border_primary" in c
    NineSliceBuilder.emit_rounded_box(doc, "hover", 10, 68, spec, fill=c["surface_alt"] if is_dark else c["tint_yellow"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r, inset=(2, 2))
    doc.add_margins("hover", 60, 68, 6, 8, 6, 8)

    NineSliceBuilder.emit_rounded_box(doc, "pressed", 10, 110, spec, fill=c["accent_selection_soft"] if is_dark else c["accent_primary"], border_color=c.get("selection_border", c.get("border_primary", c["ink"])), border_w=bw, radius=r, inset=(2, 2))
    doc.add_margins("pressed", 60, 110, 6, 8, 6, 8)

    NineSliceBuilder.emit_rounded_box(doc, "section", 100, 26, spec, fill=c["surface_alt"], border_color=c["frame_subtle"], border_w=1, radius=r, inset=(2, 2))
    doc.add_margins("section", 150, 26, 4, 8, 4, 8)

    sep = doc.add_group("separator")
    doc.add_rect(100, 76, 40, 2, c["frame_subtle"], parent=sep)
    return doc.to_bytes()


def _svg_tabbar(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(260, 240)
    bw = g["border_sm"]
    r = rad["radius_control"]
    spec = NineSliceSpec(12, 12, 12, 12, 24, 20)
    doc.add_hint_stretch_borders(10, 10)

    for idx, side in enumerate(("north", "south", "west", "east")):
        y = 26 + idx * 48
        pfx = f"{side}-active-tab"
        if side == "north":
            _emit_transparent_box(doc, pfx, 10, y, spec)
            doc.add_margins(pfx, 65, y, 0, 0, 0, 0)
        elif side == "south":
            NineSliceBuilder.emit_rounded_box(
                doc,
                pfx,
                10,
                y,
                spec,
                fill=c.get("titlebar_deep_gold", c["accent_secondary"]),
                border_color=c.get("selection_border", c.get("border_primary", c["ink"])),
                border_w=bw,
                radius=r,
                inset_sides=(3, 4, 3, 4),
            )
            doc.add_margins(pfx, 65, y, 6, 10, 6, 10)
        else:
            NineSliceBuilder.emit_rounded_box(doc, pfx, 10, y, spec, fill=c.get("titlebar_deep_gold", c["accent_secondary"]), border_color=c.get("selection_border", c.get("border_primary", c["ink"])), border_w=bw, radius=r, inset=(1, 1))
            doc.add_margins(pfx, 65, y, 6, 10, 6, 10)
        tpfx = f"{side}-tab"
        NineSliceBuilder.emit_rounded_box(doc, tpfx, 130, y, spec, fill=c["surface"], border_color=c.get("border_primary", c["ink"]), border_w=bw, radius=r, inset=(1, 1))
        doc.add_margins(tpfx, 185, y, 6, 10, 6, 10)
    return doc.to_bytes()


def _svg_viewitem(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(200, 220)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner = max(r + bw + 2, 12)
    spec = NineSliceSpec(corner, corner, corner, corner, 24, 20)
    doc.add_hint_stretch_borders(10, 10)

    for idx, (st, fill, bd, bdw, ins) in enumerate(
        (
            ("normal", c["surface"], "none", 0, (2, 1)),
            ("hover", c["surface_alt"] if "border_primary" in c else c["tint_yellow"], c.get("border_primary", c["ink"]), bw, (2, 1)),
            ("selected", c["accent_selection_soft"] if "border_primary" in c else c["accent_secondary"], c.get("selection_border", c["ink"]), bw, (2, 1)),
            ("selected+hover", c["accent_selection_soft"] if "border_primary" in c else c["accent_secondary"], c.get("selection_border", c["ink"]), bw, (2, 1)),
        )
    ):
        y = 26 + idx * 46
        NineSliceBuilder.emit_rounded_box(
            doc,
            st,
            10,
            y,
            spec,
            fill=fill,
            border_color=bd if bd != "none" else fill,
            border_w=bdw,
            radius=r,
            inset=ins,
        )
        doc.add_margins(st, 60, y, 6, 10, 6, 10)
    return doc.to_bytes()


def _svg_menubaritem(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(200, 176)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner_x = max(r + bw + 2, 12)
    corner_y = max(r + bw + 9, 19)
    spec = NineSliceSpec(corner_x, corner_y, corner_x, corner_y, 24, 6)
    doc.add_hint_stretch_borders(10, 10)

    _emit_transparent_box(doc, "normal", 10, 26, spec)
    doc.add_margins("normal", 60, 26, 6, 10, 6, 10)

    for idx, (st, fill, bd) in enumerate(
        (
            ("hover", c["surface_alt"] if "border_primary" in c else c["tint_yellow"], c.get("border_primary", c["ink"])),
            ("pressed", c["accent_selection_soft"] if "border_primary" in c else c["accent_secondary"], c.get("selection_border", c["ink"])),
        )
    ):
        y = 72 + idx * 46
        NineSliceBuilder.emit_rounded_box(
            doc,
            st,
            10,
            y,
            spec,
            fill=fill,
            border_color=bd,
            border_w=bw,
            radius=r,
            inset=(2, 7),
        )
        doc.add_margins(st, 60, y, 6, 10, 6, 10)
    return doc.to_bytes()


def _svg_frame(c: dict[str, str], rad: dict[str, Any], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(180, 180)
    bw = g["border_sm"]
    r = rad["radius_control"]
    corner = max(r + bw + 2, 12)
    spec = NineSliceSpec(corner, corner, corner, corner, 24, 24)
    doc.add_hint_stretch_borders(10, 10)

    for idx, (st, fill, bd, bdw) in enumerate(
        (
            ("plain", c["canvas"], c["frame_subtle"], 1),
            ("raised", c["surface"], c["ink"], bw),
            ("sunken", c["surface_alt"], c["frame_subtle"], 1),
        )
    ):
        y = 26 + idx * 48
        NineSliceBuilder.emit_rounded_box(doc, st, 10, y, spec, fill=fill, border_color=bd, border_w=bdw, radius=r)
        doc.add_margins(st, 60, y, 6, 6, 6, 6)
    return doc.to_bytes()


def _svg_busywidget(c: dict[str, str]) -> bytes:
    doc = SvgDocument(48, 48)
    bw = doc.add_group("busywidget")
    bw.set("transform", "translate(8,8)")
    doc.add_rect(0, 0, 32, 32, "#000000", fill_opacity="0", parent=bw)
    doc.add_path("M 16 4 A 12 12 0 1 1 4 16", fill="none", stroke=c["accent_primary"], stroke_width=3, stroke_linecap="round", parent=bw)
    doc.add_hint_rect("hint-rotation-angle", 0, 0, 15, 1)
    return doc.to_bytes()


def _svg_action_overlays(c: dict[str, str], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(160, 120)
    for r_i, (action, sym) in enumerate(
        (
            ("add", "M 6 11 L 16 11 M 11 6 L 11 16"),
            ("remove", "M 6 11 L 16 11"),
            ("open", "M 7 15 L 15 7 M 9 7 L 15 7 L 15 13"),
        )
    ):
        for c_i, (st, fill) in enumerate((("normal", c["surface"]), ("hover", c["accent_secondary"]), ("pressed", c["accent_primary"]))):
            grp = doc.add_group(f"{action}-{st}")
            grp.set("transform", f"translate({10 + c_i * 30}, {10 + r_i * 30})")
            doc.add_rect(0, 0, 22, 22, c["ink"], rx=6, ry=6, parent=grp)
            doc.add_rect(2, 2, 18, 18, fill, rx=4, ry=4, parent=grp)
            doc.add_path(sym, fill="none", stroke=c["ink"], stroke_width=2, stroke_linecap="round", stroke_linejoin="round", parent=grp)
    return doc.to_bytes()


def _svg_toolbar(c: dict[str, str], g: dict[str, Any]) -> bytes:
    doc = SvgDocument(120, 90)
    spec = NineSliceSpec(6, 6, 6, 6, 20, 20)
    doc.add_hint_stretch_borders(10, 10)
    NineSliceBuilder.emit_from_layers(
        doc,
        "",
        10,
        26,
        spec,
        NineSliceBuilder.make_box_layers(spec, fill=c["surface"], border_color=c.get("border_primary", c["ink"]), border_widths=(0, 0, g["border_sm"], 0)),
    )
    doc.add_margins("", 55, 26, 6, 8, 8, 8)
    return doc.to_bytes()


def _svg_glowbar(c: dict[str, str]) -> bytes:
    doc = SvgDocument(100, 60)
    doc.add_hint_rect("hint-glow-radius", 4, 4, 8, 8)
    center = doc.add_group("center")
    doc.add_rect(10, 20, 32, 6, c["accent_primary"], rx=3, ry=3, parent=center)
    return doc.to_bytes()


def build_all_plasma_style(tokens: dict[str, Any], root: Path) -> list[Path]:
    slug = tokens["meta"]["slug"]
    c = tokens["colors"]
    g = tokens["geometry"]
    rad = tokens["radii"]
    base = root / "dist" / "plasma" / "desktoptheme" / slug

    text_files = {
        base / "metadata.json": build_metadata_json(tokens),
        base / "plasmarc": build_plasmarc(tokens),
    }

    b_sm = g["border_sm"]
    r_popup = rad["radius_popup"]
    r_card = rad["radius_card"]
    r_ctrl = rad["radius_control"]
    sh_lg = g["shadow_lg"]
    sh_md = g["shadow_md"]
    sh_sm = g["shadow_sm"]

    svg_files = {
        base / "dialogs" / "background.svg": _svg_framed_surface_with_shadow(
            fill=c["canvas"],
            border_color=c.get("border_primary", c["ink"]),
            border_w=b_sm,
            radius=r_popup,
            margin_top=12,
            margin_bottom=12,
            margin_left=12,
            margin_right=12,
            shadow_dx=sh_sm["dx"],
            shadow_dy=sh_sm["dy"],
            shadow_color=sh_sm["color"],
            include_dialog_cardinals=True,
        ),
        base / "widgets" / "background.svg": _svg_framed_surface_with_shadow(
            fill=c["canvas"],
            border_color=c.get("border_primary", c["ink"]),
            border_w=b_sm,
            radius=r_card,
            margin_top=10,
            margin_bottom=10,
            margin_left=10,
            margin_right=10,
            shadow_dx=sh_md["dx"],
            shadow_dy=sh_md["dy"],
            shadow_color=sh_md["color"],
        ),
        base / "widgets" / "panel-background.svg": _svg_framed_surface_with_shadow(
            fill=c["surface"],
            border_color=c.get("border_primary", c["ink"]),
            border_w=b_sm,
            radius=r_popup,
            margin_top=4,
            margin_bottom=4,
            margin_left=10,
            margin_right=10,
            shadow_dx=sh_md["dx"],
            shadow_dy=sh_md["dy"],
            shadow_color=sh_md["color"],
            include_floating_thick=True,
            include_cardinals=False,
        ),
        base / "solid" / "widgets" / "panel-background.svg": _svg_framed_surface_with_shadow(
            fill=c["surface"],
            border_color=c.get("border_primary", c["ink"]),
            border_w=b_sm,
            radius=r_popup,
            margin_top=4,
            margin_bottom=4,
            margin_left=10,
            margin_right=10,
            shadow_dx=sh_md["dx"],
            shadow_dy=sh_md["dy"],
            shadow_color=sh_md["color"],
            include_floating_thick=True,
            include_cardinals=False,
        ),
        base / "translucent" / "widgets" / "panel-background.svg": _svg_transparent_panel_background(),
        base / "osd" / "osd.svg": _svg_framed_surface_with_shadow(
            fill=c["canvas"],
            border_color=c.get("border_primary", c["ink"]),
            border_w=b_sm,
            radius=r_popup,
            margin_top=12,
            margin_bottom=12,
            margin_left=14,
            margin_right=14,
            shadow_dx=sh_lg["dx"],
            shadow_dy=sh_lg["dy"],
            shadow_color=sh_lg["color"],
        ),
        base / "widgets" / "tooltip.svg": _svg_tooltip(c, rad, g),
        base / "widgets" / "button.svg": _svg_button(c, rad, g),
        base / "widgets" / "tasks.svg": _svg_tasks(c, rad, g),
        base / "widgets" / "plasmoidheading.svg": _svg_plasmoidheading(c, rad, g),
        base / "widgets" / "arrows.svg": _svg_arrows(c),
        base / "widgets" / "containment-controls.svg": _svg_containment_controls(c, rad, g),
        base / "widgets" / "lineedit.svg": _svg_lineedit(c, rad, g),
        base / "widgets" / "bar_meter_horizontal.svg": _svg_bar_meter(c, rad, g, horizontal=True),
        base / "widgets" / "bar_meter_vertical.svg": _svg_bar_meter(c, rad, g, horizontal=False),
        base / "widgets" / "slider.svg": _svg_slider(c, rad, g),
        base / "widgets" / "scrollbar.svg": _svg_scrollbar(c, g),
        base / "widgets" / "checkmarks.svg": _svg_checkmarks(c),
        base / "widgets" / "radiobutton.svg": _svg_radiobutton(c, g),
        base / "widgets" / "line.svg": _svg_line(c, g),
        base / "widgets" / "listitem.svg": _svg_listitem(c, rad, g),
        base / "widgets" / "tabbar.svg": _svg_tabbar(c, rad, g),
        base / "widgets" / "viewitem.svg": _svg_viewitem(c, rad, g),
        base / "widgets" / "menubaritem.svg": _svg_menubaritem(c, rad, g),
        base / "widgets" / "frame.svg": _svg_frame(c, rad, g),
        base / "widgets" / "pager.svg": _svg_pager(c, rad, g),
        base / "widgets" / "busywidget.svg": _svg_busywidget(c),
        base / "widgets" / "action-overlays.svg": _svg_action_overlays(c, g),
        base / "widgets" / "toolbar.svg": _svg_toolbar(c, g),
        base / "widgets" / "glowbar.svg": _svg_glowbar(c),
    }

    written: list[Path] = []
    for p, content in text_files.items():
        write_text(p, content)
        written.append(p)
    for p, data in svg_files.items():
        write_bytes(p, data)
        written.append(p)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_plasma_style(tokens_data, root_dir)
    print(f"Built {len(out)} Plasma Style files.")
