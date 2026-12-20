#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
from typing import Any

__author__ = "Rohan Gadakh"

VIEW = 64
SHADOW = (5, 5, 56, 56, 14)
BADGE = (2, 2, 56, 56, 14)
FACE = (5, 5, 50, 50, 11)

TILES_BENTO_ASYMMETRIC = (
    (10, 10, 30, 40, 8, "ink"),
    (44, 10, 16, 18, 6, "accent_primary"),
    (44, 32, 16, 18, 6, "ink"),
)

TILES_BENTO_ASYMMETRIC_MONO = (
    (10, 10, 30, 40, 8, "ink"),
    (44, 10, 16, 18, 6, "ink"),
    (44, 32, 16, 18, 6, "ink"),
)

ICON_NAMES = ("slab-bento", "hub-grid")
APP_SIZES = (
    ("16", 16),
    ("22", 22),
    ("24", 24),
    ("32", 32),
    ("48", 48),
    ("64", 64),
    ("128", 128),
    ("scalable", 64),
)


def _rect(x: int, y: int, w: int, h: int, rx: int, fill: str) -> str:
    return f'<rect x="{int(x)}" y="{int(y)}" width="{int(w)}" height="{int(h)}" rx="{int(rx)}" ry="{int(rx)}" fill="{fill}"/>'

def bento_markup(tokens: dict[str, Any], width: int = 64, height: int = 64) -> str:
    c = tokens["colors"]
    ink = c["ink"]
    paper = c["canvas"]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(width)}" height="{int(height)}" viewBox="0 0 {VIEW} {VIEW}">',
        _rect(*SHADOW, ink),
        _rect(*BADGE, ink),
        _rect(*FACE, paper),
    ]
    for x, y, w, h, rx, key in TILES_BENTO_ASYMMETRIC:
        parts.append(_rect(x, y, w, h, rx, c[key]))
    parts.append("</svg>\n")
    return "".join(parts)


def bento_bytes(tokens: dict[str, Any], width: int = 64, height: int = 64) -> bytes:
    return bento_markup(tokens, width, height).encode("utf-8")


def hub_grid_markup(tokens: dict[str, Any], width: int = 18, height: int = 18) -> str:
    c = tokens["colors"]
    ink = c["ink"]
    view = 24
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(width)}" height="{int(height)}" viewBox="0 0 {view} {view}" shape-rendering="geometricPrecision">',
    ]
    primitives = [
        ('path', 'M3 6.5C3 5.56936 3 5.10404 3.12236 4.72746C3.36965 3.96636 3.96636 3.36965 4.72746 3.12236C5.10404 3 5.56936 3 6.5 3C7.43064 3 7.89596 3 8.27254 3.12236C9.03364 3.36965 9.63035 3.96636 9.87764 4.72746C10 5.10404 10 5.56936 10 6.5C10 7.43064 10 7.89596 9.87764 8.27254C9.63035 9.03364 9.03364 9.63035 8.27254 9.87764C7.89596 10 7.43064 10 6.5 10C5.56936 10 5.10404 10 4.72746 9.87764C3.96636 9.63035 3.36965 9.03364 3.12236 8.27254C3 7.89596 3 7.43064 3 6.5Z'),
        ('path', 'M14 6.5C14 5.56936 14 5.10404 14.1224 4.72746C14.3697 3.96636 14.9664 3.36965 15.7275 3.12236C16.104 3 16.5694 3 17.5 3C18.4306 3 18.896 3 19.2725 3.12236C20.0336 3.36965 20.6303 3.96636 20.8776 4.72746C21 5.10404 21 5.56936 21 6.5C21 7.43064 21 7.89596 20.8776 8.27254C20.6303 9.03364 20.0336 9.63035 19.2725 9.87764C18.896 10 18.4306 10 17.5 10C16.5694 10 16.104 10 15.7275 9.87764C14.9664 9.63035 14.3697 9.03364 14.1224 8.27254C14 7.89596 14 7.43064 14 6.5Z'),
        ('path', 'M3 17.5C3 16.5694 3 16.104 3.12236 15.7275C3.36965 14.9664 3.96636 14.3697 4.72746 14.1224C5.10404 14 5.56936 14 6.5 14C7.43064 14 7.89596 14 8.27254 14.1224C9.03364 14.3697 9.63035 14.9664 9.87764 15.7275C10 16.104 10 16.5694 10 17.5C10 18.4306 10 18.896 9.87764 19.2725C9.63035 20.0336 9.03364 20.6303 8.27254 20.8776C7.89596 21 7.43064 21 6.5 21C5.56936 21 5.10404 21 4.72746 20.8776C3.96636 20.6303 3.36965 20.0336 3.12236 19.2725C3 18.896 3 18.4306 3 17.5Z'),
        ('path', 'M14 17.5C14 16.5694 14 16.104 14.1224 15.7275C14.3697 14.9664 14.9664 14.3697 15.7275 14.1224C16.104 14 16.5694 14 17.5 14C18.4306 14 18.896 14 19.2725 14.1224C20.0336 14.3697 20.6303 14.9664 20.8776 15.7275C21 16.104 21 16.5694 21 17.5C21 18.4306 21 18.896 20.8776 19.2725C20.6303 20.0336 20.0336 20.6303 19.2725 20.8776C18.896 21 18.4306 21 17.5 21C16.5694 21 16.104 21 15.7275 20.8776C14.9664 20.6303 14.3697 20.0336 14.1224 19.2725C14 18.896 14 18.4306 14 17.5Z'),
    ]
    stroke_width = "1.6"
    for tag, d in primitives:
        parts.append(f'<{tag} d="{d}" stroke="{ink}" stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round" fill="none" shape-rendering="geometricPrecision"/>')
    parts.append("</svg>\n")
    return "".join(parts)


