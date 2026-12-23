#!/usr/bin/env python3
from __future__ import annotations

import configparser
import hashlib
import json
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import unquote

__author__ = "Rohan Gadakh"

IMG_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
CURATED_SYSTEM = [
    ("Altai", "Altai"),
    ("Autumn", "Autumn"),
    ("Mountain", "Mountain"),
    ("SafeLanding", "Safe Landing"),
    ("ScarletTree", "Scarlet Tree"),
]
SLAB_NAMES = ("slab-light-studio-4k.png", "slab-light-editorial-4k.png")
SLAB_DARK_NAMES = ("slab-dark-studio-4k.png",)
_ACTIVE_SECTION_RE = re.compile(r"^\[Containments\]\[\d+\]\[Wallpaper\]\[org\.kde\.image\]\[General\]$")


def _home() -> Path:
    return Path.home()


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


def _state_path() -> Path:
    return _xdg_dir("XDG_DATA_HOME", _home() / ".local" / "share") / "slab-light" / "wallpaper_state.json"


def _custom_dir() -> Path:
    return _xdg_dir("XDG_DATA_HOME", _home() / ".local" / "share") / "slab-light" / "wallpapers"


def _thumb_dir() -> Path:
    return _xdg_dir("XDG_CACHE_HOME", _home() / ".cache") / "slab-light" / "wp-thumbs"


def _appletsrc_path() -> Path:
    return _xdg_dir("XDG_CONFIG_HOME", _home() / ".config") / "plasma-org.kde.plasma.desktop-appletsrc"


def _qdbus_bin() -> str | None:
    return shutil.which("qdbus6") or shutil.which("qdbus-qt6") or shutil.which("qdbus")


def _load_state() -> dict[str, Any]:
    state: dict[str, Any] = {
        "shuffle_enabled": False,
        "last_shuffled_date": "",
        "current_wallpaper_id": "",
        "custom_wallpapers": [],
    }
    p = _state_path()
    if p.is_file():
        try:
            raw = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                state["shuffle_enabled"] = bool(raw.get("shuffle_enabled", False))
                state["last_shuffled_date"] = str(raw.get("last_shuffled_date", "") or "")
                state["current_wallpaper_id"] = str(raw.get("current_wallpaper_id", "") or "")
                customs = raw.get("custom_wallpapers", [])
                if isinstance(customs, list):
                    cleaned: list[dict[str, Any]] = []
                    for entry in customs:
                        if isinstance(entry, dict) and entry.get("path"):
                            cleaned.append(
                                {
                                    "id": str(entry.get("id") or ""),
                                    "name": str(entry.get("name") or ""),
                                    "path": str(entry["path"]),
                                }
                            )
                    state["custom_wallpapers"] = cleaned
        except Exception:
            pass
    return state


def _save_state(state: dict[str, Any]) -> None:
    p = _state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".wallpaper_state.", suffix=".tmp", dir=str(p.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp_name, p)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _active_refs() -> list[str]:
    cfg_path = _appletsrc_path()
    refs: list[str] = []
    if not cfg_path.is_file():
        return refs
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    try:
        cp.read(cfg_path, encoding="utf-8")
    except Exception:
        return refs
    for sec in cp.sections():
        normalized = sec if sec.startswith("[") else "[" + sec
        if not normalized.endswith("]"):
            normalized += "]"
        if not _ACTIVE_SECTION_RE.match(normalized):
            continue
        if not cp.has_option(sec, "Image"):
            continue
        raw = cp.get(sec, "Image")
        for part in str(raw).split(","):
            val = part.strip()
            if not val:
                continue
            if val.startswith("file://"):
                val = unquote(val[7:])
            if val and val not in refs:
                refs.append(val)
    return refs


def _active_wallpaper_path() -> str:
    for val in _active_refs():
        if Path(val).exists():
            try:
                return str(Path(val).resolve())
            except OSError:
                continue
    return ""


def _package_key(path_str: str) -> str:
    try:
        parts = Path(path_str).resolve().parts
    except OSError:
        return ""
    if "contents" in parts:
        idx = parts.index("contents")
        if idx > 0:
            return f"pkg:{parts[idx - 1]}"
    if len(parts) >= 2 and parts[-2] == "SlabLight":
        return "pkg:SlabLight"
    if len(parts) >= 2 and parts[-2] == "SlabDark":
        return "pkg:SlabDark"
    if len(parts) >= 2 and parts[-2] == "slab-dark":
        return "pkg:slab-dark"
    return ""


