from __future__ import annotations

import html
import math
import re
from pathlib import Path
from typing import Any

__author__ = "Rohan Gadakh"

FONT_STACK = (
    "'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', "
    "'Liberation Sans', sans-serif"
)
CHAR_WIDTH = 7.8
SIDE_PADDING = 12
HEIGHT = 26
FONT_SIZE = 11
TEXT_BASELINE_Y = 17


def _even_ceil(value: float) -> int:
    n = int(math.ceil(value))
    return n if n % 2 == 0 else n + 1


def _segment_width(label: str) -> int:
    return _even_ceil(len(label) * CHAR_WIDTH + SIDE_PADDING * 2)


def _validate_svg(filename: str, svg: str, ver: str) -> None:
    lower = svg.lower()
    for forbidden in ("<lineargradient", "<radialgradient", "<filter", "<fegaussianblur"):
        if forbidden in lower:
            raise ValueError(f"{filename} contains forbidden SVG tag: {forbidden}")
    vb_match = re.search(r'viewBox="([^"]+)"', svg)
    if not vb_match:
        raise ValueError(f"{filename} missing viewBox")
    parts = vb_match.group(1).split()
    if len(parts) != 4 or not all(re.fullmatch(r"\d+", p) for p in parts):
        raise ValueError(f"{filename} has non-integer viewBox: {vb_match.group(1)!r}")
    for attr in ("width", "height"):
        m = re.search(rf'\b{attr}="([^"]+)"', svg)
        if not m or not re.fullmatch(r"\d+", m.group(1)):
            raise ValueError(f"{filename} has non-integer {attr}")
    for match in re.finditer(r"(?<![\d.])v?(\d+\.\d+\.\d+)(?![\d])", svg):
        found_ver = match.group(1)
        if found_ver != ver and not found_ver.startswith("0."):
            raise ValueError(f"{filename} contains unexpected version {found_ver}")
    if "\r\n" in svg:
        raise ValueError(f"{filename} contains CRLF line endings")
    if "\u2014" in svg:
        raise ValueError(f"{filename} contains forbidden em dash")


