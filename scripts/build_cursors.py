#!/usr/bin/env python3
from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

XCUR_MAGIC = b"Xcur"
XCUR_HEADER_SIZE = 16
XCUR_VERSION = 0x10000
XCUR_IMAGE_TYPE = 0xFFFD0002
XCUR_IMAGE_VERSION = 1


def _hex_rgba(h: str, alpha: int = 255) -> tuple[int, int, int, int]:
    s = h.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), alpha)


def _draw_cursor_bitmap(kind: str, size: int, colors: dict[str, str]) -> tuple[Image.Image, int, int]:
    s = size
    u = s / 24.0
    canvas = Image.new("RGBA", (s * 2, s * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    sc = 2.0 * u

    ink = _hex_rgba(colors["ink"])
    paper = _hex_rgba(colors["canvas"])
    yellow = _hex_rgba(colors["accent_secondary"])
    vermilion = _hex_rgba(colors["accent_brand_punch"])
    lw = max(2, round(1.5 * sc))

    def pt(x: float, y: float) -> tuple[float, float]:
        return (x * sc, y * sc)

    hx, hy = round(4 * u), round(3 * u)

    if kind in ("default", "wait_arrow"):
        hx, hy = round(4 * u), round(2 * u)
        poly = [pt(4, 2), pt(4, 19), pt(9, 14.5), pt(12.2, 21.5), pt(14.8, 20.3), pt(11.6, 13.5), pt(18, 13.5)]
        d.polygon(poly, fill=paper)
        d.line(poly + [poly[0]], fill=paper, width=lw + 2)
        d.polygon(poly, fill=ink, outline=paper)
        d.line(poly + [poly[0]], fill=paper, width=max(2, round(1.1 * sc)))
        if kind == "wait_arrow":
            cx, cy = round(17.5 * sc), round(17.5 * sc)
            r = round(4.2 * sc)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=yellow, outline=ink, width=lw)
            d.pieslice([cx - r + 2, cy - r + 2, cx + r - 2, cy + r - 2], start=0, end=120, fill=vermilion)
    elif kind == "pointer":
        hx, hy = round(9 * u), round(2 * u)
        outer = [pt(9, 2), pt(11, 2), pt(11, 9), pt(19, 9), pt(19, 17), pt(16, 21), pt(9, 21), pt(5, 14), pt(7, 12), pt(9, 14)]
        d.polygon(outer, fill=yellow, outline=ink)
        d.line(outer + [outer[0]], fill=ink, width=lw)
        d.rectangle([pt(9.3, 2.3), pt(10.7, 9.5)], fill=vermilion)
    elif kind == "text":
        hx, hy = round(12 * u), round(12 * u)
        for seg in ((8, 4, 16, 4), (8, 20, 16, 20), (12, 4, 12, 20)):
            d.line([pt(seg[0], seg[1]), pt(seg[2], seg[3])], fill=paper, width=lw * 2 + 2)
        for seg in ((8.5, 4, 15.5, 4), (8.5, 20, 15.5, 20), (12, 4, 12, 20)):
            d.line([pt(seg[0], seg[1]), pt(seg[2], seg[3])], fill=ink, width=lw)
    elif kind == "wait":
        hx, hy = round(12 * u), round(12 * u)
        c0, c1 = round(4 * sc), round(20 * sc)
        d.ellipse([c0, c0, c1, c1], fill=yellow, outline=ink, width=lw + 1)
        d.pieslice([c0 + lw, c0 + lw, c1 - lw, c1 - lw], start=-90, end=45, fill=vermilion)
        d.ellipse([round(10 * sc), round(10 * sc), round(14 * sc), round(14 * sc)], fill=ink)
    elif kind == "cross":
        hx, hy = round(12 * u), round(12 * u)
        d.line([pt(4, 12), pt(20, 12)], fill=paper, width=lw * 2 + 2)
        d.line([pt(12, 4), pt(12, 20)], fill=paper, width=lw * 2 + 2)
        d.line([pt(4.5, 12), pt(19.5, 12)], fill=ink, width=lw)
        d.line([pt(12, 4.5), pt(12, 19.5)], fill=ink, width=lw)
    elif kind == "not_allowed":
        hx, hy = round(12 * u), round(12 * u)
        c0, c1 = round(4 * sc), round(20 * sc)
        d.ellipse([c0, c0, c1, c1], fill=vermilion, outline=ink, width=lw + 1)
        d.line([pt(7.5, 7.5), pt(16.5, 16.5)], fill=paper, width=lw + 2)
    elif kind in ("move", "grab", "grabbing"):
        hx, hy = round(12 * u), round(12 * u)
        fill_c = yellow if kind == "grab" else (vermilion if kind == "grabbing" else paper)
        d.rounded_rectangle([pt(6, 7), pt(18, 19)], radius=round(3 * sc), fill=fill_c, outline=ink, width=lw + 1)
        d.line([pt(12, 4), pt(12, 20)], fill=ink, width=lw)
        d.line([pt(4, 12), pt(20, 12)], fill=ink, width=lw)
    elif kind in ("ew", "ns", "nwse", "nesw"):
        hx, hy = round(12 * u), round(12 * u)
        if kind == "ew":
            pts = (pt(3, 12), pt(21, 12))
        elif kind == "ns":
            pts = (pt(12, 3), pt(12, 21))
        elif kind == "nwse":
            pts = (pt(5, 5), pt(19, 19))
        else:
            pts = (pt(19, 5), pt(5, 19))
        d.line(list(pts), fill=paper, width=lw * 2 + 2)
        d.line(list(pts), fill=ink, width=lw + 1)
        for px, py in pts:
            r = round(2.5 * sc)
            d.ellipse([px - r, py - r, px + r, py + r], fill=yellow, outline=ink, width=max(2, lw // 2))

    final = canvas.resize((s, s), Image.Resampling.LANCZOS)
    return final, max(0, min(s - 1, hx)), max(0, min(s - 1, hy))


def _encode_xcur(frames: list[tuple[int, Image.Image, int, int]]) -> bytes:
    ntoc = len(frames)
    toc_offset = XCUR_HEADER_SIZE + ntoc * 12
    toc_entries = []
    chunks = []
    cur_pos = toc_offset
    for nominal_size, im, hx, hy in frames:
        w, h = im.size
        rgba = im.convert("RGBA").tobytes("raw", "BGRA")
        chunk_hdr = struct.pack("<IIIIIIIII", 36, XCUR_IMAGE_TYPE, nominal_size, XCUR_IMAGE_VERSION, w, h, hx, hy, 50)
        chunks.append(chunk_hdr + rgba)
        toc_entries.append(struct.pack("<III", XCUR_IMAGE_TYPE, nominal_size, cur_pos))
        cur_pos += len(chunk_hdr) + len(rgba)
    header = struct.pack("<IIII", XCUR_MAGIC[0] | (XCUR_MAGIC[1] << 8) | (XCUR_MAGIC[2] << 16) | (XCUR_MAGIC[3] << 24), XCUR_HEADER_SIZE, XCUR_VERSION, ntoc)
    return header + b"".join(toc_entries) + b"".join(chunks)


def build_all_cursors(tokens: dict[str, Any], root: Path) -> list[Path]:
    c = tokens["colors"]
    m = tokens["meta"]
    base = root / "dist" / "icons" / "slab-cursors-light"
    cdir = base / "cursors"
    cdir.mkdir(parents=True, exist_ok=True)

    index_path = base / "index.theme"
    index_path.write_text(
        "\n".join(
            [
                "[Icon Theme]",
                "Name=Slab Cursors Light",
                f"Comment=Neo-Brutalist Swiss ink cursors by {m['author_name']}",
                "Inherits=breeze_cursors",
                "",
            ]
        ),
        encoding="utf-8",
        newline="\n",
    )

    mapping = {
        "default": ["default", "left_ptr", "arrow"],
        "pointer": ["pointer", "hand", "hand1", "hand2"],
        "text": ["text", "xterm", "ibeam"],
        "wait": ["wait", "watch"],
        "wait_arrow": ["progress", "left_ptr_watch", "half-busy"],
        "not_allowed": ["not-allowed", "no-drop", "crossed_circle"],
        "cross": ["crosshair", "cross"],
        "move": ["move", "fleur", "all-scroll"],
        "grab": ["grab", "openhand"],
        "grabbing": ["grabbing", "closedhand"],
        "ew": ["ew-resize", "size_hor", "col-resize"],
        "ns": ["ns-resize", "size_ver", "row-resize"],
        "nwse": ["nwse-resize", "size_fdiag"],
        "nesw": ["nesw-resize", "size_bdiag"],
    }

    written = [index_path]
    for kind, names in mapping.items():
        frames = []
        for sz in (24, 32, 48):
            im, hx, hy = _draw_cursor_bitmap(kind, sz, c)
            frames.append((sz, im, hx, hy))
        blob = _encode_xcur(frames)
        for name in names:
            out_p = cdir / name
            out_p.write_bytes(blob)
            written.append(out_p)
    return written


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_cursors(tokens_data, root_dir)
    print(f"Built {len(out)} Slab Cursors Light files.")
