#!/usr/bin/env python3
from __future__ import annotations

import argparse
import configparser
import hashlib
import os
import re
import stat
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import unquote

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


def _pil_modules():
    from PIL import Image, ImageDraw, ImageOps

    return Image, ImageDraw, ImageOps


def _image_area(cand: Path) -> int:
    try:
        Image, _, _ = _pil_modules()
    except ImportError:
        return 0
    try:
        with Image.open(cand) as im:
            return im.width * im.height
    except Exception:
        return 0


def _safe_subdir(base: Path, parts: tuple[str, ...], mode: int = 0o700) -> Path | None:
    try:
        st = os.lstat(base)
    except OSError:
        return None
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
        return None
    cur = base
    for name in parts:
        cur = cur / name
        try:
            st = os.lstat(cur)
        except FileNotFoundError:
            try:
                cur.mkdir(mode=mode)
            except OSError:
                return None
            try:
                st = os.lstat(cur)
            except OSError:
                return None
        except OSError:
            return None
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
            return None
        try:
            os.chmod(cur, mode)
        except OSError:
            pass
    return cur


def _cache_dir() -> Path | None:
    runtime = os.environ.get("XDG_RUNTIME_DIR", "").strip()
    if runtime:
        found = _safe_subdir(Path(runtime), ("slab-light", "pager"))
        if found is not None:
            return found
    cache_home = _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache")
    return _safe_subdir(cache_home, ("slab-light", "pager"))


def _clean_path(raw: str) -> Path | None:
    s = raw.strip().strip('"').strip("'")
    if not s:
        return None
    if s.startswith("file://"):
        s = unquote(s[7:])
    return Path(s).expanduser()


def _resolve_package_or_file(p: Path) -> Path | None:
    if p.is_file() and p.suffix.lower() in IMAGE_EXTS:
        return p
    if p.is_dir():
        imgs_dir = p / "contents" / "images"
        search_root = imgs_dir if imgs_dir.is_dir() else p
        best: tuple[int, int, Path] | None = None
        for cand in search_root.iterdir():
            if cand.is_file() and cand.suffix.lower() in IMAGE_EXTS:
                area = _image_area(cand)
                try:
                    size = cand.stat().st_size
                except OSError:
                    size = 0
                score = (area, size, cand)
                if best is None or score[:2] > best[:2]:
                    best = score
        if best is not None:
            return best[2]
    return None


def _query_plasmashell_wallpaper() -> str | None:
    for qbin in ("qdbus6", "qdbus-qt6", "qdbus"):
        try:
            out = subprocess.check_output(
                [qbin, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.wallpaper", "0"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=2.0,
            )
            for line in out.splitlines():
                m = re.match(r"^\s*(?:Image|Slide)\s*[:=]\s*(.+)$", line)
                if m:
                    val = m.group(1).strip()
                    if val:
                        return val
        except Exception:
            continue
    return None


def _query_appletsrc_wallpaper() -> str | None:
    cfg_path = _xdg_dir("XDG_CONFIG_HOME", Path.home() / ".config") / "plasma-org.kde.plasma.desktop-appletsrc"
    if not cfg_path.is_file():
        return None
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(cfg_path, encoding="utf-8")
    except Exception:
        return None
    for sec in cp.sections():
        normalized = sec if sec.startswith("[") else "[" + sec + "]"
        if not normalized.endswith("]"):
            normalized += "]"
        if normalized.endswith("[Wallpaper][org.kde.image][General]") and cp.has_option(sec, "Image"):
            val = cp.get(sec, "Image").strip()
            if val:
                return val
        if normalized.endswith("[Wallpaper][org.kde.slideshow][General]"):
            for key in ("Image", "SlidePaths"):
                if cp.has_option(sec, key):
                    val = cp.get(sec, key).split(",")[0].strip()
                    if val:
                        return val
    return None


def resolve_live_wallpaper_path() -> Path | None:
    candidates: list[str] = []
    live_q = _query_plasmashell_wallpaper()
    if live_q:
        candidates.append(live_q)
    cfg_q = _query_appletsrc_wallpaper()
    if cfg_q:
        candidates.append(cfg_q)

    data_home = _xdg_dir("XDG_DATA_HOME", Path.home() / ".local" / "share")
    fallback = data_home / "wallpapers" / "SlabLight" / "slab-light-editorial-4k.png"
    for raw in candidates:
        p = _clean_path(raw)
        if p is None:
            continue
        resolved = _resolve_package_or_file(p)
        if resolved is not None and resolved.is_file():
            return resolved.resolve()
    if fallback.is_file():
        return fallback.resolve()
    return None


def render_rounded_thumb(src: Path, width: int, height: int, radius: int) -> Path:
    try:
        Image, ImageDraw, ImageOps = _pil_modules()
    except ImportError:
        return src
    width = max(1, int(width))
    height = max(1, int(height))
    radius = max(0, int(radius))
    try:
        st = src.stat()
    except OSError:
        return src
    key = hashlib.md5(f"{src}:{st.st_mtime_ns}:{width}x{height}:{radius}".encode("utf-8")).hexdigest()[:12]
    cache = _cache_dir()
    if cache is None:
        return src
    out_path = cache / f"thumb_{key}.png"
    try:
        ost = os.lstat(out_path)
        if stat.S_ISREG(ost.st_mode) and not stat.S_ISLNK(ost.st_mode) and ost.st_uid == os.getuid() and ost.st_size > 0:
            return out_path
        if stat.S_ISLNK(ost.st_mode) or not stat.S_ISREG(ost.st_mode) or ost.st_uid != os.getuid():
            out_path.unlink()
    except FileNotFoundError:
        pass
    except OSError:
        return src
    try:
        with Image.open(src) as im:
            fitted = ImageOps.fit(im.convert("RGBA"), (width, height), method=Image.Resampling.LANCZOS)
        mask = Image.new("L", (width, height), 0)
        mdraw = ImageDraw.Draw(mask)
        mdraw.rounded_rectangle([0, 0, width - 1, height - 1], radius=radius, fill=255)
        fitted.putalpha(mask)
        fd, tmp_name = tempfile.mkstemp(dir=str(cache), prefix="thumb_", suffix=".tmp.png")
        os.close(fd)
        tmp_path = Path(tmp_name)
        try:
            fitted.save(tmp_path, "PNG")
            os.replace(tmp_path, out_path)
        except BaseException:
            try:
                tmp_path.unlink()
            except OSError:
                pass
            raise
    except Exception:
        return src
    return out_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--thumb", nargs=3, type=int, metavar=("W", "H", "R"))
    args = parser.parse_args()
    src_path = resolve_live_wallpaper_path()
    if src_path is None:
        print("")
    elif args.thumb:
        tw, th, tr = args.thumb
        print(render_rounded_thumb(src_path, tw, th, tr).as_uri())
    else:
        print(src_path.as_uri())