def _entry_keys(entry: dict[str, Any]) -> set[str]:
    keys = {str(entry.get("path", "") or "")}
    pkg = _package_key(str(entry.get("path", "") or ""))
    if pkg:
        keys.add(pkg)
    return {k for k in keys if k}


def _ref_keys(ref: str) -> set[str]:
    if "/" not in ref:
        return {f"pkg:{ref}"} if ref else set()
    keys: set[str] = set()
    try:
        keys.add(str(Path(ref).resolve()))
    except OSError:
        keys.add(ref)
    pkg = _package_key(ref)
    if pkg:
        keys.add(pkg)
    return keys


def _display_name(raw: str) -> str:
    spaced = re.sub(r"[-_]+", " ", str(raw)).strip()
    return " ".join(word[:1].upper() + word[1:] for word in spaced.split())


def _with_urls(entry: dict[str, Any]) -> dict[str, Any]:
    try:
        entry["path_url"] = Path(str(entry.get("path", ""))).resolve().as_uri()
    except (OSError, ValueError):
        entry["path_url"] = ""
    preview = str(entry.get("preview", "") or entry.get("path", ""))
    try:
        entry["preview_url"] = Path(preview).resolve().as_uri() if preview else entry["path_url"]
    except (OSError, ValueError):
        entry["preview_url"] = entry["path_url"]
    return entry


def _thumb_for(path_str: str) -> str:
    try:
        src = Path(path_str)
        if not src.is_file():
            return path_str
        st = src.stat()
        key = hashlib.sha1(f"{src.resolve()}|{st.st_size}|{int(st.st_mtime)}".encode("utf-8")).hexdigest()[:20]
        dst = _thumb_dir() / f"{key}.jpg"
        try:
            dst_st = os.lstat(dst)
            if (
                stat.S_ISREG(dst_st.st_mode)
                and not stat.S_ISLNK(dst_st.st_mode)
                and dst_st.st_uid == os.getuid()
                and dst_st.st_size > 0
            ):
                return str(dst)
        except FileNotFoundError:
            pass
        from PIL import Image

        dst.parent.mkdir(parents=True, exist_ok=True)
        os.chmod(dst.parent, 0o700)
        with Image.open(src) as im:
            thumb = im.convert("RGB")
            thumb.thumbnail((480, 320), Image.LANCZOS)
            fd, tmp_name = tempfile.mkstemp(dir=str(dst.parent), prefix=".thumb-", suffix=".jpg")
            os.close(fd)
            tmp_path = Path(tmp_name)
            try:
                thumb.save(tmp_path, "JPEG", quality=84)
                os.replace(tmp_path, dst)
            except BaseException:
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
                raise
        if dst.is_file():
            return str(dst)
    except Exception:
        pass
    return path_str


def _parse_size(name: str) -> tuple[int, int]:
    m = re.search(r"(\d{3,5})x(\d{3,5})", name)
    if m:
        return int(m.group(1)), int(m.group(2))
    return 0, 0


def _best_image(img_dir: Path) -> Path | None:
    if not img_dir.is_dir():
        return None
    candidates = [f for f in img_dir.iterdir() if f.is_file() and f.suffix.lower() in IMG_EXTS | {".svg"}]
    if not candidates:
        return None

    def score(f: Path) -> tuple[int, int, int, int, str]:
        w, h = _parse_size(f.name)
        area = w * h
        landscape = 1 if w >= h else 0
        exact = 1 if (w, h) == (1920, 1080) else 0
        return (area, exact, landscape, f.stat().st_size, f.name)

    return max(candidates, key=score)


def _screenshot_for(bundle: Path) -> Path | None:
    shots_dir = bundle / "contents"
    if not shots_dir.is_dir():
        return None
    shots = sorted(f for f in shots_dir.iterdir() if f.is_file() and f.name.lower().startswith("screenshot") and f.suffix.lower() in IMG_EXTS)
    return shots[0] if shots else None


