#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from svg_engine import NineSliceBuilder, NineSliceSpec, SvgDocument, aurorae_button_ring_path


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


def _emit_kv_rounded(
    doc: SvgDocument,
    prefix: str,
    ox: int,
    oy: int,
    spec: NineSliceSpec,
    *,
    fill: str,
    border_col: str,
    borders: tuple[int, int, int, int],
    radius: int,
    shadow: tuple[int, int, str] | None = None,
    shift: tuple[int, int] = (0, 0),
    inset: tuple[int, int] = (0, 0),
    outer_ring: tuple[int, str] | None = None,
    transparent_center: bool = False,
    round_bottom: bool = True,
    accent_bar: tuple[str, int, str] | None = None,
) -> None:
    bl = borders[0]
    ab = (accent_bar[0], 100, accent_bar[1], accent_bar[2]) if accent_bar is not None else None
    temp_root = SvgDocument(doc.width, doc.height)
    NineSliceBuilder.emit_rounded_box(
        temp_root,
        prefix,
        ox,
        oy,
        spec,
        fill=fill,
        border_color=border_col if any(borders) else "none",
        border_w=bl if any(borders) else 0,
        radius=radius,
        shadow=shadow,
        shift=shift,
        inset=inset,
        round_bottom=round_bottom,
        accent_bar=ab,
        outer_ring=outer_ring,
        transparent_center=transparent_center,
    )
    for ch in list(temp_root.root):
        cid = ch.get("id", "")
        if cid == f"{prefix}-center":
            ch.set("id", prefix)
            ch.set("{http://www.inkscape.org/namespaces/inkscape}label", f"#{prefix}")
        doc.root.append(ch)


def _emit_kv_itemview(
    doc: SvgDocument,
    prefix: str,
    ox: int,
    oy: int,
    spec: NineSliceSpec,
    *,
    fill: str,
    border_col: str,
    border_w: int,
    rx: int,
    ry: int,
    ins_x: int,
    ins_y: int,
    transparent: bool = False,
) -> None:
    xs = (0, spec.left, spec.left + spec.center_w, spec.total_w)
    ys = (0, spec.top, spec.top + spec.center_h, spec.total_h)
    w = spec.total_w - 2 * ins_x
    h = spec.total_h - 2 * ins_y
    irx = max(0, rx - border_w)
    iry = max(0, ry - border_w)
    for suffix, xi, yi in NineSliceBuilder.SLICE_NAMES:
        sx0, sx1 = xs[xi], xs[xi + 1]
        sy0, sy1 = ys[yi], ys[yi + 1]
        gid = prefix if suffix == "center" else f"{prefix}-{suffix}"
        grp = doc.add_group(gid)
        doc.add_rect(ox + sx0, oy + sy0, sx1 - sx0, sy1 - sy0, "#000000", fill_opacity="0", parent=grp)
        if transparent:
            continue
        cx0, cx1 = max(sx0, ins_x), min(sx1, ins_x + w)
        cy0, cy1 = max(sy0, ins_y), min(sy1, ins_y + h)
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        if xi in (0, 2) and yi in (0, 2) and border_w > 0:
            if xi == 0 and yi == 0:
                d_out = (
                    f"M {ox + cx0 + rx} {oy + cy0} L {ox + cx1} {oy + cy0} L {ox + cx1} {oy + cy1} "
                    f"L {ox + cx0} {oy + cy1} L {ox + cx0} {oy + cy0 + ry} A {rx} {ry} 0 0 1 {ox + cx0 + rx} {oy + cy0} Z"
                )
                ix0, iy0 = cx0 + border_w, cy0 + border_w
                d_in = (
                    f"M {ox + ix0 + irx} {oy + iy0} L {ox + cx1} {oy + iy0} L {ox + cx1} {oy + cy1} "
                    f"L {ox + ix0} {oy + cy1} L {ox + ix0} {oy + iy0 + iry} A {irx} {iry} 0 0 1 {ox + ix0 + irx} {oy + iy0} Z"
                )
            elif xi == 2 and yi == 0:
                d_out = (
                    f"M {ox + cx0} {oy + cy0} L {ox + cx1 - rx} {oy + cy0} A {rx} {ry} 0 0 1 {ox + cx1} {oy + cy0 + ry} "
                    f"L {ox + cx1} {oy + cy1} L {ox + cx0} {oy + cy1} Z"
                )
                ix1, iy0 = cx1 - border_w, cy0 + border_w
                d_in = (
                    f"M {ox + cx0} {oy + iy0} L {ox + ix1 - irx} {oy + iy0} A {irx} {iry} 0 0 1 {ox + ix1} {oy + iy0 + iry} "
                    f"L {ox + ix1} {oy + cy1} L {ox + cx0} {oy + cy1} Z"
                )
            elif xi == 0 and yi == 2:
                d_out = (
                    f"M {ox + cx0} {oy + cy0} L {ox + cx1} {oy + cy0} L {ox + cx1} {oy + cy1} "
                    f"L {ox + cx0 + rx} {oy + cy1} A {rx} {ry} 0 0 1 {ox + cx0} {oy + cy1 - ry} Z"
                )
                ix0, iy1 = cx0 + border_w, cy1 - border_w
                d_in = (
                    f"M {ox + ix0} {oy + cy0} L {ox + cx1} {oy + cy0} L {ox + cx1} {oy + iy1} "
                    f"L {ox + ix0 + irx} {oy + iy1} A {irx} {iry} 0 0 1 {ox + ix0} {oy + iy1 - iry} Z"
                )
            else:
                d_out = (
                    f"M {ox + cx0} {oy + cy0} L {ox + cx1} {oy + cy0} L {ox + cx1} {oy + cy1 - ry} "
                    f"A {rx} {ry} 0 0 1 {ox + cx1 - rx} {oy + cy1} L {ox + cx0} {oy + cy1} Z"
                )
                ix1, iy1 = cx1 - border_w, cy1 - border_w
                d_in = (
                    f"M {ox + cx0} {oy + cy0} L {ox + ix1} {oy + cy0} L {ox + ix1} {oy + iy1 - iry} "
                    f"A {irx} {iry} 0 0 1 {ox + ix1 - irx} {oy + iy1} L {ox + cx0} {oy + iy1} Z"
                )
            doc.add_path(d_out, fill=border_col, geometric=True, parent=grp)
            doc.add_path(d_in, fill=fill, geometric=True, parent=grp)
        else:
            if border_w > 0:
                doc.add_rect(ox + cx0, oy + cy0, cx1 - cx0, cy1 - cy0, border_col, parent=grp)
            fx0, fx1 = max(sx0, ins_x + border_w), min(sx1, ins_x + w - border_w)
            fy0, fy1 = max(sy0, ins_y + border_w), min(sy1, ins_y + h - border_w)
            if fx1 > fx0 and fy1 > fy0:
                doc.add_rect(ox + fx0, oy + fy0, fx1 - fx0, fy1 - fy0, fill, parent=grp)