def hub_grid_bytes(tokens: dict[str, Any], width: int = 18, height: int = 18) -> bytes:
    return hub_grid_markup(tokens, width, height).encode("utf-8")


LOGO_GLYPH_POSITIONS = ((3, 3), (13.5, 3), (3, 13.5), (13.5, 13.5))
LOGO_EMBLEM_POSITIONS = ((18, 18), (34, 18), (18, 34), (34, 34))


def logo_glyph_markup(dark: bool = False) -> str:
    outline = "#F4EFE6" if dark else "#1C1B19"
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">']
    for idx, (x, y) in enumerate(LOGO_GLYPH_POSITIONS):
        fill = "#FFE066" if idx == 0 else "none"
        stroke = "#1C1B19" if idx == 0 else outline
        parts.append(f'  <rect x="{x:g}" y="{y:g}" width="7.5" height="7.5" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="2" />')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def logo_glyph_bytes(dark: bool = False) -> bytes:
    return logo_glyph_markup(dark).encode("utf-8")


def logo_emblem_markup(tokens: dict[str, Any], dark: bool = False, width: int = 64, height: int = 64) -> str:
    if dark:
        dk = tokens.get("dark", {})
        border = dk.get("border_primary", "#6E675C")
        shadow = dk.get("shadow_hard", "#090908")
        card = dk.get("surface_card", "#24221F")
        outline = dk.get("ink_primary", "#F4EFE6")
        accent = dk.get("hero_yellow", "#FFE066")
    else:
        c = tokens["colors"]
        border = "#1C1B19"
        shadow = "#1C1B19"
        card = "#FFFFFF"
        outline = "#1C1B19"
        accent = c.get("accent_primary", "#FFE066")
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(width)}" height="{int(height)}" viewBox="0 0 64 64">',
        f'  <rect x="5" y="5" width="56" height="56" rx="16" fill="{shadow}"/>',
        f'  <rect x="2" y="2" width="56" height="56" rx="16" fill="{card}" stroke="{border}" stroke-width="2"/>',
    ]
    for idx, (x, y) in enumerate(LOGO_EMBLEM_POSITIONS):
        fill = accent if idx == 0 else "none"
        stroke = "#1C1B19" if idx == 0 else outline
        parts.append(f'  <rect x="{x:g}" y="{y:g}" width="11.5" height="11.5" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="2.4"/>')
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def logo_emblem_bytes(tokens: dict[str, Any], dark: bool = False, width: int = 64, height: int = 64) -> bytes:
    return logo_emblem_markup(tokens, dark, width, height).encode("utf-8")


def _write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def write_copy(tokens: dict[str, Any], path: Path, width: int = 64, height: int = 64) -> Path:
    _write(path, bento_bytes(tokens, width, height))
    return path


def write_hub_grid(tokens: dict[str, Any], path: Path, width: int = 18, height: int = 18) -> Path:
    _write(path, hub_grid_bytes(tokens, width, height))
    return path


def write_logo_emblem(tokens: dict[str, Any], path: Path, dark: bool = False, width: int = 64, height: int = 64) -> Path:
    _write(path, logo_emblem_bytes(tokens, dark, width, height))
    return path


def emit_icon_theme(tokens: dict[str, Any], theme_dir: Path) -> list[Path]:
    written: list[Path] = []
    for name in ICON_NAMES:
        for size_dir, px in APP_SIZES:
            written.append(write_copy(tokens, theme_dir / "apps" / size_dir / f"{name}.svg", px, px))
        written.append(write_copy(tokens, theme_dir / "places" / "48" / f"{name}.svg", 48, 48))
    hub_sizes = (16, 18, 22, 24, 32, 48)
    for px in hub_sizes:
        written.append(write_hub_grid(tokens, theme_dir / "apps" / str(px) / "hub-grid.svg", px, px))
    written.append(write_hub_grid(tokens, theme_dir / "apps" / "scalable" / "hub-grid.svg", 48, 48))
    written.append(write_hub_grid(tokens, theme_dir / "places" / "48" / "hub-grid.svg", 48, 48))
    return written