def _system_roots() -> list[Path]:
    roots: list[Path] = [Path("/usr/share/wallpapers"), _home() / ".local" / "share" / "wallpapers"]
    for entry in os.environ.get("XDG_DATA_DIRS", "").split(":"):
        entry = entry.strip()
        if entry:
            roots.append(Path(entry) / "wallpapers")
    seen: set[str] = set()
    unique: list[Path] = []
    for root in roots:
        key = str(root)
        if key not in seen:
            seen.add(key)
            unique.append(root)
    return unique


def _slab_studio_path() -> str:
    slab_dirs: list[Path] = [_home() / ".local" / "share" / "wallpapers" / "SlabLight"]
    for parent in Path(__file__).resolve().parents:
        slab_dirs.append(parent / "dist" / "wallpapers" / "SlabLight")
        slab_dirs.append(parent / "wallpapers" / "SlabLight")
    for folder in slab_dirs:
        for name in SLAB_NAMES:
            cand = folder / name
            if cand.is_file():
                return str(cand.resolve())
    for folder in slab_dirs:
        if folder.is_dir():
            studio = sorted(f for f in folder.glob("slab-light*.png") if "studio" in f.name.lower())
            if studio:
                return str(studio[0].resolve())
            any_png = sorted(folder.glob("slab-light*.png"))
            if any_png:
                return str(any_png[0].resolve())
    return ""


def _slab_dark_path() -> str:
    slab_dirs: list[Path] = [_home() / ".local" / "share" / "wallpapers" / "SlabDark", _home() / ".local" / "share" / "wallpapers" / "slab-dark"]
    for parent in Path(__file__).resolve().parents:
        slab_dirs.append(parent / "dist" / "wallpapers" / "SlabDark")
        slab_dirs.append(parent / "dist" / "wallpapers" / "slab-dark")
        slab_dirs.append(parent / "wallpapers" / "SlabDark")
    for folder in slab_dirs:
        for name in SLAB_DARK_NAMES:
            cand = folder / name
            if cand.is_file():
                return str(cand.resolve())
    for folder in slab_dirs:
        for name in SLAB_DARK_NAMES:
            cand = folder / "contents" / "images" / "1920x1080.png"
            if folder.is_dir() and cand.is_file() and ("SlabDark" in str(folder) or "slab-dark" in str(folder)):
                return str(cand.resolve())
    return ""


def _custom_entries(state: dict[str, Any]) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    seen_paths: set[str] = set()
    custom_dir = _custom_dir()
    for reg in state.get("custom_wallpapers", []):
        rp = Path(str(reg.get("path", ""))).expanduser()
        if not rp.is_file():
            continue
        resolved = str(rp.resolve())
        if resolved in seen_paths:
            continue
        seen_paths.add(resolved)
        wid = str(reg.get("id") or f"custom:{rp.stem}")
        name = str(reg.get("name") or _display_name(rp.stem))
        entries.append({"id": wid, "name": name, "path": resolved, "custom": True, "registered": True})
    if custom_dir.is_dir():
        for f in sorted((x for x in custom_dir.iterdir() if x.is_file() and x.suffix.lower() in IMG_EXTS), key=lambda x: x.name.lower()):
            resolved = str(f.resolve())
            if resolved in seen_paths:
                continue
            seen_paths.add(resolved)
            entries.append(
                {
                    "id": f"custom:{f.stem}",
                    "name": _display_name(f.stem),
                    "path": resolved,
                    "custom": True,
                    "registered": False,
                }
            )
    entries.sort(key=lambda e: str(e["name"]).lower())
    return entries