def build_kvconfig(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    kv = tokens["kvantum"]
    b_sm = kv["border_sm"]
    sh_m = kv["shadow_menu"]
    is_dark = m["slug"].endswith("dark")
    tooltip_bg = c["surface_topbar"] if is_dark else c["canvas"]

    lines = [
        "[%General]",
        f"author={m['author_name']}",
        f"comment={m['display_name']} Swiss Print Kvantum theme v{m['version']}",
        "x11drag=menubar_and_primary_toolbar",
        "alt_mnemonic=true",
        "left_tabs=true",
        "attach_active_tab=false",
        "center_doc_tabs=false",
        "center_normal_tabs=false",
        "group_toolbar_buttons=false",
        "spread_progressbar=true",
        "progressbar_thickness=12",
        "composite=true",
        "menu_shadow_depth=0",
        "shadowless_popup=false",
        "menu_blur_radius=0",
        "tooltip_blur_radius=0",
        "tooltip_shadow_depth=0",
        "splitter_width=1",
        "scroll_width=6",
        "scroll_min_extent=36",
        "scroll_arrows=false",
        "transient_scrollbar=true",
        "transient_groove=true",
        "slider_width=8",
        "slider_handle_width=18",
        "slider_handle_length=18",
        "tickless_slider_handle_size=18",
        "center_toolbar_handle=true",
        "toolbar_interior_spacing=4",
        "check_size=18",
        "menubar_mouse_tracking=true",
        "toolbutton_style=0",
        "click_behavior=0",
        "translucent_windows=false",
        "blurring=false",
        "popup_blurring=false",
        "vertical_spin_indicators=false",
        "fill_rubberband=false",
        "merge_menubar_with_toolbar=false",
        "small_icon_size=16",
        "large_icon_size=32",
        "button_icon_size=16",
        "toolbar_icon_size=16",
        "animate_states=false",
        "combo_as_lineedit=true",
        "combo_menu=true",
        "combo_focus_rect=true",
        "groupbox_top_label=true",
        "inline_spin_indicators=true",
        "joined_inactive_tabs=false",
        "layout_margin=6",
        "layout_spacing=6",
        "tree_branch_line=false",
        "scrollbar_in_view=false",
        "menu_separator_height=9",
        "spread_menuitems=true",
        "submenu_overlap=0",
        "submenu_delay=120",
        "tooltip_delay=-1",
        "",
        "[GeneralColors]",
        f"window.color={c['canvas']}",
        f"base.color={c['canvas']}",
        f"alt.base.color={c['canvas_alt']}",
        f"button.color={c['surface']}",
        f"light.color={c['surface']}",
        f"mid.light.color={c['surface_alt']}",
        f"dark.color={c['ink']}",
        f"mid.color={c['ink_inactive']}",
        f"highlight.color={tokens.get('dark', {}).get('selection_bg', '#36301C') if m['slug'].endswith('dark') else c['accent_secondary']}",
        f"inactive.highlight.color={c['surface_inactive']}",
        f"text.color={c['ink']}",
        f"window.text.color={c['ink']}",
        f"button.text.color={c['ink']}",
        f"disabled.text.color={c['ink_disabled']}",
        f"tooltip.base.color={tooltip_bg}",
        f"tooltip.text.color={c['ink']}",
        f"highlight.text.color={c['ink']}",
        f"link.color={c['accent_link_text']}",
        f"link.visited.color={c['accent_visited']}",
        f"progress.indicator.text.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        "",
        "[Hacks]",
        "transparent_ktitle_label=true",
        "transparent_dolphin_view=false",
        "blur_translucent=false",
        "transparent_menutitle=false",
        "respect_darkness=false",
        "disabled_icon_opacity=100",
        "force_size_grip=true",
        "iconless_menu=false",
        "iconless_pushbutton=false",
        "lxqtmainmenu_iconsize=22",
        "normal_default_pushbutton=false",
        "single_top_toolbar=true",
        "tint_on_mouseover=0",
        "transparent_pcmanfm_sidepane=false",
        "transparent_pcmanfm_view=false",
        "no_selection_tint=true",
        "transparent_arrow_button=true",
        "",
        "[PanelButtonCommand]",
        "frame=true",
        "frame.element=button",
        "frame.top=7",
        "frame.bottom=7",
        "frame.left=10",
        "frame.right=10",
        "interior=true",
        "interior.element=button",
        "indicator.size=10",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        f"text.press.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        f"text.toggle.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        "text.shadow=0",
        "text.margin=1",
        "text.iconspacing=6",
        "indicator.element=b-arrow",
        "text.margin.top=2",
        "text.margin.bottom=2",
        "text.margin.left=6",
        "text.margin.right=6",
        "frame.expansion=0",
        "min_width=+0.2font",
        "",
        "[PanelButtonTool]",
        "inherits=PanelButtonCommand",
        "",
        "[ToolbarButton]",
        "inherits=PanelButtonTool",
        "frame.element=tbutton",
        "interior.element=tbutton",
        "frame.top=10",
        "frame.bottom=10",
        "frame.left=10",
        "frame.right=10",
        "text.margin.top=3",
        "text.margin.bottom=3",
        "text.margin.left=6",
        "text.margin.right=6",
        "frame.expansion=0",
        "min_width=0",
        "focusRectElement=tfocus",
        "",
        "[ToolbarComboBox]",
        "inherits=PanelButtonCommand",
        "indicator.element=none",
        "focusRectElement=tfocus",
        "",
        "[ToolbarLineEdit]",
        "interior.element=tlineedit",
        "frame.element=tlineedit",
        "frame.top=10",
        "frame.bottom=10",
        "frame.left=10",
        "frame.right=10",
        "text.margin.left=6",
        "text.margin.right=6",
        "frame.expansion=0",
        "",
        "[Dock]",
        "inherits=PanelButtonCommand",
        "frame=true",
        "interior=true",
        "frame.element=dock",
        "interior.element=dock",
        "frame.top=4",
        "frame.bottom=4",
        "frame.left=8",
        "frame.right=6",
        "text.margin.left=8",
        "text.margin.right=6",
        "frame.expansion=0",
        "",
        "[DockTitle]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior=false",
        "text.margin=2",
        f"text.normal.color={c['ink']}",
        "text.bold=true",
        "indicator.element=btn",
        "indicator.size=12",
        "",
        "[IndicatorSpinBox]",
        "inherits=PanelButtonCommand",
        "indicator.element=flat-s-arrow",
        "indicator.size=10",
        "",
        "[RadioButton]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior=true",
        "interior.element=radio",
        "indicator.element=radio",
        "indicator.size=18",
        f"text.press.color={c['ink']}",
        f"text.toggle.color={c['ink']}",
        "text.margin=4",
        "",
        "[CheckBox]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior=true",
        "interior.element=checkbox",
        "indicator.element=checkbox",
        "indicator.size=18",
        f"text.press.color={c['ink']}",
        f"text.toggle.color={c['ink']}",
        "text.margin=4",
        "",
        "[GenericFrame]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior=false",
        "frame.element=common",
        "interior.element=common",
        "frame.top=0",
        "frame.bottom=0",
        "frame.left=0",
        "frame.right=0",
        "",
        "[LineEdit]",
        "inherits=PanelButtonCommand",
        "frame.element=lineedit",
        "interior.element=lineedit",
        "indicator.element=flat-s-arrow-down",
        "frame.top=6",
        "frame.bottom=6",
        "frame.left=10",
        "frame.right=10",
        "text.margin.top=0",
        "text.margin.bottom=0",
        "text.margin.left=6",
        "text.margin.right=6",
        "frame.expansion=0",
        "",
        "[DropDownButton]",
        "inherits=PanelButtonCommand",
        "indicator.element=b-arrow-down",
        "",
        "[IndicatorArrow]",
        "indicator.element=arrow",
        "indicator.size=10",
        "",
        "[ToolboxTab]",
        "inherits=PanelButtonCommand",
        f"text.normal.color={c['ink']}",
        f"text.press.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        "",
        "[Tab]",
        "inherits=PanelButtonCommand",
        "interior.element=tab",
        "frame.element=tab",
        "indicator.element=tab",
        "indicator.size=12",
        "text.margin.left=6",
        "text.margin.right=6",
        "text.margin.top=2",
        "text.margin.bottom=2",
        "frame.top=10",
        "frame.bottom=10",
        "frame.left=12",
        "frame.right=12",
        f"text.normal.color={c['ink'] if m['slug'].endswith('dark') else c['ink_inactive']}",
        f"text.focus.color={c['ink']}",
        f"text.press.color={c['ink']}",
        f"text.toggle.color={c['ink']}",
        "text.bold=true",
        "text.shadow=0",
        "min_width=+0.3font",
        "min_height=0",
        "frame.expansion=0",
        "",
        "[TabFrame]",
        "inherits=PanelButtonCommand",
        "frame.element=tabframe",
        "interior=false",
        "frame.top=6",
        "frame.bottom=6",
        "frame.left=12",
        "frame.right=12",
        "",
        "[TreeExpander]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior=false",
        "indicator.size=10",
        "indicator.element=arrow",
        "",
        "[HeaderSection]",
        "inherits=PanelButtonCommand",
        "frame=true",
        "interior=true",
        "frame.element=header",
        "interior.element=header",
        f"frame.top={b_sm}",
        f"frame.bottom={b_sm}",
        f"frame.left={b_sm}",
        f"frame.right={b_sm}",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        f"text.press.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        "text.bold=true",
        "",
        "[SizeGrip]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior=false",
        "indicator.element=resize-grip",
        "indicator.size=13",
        "",
        "[Toolbar]",
        "inherits=PanelButtonCommand",
        "indicator.element=toolbar",
        "indicator.size=5",
        "text.margin=0",
        "interior.element=toolbar",
        "frame.element=toolbar",
        "frame.top=0",
        f"frame.bottom={b_sm}",
        "frame.left=0",
        "frame.right=0",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        "",
        "[Slider]",
        "inherits=PanelButtonCommand",
        "frame.element=slider",
        "interior.element=slider",
        "frame.top=7",
        "frame.bottom=7",
        "frame.left=7",
        "frame.right=7",
        "",
        "[SliderCursor]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior.element=slidercursor",
        "indicator.element=none",
        "",
        "[Progressbar]",
        "inherits=PanelButtonCommand",
        "frame.element=progress",
        "interior.element=progress",
        "frame.top=2",
        "frame.bottom=2",
        "frame.left=4",
        "frame.right=4",
        "text.margin=0",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        f"text.press.color={c['ink']}",
        f"text.toggle.color={c['ink']}",
        "text.bold=true",
        "frame.expansion=0",
        "",
        "[ProgressbarContents]",
        "inherits=PanelButtonCommand",
        "frame=true",
        "frame.element=progress-pattern",
        "interior.element=progress-pattern",
        "frame.top=7",
        "frame.bottom=7",
        "frame.left=7",
        "frame.right=7",
        "frame.expansion=2.8font",
        "",
        "[ItemView]",
        "inherits=PanelButtonCommand",
        "text.margin=true",
        "frame.element=itemview",
        "interior.element=itemview",
        "frame.top=6",
        "frame.bottom=6",
        "frame.left=6",
        "frame.right=6",
        "text.margin.top=5",
        "text.margin.bottom=5",
        "text.margin.left=16",
        "text.margin.right=12",
        "text.iconspacing=10",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        f"text.press.color={c['ink']}",
        f"text.toggle.color={c['ink']}",
        "frame.expansion=0",
        "min_height=0",
        "",
        "[Focus]",
        "inherits=PanelButtonCommand",
        "frame=true",
        "interior=false",
        "frame.element=focus",
        "frame.top=2",
        "frame.bottom=2",
        "frame.left=2",
        "frame.right=2",
        "frame.patternsize=20",
        "",
        "[Splitter]",
        "inherits=PanelButtonCommand",
        "interior.element=splitter",
        "frame.element=splitter",
        "frame.top=0",
        "frame.bottom=0",
        "frame.left=0",
        "frame.right=0",
        "indicator.element=none",
        "indicator.size=0",
        "",
        "[Scrollbar]",
        "inherits=PanelButtonCommand",
        "indicator.element=arrow",
        "indicator.size=12",
        "",
        "[ScrollbarSlider]",
        "inherits=PanelButtonCommand",
        "frame.element=scrollbarslider",
        "interior.element=scrollbarslider",
        "frame.top=4",
        "frame.bottom=4",
        "frame.left=5",
        "frame.right=5",
        "indicator.element=none",
        "indicator.size=0",
        "frame.expansion=0",
        "",
        "[ScrollbarGroove]",
        "inherits=PanelButtonCommand",
        "interior=false",
        "frame=false",
        "frame.element=scrollbargroove",
        "interior.element=scrollbargroove",
        "frame.top=4",
        "frame.bottom=4",
        "frame.left=4",
        "frame.right=4",
        "",
        "[MenuItem]",
        "inherits=PanelButtonCommand",
        "frame=true",
        "frame.element=menuitem",
        "interior.element=menuitem",
        "indicator.element=menuitem",
        "indicator.size=12",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        f"text.press.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        f"text.toggle.color={c['ink']}",
        f"text.normal.inactive.color={c['ink_disabled']}",
        "text.margin.top=1",
        "text.margin.bottom=1",
        "text.margin.left=8",
        "text.margin.right=10",
        "frame.top=8",
        "frame.bottom=8",
        "frame.left=10",
        "frame.right=10",
        "frame.expansion=0",
        "min_height=0",
        "min_width=0",
        "",
        "[MenuBar]",
        "inherits=PanelButtonCommand",
        "frame=true",
        "frame.element=menubar",
        "interior.element=menubar",
        "frame.top=0",
        "frame.bottom=2",
        "frame.left=0",
        "frame.right=0",
        f"text.normal.color={c['ink']}",
        "frame.expansion=0",
        "",
        "[MenuBarItem]",
        "inherits=PanelButtonCommand",
        "interior=true",
        "frame=true",
        "frame.element=menuitem",
        "interior.element=menuitem",
        "frame.top=8",
        "frame.bottom=8",
        "frame.left=10",
        "frame.right=10",
        "text.margin.left=6",
        "text.margin.right=6",
        f"text.normal.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        f"text.toggle.color={c['ink']}",
        "frame.expansion=0",
        "min_height=0",
        "min_width=0",
        "",
        "[TitleBar]",
        "inherits=PanelButtonCommand",
        "frame=false",
        "interior.element=titlebar",
        "indicator.size=12",
        "indicator.element=mdi",
        f"text.normal.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        f"text.focus.color={'#1C1B19' if m['slug'].endswith('dark') else c['ink']}",
        "text.bold=true",
        "frame.expansion=0",
        "",
        "[ComboBox]",
        "inherits=PanelButtonCommand",
        "indicator.element=none",
        "text.margin.left=6",
        "text.margin.right=6",
        "",
        "[Menu]",
        "inherits=PanelButtonCommand",
        "frame.top=14",
        "frame.bottom=14",
        "frame.left=14",
        "frame.right=14",
        "text.margin.top=6",
        "text.margin.bottom=6",
        "text.margin.left=6",
        "text.margin.right=6",
        "frame.element=menu",
        "interior.element=menu",
        f"text.normal.color={c['ink']}",
        "text.shadow=0",
        "frame.expansion=0",
        "",
        "[GroupBox]",
        "inherits=GenericFrame",
        "frame=true",
        "frame.element=group",
        "text.shadow=0",
        "text.margin=2",
        "frame.top=6",
        "frame.bottom=6",
        "frame.left=12",
        "frame.right=12",
        f"text.normal.color={c['ink']}",
        f"text.press.color={c['ink']}",
        f"text.focus.color={c['ink']}",
        "frame.expansion=0",
        "",
        "[TabBarFrame]",
        "inherits=GenericFrame",
        "frame=true",
        "frame.element=tabbarFrame",
        "interior=false",
        "frame.top=0",
        f"frame.bottom={b_sm}",
        "frame.left=0",
        "frame.right=0",
        "",
        "[ToolTip]",
        "inherits=GenericFrame",
        "frame=true",
        "frame.top=10",
        "frame.bottom=10",
        "frame.left=10",
        "frame.right=10",
        "interior=true",
        "text.shadow=0",
        "text.margin=4",
        "interior.element=tooltip",
        "frame.element=tooltip",
        f"text.normal.color={c['ink']}",
        "frame.expansion=0",
        "",
        "[StatusBar]",
        "inherits=GenericFrame",
        "frame=true",
        "interior=true",
        "frame.element=statusbar",
        "interior.element=statusbar",
        "frame.top=2",
        "frame.bottom=0",
        "frame.left=0",
        "frame.right=0",
        "frame.expansion=0",
        "",
        "[Window]",
        "interior=false",
        "",
    ]
    return "\n".join(lines)


def _draw_checkbox_variant(doc: SvgDocument, eid: str, ox: int, oy: int, border_col: str, fill_col: str, ink_col: str, state: str) -> None:
    grp = doc.add_group(eid)
    doc.add_rect(ox, oy, 18, 18, "#000000", fill_opacity="0", parent=grp)
    doc.add_rect(ox + 1, oy + 1, 16, 16, fill_col, rx=4, ry=4, crisp=False, parent=grp)
    doc.add_path(aurorae_button_ring_path(ox, oy, 18, 2, 5), fill=border_col, fill_rule="evenodd", geometric=True, parent=grp)
    if state == "checked":
        doc.add_path(
            f"M {ox + 4},{oy + 9} L {ox + 8},{oy + 13} L {ox + 14},{oy + 5}",
            fill="none",
            stroke=ink_col,
            stroke_width=2,
            stroke_linecap="round",
            stroke_linejoin="round",
            parent=grp,
        )
    elif state == "tristate":
        doc.add_rect(ox + 5, oy + 8, 8, 2, ink_col, rx=1, ry=1, parent=grp)


def _draw_radio_variant(doc: SvgDocument, eid: str, ox: int, oy: int, border_col: str, fill_col: str, ink_col: str, checked: bool) -> None:
    grp = doc.add_group(eid)
    doc.add_rect(ox, oy, 18, 18, "#000000", fill_opacity="0", parent=grp)
    doc.add_path(_circle_path(ox + 9, oy + 9, 7), fill=fill_col, stroke=border_col, stroke_width=2, parent=grp)
    if checked:
        doc.add_path(_circle_path(ox + 9, oy + 9, 3), fill=ink_col, parent=grp)


def _draw_kv_arrow(doc: SvgDocument, eid: str, ox: int, oy: int, direction: str, col: str, sw: int = 2) -> None:
    grp = doc.add_group(eid)
    doc.add_rect(ox, oy, 12, 12, "#000000", fill_opacity="0", parent=grp)
    if direction == "up":
        doc.add_path(f"M {ox + 2},{oy + 8} L {ox + 6},{oy + 3} L {ox + 10},{oy + 8}", fill="none", stroke=col, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round", parent=grp)
    elif direction == "down":
        doc.add_path(f"M {ox + 2},{oy + 4} L {ox + 6},{oy + 9} L {ox + 10},{oy + 4}", fill="none", stroke=col, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round", parent=grp)
    elif direction == "left":
        doc.add_path(f"M {ox + 8},{oy + 2} L {ox + 3},{oy + 6} L {ox + 8},{oy + 10}", fill="none", stroke=col, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round", parent=grp)
    elif direction == "right":
        doc.add_path(f"M {ox + 4},{oy + 2} L {ox + 9},{oy + 6} L {ox + 4},{oy + 10}", fill="none", stroke=col, stroke_width=sw, stroke_linecap="round", stroke_linejoin="round", parent=grp)
    elif direction == "plus":
        doc.add_path(f"M {ox + 3},{oy + 6} L {ox + 9},{oy + 6} M {ox + 6},{oy + 3} L {ox + 6},{oy + 9}", fill="none", stroke=col, stroke_width=sw, stroke_linecap="round", parent=grp)
    elif direction == "minus":
        doc.add_path(f"M {ox + 3},{oy + 6} L {ox + 9},{oy + 6}", fill="none", stroke=col, stroke_width=sw, stroke_linecap="round", parent=grp)


def _draw_focus_ring(doc: SvgDocument, fpfx: str, ox: int, oy: int, col: str) -> None:
    slices = (
        ("topleft", 0, 0, 2, 2),
        ("top", 2, 0, 24, 2),
        ("topright", 26, 0, 2, 2),
        ("left", 0, 2, 2, 24),
        ("center", 2, 2, 24, 24),
        ("right", 26, 2, 2, 24),
        ("bottomleft", 0, 26, 2, 2),
        ("bottom", 2, 26, 24, 2),
        ("bottomright", 26, 26, 2, 2),
    )
    for suf, sx, sy, w, h in slices:
        gid = fpfx if suf == "center" else f"{fpfx}-{suf}"
        grp = doc.add_group(gid)
        doc.add_rect(ox + sx, oy + sy, w, h, "#000000", fill_opacity="0", parent=grp)
        if suf == "top":
            doc.add_rect(ox + sx, oy + sy, w, 1, col, parent=grp)
        elif suf == "bottom":
            doc.add_rect(ox + sx, oy + sy + 1, w, 1, col, parent=grp)
        elif suf == "left":
            doc.add_rect(ox + sx, oy + sy, 1, h, col, parent=grp)
        elif suf == "right":
            doc.add_rect(ox + sx + 1, oy + sy, 1, h, col, parent=grp)
        elif suf == "topleft":
            doc.add_rect(ox + sx + 1, oy + sy, 1, 1, col, parent=grp)
            doc.add_rect(ox + sx, oy + sy + 1, 1, 1, col, parent=grp)
        elif suf == "topright":
            doc.add_rect(ox + sx, oy + sy, 1, 1, col, parent=grp)
            doc.add_rect(ox + sx + 1, oy + sy + 1, 1, 1, col, parent=grp)
        elif suf == "bottomleft":
            doc.add_rect(ox + sx, oy + sy, 1, 1, col, parent=grp)
            doc.add_rect(ox + sx + 1, oy + sy + 1, 1, 1, col, parent=grp)
        elif suf == "bottomright":
            doc.add_rect(ox + sx + 1, oy + sy, 1, 1, col, parent=grp)
            doc.add_rect(ox + sx, oy + sy + 1, 1, 1, col, parent=grp)


def build_kvantum_svg(tokens: dict[str, Any]) -> bytes:
    c = tokens["colors"]
    kv = tokens["kvantum"]
    rad = tokens["radii"]
    b_sm = kv["border_sm"]
    b_md = kv["border_md"]
    r_kv = rad["radius_control"]
    r_card = rad["radius_card"]
    r_micro = rad["radius_micro"]
    sh_s = kv["shadow_sm"]
    sh_m = kv["shadow_menu"]
    ink = c["ink"]

    doc = SvgDocument(900, 840)

    c_ctrl = max(r_kv + b_sm + 2, 12)
    c_card = max(r_card + b_md + 2, 14)
    c_micro = max(r_micro + b_sm + 2, 9)
    spec_btn_up = NineSliceSpec(c_ctrl, c_ctrl, c_ctrl, c_ctrl, 24, 24)
    spec_btn_dn = NineSliceSpec(c_ctrl, c_ctrl, c_ctrl, c_ctrl, 24, 24)
    spec_r6 = NineSliceSpec(c_ctrl, c_ctrl, c_ctrl, c_ctrl, 24, 24)
    spec_r8 = NineSliceSpec(c_card, c_card, c_card, c_card, 24, 24)
    spec_r6_ring = NineSliceSpec(c_ctrl, c_ctrl, c_ctrl, c_ctrl, 24, 24)
    spec_iv = NineSliceSpec(6, 6, 6, 6, 24, 24)
    spec_focus = NineSliceSpec(10, 10, 10, 10, 24, 24)
    spec_r4 = NineSliceSpec(c_micro, c_micro, c_micro, c_micro, 18, 18)
    spec_scroll = NineSliceSpec(6, 6, 6, 6, 16, 16)
    spec_line = NineSliceSpec(2, 2, 2, 2, 24, 24)
    spec_tab = NineSliceSpec(12, 10, 12, 10, 24, 24)
    spec_mi = NineSliceSpec(10, 8, 10, 8, 24, 16)

    for pfx, ox, spec, fill, bcol, shad, shift in (
        ("button-normal", 10, spec_btn_up, c["surface"], "#C9C0B3", None, (0, 0)),
        ("button-focused", 65, spec_btn_up, c["surface_hover"], ink, None, (0, 0)),
        ("button-pressed", 120, spec_btn_dn, c["accent_secondary"], ink, None, (0, 0)),
        ("button-toggled", 175, spec_btn_dn, c["accent_secondary"], ink, None, (0, 0)),
        ("button-disabled", 230, spec_r6, c["canvas_alt"], c["frame_subtle"], None, (0, 0)),
    ):
        _emit_kv_rounded(
            doc,
            pfx,
            ox,
            10,
            spec,
            fill=fill,
            border_col=bcol,
            borders=(b_sm, b_sm, b_sm, b_sm),
            radius=r_kv,
            shadow=shad,
            shift=shift,
        )
    doc.add_rect(285, 10, 18, 18, c["accent_primary"], rx=4, ry=4, element_id="button-default-indicator")
    doc.add_rect(310, 10, 18, 18, c["accent_primary"], rx=4, ry=4, element_id="flat-button-default-indicator")

    _emit_kv_rounded(doc, "tbutton-normal", 360, 10, spec_r6, fill="#000000", border_col="#000000", borders=(0, 0, 0, 0), radius=r_kv, transparent_center=True)
    _emit_kv_rounded(doc, "tbutton-disabled", 580, 10, spec_r6, fill="#000000", border_col="#000000", borders=(0, 0, 0, 0), radius=r_kv, transparent_center=True)
    for tpfx, tox, tfill in (
        ("tbutton-focused", 415, c["surface_hover"]),
        ("tbutton-pressed", 470, c["accent_secondary"]),
        ("tbutton-toggled", 525, c["accent_secondary"]),
    ):
        _emit_kv_rounded(
            doc,
            tpfx,
            tox,
            10,
            spec_r6,
            fill=tfill,
            border_col=ink,
            borders=(b_sm, b_sm, b_sm, b_sm),
            radius=r_kv,
        )

    for pfx, ox in (("lineedit-normal", 10), ("tlineedit-normal", 65)):
        _emit_kv_rounded(doc, pfx, ox, 65, spec_r6, fill=c["surface"], border_col="#C9C0B3", borders=(b_sm, b_sm, b_sm, b_sm), radius=r_kv)
    for pfx, ox in (("lineedit-focused", 120), ("tlineedit-focused", 180)):
        _emit_kv_rounded(
            doc,
            pfx,
            ox,
            65,
            spec_r6_ring,
            fill=c["surface"],
            border_col=ink,
            borders=(b_sm, b_sm, b_sm, b_sm),
            radius=r_kv,
        )
    for pfx, ox in (("lineedit-disabled", 240), ("tlineedit-disabled", 300)):
        _emit_kv_rounded(
            doc,
            pfx,
            ox,
            65,
            spec_r6,
            fill=c["canvas_alt"],
            border_col=c["frame_subtle"],
            borders=(b_sm, b_sm, b_sm, b_sm),
            radius=r_kv,
        )

    _emit_kv_rounded(doc, "common-normal", 10, 125, spec_r6, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=r_kv)
    _emit_kv_rounded(doc, "common-focused", 65, 125, spec_r6, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=r_kv)
    _emit_kv_rounded(doc, "group-normal", 120, 125, spec_r8, fill=c["surface"], border_col=c["frame_subtle"], borders=(b_sm, b_sm, b_sm, b_sm), radius=r_card)
    _emit_kv_rounded(doc, "group-focused", 180, 125, spec_r8, fill=c["surface"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=r_card)
    _emit_kv_rounded(doc, "dock-normal", 240, 125, spec_line, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=0)
    _emit_kv_rounded(doc, "dock-focused", 290, 125, spec_line, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=0)

    is_dark_kv = tokens.get("dark") if tokens["meta"]["slug"].endswith("dark") else None
    tab_norm_fill = c["canvas"] if is_dark_kv else c["canvas_alt"]
    tab_norm_border = c["frame_subtle"] if is_dark_kv else "#C9C0B3"
    tab_foc_fill = c["surface_alt"] if is_dark_kv else c["surface_hover"]
    tab_foc_border = "#8C8375" if is_dark_kv else ink
    tab_act_fill = "#3D3418" if is_dark_kv else c["accent_secondary"]
    tab_act_border = c["selection_border"] if is_dark_kv else ink
    _emit_kv_rounded(doc, "tab-normal", 10, 180, spec_tab, fill=tab_norm_fill, border_col=tab_norm_border, borders=(b_sm, b_sm, b_sm, b_sm), radius=6, inset=(4, 2), round_bottom=True)
    _emit_kv_rounded(doc, "tab-focused", 65, 180, spec_tab, fill=tab_foc_fill, border_col=tab_foc_border, borders=(b_sm, b_sm, b_sm, b_sm), radius=6, inset=(4, 2), round_bottom=True)
    _emit_kv_rounded(doc, "tab-toggled", 120, 180, spec_tab, fill=tab_act_fill, border_col=tab_act_border, borders=(b_sm, b_sm, b_sm, b_sm), radius=6, inset=(4, 2), round_bottom=True)
    _emit_kv_rounded(doc, "floating-tab-normal", 175, 180, spec_tab, fill=tab_norm_fill, border_col=tab_norm_border, borders=(b_sm, b_sm, b_sm, b_sm), radius=6, inset=(4, 2), round_bottom=True)
    _emit_kv_rounded(doc, "floating-tab-focused", 230, 180, spec_tab, fill=tab_foc_fill, border_col=tab_foc_border, borders=(b_sm, b_sm, b_sm, b_sm), radius=6, inset=(4, 2), round_bottom=True)
    _emit_kv_rounded(doc, "floating-tab-toggled", 285, 180, spec_tab, fill=tab_act_fill, border_col=tab_act_border, borders=(b_sm, b_sm, b_sm, b_sm), radius=6, inset=(4, 2), round_bottom=True)
    _emit_kv_rounded(doc, "tabframe-normal", 340, 180, spec_r8, fill=c["surface"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=r_card, transparent_center=True)
    _emit_kv_rounded(doc, "tabbarFrame-normal", 395, 180, spec_line, fill=c["surface"], border_col=ink, borders=(0, 0, 0, b_sm), radius=0)

    _emit_kv_rounded(doc, "header-normal", 10, 235, spec_line, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=0, accent_bar=("bottom", 1, c["frame_subtle"]))
    _emit_kv_rounded(doc, "header-focused", 65, 235, spec_line, fill=c["surface_hover"], border_col=c["surface_hover"], borders=(0, 0, 0, 0), radius=0, accent_bar=("bottom", 1, ink))
    _emit_kv_rounded(doc, "header-pressed", 120, 235, spec_line, fill=c["accent_secondary"], border_col=c["accent_secondary"], borders=(0, 0, 0, 0), radius=0, accent_bar=("bottom", 1, ink))
    doc.add_rect(175, 235, 1, 24, c["frame_subtle"], element_id="header-separator")

    _emit_kv_itemview(doc, "itemview-normal", 10, 290, spec_iv, fill=c["canvas"], border_col=c["canvas"], border_w=0, rx=6, ry=5, ins_x=0, ins_y=1, transparent=True)
    iv_sel_fill = is_dark_kv["selection_bg"] if is_dark_kv else c["accent_selection_soft"]
    iv_sel_border = is_dark_kv["selection_border"] if is_dark_kv else ink
    _emit_kv_itemview(doc, "itemview-focused", 65, 290, spec_iv, fill=iv_sel_fill if is_dark_kv else c["surface_hover"], border_col=is_dark_kv["selection_border"] if is_dark_kv else c["ink_inactive"], border_w=b_sm, rx=6, ry=5, ins_x=0, ins_y=1)
    _emit_kv_itemview(doc, "itemview-pressed", 120, 290, spec_iv, fill=iv_sel_fill, border_col=iv_sel_border, border_w=b_sm, rx=6, ry=5, ins_x=0, ins_y=1)
    _emit_kv_itemview(doc, "itemview-toggled", 175, 290, spec_iv, fill=iv_sel_fill, border_col=iv_sel_border, border_w=b_sm, rx=6, ry=5, ins_x=0, ins_y=1)

    _emit_kv_rounded(doc, "menu-normal", 235, 290, spec_r8, fill=c["canvas"], border_col=ink, borders=(b_md, b_md, b_md, b_md), radius=r_card)
    doc.add_rect(290, 290, 28, 28, "#000000", fill_opacity="0", stroke_opacity="0", element_id="menu-shadow")

    _emit_kv_rounded(doc, "menuitem-normal", 330, 290, spec_mi, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=5, inset=(3, 1), transparent_center=True)
    _emit_kv_rounded(doc, "menuitem-focused", 380, 290, spec_mi, fill=c["surface_hover"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=5, inset=(3, 1))
    _emit_kv_rounded(doc, "menuitem-pressed", 430, 290, spec_mi, fill=c["accent_secondary"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=5, inset=(3, 1))
    _emit_kv_rounded(doc, "menuitem-toggled", 480, 290, spec_mi, fill=c["surface_hover"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=5, inset=(3, 1))
    _emit_kv_rounded(doc, "menubar-normal", 565, 290, spec_line, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=0, accent_bar=("bottom", 1, c["frame_subtle"]))
    tooltip_bg = c["surface_topbar"] if is_dark_kv else c["canvas"]
    _emit_kv_rounded(doc, "tooltip-normal", 620, 290, spec_r6, fill=tooltip_bg, border_col=ink, borders=(b_md, b_md, b_md, b_md), radius=r_kv)
    for m_idx, (mst, mcol) in enumerate((("normal", ink), ("focused", ink), ("pressed", ink), ("disabled", c["ink_disabled"]))):
        _draw_kv_arrow(doc, f"menuitem-left-{mst}", 680 + m_idx * 16, 290, "left", mcol, sw=2)
        _draw_kv_arrow(doc, f"menuitem-right-{mst}", 680 + m_idx * 16, 308, "right", mcol, sw=2)

    _emit_kv_rounded(doc, "toolbar-normal", 10, 355, spec_line, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=0, accent_bar=("bottom", 1, c["frame_subtle"]))
    _emit_kv_rounded(doc, "statusbar-normal", 565, 355, spec_line, fill=c["canvas"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=0, accent_bar=("top", 1, c["frame_subtle"]))
    doc.add_rect(65, 355, 2, 24, c["frame_subtle"], element_id="toolbar-handle")
    doc.add_rect(85, 355, 24, 24, c["accent_secondary"], rx=4, ry=4, element_id="titlebar-normal")
    _emit_kv_rounded(doc, "splitter-normal", 125, 355, spec_line, fill=c["frame_subtle"], border_col=c["frame_subtle"], borders=(0, 0, 0, 0), radius=0)
    doc.add_rect(175, 355, 1, 1, c["frame_subtle"], element_id="splitter-grip-normal")
    doc.add_rect(185, 355, 1, 1, c["ink_inactive"], element_id="splitter-grip-focused")
    doc.add_rect(195, 355, 1, 1, c["accent_primary"], element_id="splitter-grip-pressed")

    doc.add_rect(10, 415, 28, 28, "#000000", fill_opacity="0", stroke_opacity="0", element_id="scrollbargroove-normal")
    _emit_kv_rounded(doc, "scrollbarslider-normal", 65, 415, spec_scroll, fill=c["scrollbar_track_thumb"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=3, inset=(1, 1))
    _emit_kv_rounded(doc, "scrollbarslider-focused", 120, 415, spec_scroll, fill=c["ink_inactive"], border_col=c["canvas"], borders=(0, 0, 0, 0), radius=3, inset=(1, 1))
    _emit_kv_rounded(doc, "scrollbarslider-pressed", 175, 415, spec_scroll, fill=ink, border_col=c["canvas"], borders=(0, 0, 0, 0), radius=3, inset=(1, 1))

    _emit_kv_rounded(doc, "slider-normal", 235, 415, spec_r4, fill=c["canvas"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=r_micro)
    _emit_kv_rounded(doc, "slider-toggled", 290, 415, spec_r4, fill=c["accent_primary"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=r_micro)
    doc.add_rect(345, 415, 2, 6, ink, element_id="slider-tick-normal")
    for cur_state, cur_ox, fill, bcol in (
        ("normal", 365, c["surface"], ink),
        ("focused", 395, c["surface_hover"], ink),
        ("pressed", 425, c["accent_primary"], ink),
        ("disabled", 455, c["surface_alt"], c["ink_disabled"]),
    ):
        for prefix in ("slidercursor", "slidercursor-tickless"):
            y_off = 415 if prefix == "slidercursor" else 439
            grp = doc.add_group(f"{prefix}-{cur_state}")
            doc.add_rect(cur_ox + 1, y_off + 1, 16, 16, fill, rx=r_micro, ry=r_micro, crisp=False, parent=grp)
            doc.add_path(aurorae_button_ring_path(cur_ox, y_off, 18, 2, r_micro), fill=bcol, fill_rule="evenodd", geometric=True, parent=grp)

    _emit_kv_rounded(doc, "progress-normal", 500, 415, spec_r4, fill=c["canvas"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=r_micro)
    _emit_kv_rounded(doc, "progress-pattern-normal", 555, 415, spec_r4, fill=c["accent_primary"], border_col=ink, borders=(b_sm, b_sm, b_sm, b_sm), radius=r_micro)
    _emit_kv_rounded(doc, "progress-pattern-disabled", 610, 415, spec_r4, fill=c["surface_inactive"], border_col=c["ink_disabled"], borders=(b_sm, b_sm, b_sm, b_sm), radius=r_micro)

    accent_ink = "#1C1B19" if is_dark_kv else ink
    for p_idx, pfx in enumerate(("checkbox", "menu-checkbox", "item-checkbox")):
        cy = 485 + p_idx * 26
        _draw_checkbox_variant(doc, f"{pfx}-normal", 10, cy, ink, c["surface"], ink, "none")
        _draw_checkbox_variant(doc, f"{pfx}-focused", 34, cy, ink, c["surface_hover"], ink, "none")
        _draw_checkbox_variant(doc, f"{pfx}-pressed", 58, cy, ink, c["surface_hover"], ink, "none")
        _draw_checkbox_variant(doc, f"{pfx}-disabled", 82, cy, "#B8AE9E", c["canvas_alt"], c["ink_disabled"], "none")
        _draw_checkbox_variant(doc, f"{pfx}-checked-normal", 106, cy, ink, c["accent_secondary"], accent_ink, "checked")
        _draw_checkbox_variant(doc, f"{pfx}-checked-focused", 130, cy, ink, c["accent_secondary"], accent_ink, "checked")
        _draw_checkbox_variant(doc, f"{pfx}-checked-pressed", 154, cy, ink, c["accent_secondary"], accent_ink, "checked")
        _draw_checkbox_variant(doc, f"{pfx}-checked-disabled", 178, cy, "#B8AE9E", c["canvas_alt"], c["ink_disabled"], "checked")
        _draw_checkbox_variant(doc, f"{pfx}-tristate-normal", 202, cy, ink, c["accent_secondary"], accent_ink, "tristate")
        _draw_checkbox_variant(doc, f"{pfx}-tristate-focused", 226, cy, ink, c["accent_secondary"], accent_ink, "tristate")
        _draw_checkbox_variant(doc, f"{pfx}-tristate-disabled", 250, cy, "#B8AE9E", c["canvas_alt"], c["ink_disabled"], "tristate")

    for r_idx, pfx in enumerate(("radio", "menu-radio")):
        ry = 485 + r_idx * 26
        _draw_radio_variant(doc, f"{pfx}-normal", 290, ry, c["ink_inactive"], c["surface"], ink, False)
        _draw_radio_variant(doc, f"{pfx}-focused", 314, ry, ink, c["surface_hover"], ink, False)
        _draw_radio_variant(doc, f"{pfx}-pressed", 338, ry, ink, c["surface_hover"], ink, False)
        _draw_radio_variant(doc, f"{pfx}-disabled", 362, ry, "#B8AE9E", c["canvas_alt"], c["ink_disabled"], False)
        _draw_radio_variant(doc, f"{pfx}-checked-normal", 386, ry, ink, c["accent_secondary"], accent_ink, True)
        _draw_radio_variant(doc, f"{pfx}-checked-focused", 410, ry, ink, c["accent_secondary"], accent_ink, True)
        _draw_radio_variant(doc, f"{pfx}-checked-pressed", 434, ry, ink, c["accent_secondary"], accent_ink, True)
        _draw_radio_variant(doc, f"{pfx}-checked-disabled", 458, ry, "#B8AE9E", c["canvas_alt"], c["ink_disabled"], True)

    arrow_prefixes = ("arrow", "b-arrow", "s-arrow", "flat-b-arrow", "flat-s-arrow")
    for a_idx, apfx in enumerate(arrow_prefixes):
        ay = 575 + a_idx * 24
        for s_idx, (st, acol) in enumerate(
            (("normal", ink), ("focused", ink), ("pressed", c["accent_primary"]), ("disabled", c["ink_disabled"]))
        ):
            for d_idx, dname in enumerate(("up", "down", "left", "right", "plus", "minus")):
                if dname in {"plus", "minus"} and apfx in {"b-arrow", "flat-b-arrow"}:
                    continue
                ax = 10 + (s_idx * 6 + d_idx) * 16
                _draw_kv_arrow(doc, f"{apfx}-{dname}-{st}", ax, ay, dname, acol, sw=2)

    for s_idx, (st, acol) in enumerate((("normal", ink), ("focused", ink), ("pressed", c["accent_primary"]), ("disabled", c["ink_disabled"]))):
        _draw_kv_arrow(doc, f"b-arrow-{st}", 440 + s_idx * 16, 575, "down", acol, sw=2)
    _draw_kv_arrow(doc, "btn-close", 520, 575, "minus", ink)
    _draw_kv_arrow(doc, "btn-restore", 540, 575, "plus", ink)
    doc.add_rect(560, 575, 14, 14, "#000000", fill_opacity="0", element_id="expand-button-normal")
    doc.add_rect(580, 575, 14, 14, "#000000", fill_opacity="0", element_id="expand-lineedit-normal")
    doc.add_rect(600, 575, 14, 14, "#000000", fill_opacity="0", element_id="expand-tlineedit-normal")
    doc.add_rect(620, 575, 12, 12, ink, rx=3, ry=3, element_id="dial")
    doc.add_rect(636, 575, 4, 12, c["accent_primary"], rx=2, ry=2, element_id="dial-handle")
    doc.add_rect(644, 575, 12, 2, ink, element_id="dial-notches")

    for fpfx, fx in (("focus", 10), ("tfocus", 60)):
        _draw_focus_ring(doc, fpfx, fx, 710, is_dark_kv["selection_border"] if is_dark_kv else c["ink_inactive"])

    for rname, rx, rcol in (("resize-grip-normal", 115, ink), ("tab-tear", 135, ink)):
        doc.add_rect(rx, 715, 12, 12, rcol, rx=2, ry=2, element_id=rname)
    for m_idx, mname in enumerate(("close", "maximize", "minimize", "restore", "shade", "menu")):
        for s_idx, (st, mcol) in enumerate((("normal", ink), ("focused", c["accent_primary"]), ("pressed", c["accent_primary"]), ("disabled", c["ink_disabled"]))):
            if mname == "menu" and st != "normal":
                continue
            doc.add_rect(170 + m_idx * 50 + s_idx * 12, 715, 10, 10, mcol, rx=2, ry=2, element_id=f"mdi-{mname}-{st}")
    active_ink = "#1C1B19" if is_dark_kv else ink
    for s_idx, (st, tcol) in enumerate((("normal", ink), ("focused", active_ink), ("pressed", active_ink), ("disabled", c["ink_disabled"]), ("toggled", ink))):
        tx = 490 + s_idx * 18
        ty = 715
        tc_grp = doc.add_group(f"tab-close-{st}")
        doc.add_rect(tx, ty, 14, 14, "#000000", fill_opacity="0", parent=tc_grp)
        if st in {"focused", "pressed"}:
            doc.add_rect(tx + 1, ty + 1, 12, 12, c["tint_coral"], rx=3, ry=3, parent=tc_grp)
        x_d = (
            f"M {tx + 3} {ty + 4} L {tx + 4} {ty + 3} L {tx + 7} {ty + 6} "
            f"L {tx + 10} {ty + 3} L {tx + 11} {ty + 4} L {tx + 8} {ty + 7} "
            f"L {tx + 11} {ty + 10} L {tx + 10} {ty + 11} L {tx + 7} {ty + 8} "
            f"L {tx + 4} {ty + 11} L {tx + 3} {ty + 10} L {tx + 6} {ty + 7} Z"
        )
        doc.add_path(x_d, fill=tcol, geometric=True, parent=tc_grp)

    _emit_kv_itemview(doc, "itemview-toggled-focused", 10, 770, spec_iv, fill=iv_sel_fill, border_col=iv_sel_border, border_w=b_sm, rx=6, ry=5, ins_x=0, ins_y=1)
    _emit_kv_itemview(doc, "itemview-toggled-inactive", 70, 770, spec_iv, fill=iv_sel_fill, border_col=iv_sel_border, border_w=b_sm, rx=6, ry=5, ins_x=0, ins_y=1)

    return doc.to_bytes()


def build_all_kvantum(tokens: dict[str, Any], root: Path) -> list[Path]:
    tname = tokens["kvantum"]["theme_name"]
    base = root / "dist" / "Kvantum" / tname
    kv_cfg = base / f"{tname}.kvconfig"
    kv_svg = base / f"{tname}.svg"
    write_text(kv_cfg, build_kvconfig(tokens))
    write_bytes(kv_svg, build_kvantum_svg(tokens))
    return [kv_cfg, kv_svg]


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_kvantum(tokens_data, root_dir)
    print(f"Built {len(out)} Kvantum theme files.")
