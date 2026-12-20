#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def hex_to_rgb_triplet(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Expected #RRGGBB hex color, got {hex_color!r}")
    return f"{int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)}"


def write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _format_color_group(name: str, data: dict[str, str]) -> str:
    keys = [
        "BackgroundAlternate",
        "BackgroundNormal",
        "DecorationFocus",
        "DecorationHover",
        "ForegroundActive",
        "ForegroundInactive",
        "ForegroundLink",
        "ForegroundNegative",
        "ForegroundNeutral",
        "ForegroundNormal",
        "ForegroundPositive",
        "ForegroundVisited",
    ]
    lines = [f"[{name}]"]
    for k in keys:
        lines.append(f"{k}={hex_to_rgb_triplet(data[k])}")
    return "\n".join(lines)


def build_kde_color_groups(c: dict[str, str]) -> dict[str, dict[str, str]]:
    common_fg = {
        "ForegroundNormal": c["ink"],
        "ForegroundInactive": c["ink_inactive"],
        "ForegroundActive": c["accent_link_text"],
        "ForegroundLink": c["accent_link_text"],
        "ForegroundVisited": c["accent_visited"],
        "ForegroundPositive": c["positive_text"],
        "ForegroundNeutral": c["neutral_text"],
        "ForegroundNegative": c["negative_text"],
        "DecorationFocus": "#B8AE9E",
        "DecorationHover": "#C9C0B3",
    }
    view_fg = {
        "ForegroundNormal": c["ink"],
        "ForegroundInactive": c["ink_inactive"],
        "ForegroundActive": "#8B6914",
        "ForegroundLink": c["accent_link_text"],
        "ForegroundVisited": c["accent_visited"],
        "ForegroundPositive": c["positive_text"],
        "ForegroundNeutral": c["neutral_text"],
        "ForegroundNegative": c["negative_text"],
        "DecorationFocus": "#8B6914",
        "DecorationHover": "#8B6914",
    }
    return {
        "Colors:Button": {
            "BackgroundNormal": c["surface"],
            "BackgroundAlternate": c["surface_alt"],
            **common_fg,
        },
        "Colors:Complementary": {
            "BackgroundNormal": c["complementary_bg"],
            "BackgroundAlternate": c["complementary_bg_alt"],
            "ForegroundNormal": c["complementary_fg"],
            "ForegroundInactive": c["complementary_fg_inactive"],
            "ForegroundActive": c["accent_tertiary_fill"],
            "ForegroundLink": c["complementary_link"],
            "ForegroundVisited": c["complementary_visited"],
            "ForegroundPositive": c["complementary_positive"],
            "ForegroundNeutral": c["complementary_neutral"],
            "ForegroundNegative": c["complementary_negative"],
            "DecorationFocus": c["accent_secondary"],
            "DecorationHover": c["accent_tertiary_fill"],
        },
        "Colors:Header": {
            "BackgroundNormal": c["canvas"],
            "BackgroundAlternate": c["canvas_alt"],
            **common_fg,
        },
        "Colors:Header][Inactive": {
            "BackgroundNormal": c["canvas_alt"],
            "BackgroundAlternate": c["surface_inactive"],
            "ForegroundNormal": c["ink_inactive"],
            "ForegroundInactive": c["ink_inactive"],
            "ForegroundActive": c["accent_link_text"],
            "ForegroundLink": c["accent_link_text"],
            "ForegroundVisited": c["accent_visited"],
            "ForegroundPositive": c["positive_text"],
            "ForegroundNeutral": c["neutral_text"],
            "ForegroundNegative": c["negative_text"],
            "DecorationFocus": "#B8AE9E",
            "DecorationHover": "#C9C0B3",
        },
        "Colors:Selection": {
            "BackgroundNormal": c["accent_selection_soft"],
            "BackgroundAlternate": c["accent_selection_soft"],
            "ForegroundNormal": c["ink"],
            "ForegroundInactive": c["ink"],
            "ForegroundActive": c["ink"],
            "ForegroundLink": c["ink"],
            "ForegroundVisited": c["ink"],
            "ForegroundPositive": c["ink"],
            "ForegroundNeutral": c["ink"],
            "ForegroundNegative": c["ink"],
            "DecorationFocus": "#B8AE9E",
            "DecorationHover": "#C9C0B3",
        },
        "Colors:Tooltip": {
            "BackgroundNormal": c["canvas"],
            "BackgroundAlternate": c["canvas_alt"],
            **common_fg,
        },
        "Colors:View": {
            "BackgroundNormal": c["canvas"],
            "BackgroundAlternate": c["canvas_alt"],
            **view_fg,
        },
        "Colors:Window": {
            "BackgroundNormal": c["canvas"],
            "BackgroundAlternate": c["canvas_alt"],
            **common_fg,
        },
    }


