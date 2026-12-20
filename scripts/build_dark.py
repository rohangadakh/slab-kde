#!/usr/bin/env python3
from __future__ import annotations

import copy
import json
import shutil
from pathlib import Path
from typing import Any

from PIL import Image

from build_aurorae import build_all_aurorae
from build_colors import _format_color_group, hex_to_rgb_triplet, render_alacritty_toml, render_gtk_override_css, render_kate_theme, render_kitty_conf, render_konsole_colorscheme
from build_extras import build_all_extras
from build_icons import build_all_icons
from build_kvantum import build_all_kvantum
from build_lookandfeel import build_all_lookandfeel
from build_plasma_style import build_all_plasma_style
from build_wallpaper import _hex_rgb, _render_mesh_4k, build_all_wallpaper, build_metadata_json as build_wallpaper_metadata

__author__ = "Rohan Gadakh"


def _write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def dark_tokens(tokens: dict[str, Any]) -> dict[str, Any]:
    dk = tokens["dark"]
    dt = copy.deepcopy(tokens)
    dt["meta"] = {**dt["meta"], "slug": "slab-dark", "scheme_basename": "SlabDark", "display_name": "Slab Dark"}
    c = dt["colors"]
    c.update(
        {
            "canvas": dk["surface_canvas"],
            "canvas_alt": dk["surface_sidebar_recessed"],
            "surface": dk["surface_card"],
            "surface_alt": dk["surface_muted"],
            "surface_inactive": dk["surface_topbar"],
            "surface_topbar": dk["surface_topbar"],
            "surface_topbar_hover": dk["hover_neutral"],
            "surface_topbar_muted": dk["surface_muted"],
            "ink": dk["ink_primary"],
            "ink_inactive": dk["ink_muted"],
            "ink_topbar_muted": dk["ink_muted"],
            "ink_disabled": dk["ink_muted"],
            "ink_deactivated": dk["ink_muted"],
            "ink_overflow": dk["ink_muted"],
            "ink_placeholder": dk["ink_muted"],
            "divider_subtle": dk["border_subtle"],
            "border_primary": dk["border_primary"],
            "breeze_symbolic_icon_ref": dk["ink_primary"],
            "accent_primary": dk["hero_yellow"],
            "accent_secondary": dk["hero_yellow"],
            "accent_tertiary_fill": dk["lilac"],
            "accent_positive": dk["mint"],
            "accent_mint": dk["mint"],
            "accent_indigo": dk["sky"],
            "accent_periwinkle": dk["sky"],
            "accent_link_text": dk["sky"],
            "accent_visited": dk["lilac"],
            "tint_yellow": "#FFF3BF",
            "tint_coral": dk["coral"],
            "tint_mint": dk["mint"],
            "tint_periwinkle": dk["sky"],
            "positive_text": dk["mint"],
            "positive_fill": dk["mint"],
            "neutral_text": dk["hero_yellow"],
            "neutral_fill": dk["hero_yellow"],
            "negative_text": dk["danger"],
            "negative_fill": dk["brand_punch"],
            "complementary_bg": dk["surface_canvas"],
            "complementary_bg_alt": dk["surface_card"],
            "complementary_fg": dk["ink_primary"],
            "complementary_fg_inactive": dk["ink_muted"],
            "complementary_link": dk["sky"],
            "complementary_visited": dk["lilac"],
            "complementary_positive": dk["mint"],
            "complementary_neutral": dk["hero_yellow"],
            "complementary_negative": dk["coral"],
            "wallpaper_grid": dk["border_subtle"],
            "wallpaper_sand": dk["surface_card"],
            "wallpaper_peach": "#4A3D18",
            "wallpaper_lavender": "#2E243B",
            "wallpaper_sun": "#36301C",
            "wallpaper_teal": "#18362C",
            "titlebar_active_bg": dk["titlebar_active_bg"],
            "titlebar_deep_gold": "#4A3D18",
            "titlebar_active_fg": dk["titlebar_active_fg"],
            "selection_bg": dk["selection_bg"],
            "selection_border": dk["selection_border"],
            "ink_on_accent": "#1C1B19",
            "hover_neutral": dk["hover_neutral"],
            "frame_subtle": dk["border_subtle"],
            "track_border": dk["border_subtle"],
            "scrollbar_idle": dk["ink_muted"],
            "scrollbar_track_thumb": dk["surface_muted"],
            "surface_hover": dk["hover_neutral"],
            "surface_canvas": dk["surface_canvas"],
            "surface_card": dk["surface_card"],
            "ink_primary": dk["ink_primary"],
            "accent_brand_punch": dk["brand_punch"],
            "pastel_mint": dk["mint"],
            "pastel_coral": dk["coral"],
            "pastel_sky": dk["sky"],
            "pastel_lilac": dk["lilac"],
            "pastel_apricot": dk["apricot"],
            "accent_selection_soft": dk["selection_bg"],
            "accent_danger": dk["danger"],
            "accent_danger_hover": dk["danger_hover"],
            "accent_danger_pressed": dk["danger_pressed"],
        }
    )
    for key in ("shadow_sm", "shadow_md", "shadow_lg", "shadow_inactive"):
        dt["geometry"][key] = {**dt["geometry"][key], "color": dk["shadow_hard"]}
    dt["icons"] = {**dt["icons"], "theme_slug": "slab-icons-dark", "theme_name": "Slab Icons Dark"}
    dt["kvantum"] = {**dt["kvantum"], "theme_name": "SlabDark"}
    dt["island"] = {
        **dt["island"],
        "bg": dk["surface_topbar"],
        "fg": dk["ink_primary"],
        "fg_muted": dk["ink_muted"],
        "subtle_border": dk["border_primary"],
        "media_base": "#1C1B19",
        "media_disc": dk["surface_muted"],
        "media_artist": dk["ink_muted"],
    }
    dt["konsole_ansi"] = {
        "color0": {"normal": "#877E72", "intense": "#A69D90", "faint": "#6B645A"},
        "color1": {"normal": "#FF8080", "intense": "#FF9E8A", "faint": "#C46A6A"},
        "color2": {"normal": "#63E6BE", "intense": "#8FF0D2", "faint": "#4FAE94"},
        "color3": {"normal": "#FFE066", "intense": "#FFEB99", "faint": "#C9AE4A"},
        "color4": {"normal": "#8DB4FF", "intense": "#B8D2FF", "faint": "#6E8CC4"},
        "color5": {"normal": "#CFA8F5", "intense": "#DFC4FA", "faint": "#9E7FBF"},
        "color6": {"normal": "#FFC078", "intense": "#FFD8AD", "faint": "#BF9260"},
        "color7": {"normal": "#B3AA9C", "intense": "#F4EFE6", "faint": "#8A8172"},
    }
    dt["kate_syntax"] = {
        "keyword": "#F4EFE6",
        "control_flow": "#FF9E8A",
        "function": "#8DB4FF",
        "variable": "#F4EFE6",
        "string": "#63E6BE",
        "number": "#CFA8F5",
        "type": "#FFC078",
        "constant": "#FFE066",
        "operator": "#CFA8F5",
        "comment": "#B3AA9C",
        "preprocessor": "#CFA8F5",
        "attribute": "#8DB4FF",
        "error": "#FF8080",
        "warning": "#FFE066",
    }
    return dt