def _pool(state: dict[str, Any], previews: bool = True) -> list[dict[str, Any]]:
    pool: list[dict[str, Any]] = []
    slab = _slab_studio_path()
    if slab:
        entry: dict[str, Any] = {"id": "slab-studio", "name": "Slab Studio", "path": slab, "custom": False}
        entry["preview"] = _thumb_for(slab) if previews else slab
        pool.append(entry)
    slab_dark = _slab_dark_path()
    if slab_dark:
        entry = {"id": "slab-studio-dark", "name": "Slab Studio Dark", "path": slab_dark, "custom": False}
        entry["preview"] = _thumb_for(slab_dark) if previews else slab_dark
        pool.append(entry)
    for bundle_name, display in CURATED_SYSTEM:
        resolved_img: Path | None = None
        preview_path: Path | None = None
        for root in _system_roots():
            bundle = root / bundle_name
            if not bundle.is_dir():
                continue
            resolved_img = _best_image(bundle / "contents" / "images")
            shot = _screenshot_for(bundle)
            if resolved_img is None and shot is not None:
                resolved_img = shot
            if resolved_img is not None:
                if shot is not None:
                    preview_path = shot
                elif previews:
                    preview_path = Path(_thumb_for(str(resolved_img.resolve())))
                else:
                    preview_path = resolved_img
                break
        if resolved_img is None or preview_path is None:
            continue
        entry = {
            "id": f"kde:{bundle_name}",
            "name": display,
            "path": str(resolved_img.resolve()),
            "preview": str(preview_path.resolve()) if previews else str(resolved_img.resolve()),
            "custom": False,
        }
        pool.append(entry)
    for entry in _custom_entries(state):
        item = {"id": entry["id"], "name": entry["name"], "path": entry["path"], "custom": True}
        item["preview"] = _thumb_for(entry["path"]) if previews else entry["path"]
        pool.append(item)
    for entry in pool:
        entry["active"] = False
    matched_id = ""
    for ref in _active_refs():
        ref_keys = _ref_keys(ref)
        if not ref_keys:
            continue
        for entry in pool:
            if _entry_keys(entry) & ref_keys:
                entry["active"] = True
                if not matched_id:
                    matched_id = str(entry["id"])
    if not matched_id:
        current_id = str(state.get("current_wallpaper_id", "") or "")
        for entry in pool:
            if current_id and entry["id"] == current_id:
                entry["active"] = True
                break
    return [_with_urls(entry) for entry in pool]


def _state_payload(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "shuffle_enabled": bool(state.get("shuffle_enabled", False)),
        "last_shuffled_date": str(state.get("last_shuffled_date", "") or ""),
        "current_wallpaper_id": str(state.get("current_wallpaper_id", "") or ""),
    }


def _find_entry(pool: list[dict[str, Any]], ref: str) -> dict[str, Any] | None:
    ref_clean = ref.strip()
    for entry in pool:
        if entry["id"] == ref_clean:
            return entry
    expanded = str(Path(ref_clean).expanduser())
    for entry in pool:
        if entry["path"] == expanded:
            return entry
    try:
        resolved = str(Path(ref_clean).expanduser().resolve())
    except OSError:
        return None
    for entry in pool:
        if entry["path"] == resolved:
            return entry
    return None


def _wallpaper_js(uri: str) -> str:
    return (
        "var allDesktops = desktops();"
        "for (var i = 0; i < allDesktops.length; i++) {"
        "  var d = allDesktops[i];"
        "  d.wallpaperPlugin = 'org.kde.image';"
        "  d.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];"
        "  d.writeConfig('Image', " + json.dumps(uri) + ");"
        "}"
    )


