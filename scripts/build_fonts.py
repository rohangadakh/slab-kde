#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any


def build_all_fonts(tokens: dict[str, Any], root: Path) -> list[Path]:
    src_dir = root / "assets" / "fonts"
    dst_dir = root / "dist" / "fonts"
    dst_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    if src_dir.is_dir():
        for ttf in sorted(src_dir.glob("*.ttf")):
            out = dst_dir / ttf.name
            shutil.copyfile(ttf, out)
            written.append(out)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_fonts(tokens_data, root_dir)
    print(f"Built {len(out)} font files.")