def render_colors_ini(tokens: dict[str, Any], *, include_color_effects: bool) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    groups = build_kde_color_groups(c)

    sections: list[str] = [
        f"# {m['display_name']} KDE Color Scheme v{m['version']}",
        "",
    ]

    if include_color_effects:
        sections.extend(
            [
                "[ColorEffects:Disabled]",
                f"Color={hex_to_rgb_triplet(c['ink_disabled'])}",
                "ColorAmount=0.15",
                "ColorEffect=0",
                "ContrastAmount=0.55",
                "ContrastEffect=1",
                "IntensityAmount=0.1",
                "IntensityEffect=2",
                "",
                "[ColorEffects:Inactive]",
                "ChangeSelectionColor=true",
                f"Color={hex_to_rgb_triplet(c['canvas_alt'])}",
                "ColorAmount=0.05",
                "ColorEffect=0",
                "ContrastAmount=0.05",
                "ContrastEffect=0",
                "Enable=false",
                "IntensityAmount=0",
                "IntensityEffect=0",
                "",
            ]
        )

    for group_name in sorted(groups.keys()):
        sections.append(_format_color_group(group_name, groups[group_name]))
        sections.append("")

    sections.extend(
        [
            "[General]",
            f"AccentColor={hex_to_rgb_triplet(c['accent_primary'])}",
            f"ColorScheme={m['scheme_basename']}",
            f"Name={m['display_name']}",
            "shadeSortColumn=true",
            "",
            "[WM]",
            f"activeBackground={hex_to_rgb_triplet(c['accent_secondary'])}",
            f"activeBlend={hex_to_rgb_triplet(c['accent_secondary'])}",
            f"activeForeground={hex_to_rgb_triplet(c['ink'])}",
            f"frame={hex_to_rgb_triplet(c['ink'])}",
            f"inactiveBackground={hex_to_rgb_triplet(c['surface_inactive'])}",
            f"inactiveBlend={hex_to_rgb_triplet(c['surface_inactive'])}",
            f"inactiveForeground={hex_to_rgb_triplet(c['ink_inactive'])}",
            f"inactiveFrame={hex_to_rgb_triplet(c['ink_inactive'])}",
            "",
        ]
    )
    return "\n".join(sections)


