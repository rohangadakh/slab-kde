#!/usr/bin/env python3
from __future__ import annotations

import array
import json
import math
import random
from pathlib import Path
from typing import Any

from PIL import Image, ImageMath


def _hex_rgb(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    return (float(int(h[0:2], 16)), float(int(h[2:4], 16)), float(int(h[4:6], 16)))


def _mix_rgb(a: tuple[float, float, float], b: tuple[float, float, float], t: float) -> tuple[float, float, float]:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def _render_mesh_4k(
    base_rgb: tuple[float, float, float],
    blobs: list[tuple[float, float, float, float, float, tuple[float, float, float]]],
    *,
    seed: int,
    grain_amp: float,
) -> Image.Image:
    gw, gh = 480, 270
    w, h = 3840, 2160
    r_buf = array.array("f", [0.0]) * (gw * gh)
    g_buf = array.array("f", [0.0]) * (gw * gh)
    b_buf = array.array("f", [0.0]) * (gw * gh)

    br, bg, bb = base_rgb
    idx = 0
    for py in range(gh):
        v = (py + 0.5) / gh
        for px in range(gw):
            u = (px + 0.5) / gw
            total_w = 0.0
            acc_r = 0.0
            acc_g = 0.0
            acc_b = 0.0
            for cx, cy, sx, sy, strength, (cr, cg, cb) in blobs:
                du = (u - cx) / sx
                dv = (v - cy) / sy
                w_val = strength * math.exp(-0.5 * (du * du + dv * dv))
                if w_val > 1e-4:
                    total_w += w_val
                    acc_r += cr * w_val
                    acc_g += cg * w_val
                    acc_b += cb * w_val
            if total_w > 1.0:
                inv = 1.0 / total_w
                r_buf[idx] = acc_r * inv
                g_buf[idx] = acc_g * inv
                b_buf[idx] = acc_b * inv
            else:
                rem = 1.0 - total_w
                r_buf[idx] = br * rem + acc_r
                g_buf[idx] = bg * rem + acc_g
                b_buf[idx] = bb * rem + acc_b
            idx += 1

    ch_imgs = []
    for buf in (r_buf, g_buf, b_buf):
        low = Image.frombytes("F", (gw, gh), buf.tobytes())
        ch_imgs.append(low.resize((w, h), Image.Resampling.BICUBIC))

    rng = random.Random(seed)
    tw, th = 512, 512
    n_buf = array.array("f", [0.0]) * (tw * th)
    for i in range(tw * th):
        tri = rng.random() - rng.random()
        grain = (rng.random() - rng.random()) * grain_amp
        n_buf[i] = tri + grain
    tile = Image.frombytes("F", (tw, th), n_buf.tobytes())
    noise_full = Image.new("F", (w, h))
    ty = 0
    row_idx = 0
    while ty < h:
        tx = 0
        col_idx = 0
        while tx < w:
            t_cur = tile
            if (row_idx + col_idx) % 2 == 1:
                t_cur = t_cur.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if row_idx % 2 == 1:
                t_cur = t_cur.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            noise_full.paste(t_cur, (tx, ty))
            tx += tw
            col_idx += 1
        ty += th
        row_idx += 1

    u8_channels = []
    for ch in ch_imgs:
        dithered = ImageMath.lambda_eval(
            lambda args: args["c"] + args["n"] + 0.5,
            c=ch,
            n=noise_full,
        )
        u8_channels.append(dithered.convert("L"))

    return Image.merge("RGB", tuple(u8_channels))


def build_metadata_json(tokens: dict[str, Any]) -> str:
    m = tokens["meta"]
    payload = {
        "KPackageStructure": "Plasma/Wallpaper",
        "KPlugin": {
            "Authors": [{"Email": m["author_email"], "Name": m["author_name"]}],
            "Description": "Slab Light Warm Risograph Studio zero-banding pastel mesh 4K wallpaper",
            "Id": m["scheme_basename"],
            "License": m["license_wallpaper"],
            "Name": f"{m['display_name']} Editorial",
            "Version": m["version"],
            "Website": m["repo_url"],
        },
        "X-KDE-ParentApp": "org.kde.plasmashell",
    }
    return json.dumps(payload, indent=2) + "\n"


def _render_editorial_4k(tokens: dict[str, Any]) -> Image.Image:
    c = tokens["colors"]
    base_rgb = _hex_rgb(c["canvas"])
    blobs = [
        (0.22, 0.78, 0.42, 0.38, 0.90, _hex_rgb(c["wallpaper_peach"])),
        (0.80, 0.22, 0.44, 0.38, 0.90, _hex_rgb(c["wallpaper_lavender"])),
        (0.14, 0.16, 0.36, 0.34, 0.85, _hex_rgb(c["wallpaper_sun"])),
        (0.84, 0.82, 0.40, 0.36, 0.85, _hex_rgb(c["wallpaper_teal"])),
    ]
    return _render_mesh_4k(base_rgb, blobs, seed=8301, grain_amp=3.1)


def _render_studio_4k(tokens: dict[str, Any]) -> Image.Image:
    c = tokens["colors"]
    base_rgb = _hex_rgb(c["canvas"])
    coral_peach = _mix_rgb(_hex_rgb(c["wallpaper_peach"]), _hex_rgb(c["accent_primary"]), 0.22)
    marigold_glow = _mix_rgb(_hex_rgb(c["wallpaper_sun"]), _hex_rgb(c["accent_secondary"]), 0.28)
    periwinkle_bloom = _mix_rgb(_hex_rgb(c["wallpaper_lavender"]), _hex_rgb(c["accent_periwinkle"]), 0.18)
    sage_mist = _mix_rgb(_hex_rgb(c["wallpaper_teal"]), _hex_rgb(c["accent_mint"]), 0.20)
    blobs = [
        (0.20, 0.76, 0.42, 0.38, 0.92, coral_peach),
        (0.18, 0.18, 0.38, 0.34, 0.86, marigold_glow),
        (0.80, 0.20, 0.44, 0.38, 0.92, periwinkle_bloom),
        (0.82, 0.80, 0.40, 0.36, 0.88, sage_mist),
    ]
    return _render_mesh_4k(base_rgb, blobs, seed=8302, grain_amp=3.2)


def build_all_wallpaper(tokens: dict[str, Any], root: Path) -> list[Path]:
    sname = tokens["meta"]["scheme_basename"]
    base = root / "dist" / "wallpapers" / sname
    images_dir = base / "contents" / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    meta_path = base / "metadata.json"

    slug = tokens["meta"]["slug"]
    png_editorial_4k = base / f"{slug}-editorial-4k.png"
    png_studio_4k = base / f"{slug}-studio-4k.png"
    png_3840 = images_dir / "3840x2160.png"
    png_1920 = images_dir / "1920x1080.png"

    ed_img = _render_editorial_4k(tokens)
    ed_img.save(png_editorial_4k, format="PNG", optimize=True)
    ed_img.save(png_3840, format="PNG", optimize=True)
    ed_img.resize((1920, 1080), Image.Resampling.LANCZOS).save(png_1920, format="PNG", optimize=True)

    st_img = _render_studio_4k(tokens)
    st_img.save(png_studio_4k, format="PNG", optimize=True)

    meta_path.write_text(build_metadata_json(tokens), encoding="utf-8", newline="\n")

    return [meta_path, png_editorial_4k, png_studio_4k, png_3840, png_1920]


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parent.parent
    tokens_data = json.loads((root_dir / "design" / "tokens.json").read_text(encoding="utf-8"))
    out = build_all_wallpaper(tokens_data, root_dir)
    print(f"Built {len(out)} wallpaper files.")