def _apply_wallpaper(target_path: str, dry_run: bool = False) -> tuple[bool, str]:
    p = Path(target_path).expanduser()
    if not p.is_file():
        return False, f"File not found: {target_path}"
    rp = str(p.resolve())
    if dry_run:
        return True, rp
    if shutil.which("plasma-apply-wallpaperimage"):
        try:
            proc = subprocess.run(
                ["plasma-apply-wallpaperimage", rp],
                capture_output=True,
                text=True,
                timeout=12.0,
                check=False,
                env={**os.environ, "LC_ALL": "C", "LANG": "C"},
            )
            if proc.returncode == 0:
                return True, rp
            last_err = proc.stderr.strip() or proc.stdout.strip()
        except Exception as exc:
            last_err = str(exc)
    else:
        last_err = ""
    qdbus = _qdbus_bin()
    if qdbus:
        uri = Path(rp).resolve().as_uri()
        js = _wallpaper_js(uri)
        try:
            proc = subprocess.run(
                [qdbus, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", js],
                capture_output=True,
                text=True,
                timeout=8.0,
                check=False,
                env={**os.environ, "LC_ALL": "C", "LANG": "C"},
            )
            if proc.returncode == 0:
                return True, rp
            last_err = proc.stderr.strip() or proc.stdout.strip() or last_err
        except Exception as exc:
            last_err = str(exc) or last_err
    return False, last_err or "Failed to apply wallpaper"


def _current_entry_id(pool: list[dict[str, Any]], state: dict[str, Any]) -> str:
    current = str(state.get("current_wallpaper_id", "") or "")
    if current and any(e["id"] == current for e in pool):
        return current
    for entry in pool:
        if entry.get("active"):
            return str(entry["id"])
    return current


def _pick_next(pool: list[dict[str, Any]], current_id: str, seed_text: str = "") -> dict[str, Any] | None:
    candidates = [e for e in pool if e["id"] != current_id]
    if not candidates:
        return pool[0] if pool else None
    if len(candidates) == 1:
        return candidates[0]
    rng = random.Random()
    if seed_text:
        rng.seed(hashlib.sha256(seed_text.encode("utf-8")).hexdigest())
    return rng.choice(candidates)


def _roll_daily(state: dict[str, Any], today_str: str, dry_run: bool, force: bool) -> dict[str, Any]:
    payload = _state_payload(state)
    payload.update({"ok": True, "changed": False, "dry_run": bool(dry_run)})
    if not force and not state.get("shuffle_enabled", False):
        payload["reason"] = "disabled"
        return payload
    if not force and str(state.get("last_shuffled_date", "") or "") == today_str:
        payload["reason"] = "already-rolled"
        return payload
    pool = _pool(state, previews=False)
    if not pool:
        payload.update({"ok": False, "reason": "empty-pool", "error": "No wallpapers available"})
        return payload
    current_id = _current_entry_id(pool, state)
    nxt = _pick_next(pool, current_id, seed_text=f"{today_str}|{current_id}")
    if nxt is None:
        payload.update({"ok": False, "reason": "empty-pool"})
        return payload
    if len(pool) > 1 and nxt["id"] == current_id:
        payload["reason"] = "no-alternative"
        return payload
    ok, info = _apply_wallpaper(str(nxt["path"]), dry_run=dry_run)
    if not ok:
        payload.update({"ok": False, "reason": "apply-failed", "error": info})
        return payload
    state["current_wallpaper_id"] = str(nxt["id"])
    state["last_shuffled_date"] = today_str
    _save_state(state)
    payload = _state_payload(state)
    payload.update(
        {
            "ok": True,
            "changed": True,
            "reason": "rolled",
            "dry_run": bool(dry_run),
            "wallpaper_id": str(nxt["id"]),
            "path": str(nxt["path"]),
        }
    )
    return payload


def _register_custom(state: dict[str, Any], wp_id: str, name: str, path_str: str) -> None:
    customs = [c for c in state.get("custom_wallpapers", []) if c.get("path") != path_str and c.get("id") != wp_id]
    customs.append({"id": wp_id, "name": name, "path": path_str})
    customs.sort(key=lambda c: str(c.get("name", "")).lower())
    state["custom_wallpapers"] = customs


def _add_custom_file(state: dict[str, Any], src_raw: str, apply_it: bool) -> dict[str, Any]:
    src = Path(src_raw).expanduser()
    if not src.is_file():
        return {"ok": False, "error": f"File not found: {src_raw}"}
    if src.suffix.lower() not in IMG_EXTS:
        return {"ok": False, "error": f"Unsupported image type: {src.suffix}"}
    dest_dir = _custom_dir()
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    counter = 2
    while dest.exists() and dest.resolve() != src.resolve():
        dest = dest_dir / f"{src.stem}-{counter}{src.suffix.lower()}"
        counter += 1
    if dest.resolve() != src.resolve():
        shutil.copyfile(src, dest)
    wp_id = f"custom:{dest.stem}"
    name = _display_name(dest.stem)
    dest_str = str(dest.resolve())
    _register_custom(state, wp_id, name, dest_str)
    applied = False
    if apply_it:
        ok, info = _apply_wallpaper(dest_str)
        if not ok:
            _save_state(state)
            return {"ok": False, "error": info, "id": wp_id, "name": name, "path": dest_str}
        state["current_wallpaper_id"] = wp_id
        applied = True
    _save_state(state)
    payload = _state_payload(state)
    payload.update({"ok": True, "id": wp_id, "name": name, "path": dest_str, "applied": applied})
    return payload


def _pick_file_dialog() -> tuple[bool, str, str]:
    start_dir = str(_home())
    kdialog = shutil.which("kdialog")
    if kdialog:
        try:
            proc = subprocess.run(
                [kdialog, "--title", "Add Wallpaper", "--getopenfilename", start_dir, "Image Files (*.png *.jpg *.jpeg *.webp)"],
                capture_output=True,
                text=True,
                timeout=600.0,
                check=False,
            )
            picked = proc.stdout.strip()
            if proc.returncode == 0 and picked:
                return False, picked, ""
            return True, "", ""
        except Exception:
            pass
    zenity = shutil.which("zenity")
    if zenity:
        try:
            proc = subprocess.run(
                [zenity, "--file-selection", "--title", "Add Wallpaper", '--file-filter=Images | *.png *.jpg *.jpeg *.webp'],
                capture_output=True,
                text=True,
                timeout=600.0,
                check=False,
            )
            picked = proc.stdout.strip()
            if proc.returncode == 0 and picked:
                return False, picked, ""
            return True, "", ""
        except Exception:
            pass
    missing_err = "Install kdialog or zenity to add custom wallpapers."
    if os.environ.get("QT_QPA_PLATFORM") == "offscreen":
        return False, "", missing_err
    try:
        from PySide6.QtWidgets import QApplication, QFileDialog

        app = QApplication.instance() or QApplication(sys.argv)
        picked, _sel = QFileDialog.getOpenFileName(None, "Add Wallpaper", start_dir, "Images (*.png *.jpg *.jpeg *.webp)")
        if picked:
            return False, str(picked), ""
        return True, "", ""
    except Exception:
        return False, "", missing_err


def _parse_flags(args: list[str]) -> tuple[list[str], dict[str, Any]]:
    positional: list[str] = []
    flags: dict[str, Any] = {"dry_run": False, "no_apply": False, "now": ""}
    idx = 0
    while idx < len(args):
        arg = args[idx]
        if arg == "--dry-run":
            flags["dry_run"] = True
        elif arg == "--no-apply":
            flags["no_apply"] = True
        elif arg == "--now" and idx + 1 < len(args):
            flags["now"] = args[idx + 1]
            idx += 1
        elif arg.startswith("--now="):
            flags["now"] = arg.split("=", 1)[1]
        else:
            positional.append(arg)
        idx += 1
    return positional, flags


def _today_str(flags: dict[str, Any]) -> str:
    raw = str(flags.get("now", "") or "")
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return raw
    return date.today().isoformat()


def main(argv: list[str]) -> int:
    if not argv:
        print(json.dumps({"ok": False, "error": "Missing command"}))
        return 1
    cmd = argv[0]
    positional, flags = _parse_flags(argv[1:])
    dry_run = bool(flags["dry_run"])
    state = _load_state()
    if cmd == "list":
        pool = _pool(state, previews=True)
        payload = _state_payload(state)
        payload["wallpapers"] = pool
        payload["active_path"] = _active_wallpaper_path()
        print(json.dumps(payload))
        return 0
    if cmd == "state":
        print(json.dumps(_state_payload(state)))
        return 0
    if cmd == "apply":
        if not positional:
            print(json.dumps({"ok": False, "error": "Missing wallpaper reference"}))
            return 1
        pool = _pool(state, previews=False)
        entry = _find_entry(pool, positional[0])
        target = str(entry["path"]) if entry else positional[0]
        ok, info = _apply_wallpaper(target, dry_run=dry_run)
        if not ok:
            print(json.dumps({"ok": False, "error": info}))
            return 1
        if entry is not None:
            state["current_wallpaper_id"] = str(entry["id"])
        else:
            state["current_wallpaper_id"] = str(Path(target).expanduser())
        if not dry_run:
            _save_state(state)
        payload = _state_payload(state)
        payload.update({"ok": True, "path": info, "dry_run": dry_run})
        print(json.dumps(payload))
        return 0
    if cmd == "set-shuffle":
        if not positional or positional[0] not in ("on", "off"):
            print(json.dumps({"ok": False, "error": "Usage: set-shuffle on|off"}))
            return 1
        state["shuffle_enabled"] = positional[0] == "on"
        _save_state(state)
        if state["shuffle_enabled"]:
            payload = _roll_daily(state, _today_str(flags), dry_run, force=False)
            print(json.dumps(payload))
            return 0 if payload.get("ok", False) else 1
        print(json.dumps(_state_payload(state)))
        return 0
    if cmd == "shuffle-now":
        payload = _roll_daily(state, _today_str(flags), dry_run, force=True)
        print(json.dumps(payload))
        return 0 if payload.get("ok", False) else 1
    if cmd == "check-daily":
        payload = _roll_daily(state, _today_str(flags), dry_run, force=False)
        print(json.dumps(payload))
        return 0 if payload.get("ok", False) else 1
    if cmd == "add":
        if not positional:
            print(json.dumps({"ok": False, "error": "Missing source path"}))
            return 1
        if dry_run:
            print(json.dumps({"ok": True, "dry_run": True, "path": str(Path(positional[0]).expanduser())}))
            return 0
        payload = _add_custom_file(state, positional[0], apply_it=not bool(flags["no_apply"]))
        print(json.dumps(payload))
        return 0 if payload.get("ok", False) else 1
    if cmd == "add-dialog":
        cancelled, picked, pick_err = _pick_file_dialog()
        if cancelled:
            payload = _state_payload(state)
            payload.update({"ok": False, "cancelled": True})
            print(json.dumps(payload))
            return 0
        if not picked:
            payload = _state_payload(state)
            payload.update({"ok": False, "cancelled": False, "error": pick_err or "No file picker available"})
            print(json.dumps(payload))
            return 1
        payload = _add_custom_file(state, picked, apply_it=not bool(flags["no_apply"]))
        print(json.dumps(payload))
        return 0 if payload.get("ok", False) else 1
    if cmd == "remove":
        if not positional:
            print(json.dumps({"ok": False, "error": "Missing wallpaper reference"}))
            return 1
        pool = _pool(state, previews=False)
        entry = _find_entry(pool, positional[0])
        if entry is None:
            print(json.dumps({"ok": False, "error": f"Unknown wallpaper: {positional[0]}"}))
            return 1
        if not entry.get("custom", False):
            print(json.dumps({"ok": False, "error": "Only custom wallpapers can be removed"}))
            return 1
        target_path = Path(str(entry["path"])).resolve()
        custom_root = _custom_dir().resolve()
        if dry_run:
            payload = _state_payload(state)
            payload.update({"ok": True, "dry_run": True, "removed": str(entry["id"])})
            print(json.dumps(payload))
            return 0
        is_active = bool(entry.get("active", False))
        if not is_active:
            active_keys: set[str] = set()
            for ref in _active_refs():
                active_keys |= _ref_keys(ref)
            is_active = bool(_entry_keys(entry) & active_keys)
        if is_active:
            fallback = next(
                (e for e in pool if str(e["id"]) == "slab-studio" and Path(str(e["path"])).is_file()),
                None,
            )
            if fallback is None:
                fallback = next((e for e in pool if not e.get("custom", False) and Path(str(e["path"])).is_file()), None)
            if fallback is None:
                print(json.dumps({"ok": False, "error": "No fallback wallpaper available; refusing to delete the active wallpaper"}))
                return 1
            ok, info = _apply_wallpaper(str(fallback["path"]))
            if not ok:
                print(json.dumps({"ok": False, "error": info}))
                return 1
            state["current_wallpaper_id"] = str(fallback["id"])
        if custom_root in target_path.parents and target_path.is_file():
            target_path.unlink()
        state["custom_wallpapers"] = [c for c in state.get("custom_wallpapers", []) if c.get("path") != str(entry["path"]) and c.get("id") != entry["id"]]
        if str(state.get("current_wallpaper_id", "")) == str(entry["id"]):
            state["current_wallpaper_id"] = ""
        _save_state(state)
        payload = _state_payload(state)
        payload.update({"ok": True, "removed": str(entry["id"])})
        print(json.dumps(payload))
        return 0
    print(json.dumps({"ok": False, "error": f"Unknown command: {cmd}"}))
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