def _group(bg: str, bg_alt: str, fg: str, fg_inactive: str, dk: dict[str, str]) -> dict[str, str]:
    return {
        "BackgroundNormal": bg,
        "BackgroundAlternate": bg_alt,
        "ForegroundNormal": fg,
        "ForegroundInactive": fg_inactive,
        "ForegroundActive": fg,
        "ForegroundLink": dk["sky"],
        "ForegroundVisited": dk["lilac"],
        "ForegroundPositive": dk["mint"],
        "ForegroundNeutral": dk["apricot"],
        "ForegroundNegative": dk["danger"],
        "DecorationFocus": dk["hero_yellow"],
        "DecorationHover": dk["border_primary"],
    }


def render_dark_colors(dt: dict[str, Any], *, include_color_effects: bool) -> str:
    dk = dt["dark"]
    canvas = dk["surface_canvas"]
    sidebar = dk["surface_sidebar_recessed"]
    card = dk["surface_card"]
    muted = dk["surface_muted"]
    topbar = dk["surface_topbar"]
    ink = dk["ink_primary"]
    ink_muted = dk["ink_muted"]
    groups = {
        "Colors:Window": _group(canvas, sidebar, ink, ink_muted, dk),
        "Colors:View": _group(canvas, card, ink, ink_muted, dk),
        "Colors:Button": _group(card, muted, ink, ink_muted, dk),
        "Colors:Header": _group(topbar, sidebar, ink, ink_muted, dk),
        "Colors:Header][Inactive": _group(sidebar, topbar, ink_muted, ink_muted, dk),
        "Colors:Tooltip": _group(topbar, muted, ink, ink_muted, dk),
        "Colors:Complementary": _group(topbar, muted, ink, ink_muted, dk),
    }
    selection = _group(dk["selection_bg"], dk["titlebar_active_bg"], ink, dk["titlebar_active_fg"], dk)
    selection["DecorationFocus"] = dk["selection_border"]
    selection["DecorationHover"] = dk["border_primary"]
    groups["Colors:Selection"] = selection
    lines: list[str] = []
    if include_color_effects:
        lines.extend(
            [
                "[ColorEffects:Disabled]",
                f"Color={hex_to_rgb_triplet(ink_muted)}",
                "ColorAmount=0.15",
                "ColorEffect=0",
                "ContrastAmount=0.55",
                "ContrastEffect=1",
                "IntensityAmount=0.1",
                "IntensityEffect=2",
                "",
                "[ColorEffects:Inactive]",
                "ChangeSelectionColor=true",
                f"Color={hex_to_rgb_triplet(sidebar)}",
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
    for name in sorted(groups.keys()):
        lines.append(_format_color_group(name, groups[name]))
        lines.append("")
    lines.extend(
        [
            "[General]",
            f"AccentColor={hex_to_rgb_triplet(dk['hero_yellow'])}",
            "ColorScheme=SlabDark",
            "Name=Slab Dark",
            "shadeSortColumn=true",
            "",
            "[WM]",
            f"activeBackground={hex_to_rgb_triplet(dk['titlebar_active_bg'])}",
            f"activeBlend={hex_to_rgb_triplet(dk['titlebar_active_bg'])}",
            f"activeForeground={hex_to_rgb_triplet(dk['titlebar_active_fg'])}",
            f"frame={hex_to_rgb_triplet(dk['border_primary'])}",
            f"inactiveBackground={hex_to_rgb_triplet(topbar)}",
            f"inactiveBlend={hex_to_rgb_triplet(topbar)}",
            f"inactiveForeground={hex_to_rgb_triplet(ink_muted)}",
            f"inactiveFrame={hex_to_rgb_triplet(dk['border_subtle'])}",
            "",
        ]
    )
    return "\n".join(lines)


def _hex_list(value: str) -> list[int]:
    raw = value.lstrip("#")
    return [int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)]


def _render_studio_dark(dt: dict[str, Any]) -> Image.Image:
    dk = dt["dark"]
    blobs = [
        (0.20, 0.76, 0.42, 0.38, 0.85, _hex_rgb("#27221C")),
        (0.18, 0.18, 0.38, 0.34, 0.80, _hex_rgb("#36301C")),
        (0.80, 0.20, 0.44, 0.38, 0.85, _hex_rgb("#1A2623")),
        (0.82, 0.80, 0.40, 0.36, 0.80, _hex_rgb("#2E243B")),
    ]
    return _render_mesh_4k(_hex_rgb(dk["wallpaper_g2"]), blobs, seed=8303, grain_amp=2.4)


def build_all_dark(tokens: dict[str, Any], root: Path) -> list[Path]:
    dt = dark_tokens(tokens)
    dk = dt["dark"]
    written: list[Path] = []
    colors_text = render_dark_colors(dt, include_color_effects=True)
    colors_plain = render_dark_colors(dt, include_color_effects=False)
    for path, content in [
        (root / "dist" / "color-schemes" / "SlabDark.colors", colors_text),
        (root / "dist" / "plasma" / "desktoptheme" / "slab-dark" / "colors", colors_plain),
        (root / "dist" / "konsole" / "SlabDark.colorscheme", render_konsole_colorscheme(dt)),
        (root / "extras" / "kate" / "slab-dark.theme", render_kate_theme(dt)),
        (root / "extras" / "kitty" / "slab-dark.conf", render_kitty_conf(dt)),
        (root / "extras" / "alacritty" / "slab-dark.toml", render_alacritty_toml(dt)),
        (root / "extras" / "gtk" / "slab-dark-override.css", render_gtk_override_css(dt)),
        (root / "dist" / "gtk" / "gtk-dark.css", render_gtk_override_css(dt)),
    ]:
        _write_lf(path, content)
        written.append(path)
    written.extend(build_all_kvantum(dt, root))
    written.extend(build_all_aurorae(dt, root))
    written.extend(build_all_plasma_style(dt, root))
    for rel in ("widgets/panel-background.svg", "solid/widgets/panel-background.svg"):
        panel_path = root / "dist" / "plasma" / "desktoptheme" / "slab-dark" / rel
        if panel_path.is_file():
            text = panel_path.read_text(encoding="utf-8")
            text = text.replace(dk["surface_card"], dk["surface_topbar"])
            panel_path.write_text(text, encoding="utf-8", newline="\n")
            written.append(panel_path)
    written.extend(build_all_icons(dt, root))
    light_icons = root / "dist" / "icons" / "slab-icons-light"
    dark_icons = root / "dist" / "icons" / "slab-icons-dark"
    for sub in ("apps", "mimetypes"):
        src = light_icons / sub
        dst = dark_icons / sub
        if src.is_dir():
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst)
            written.append(dst)
    light_places = light_icons / "places"
    if light_places.is_dir():
        for large_dir in sorted(light_places.iterdir()):
            if large_dir.is_dir() and large_dir.name not in ("16", "22", "24"):
                dst_large = dark_icons / "places" / large_dir.name
                if dst_large.exists():
                    shutil.rmtree(dst_large)
                shutil.copytree(large_dir, dst_large)
                written.append(dst_large)
    index_path = dark_icons / "index.theme"
    if index_path.is_file():
        text = index_path.read_text(encoding="utf-8")
        lines = []
        for line in text.splitlines():
            if line.startswith("Inherits="):
                lines.append("Inherits=breeze-dark,hicolor")
            else:
                lines.append(line)
        index_path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        written.append(index_path)
    style_tag = '<style id="current-color-scheme" type="text/css">.ColorScheme-Text { color:#F4EFE6; }</style>'
    for sub in ("places", "categories", "actions", "status", "devices"):
        sub_dir = dark_icons / sub
        if not sub_dir.is_dir():
            continue
        for svg_path in sub_dir.rglob("*.svg"):
            if sub == "places" and svg_path.parent.name in ("32", "48", "64", "128", "scalable"):
                continue
            text = svg_path.read_text(encoding="utf-8")
            updated = text.replace("#1C1B19", dk["ink_primary"])
            if 'id="current-color-scheme"' not in updated:
                svg_idx = updated.find("<svg")
                close_idx = updated.find(">", svg_idx) if svg_idx >= 0 else -1
                if close_idx > 0:
                    updated = updated[: close_idx + 1] + style_tag + updated[close_idx + 1 :]
            if updated != text:
                svg_path.write_text(updated, encoding="utf-8", newline="\n")
                written.append(svg_path)
    slab_dark_base = root / "dist" / "wallpapers" / "SlabDark"
    slug_base = root / "dist" / "wallpapers" / "slab-dark"
    if slug_base.exists() and slug_base.resolve() != slab_dark_base.resolve():
        shutil.rmtree(slug_base)
    written.extend(build_all_wallpaper(dt, root))
    studio = _render_studio_dark(dt)
    studio_dark_path = slab_dark_base / "slab-dark-studio-4k.png"
    studio.save(studio_dark_path, format="PNG", optimize=True)
    for stale_name in ("slab-light-editorial-4k.png", "slab-light-studio-4k.png"):
        stale_file = slab_dark_base / stale_name
        if stale_file.is_file():
            stale_file.unlink()
    written.append(studio_dark_path)
    written.extend(build_all_lookandfeel(dt, root))
    written.extend(build_all_extras(dt, root))
    manifest_path = root / "extras" / "chrome-slab-dark" / "manifest.json"
    if manifest_path.is_file():
        payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        payload["name"] = "Slab Dark — Neo-Brutalist Warm Obsidian Theme"
        payload["description"] = "Warm obsidian canvas, Hero Yellow #FFE066 active window frame, and crisp chalk contrast for Chrome and Chromium."
        theme_colors = payload.get("theme", {}).get("colors", {})
        theme_colors.update(
            {
                "frame": _hex_list(dk["titlebar_active_bg"]),
                "frame_inactive": _hex_list(dk["surface_topbar"]),
                "toolbar": _hex_list(dk["surface_canvas"]),
                "tab_text": _hex_list(dk["ink_primary"]),
                "tab_background_text": _hex_list(dk["titlebar_active_fg"]),
                "bookmark_text": _hex_list(dk["ink_primary"]),
                "omnibox_background": _hex_list(dk["surface_card"]),
                "omnibox_text": _hex_list(dk["ink_primary"]),
                "ntp_background": _hex_list(dk["surface_canvas"]),
                "ntp_text": _hex_list(dk["ink_primary"]),
                "ntp_link": _hex_list(dk["sky"]),
                "button_background": _hex_list(dk["surface_card"]),
            }
        )
        payload["theme"]["colors"] = theme_colors
        _write_lf(manifest_path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
        written.append(manifest_path)
    readme_path = root / "extras" / "chrome-slab-dark" / "README_CHROME.txt"
    if readme_path.is_file():
        text = readme_path.read_text(encoding="utf-8")
        text = text.replace("Slab Light", "Slab Dark").replace("chrome-slab-light", "chrome-slab-dark")
        _write_lf(readme_path, text)
        written.append(readme_path)
    deck_scripts = root / "dist" / "plasmoids" / "org.kde.slab.deck" / "contents" / "scripts"
    source_mode = root / "scripts" / "slab_theme_mode.py"
    if source_mode.is_file() and deck_scripts.is_dir():
        dest_mode = deck_scripts / "slab_theme_mode.py"
        shutil.copyfile(source_mode, dest_mode)
        dest_mode.chmod(0o755)
        written.append(dest_mode)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_dark(tokens_data, root_dir)
    print(f"Built {len(out)} Slab Dark artifacts.")