def _render_badge(
    title: str,
    left_text: str,
    right_text: str,
    chip_color: str,
    tokens: dict[str, Any],
) -> str:
    colors = tokens["colors"]
    dark = tokens["dark"]
    geom = tokens["geometry"]

    ink = colors["ink"]
    light_bg = colors["canvas"]
    dark_bg = dark["surface_card"]
    dark_fg = dark["ink_primary"]
    dark_border = dark["border_primary"]
    dark_shadow = dark["shadow_hard"]

    border = int(geom["border_sm"])
    shadow_dx = int(geom["shadow_sm"]["dx"])
    shadow_dy = int(geom["shadow_sm"]["dy"])
    rx = int(geom["radius"])
    inner_rx = max(0, rx - border)
    inner_h = HEIGHT - 2 * border

    left_w = _segment_width(left_text)
    right_w = _segment_width(right_text)
    pill_w = 3 * border + left_w + right_w
    svg_w = pill_w + shadow_dx
    svg_h = HEIGHT + shadow_dy

    divider_x = border + left_w
    right_x = divider_x + border
    left_cx = border + left_w // 2
    right_cx = right_x + right_w // 2

    safe_title = html.escape(title)
    safe_left = html.escape(left_text)
    safe_right = html.escape(right_text)

    style = (
        f".shadow{{fill:{ink}}}"
        f".frame{{fill:{ink}}}"
        f".label-bg{{fill:{light_bg}}}"
        f".label-fg{{fill:{ink}}}"
        f".chip-bg{{fill:{chip_color}}}"
        f".chip-fg{{fill:{ink}}}"
        f"text{{font-family:{FONT_STACK};font-size:{FONT_SIZE}px;font-weight:700;"
        f"text-anchor:middle}}"
        f"@media (prefers-color-scheme: dark){{"
        f".shadow{{fill:{dark_shadow}}}"
        f".frame{{fill:{dark_border}}}"
        f".label-bg{{fill:{dark_bg}}}"
        f".label-fg{{fill:{dark_fg}}}"
        f"}}"
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
        f'viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="{safe_title}">',
        f"<title>{safe_title}</title>",
        f"<style>{style}</style>",
        f'<rect class="shadow" x="{shadow_dx}" y="{shadow_dy}" width="{pill_w}" '
        f'height="{HEIGHT}" rx="{rx}" ry="{rx}"/>',
        f'<rect class="frame" x="0" y="0" width="{pill_w}" height="{HEIGHT}" '
        f'rx="{rx}" ry="{rx}"/>',
        f'<rect class="label-bg" x="{border}" y="{border}" width="{left_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<rect class="label-bg" x="{border + left_w - inner_rx}" y="{border}" '
        f'width="{inner_rx}" height="{inner_h}"/>',
        f'<rect class="chip-bg" x="{right_x}" y="{border}" width="{right_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<rect class="chip-bg" x="{right_x}" y="{border}" width="{inner_rx}" '
        f'height="{inner_h}"/>',
        f'<rect class="frame" x="{divider_x}" y="{border}" width="{border}" '
        f'height="{inner_h}"/>',
        f'<text class="label-fg" x="{left_cx}" y="{TEXT_BASELINE_Y}">{safe_left}</text>',
        f'<text class="chip-fg" x="{right_cx}" y="{TEXT_BASELINE_Y}">{safe_right}</text>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


SECTION_HEIGHT = 32
SECTION_FONT_SIZE = 12
SECTION_BASELINE_Y = 20
SECTION_CHAR_WIDTH = 8.8
SECTION_SIDE_PADDING = 16


def _render_section_pill(
    title: str,
    text: str,
    chip_color: str,
    tokens: dict[str, Any],
) -> str:
    colors = tokens["colors"]
    dark = tokens["dark"]
    geom = tokens["geometry"]

    ink = colors["ink"]
    dark_border = dark["border_primary"]
    dark_shadow = dark["shadow_hard"]

    border = int(geom["border_sm"])
    shadow_dx = int(geom["shadow_sm"]["dx"])
    shadow_dy = int(geom["shadow_sm"]["dy"])
    rx = int(geom["radius"])
    inner_rx = max(0, rx - border)
    inner_h = SECTION_HEIGHT - 2 * border

    chip_w = _even_ceil(len(text) * SECTION_CHAR_WIDTH + SECTION_SIDE_PADDING * 2)
    pill_w = 2 * border + chip_w
    svg_w = pill_w + shadow_dx
    svg_h = SECTION_HEIGHT + shadow_dy
    cx = border + chip_w // 2

    safe_title = html.escape(title)
    safe_text = html.escape(text)

    style = (
        f".shadow{{fill:{ink}}}"
        f".frame{{fill:{ink}}}"
        f".chip-bg{{fill:{chip_color}}}"
        f".chip-fg{{fill:{ink}}}"
        f"text{{font-family:{FONT_STACK};font-size:{SECTION_FONT_SIZE}px;font-weight:700;"
        f"text-anchor:middle}}"
        f"@media (prefers-color-scheme: dark){{"
        f".shadow{{fill:{dark_shadow}}}"
        f".frame{{fill:{dark_border}}}"
        f"}}"
    )

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_w}" height="{svg_h}" '
        f'viewBox="0 0 {svg_w} {svg_h}" role="img" aria-label="{safe_title}">',
        f"<title>{safe_title}</title>",
        f"<style>{style}</style>",
        f'<rect class="shadow" x="{shadow_dx}" y="{shadow_dy}" width="{pill_w}" '
        f'height="{SECTION_HEIGHT}" rx="{rx}" ry="{rx}"/>',
        f'<rect class="frame" x="0" y="0" width="{pill_w}" height="{SECTION_HEIGHT}" '
        f'rx="{rx}" ry="{rx}"/>',
        f'<rect class="chip-bg" x="{border}" y="{border}" width="{chip_w}" '
        f'height="{inner_h}" rx="{inner_rx}" ry="{inner_rx}"/>',
        f'<text class="chip-fg" x="{cx}" y="{SECTION_BASELINE_Y}">{safe_text}</text>',
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def build_all_badges(tokens: dict[str, Any], root_dir: Path) -> list[Path]:
    ver = str(tokens["meta"]["version"])
    colors = tokens["colors"]

    specs = (
        ("verify.svg", "Verify: 1005 checks", "VERIFY", "1005 CHECKS", colors["pastel_mint"]),
        ("release.svg", f"Release: v{ver}", "RELEASE", f"v{ver}", colors["accent_primary"]),
        ("plasma.svg", "Plasma: 6.2+ Wayland", "PLASMA", "6.2+ WAYLAND", colors["accent_periwinkle"]),
        ("themes.svg", "Themes: Light + Dark", "THEMES", "LIGHT + DARK", colors["accent_primary"]),
        ("kde-store.svg", "KDE Store: Global Theme", "KDE STORE", "GLOBAL THEME", colors["pastel_mint"]),
        ("license.svg", "License: GPL-3.0 / CC-BY-SA", "LICENSE", "GPL-3.0 / CC-BY-SA", colors["pastel_coral"]),
        ("footer-code.svg", "Code: GPL-3.0-or-later", "CODE", "GPL-3.0-OR-LATER", colors["pastel_coral"]),
        ("footer-wallpapers.svg", "Wallpapers: CC-BY-SA-4.0", "WALLPAPERS", "CC-BY-SA-4.0", colors["pastel_mint"]),
        ("footer-assets.svg", "Icons & Fonts: MIT / OFL-1.1", "ICONS & FONTS", "MIT / OFL-1.1", colors["accent_periwinkle"]),
    )

    section_specs = (
        ("section-quick-start.svg", "Quick Start", "QUICK START", colors["accent_primary"]),
    )

    out_dir = root_dir / "docs" / "badges"
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []

    for filename, title, left_text, right_text, chip_color in specs:
        svg = _render_badge(title, left_text, right_text, chip_color, tokens)
        _validate_svg(filename, svg, ver)
        target = out_dir / filename
        target.write_bytes(svg.encode("utf-8"))
        written.append(target)

    for filename, title, text, chip_color in section_specs:
        svg = _render_section_pill(title, text, chip_color, tokens)
        _validate_svg(filename, svg, ver)
        target = out_dir / filename
        target.write_bytes(svg.encode("utf-8"))
        written.append(target)

    return written