def render_konsole_colorscheme(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    ansi = tokens["konsole_ansi"]

    lines: list[str] = [
        f"# {m['display_name']} Konsole Color Scheme v{m['version']}",
        f"# Author: {m['author_name']} <{m['author_email']}>",
        f"# License: {m['license_code']}",
        "",
        "[Background]",
        f"Color={hex_to_rgb_triplet(c['canvas'])}",
        "",
        "[BackgroundFaint]",
        f"Color={hex_to_rgb_triplet(c['canvas_alt'])}",
        "",
        "[BackgroundIntense]",
        f"Color={hex_to_rgb_triplet(c['surface'])}",
        "",
        "[Foreground]",
        f"Color={hex_to_rgb_triplet(c['ink'])}",
        "",
        "[ForegroundFaint]",
        f"Color={hex_to_rgb_triplet(c['ink_disabled'])}",
        "",
        "[ForegroundIntense]",
        f"Color={hex_to_rgb_triplet(c['ink'])}",
        "",
    ]

    for idx in range(8):
        entry = ansi[f"color{idx}"]
        for suffix, key in (("", "normal"), ("Faint", "faint"), ("Intense", "intense")):
            lines.extend(
                [
                    f"[Color{idx}{suffix}]",
                    f"Color={hex_to_rgb_triplet(entry[key])}",
                    "",
                ]
            )

    lines.extend(
        [
            "[General]",
            "Anchor=0.5,0.5",
            "Blur=false",
            f"Description={m['display_name']}",
            "FillStyle=Tile",
            "Opacity=1",
            "Wallpaper=",
            "WallpaperFlipType=NoFlip",
            "WallpaperOpacity=1",
            "",
        ]
    )
    return "\n".join(lines)


def render_kate_theme(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    k = tokens["kate_syntax"]

    def style(fg: str, *, bold: bool = False, italic: bool = False) -> dict[str, Any]:
        d: dict[str, Any] = {
            "text-color": fg,
            "selected-text-color": c["ink"],
        }
        if bold:
            d["bold"] = True
        if italic:
            d["italic"] = True
        return d

    theme = {
        "metadata": {
            "name": m["display_name"],
            "author": f"{m['author_name']} <{m['author_email']}>",
            "license": m["license_code"],
            "revision": 1,
        },
        "editor-colors": {
            "BackgroundColor": c["canvas"],
            "BracketMatching": c["accent_secondary"],
            "CodeFolding": c["surface_inactive"],
            "CurrentLine": c["canvas_alt"],
            "CurrentLineNumber": c["ink"],
            "IconBorder": c["surface"],
            "IndentationLine": c["wallpaper_grid"],
            "LineNumbers": c["ink_inactive"],
            "MarkBookmark": c["accent_periwinkle"],
            "MarkBreakpointActive": c["accent_primary"],
            "MarkBreakpointDisabled": c["ink_disabled"],
            "MarkBreakpointReached": c["accent_secondary"],
            "MarkError": c["negative_text"],
            "MarkExecution": c["positive_fill"],
            "MarkWarning": c["neutral_text"],
            "ModifiedLines": c["accent_primary"],
            "ReplaceHighlight": c["accent_tertiary_fill"],
            "SavedLines": c["positive_text"],
            "SearchHighlight": c["accent_secondary"],
            "Separator": c["ink"],
            "SpellChecking": c["negative_text"],
            "TabMarker": c["ink_disabled"],
            "TemplateBackground": c["surface_alt"],
            "TemplateFocusedPlaceholder": c["accent_secondary"],
            "TemplatePlaceholder": c["canvas_alt"],
            "TemplateReadOnlyPlaceholder": c["surface_inactive"],
            "TextSelection": c["accent_selection_soft"],
            "WordWrapMarker": c["ink_disabled"],
        },
        "text-styles": {
            "Normal": style(c["ink"]),
            "Keyword": style(k["keyword"], bold=True),
            "Function": style(k["function"], bold=True),
            "Variable": style(k["variable"]),
            "ControlFlow": style(k["control_flow"], bold=True),
            "Operator": style(k["operator"]),
            "BuiltIn": style(k["type"], bold=True),
            "Extension": style(k["type"]),
            "Preprocessor": style(k["preprocessor"], bold=True),
            "Attribute": style(k["attribute"]),
            "Char": style(k["string"]),
            "SpecialChar": style(k["control_flow"], bold=True),
            "String": style(k["string"]),
            "VerbatimString": style(k["string"]),
            "SpecialString": style(k["constant"]),
            "Import": style(k["preprocessor"]),
            "DataType": style(k["type"], bold=True),
            "DecVal": style(k["number"]),
            "BaseN": style(k["number"]),
            "Float": style(k["number"]),
            "Constant": style(k["constant"], bold=True),
            "Comment": style(k["comment"], italic=True),
            "Documentation": style(k["comment"], italic=True),
            "Annotation": style(k["attribute"], bold=True),
            "CommentVar": style(k["type"], bold=True),
            "RegionMarker": style(k["constant"], bold=True),
            "Information": style(k["type"], bold=True),
            "Warning": style(k["warning"], bold=True),
            "Alert": style(k["error"], bold=True),
            "Error": style(k["error"], bold=True),
            "Others": style(c["ink_inactive"]),
        },
        "custom-styles": {},
    }
    return json.dumps(theme, indent=2) + "\n"


def render_kitty_conf(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    ansi = tokens["konsole_ansi"]
    lines = [
        f"# {m['display_name']} Kitty Theme v{m['version']}",
        f"# Author: {m['author_name']} <{m['author_email']}>",
        f"# License: {m['license_code']}",
        "",
        f"foreground {c['ink']}",
        f"background {c['canvas']}",
        f"selection_foreground {c['ink']}",
        f"selection_background {c['accent_selection_soft']}",
        f"cursor {c['accent_primary']}",
        f"cursor_text_color {c['ink']}",
        f"url_color {c['accent_link_text']}",
        f"active_border_color {c['ink']}",
        f"inactive_border_color {c['ink_inactive']}",
        f"active_tab_foreground {c['ink']}",
        f"active_tab_background {c['accent_secondary']}",
        f"inactive_tab_foreground {c['ink_inactive']}",
        f"inactive_tab_background {c['surface_inactive']}",
        f"tab_bar_background {c['surface']}",
        "",
    ]
    for i in range(8):
        lines.append(f"color{i} {ansi[f'color{i}']['normal']}")
        lines.append(f"color{i + 8} {ansi[f'color{i}']['intense']}")
    lines.append("")
    return "\n".join(lines)


def render_alacritty_toml(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    ansi = tokens["konsole_ansi"]
    names = ["black", "red", "green", "yellow", "blue", "magenta", "cyan", "white"]
    lines = [
        f"# {m['display_name']} Alacritty Theme v{m['version']}",
        f"# Author: {m['author_name']} <{m['author_email']}>",
        f"# License: {m['license_code']}",
        "",
        "[colors.primary]",
        f'background = "{c["canvas"]}"',
        f'foreground = "{c["ink"]}"',
        "",
        "[colors.cursor]",
        f'text = "{c["ink"]}"',
        f'cursor = "{c["accent_primary"]}"',
        "",
        "[colors.selection]",
        f'text = "{c["ink"]}"',
        f'background = "{c["accent_selection_soft"]}"',
        "",
        "[colors.normal]",
    ]
    for i, name in enumerate(names):
        lines.append(f'{name} = "{ansi[f"color{i}"]["normal"]}"')
    lines.extend(["", "[colors.bright]"])
    for i, name in enumerate(names):
        lines.append(f'{name} = "{ansi[f"color{i}"]["intense"]}"')
    lines.append("")
    return "\n".join(lines)


def render_gtk_override_css(tokens: dict[str, Any]) -> str:
    c = tokens["colors"]
    t = tokens["typography"]
    r_w = tokens["geometry"]["radius"]
    r_p = tokens["geometry"]["radius_panel"]
    return "\n".join(
        [
            f"@define-color window_bg_color {c['canvas']};",
            f"@define-color window_fg_color {c['ink']};",
            f"@define-color view_bg_color {c['surface']};",
            f"@define-color view_fg_color {c['ink']};",
            f"@define-color headerbar_bg_color {c['accent_secondary']};",
            f"@define-color headerbar_fg_color {c['ink']};",
            f"@define-color accent_bg_color {c['accent_secondary']};",
            f"@define-color accent_fg_color {c['ink']};",
            "",
            "window, dialog, .background {",
            f"    background-color: {c['canvas']};",
            f"    color: {c['ink']};",
            f"    font-family: \"{t['ui_font']}\", \"{t['ui_fallback']}\", sans-serif;",
            "}",
            "",
            ".view, treeview.view, list, iconview, textview text {",
            f"    background-color: {c['surface']};",
            f"    color: {c['ink']};",
            "}",
            "",
            ".sidebar, placessidebar {",
            f"    background-color: {c['surface_alt']};",
            f"    color: {c['ink']};",
            f"    border-right: 2px solid {c['ink']};",
            "}",
            "",
            "headerbar, .titlebar {",
            f"    background-color: {c['accent_secondary']};",
            f"    color: {c['ink']};",
            f"    border-bottom: 2px solid {c['ink']};",
            "    box-shadow: none;",
            "}",
            "",
            "button {",
            f"    background-color: {c['surface']};",
            f"    color: {c['ink']};",
            f"    border: 2px solid {c['ink']};",
            f"    border-radius: {r_w}px;",
            f"    box-shadow: 2px 2px 0 {c['ink']};",
            "}",
            "",
            "button:hover {",
            f"    background-color: {c['surface_hover']};",
            "}",
            "",
            "button:active, button:checked {",
            f"    background-color: {c['accent_secondary']};",
            "    box-shadow: none;",
            "}",
            "",
            "entry, searchentry {",
            f"    background-color: {c['surface']};",
            f"    color: {c['ink']};",
            f"    border: 2px solid {c['ink']};",
            f"    border-radius: {r_w}px;",
            "}",
            "",
            "entry:focus, searchentry:focus {",
            f"    border: 2px solid {c['ink']};",
            f"    outline: 2px solid {c['accent_primary']};",
            "    outline-offset: -4px;",
            "}",
            "",
            "row:selected, treeview.view:selected {",
            f"    background-color: {c['accent_selection_soft']};",
            f"    color: {c['ink']};",
            "}",
            "",
            "modelbutton:hover, menuitem:hover {",
            f"    background-color: {c['surface_hover']};",
            f"    color: {c['ink']};",
            "}",
            "",
            "popover, menu, .menu {",
            f"    background-color: {c['surface']};",
            f"    color: {c['ink']};",
            f"    border: 2px solid {c['ink']};",
            f"    border-radius: {r_p}px;",
            f"    box-shadow: 4px 4px 0 {c['ink']};",
            "}",
            "",
            "scrollbar slider {",
            f"    background-color: {c['scrollbar_idle']};",
            "    border-radius: 4px;",
            "    min-width: 7px;",
            "    min-height: 7px;",
            "}",
            "",
            "scrollbar slider:hover {",
            f"    background-color: {c['ink']};",
            "}",
            "",
        ]
    )


def build_all_colors(tokens: dict[str, Any], root: Path) -> list[Path]:
    slug = tokens["meta"]["slug"]
    scheme = tokens["meta"]["scheme_basename"]
    gtk_css = render_gtk_override_css(tokens)
    outputs: list[tuple[Path, str]] = [
        (root / "dist" / "color-schemes" / f"{scheme}.colors", render_colors_ini(tokens, include_color_effects=True)),
        (
            root / "dist" / "plasma" / "desktoptheme" / slug / "colors",
            render_colors_ini(tokens, include_color_effects=False),
        ),
        (root / "dist" / "konsole" / f"{scheme}.colorscheme", render_konsole_colorscheme(tokens)),
        (root / "extras" / "kate" / f"{slug}.theme", render_kate_theme(tokens)),
        (root / "extras" / "kitty" / f"{slug}.conf", render_kitty_conf(tokens)),
        (root / "extras" / "alacritty" / f"{slug}.toml", render_alacritty_toml(tokens)),
        (root / "extras" / "gtk" / f"{slug}-override.css", gtk_css),
        (root / "dist" / "gtk" / "gtk-3.0" / "gtk.css", gtk_css),
        (root / "dist" / "gtk" / "gtk-4.0" / "gtk.css", gtk_css),
    ]
    written: list[Path] = []
    for path, content in outputs:
        write_lf(path, content)
        written.append(path)
    return written
