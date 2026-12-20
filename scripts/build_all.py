#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from build_aurorae import build_all_aurorae
from build_colors import build_all_colors
from build_cursors import build_all_cursors
from build_dashboard import build_all_dashboard
from build_dark import build_all_dark
from build_deck import build_all_deck
from build_extras import build_all_extras
from build_fonts import build_all_fonts
from build_icons import build_all_icons
from build_island import build_all_island
from build_krunner_pos import build_all_krunner_pos
from build_kvantum import build_all_kvantum
from build_lookandfeel import build_all_lookandfeel
from build_pager import build_all_pager
from build_plasma_style import build_all_plasma_style
from build_tabbox import build_all_tabbox
from build_wallpaper import build_all_wallpaper
from build_widgets import build_all_widgets
from build_window_gaps import build_all_window_gaps


def load_tokens() -> dict:
    return json.loads((ROOT_DIR / "design" / "tokens.json").read_text(encoding="utf-8"))


def clean_generated() -> None:
    for rel in ("dist", "extras"):
        target = ROOT_DIR / rel
        if target.exists():
            shutil.rmtree(target)


def main() -> None:
    tokens = load_tokens()
    clean_generated()

    written: list[Path] = []
    written.extend(build_all_colors(tokens, ROOT_DIR))
    written.extend(build_all_plasma_style(tokens, ROOT_DIR))
    written.extend(build_all_aurorae(tokens, ROOT_DIR))
    written.extend(build_all_wallpaper(tokens, ROOT_DIR))
    written.extend(build_all_icons(tokens, ROOT_DIR))
    written.extend(build_all_cursors(tokens, ROOT_DIR))
    written.extend(build_all_fonts(tokens, ROOT_DIR))
    written.extend(build_all_kvantum(tokens, ROOT_DIR))
    written.extend(build_all_tabbox(tokens, ROOT_DIR))
    written.extend(build_all_krunner_pos(tokens, ROOT_DIR))
    written.extend(build_all_window_gaps(tokens, ROOT_DIR))
    written.extend(build_all_island(tokens, ROOT_DIR))
    written.extend(build_all_deck(tokens, ROOT_DIR))
    written.extend(build_all_pager(tokens, ROOT_DIR))
    written.extend(build_all_dashboard(tokens, ROOT_DIR))
    written.extend(build_all_widgets(tokens, ROOT_DIR))
    written.extend(build_all_lookandfeel(tokens, ROOT_DIR))
    written.extend(build_all_extras(tokens, ROOT_DIR))
    written.extend(build_all_dark(tokens, ROOT_DIR))

    print(
        f"Slab Light + Slab Dark v{tokens['meta']['version']} built cleanly: "
        f"{len(written)} generated artifacts under dist/ and extras/."
    )


if __name__ == "__main__":
    main()
