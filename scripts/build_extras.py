#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _write_lf(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def _hex_to_rgb_list(hex_color: str) -> list[int]:
    h = hex_color.lstrip("#")
    return [int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)]


def render_fastfetch_jsonc(tokens: dict[str, Any]) -> str:
    ver = tokens["meta"]["version"]
    logo_art = "\n".join(
        [
            "╭────────────╮",
            "│ ████  SLAB │",
            f"│ ░░░░ v{ver}│",
            "├────────────┤",
            "│ ██  ██  ██ │",
            "│ ▓▓  ▓▓  ▓▓ │",
            "╰────────────╯",
        ]
    )
    payload = {
        "$schema": "https://github.com/fastfetch-cli/fastfetch/raw/dev/doc/json_schema.json",
        "logo": {
            "type": "data",
            "source": logo_art,
            "padding": {
                "top": 1,
                "left": 1,
                "right": 2,
            },
            "color": {
                "1": "red",
                "2": "blue",
            },
        },
        "display": {
            "separator": " │ ",
            "color": {
                "keys": "red",
                "title": "blue",
                "output": "bright_white" if "dark" in str(tokens["meta"].get("slug", "")) else "black",
                "separator": "white" if "dark" in str(tokens["meta"].get("slug", "")) else "black",
            },
        },
        "modules": [
            {"type": "title", "format": "╭─ {user-name}@{host-name}"},
            {"type": "os", "key": "│ OS      "},
            {"type": "kernel", "key": "│ Kernel  "},
            {"type": "de", "key": "│ DE      "},
            {"type": "wm", "key": "│ WM      "},
            {"type": "theme", "key": "│ Theme   "},
            {"type": "icons", "key": "│ Icons   "},
            {"type": "shell", "key": "│ Shell   "},
            {"type": "terminal", "key": "│ Terminal"},
            {"type": "cpu", "key": "│ CPU     "},
            {"type": "memory", "key": "│ Memory  "},
            {"type": "uptime", "key": "│ Uptime  "},
            {"type": "packages", "key": "│ Packages"},
            {"type": "custom", "format": "╰────────────────────────────────────────"},
            {"type": "colors", "symbol": "square"},
        ],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def render_konsole_profile(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    mono_font = tokens["typography"]["mono_font"]
    return "\n".join(
        [
            "[Appearance]",
            f"ColorScheme={m['scheme_basename']}",
            f"Font={mono_font},11,-1,5,400,0,0,0,0,0",
            "AntiAliasFonts=true",
            "",
            "[General]",
            f"Name={m['display_name']}",
            "Parent=FALLBACK/",
            "TerminalMargin=16",
            "StartInCurrentSessionDir=true",
            "",
            "[Scrolling]",
            "ScrollBarPosition=2",
            "",
            "[Cursor Options]",
            "CursorShape=0",
            "",
        ]
    )


def render_chrome_manifest(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    c = tokens["colors"]
    payload = {
        "manifest_version": 3,
        "name": "Slab Light — Neo-Brutalist Paper Theme",
        "version": m["version"],
        "description": "Warm paper canvas, hero yellow titlebar, and crisp ink contrast for Chrome & Chromium.",
        "theme": {
            "colors": {
                "frame": _hex_to_rgb_list(c["accent_secondary"]),
                "frame_inactive": _hex_to_rgb_list(c["surface_inactive"]),
                "toolbar": _hex_to_rgb_list(c["canvas"]),
                "tab_text": _hex_to_rgb_list(c["ink"]),
                "tab_background_text": _hex_to_rgb_list(c["ink_inactive"]),
                "bookmark_text": _hex_to_rgb_list(c["ink"]),
                "omnibox_background": _hex_to_rgb_list(c["surface"]),
                "omnibox_text": _hex_to_rgb_list(c["ink"]),
                "ntp_background": _hex_to_rgb_list(c["canvas"]),
                "ntp_text": _hex_to_rgb_list(c["ink"]),
                "ntp_link": [0, 95, 115],
                "button_background": _hex_to_rgb_list(c["canvas_alt"]),
            }
        },
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def render_chrome_readme(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    return "\n".join(
        [
            f"Slab Light v{m['version']} — Google Chrome / Chromium Theme",
            f"Author: {m['author_name']} <{m['author_email']}>",
            "",
            "Install locally in Chrome / Chromium:",
            "1. Open chrome://extensions in a new tab.",
            "2. Enable Developer mode (top-right toggle).",
            "3. Click 'Load unpacked' and select this extras/chrome-slab-light folder.",
            "4. Optional: Right-click the tab strip and enable 'Use system title bar and borders'",
            "   to frame the browser window with the Slab Light Aurorae v2 border.",
            "",
        ]
    )


def build_all_extras(tokens: dict[str, Any], root: Path) -> list[Path]:
    slug = tokens["meta"]["slug"]
    scheme = tokens["meta"]["scheme_basename"]
    profile_name = f"{tokens['meta']['display_name']}.profile"
    outputs: list[tuple[Path, str]] = [
        (root / "extras" / "fastfetch" / f"{slug}.jsonc", render_fastfetch_jsonc(tokens)),
        (root / "extras" / "konsole" / profile_name, render_konsole_profile(tokens)),
        (root / "extras" / f"chrome-{slug}" / "manifest.json", render_chrome_manifest(tokens)),
        (root / "extras" / f"chrome-{slug}" / "README_CHROME.txt", render_chrome_readme(tokens)),
    ]
    written: list[Path] = []
    for path, content in outputs:
        _write_lf(path, content)
        written.append(path)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_extras(tokens_data, root_dir)
    print(f"Built {len(out)} extra files.")
