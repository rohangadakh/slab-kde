#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from lxml import etree

from hugeicons_loader import emit_hugeicon
from svg_engine import NineSliceBuilder, NineSliceSpec, SvgDocument, make_aurorae_button_frame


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


def build_metadata_desktop(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    return "\n".join(
        [
            "[Desktop Entry]",
            f"Name={m['display_name']}",
            f"Comment=Swiss Print and Tactile Bento Aurorae v2 window decoration by {m['author_name']}",
            "Type=Service",
            "X-KDE-ServiceTypes=KDecoration/Aurorae",
            f"X-KDE-PluginInfo-Author={m['author_name']}",
            f"X-KDE-PluginInfo-Email={m['author_email']}",
            f"X-KDE-PluginInfo-Name={m['slug']}",
            f"X-KDE-PluginInfo-Version={m['version']}",
            f"X-KDE-PluginInfo-License={m['license_code']}",
            f"X-KDE-PluginInfo-Website={m['repo_url']}",
            "X-KDE-PluginInfo-EnabledByDefault=true",
            "",
        ]
    )


def build_aurorae_rc(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    dk = tokens.get("dark") if tokens["meta"]["slug"].endswith("dark") else None
    active_text = dk["titlebar_active_fg"] if dk else c["ink"]
    inactive_text = dk["ink_muted"] if dk else c["ink_inactive"]
    l = tokens["aurorae_layout"]
    return "\n".join(
        [
            "[General]",
            f"Animation={l['animation']}",
            f"UseTextShadow={'true' if l['use_text_shadow'] else 'false'}",
            f"HaloActive={'true' if l['halo_active'] else 'false'}",
            f"HaloInactive={'true' if l['halo_inactive'] else 'false'}",
            f"ActiveTextColor={active_text}",
            f"InactiveTextColor={inactive_text}",
            f"Shadow={'true' if l['shadow'] else 'false'}",
            f"DecorationPosition={l['decoration_position']}",
            f"LeftButtons={l['left_buttons']}",
            f"RightButtons={l['right_buttons']}",
            "",
            "[Layout]",
            f"BorderLeft={l['border_left']}",
            f"BorderRight={l['border_right']}",
            f"BorderBottom={l['border_bottom']}",
            f"BorderTop={l['border_top']}",
            f"TitleEdgeTop={l['title_edge_top']}",
            f"TitleEdgeBottom={l['title_edge_bottom']}",
            f"TitleEdgeLeft={l['title_edge_left']}",
            f"TitleEdgeRight={l['title_edge_right']}",
            f"TitleEdgeTopMaximized={l['title_edge_top_maximized']}",
            f"TitleEdgeBottomMaximized={l['title_edge_bottom_maximized']}",
            f"TitleEdgeLeftMaximized={l['title_edge_left_maximized']}",
            f"TitleEdgeRightMaximized={l['title_edge_right_maximized']}",
            f"TitleBorderLeft={l['title_border_left']}",
            f"TitleBorderRight={l['title_border_right']}",
            f"TitleVerticalAlignment={l['title_vertical_alignment']}",
            f"TitleHeight={l['title_height']}",
            f"ButtonWidth={l['button_width']}",
            f"ButtonHeight={l['button_height']}",
            f"ButtonSpacing={l['button_spacing']}",
            f"ButtonMarginTop={l['button_margin_top']}",
            f"ButtonMarginTopMaximized={l['button_margin_top_maximized']}",
            f"PaddingTop={l['padding_top']}",
            f"PaddingLeft={l['padding_left']}",
            f"PaddingRight={l['padding_right']}",
            f"PaddingBottom={l['padding_bottom']}",
            "",
        ]
    )


def _emit_aurorae_shadow_slice(
    doc: SvgDocument,
    grp: etree._Element,
    ox: int,
    oy: int,
    sx0: int,
    sx1: int,
    sy0: int,
    sy1: int,
    body_w: int,
    body_h: int,
    title_h: int,
    r: int,
    sdx: int,
    sdy: int,
    scol: str,
    suffix: str,
) -> None:
    if suffix == "topright" and sdx > 0:
        d = (
            f"M {ox + body_w - 2} {oy + r - 2} "
            f"A {sdx + 2} {sdx + 2} 0 0 1 {ox + body_w + sdx} {oy + r + sdx} "
            f"L {ox + body_w + sdx} {oy + title_h} "
            f"L {ox + body_w - 2} {oy + title_h} Z"
        )
        doc.add_path(d, fill=scol, geometric=True, parent=grp)
    elif suffix == "right" and sdx > 0:
        doc.add_rect(ox + body_w - 2, oy + sy0, sdx + 2, sy1 - sy0, scol, parent=grp)
    elif suffix == "bottomright" and sdx > 0 and sdy > 0:
        d = (
            f"M {ox + sx0} {oy + sy0} "
            f"L {ox + body_w + sdx} {oy + sy0} "
            f"L {ox + body_w + sdx} {oy + body_h + sdy - r} "
            f"A {r} {r} 0 0 1 {ox + body_w + sdx - r} {oy + body_h + sdy} "
            f"L {ox + sx0} {oy + body_h + sdy} Z"
        )
        doc.add_path(d, fill=scol, geometric=True, parent=grp)
    elif suffix == "bottom" and sdy > 0:
        doc.add_rect(ox + sx0, oy + body_h - 2, sx1 - sx0, sdy + 2, scol, parent=grp)
    elif suffix == "bottomleft" and sdx > 0 and sdy > 0:
        d = (
            f"M {ox + r - 2} {oy + body_h - 2} "
            f"L {ox + sx1} {oy + body_h - 2} "
            f"L {ox + sx1} {oy + body_h + sdy} "
            f"L {ox + r + sdx} {oy + body_h + sdy} "
            f"A {sdy + 2} {sdy + 2} 0 0 1 {ox + r - 2} {oy + body_h - 2} Z"
        )
        doc.add_path(d, fill=scol, geometric=True, parent=grp)


def _emit_aurorae_frame(
    doc: SvgDocument,
    prefix: str,
    ox: int,
    oy: int,
    spec: NineSliceSpec,
    *,
    body_w: int,
    body_h: int,
    title_h: int,
    fill: str,
    body_fill: str,
    border_color: str,
    border_w: int,
    radius: int,
    shadow: tuple[int, int, str] | None,
) -> None:
    xs = (0, spec.left, spec.left + spec.center_w, spec.total_w)
    ys = (0, spec.top, spec.top + spec.center_h, spec.total_h)
    slices = (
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
    inner_r = max(0, radius - border_w)
    ext_r = min(radius, inner_r + 1)
    for suffix, xi, yi in slices:
        sx0, sx1 = xs[xi], xs[xi + 1]
        sy0, sy1 = ys[yi], ys[yi + 1]
        grp = doc.add_group(f"{prefix}-{suffix}")
        doc.add_rect(ox + sx0, oy + sy0, sx1 - sx0, sy1 - sy0, "#000000", fill_opacity="0", parent=grp)
        if shadow is not None:
            sdx, sdy, scol = shadow
            _emit_aurorae_shadow_slice(
                doc, grp, ox, oy, sx0, sx1, sy0, sy1, body_w, body_h, title_h, radius, sdx, sdy, scol, suffix
            )
        slice_fill = fill if yi == 0 else body_fill
        NineSliceBuilder.emit_rounded_rect_slice(
            doc, grp, ox, oy, sx0, sy0, sx1, sy1,
            border_w - 1, border_w - 1, body_w - (border_w - 1) * 2, body_h - (border_w - 1) * 2, ext_r, ext_r, slice_fill, xi, yi
        )
        NineSliceBuilder.emit_rounded_ring_slice(
            doc, grp, ox, oy, sx0, sy0, sx1, sy1, 0, 0, body_w, body_h, radius, radius, border_w, border_color, xi, yi
        )
        rx0, ry0 = max(sx0, 0), max(sy0, title_h - border_w)
        rx1, ry1 = min(sx1, body_w), min(sy1, title_h)
        if rx1 > rx0 and ry1 > ry0:
            doc.add_rect(ox + rx0, oy + ry0, rx1 - rx0, ry1 - ry0, border_color, parent=grp)


def build_decoration_svg(tokens: dict[str, Any]) -> bytes:
    c = tokens["colors"]
    g = tokens["geometry"]
    rad = tokens["radii"]
    l = tokens["aurorae_layout"]
    b_lg = g["border_sm"]
    b_bot = l["border_bottom"]
    r_win = rad["radius_card"]
    pad_r = l["padding_right"]
    pad_b = l["padding_bottom"]
    title_total = l["title_edge_top"] + l["title_height"] + l["title_edge_bottom"]
    cw, ch = 32, 32
    left_w = max(12, r_win + pad_r)

    doc = SvgDocument(520, 420)
    spec_shadowed = NineSliceSpec(left_w, title_total, left_w + pad_r, b_bot + pad_b, cw, ch)
    spec_opaque = NineSliceSpec(left_w, title_total, left_w, b_bot, cw, ch)
    body_w = left_w + cw + left_w
    body_h = title_total + ch + b_bot

    dk = tokens.get("dark") if tokens["meta"]["slug"].endswith("dark") else None
    active_fill = dk["titlebar_active_bg"] if dk else c["accent_secondary"]
    inactive_fill = dk["surface_topbar"] if dk else c["surface_inactive"]
    body_col = dk["surface_canvas"] if dk else c["canvas"]
    border_active = dk["border_primary"] if dk else c["ink"]
    border_inactive = dk["border_subtle"] if dk else c["ink_inactive"]
    sh_act = (pad_r, pad_b, dk["shadow_hard"] if dk else c["ink"])
    sh_inact = (g["shadow_inactive"]["dx"], g["shadow_inactive"]["dy"], g["shadow_inactive"]["color"])

    _emit_aurorae_frame(
        doc,
        "decoration",
        10,
        10,
        spec_shadowed,
        body_w=body_w,
        body_h=body_h,
        title_h=title_total,
        fill=active_fill,
        body_fill=body_col,
        border_color=border_active,
        border_w=b_lg,
        radius=r_win,
        shadow=sh_act,
    )
    _emit_aurorae_frame(
        doc,
        "decoration-inactive",
        110,
        10,
        spec_shadowed,
        body_w=body_w,
        body_h=body_h,
        title_h=title_total,
        fill=inactive_fill,
        body_fill=body_col,
        border_color=border_inactive,
        border_w=b_lg,
        radius=r_win,
        shadow=sh_inact,
    )
    _emit_aurorae_frame(
        doc,
        "decoration-opaque",
        10,
        120,
        spec_opaque,
        body_w=body_w,
        body_h=body_h,
        title_h=title_total,
        fill=active_fill,
        body_fill=body_col,
        border_color=border_active,
        border_w=b_lg,
        radius=r_win,
        shadow=None,
    )
    _emit_aurorae_frame(
        doc,
        "decoration-opaque-inactive",
        110,
        120,
        spec_opaque,
        body_w=body_w,
        body_h=body_h,
        title_h=title_total,
        fill=inactive_fill,
        body_fill=body_col,
        border_color=border_inactive,
        border_w=b_lg,
        radius=r_win,
        shadow=None,
    )

    ib_spec = NineSliceSpec(b_lg, b_lg, b_lg, b_lg, 16, 16)
    for ib_pfx, ib_oy in (("innerborder", 10), ("innerborder-inactive", 50)):
        for suffix, sx, sy, sw, sh in _slice_parts(ib_spec):
            grp = doc.add_group(f"{ib_pfx}-{suffix}")
            doc.add_rect(210 + sx, ib_oy + sy, sw, sh, "#000000", fill_opacity="0", parent=grp)

    for idx, (mid, fill) in enumerate(
        (
            ("decoration-maximized-center", active_fill),
            ("decoration-maximized-inactive-center", inactive_fill),
            ("decoration-maximized-opaque-center", active_fill),
            ("decoration-maximized-opaque-inactive-center", inactive_fill),
        )
    ):
        doc.add_rect(10 + idx * 70, 240, 50, 30, fill, element_id=mid)

    doc.add_hint_stretch_borders(10, 310)
    return doc.to_bytes()


def _emit_btn_hugeicon(grp, name: str, bx: int, by: int, size: int, col: str, sw: float = 2.6) -> None:
    inner = size - 6.0
    sc = inner / 24.0
    tx = bx + (size - inner) / 2.0
    ty = by + (size - inner) / 2.0
    emit_hugeicon(grp, name, stroke=col, stroke_width=sw, tx=tx, ty=ty, scale=sc)


def _glyph_close(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "Cancel01Icon", bx, by, size, col, sw=2.6)


def _glyph_maximize(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "SquareIcon", bx, by, size, col, sw=2.6)


def _glyph_restore(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "Copy01Icon", bx, by, size, col, sw=2.5)


def _glyph_minimize(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "MinusSignIcon", bx, by, size, col, sw=2.6)


def _glyph_alldesktops(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "GridViewIcon", bx, by, size, col, sw=2.4)


def _glyph_keepabove(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "ArrowUp01Icon", bx, by, size, col, sw=2.6)


def _glyph_keepbelow(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "ArrowDown01Icon", bx, by, size, col, sw=2.6)


def _glyph_shade(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "ArrowUp02Icon", bx, by, size, col, sw=2.6)


def _glyph_help(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "HelpCircleIcon", bx, by, size, col, sw=2.4)


def _glyph_appmenu(_doc: SvgDocument, grp, bx: int, by: int, size: int, col: str) -> None:
    _emit_btn_hugeicon(grp, "Menu01Icon", bx, by, size, col, sw=2.6)


def build_button_svg(tokens: dict[str, Any], name: str, glyph_fn, kind: str) -> bytes:
    c = tokens["colors"]
    g = tokens["geometry"]
    rad = tokens["radii"]
    bw = g["border_sm"]
    r = rad["radius_control"]
    btn_sz = tokens["aurorae_layout"]["button_width"]
    cell = btn_sz + 8
    doc = SvgDocument(cell * 4 + 20, cell * 2 + 20)

    dk = tokens.get("dark") if tokens["meta"]["slug"].endswith("dark") else None
    is_close = kind == "close"
    if dk:
        dark_ink = dk["clock_tile_fg"]
        if is_close:
            hover_fill = dk["danger_hover"]
            hover_glyph = dark_ink
            press_fill = dk["danger_pressed"]
            press_glyph = dark_ink
            active_fill = dk["danger"]
            border_main = dark_ink
            glyph_main = dark_ink
        else:
            hover_fill = dk["border_subtle"]
            hover_glyph = dk["titlebar_active_fg"]
            press_fill = dk["surface_card"]
            press_glyph = dk["ink_primary"]
            active_fill = dk["surface_muted"]
            border_main = dark_ink
            glyph_main = dk["ink_primary"]
        deact_col = dk["ink_muted"]
        deact_fill = dk["surface_card"]
        inactive_fill = dk["surface_card"]
        inactive_col = dk["ink_muted"]
        shadow_col = dk["shadow_hard"]
    elif is_close:
        hover_fill = c["accent_danger_hover"]
        hover_glyph = c["ink"]
        press_fill = c["accent_danger_pressed"]
        press_glyph = c["ink"]
        active_fill = c["accent_danger"]
        border_main = c["ink"]
        glyph_main = c["ink"]
        deact_col = c["ink_deactivated"]
        deact_fill = c["surface_alt"]
        inactive_fill = c["surface_inactive"]
        inactive_col = c["ink_inactive"]
        shadow_col = c["ink"]
    else:
        hover_fill = c["ink"]
        hover_glyph = c["surface"]
        press_fill = c["canvas"]
        press_glyph = c["ink"]
        active_fill = c["surface"]
        border_main = c["ink"]
        glyph_main = c["ink"]
        deact_col = c["ink_deactivated"]
        deact_fill = c["surface_alt"]
        inactive_fill = c["surface_inactive"]
        inactive_col = c["ink_inactive"]
        shadow_col = c["ink"]
    states = (
        ("active-center", 0, 0, active_fill, border_main, glyph_main, (1, 1)),
        ("hover-center", 1, 0, hover_fill, border_main, hover_glyph, (1, 1)),
        ("pressed-center", 2, 0, press_fill, border_main, press_glyph, (0, 0)),
        ("deactivated-center", 3, 0, deact_fill, deact_col, deact_col, None),
        ("inactive-center", 0, 1, inactive_fill, inactive_col, inactive_col, None),
        ("hover-inactive-center", 1, 1, hover_fill, border_main, hover_glyph, None),
        ("pressed-inactive-center", 2, 1, press_fill, border_main, press_glyph, None),
        ("deactivated-inactive-center", 3, 1, deact_fill, deact_col, deact_col, None),
    )

    for sid, ci, ri, fill, bcol, gcol, sh in states:
        ox = 10 + ci * cell
        oy = 10 + ri * cell
        bw_state = 1 if sid.startswith("deactivated") else bw
        make_aurorae_button_frame(
            doc,
            sid,
            ox,
            oy,
            size=btn_sz,
            fill=fill,
            border_color=bcol,
            border_w=bw_state,
            radius=r,
            shadow=(sh[0], sh[1], shadow_col) if sh else None,
            pressed=sid.startswith("pressed"),
            glyph_fn=glyph_fn,
            glyph_color=gcol,
        )

    return doc.to_bytes()


def build_all_aurorae(tokens: dict[str, Any], root: Path) -> list[Path]:
    slug = tokens["meta"]["slug"]
    base = root / "dist" / "aurorae" / "themes" / slug

    written: list[Path] = []
    meta_path = base / "metadata.desktop"
    rc_path = base / f"{slug}rc"
    dec_path = base / "decoration.svg"

    write_text(meta_path, build_metadata_desktop(tokens))
    write_text(rc_path, build_aurorae_rc(tokens))
    write_bytes(dec_path, build_decoration_svg(tokens))
    written.extend([meta_path, rc_path, dec_path])

    buttons = (
        ("close", _glyph_close, "close"),
        ("maximize", _glyph_maximize, "normal"),
        ("restore", _glyph_restore, "normal"),
        ("minimize", _glyph_minimize, "normal"),
        ("alldesktops", _glyph_alldesktops, "normal"),
        ("keepabove", _glyph_keepabove, "normal"),
        ("keepbelow", _glyph_keepbelow, "normal"),
        ("shade", _glyph_shade, "normal"),
        ("help", _glyph_help, "normal"),
        ("appmenu", _glyph_appmenu, "normal"),
    )
    for bname, gfn, kind in buttons:
        bpath = base / f"{bname}.svg"
        write_bytes(bpath, build_button_svg(tokens, bname, gfn, kind))
        written.append(bpath)

    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_aurorae(tokens_data, root_dir)
    print(f"Built {len(out)} Aurorae files.")
