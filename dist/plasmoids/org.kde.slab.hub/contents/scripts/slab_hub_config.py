#!/usr/bin/env python3
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import base64
import fcntl
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.parse
import uuid
from pathlib import Path
from typing import Any, Iterator

__author__ = "Rohan Gadakh"


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


STATE_DIR = _xdg_dir("XDG_STATE_HOME", Path.home() / ".local" / "state") / "slab-light"
CONFIG_FILE = STATE_DIR / "hub_config.json"
CLOCK_FORMAT_FILE = STATE_DIR / "clock_format.json"
LOCK_FILE = STATE_DIR / ".hub_config.lock"

ALLOWED_ICONS = ("github", "youtube", "spark", "mail", "reddit", "globe", "code", "music")
ALLOWED_COLORS = ("yellow", "coral", "sky", "lilac", "apricot", "mint")
ALLOWED_TEMP_UNITS = ("C", "F")
ALLOWED_POSTER_SIDES = ("left", "right")
MODULE_KEYS = ("search", "weather", "media", "today", "timer", "links")
MIN_LINKS = 1
MAX_LINKS = 8
MAX_LABEL_LEN = 24
MAX_URL_LEN = 512

DEFAULT_LINKS: list[dict[str, str]] = [
    {"id": "github", "label": "GitHub", "url": "https://github.com", "icon": "github", "color": "lilac"},
    {"id": "youtube", "label": "YouTube", "url": "https://youtube.com", "icon": "youtube", "color": "coral"},
    {"id": "gemini", "label": "Gemini", "url": "https://gemini.google.com", "icon": "spark", "color": "sky"},
    {"id": "gmail", "label": "Mail", "url": "https://mail.google.com", "icon": "mail", "color": "yellow"},
    {"id": "reddit", "label": "Reddit", "url": "https://reddit.com", "icon": "reddit", "color": "apricot"},
    {"id": "fedora", "label": "Fedora", "url": "https://fedoraproject.org", "icon": "globe", "color": "mint"},
]


def default_config() -> dict[str, Any]:
    return {
        "version": 1,
        "temp_unit": "C",
        "poster_side": "left",
        "clock_24": True,
        "close_on_launch": True,
        "compact_cards": False,
        "modules": {k: True for k in MODULE_KEYS},
        "quick_links": [dict(item) for item in DEFAULT_LINKS],
    }


@contextmanager
def _config_lock() -> Iterator[None]:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _atomic_write(payload: dict[str, Any]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(STATE_DIR), prefix=".hub_config.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, CONFIG_FILE)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def _backup_corrupt(path: Path) -> None:
    if not path.is_file():
        return
    try:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = path.with_name(f"{path.stem}.corrupt-{stamp}{path.suffix}")
        counter = 2
        while dest.exists():
            dest = path.with_name(f"{path.stem}.corrupt-{stamp}-{counter}{path.suffix}")
            counter += 1
        shutil.copy2(path, dest)
    except OSError:
        pass


def validate_url(raw_url: str) -> str | None:
    s = str(raw_url or "").strip()
    if not s or len(s) > MAX_URL_LEN:
        return None
    if re.search(r"[\s\x00-\x1f\x7f]", s):
        return None
    parsed = urllib.parse.urlparse(s)
    if parsed.scheme.lower() not in ("http", "https"):
        return None
    if not parsed.netloc or "." not in parsed.netloc and parsed.netloc.lower() != "localhost" and ":" not in parsed.netloc:
        return None
    return s


def _sanitize_label(raw: Any, fallback: str = "Link") -> str:
    clean = " ".join(str(raw or "").strip().split())
    if not clean:
        return fallback
    return clean[:MAX_LABEL_LEN]


def _sanitize_link(raw: Any) -> dict[str, str] | None:
    if not isinstance(raw, dict):
        return None
    url = validate_url(str(raw.get("url", "")))
    if url is None:
        return None
    lid = re.sub(r"[^a-zA-Z0-9_-]", "", str(raw.get("id", "")))[:24]
    if not lid:
        lid = uuid.uuid4().hex[:10]
    icon = str(raw.get("icon", "globe")).strip().lower()
    if icon not in ALLOWED_ICONS:
        icon = "globe"
    color = str(raw.get("color", "sky")).strip().lower()
    if color not in ALLOWED_COLORS:
        color = "sky"
    label = _sanitize_label(raw.get("label", ""), fallback="Link")
    return {"id": lid, "label": label, "url": url, "icon": icon, "color": color}


def normalize_config(raw: Any) -> dict[str, Any]:
    cfg = default_config()
    if not isinstance(raw, dict):
        return cfg
    tu = str(raw.get("temp_unit", "C")).strip().upper()
    cfg["temp_unit"] = tu if tu in ALLOWED_TEMP_UNITS else "C"
    ps = str(raw.get("poster_side", "left")).strip().lower()
    cfg["poster_side"] = ps if ps in ALLOWED_POSTER_SIDES else "left"
    for bkey in ("clock_24", "close_on_launch", "compact_cards"):
        if isinstance(raw.get(bkey), bool):
            cfg[bkey] = raw[bkey]
    raw_mods = raw.get("modules")
    if isinstance(raw_mods, dict):
        for mk in MODULE_KEYS:
            if isinstance(raw_mods.get(mk), bool):
                cfg["modules"][mk] = raw_mods[mk]
    raw_links = raw.get("quick_links")
    if isinstance(raw_links, list):
        cleaned: list[dict[str, str]] = []
        seen_ids: set[str] = set()
        for entry in raw_links:
            item = _sanitize_link(entry)
            if item is None:
                continue
            if item["id"] in seen_ids:
                item["id"] = uuid.uuid4().hex[:10]
            seen_ids.add(item["id"])
            cleaned.append(item)
            if len(cleaned) >= MAX_LINKS:
                break
        if cleaned:
            cfg["quick_links"] = cleaned
    return cfg


def _read_shared_clock_24() -> bool | None:
    if not CLOCK_FORMAT_FILE.is_file():
        return None
    try:
        raw = json.loads(CLOCK_FORMAT_FILE.read_text(encoding="utf-8"))
        if isinstance(raw, dict) and isinstance(raw.get("use24Hour"), bool):
            return raw["use24Hour"]
    except Exception:
        return None
    return None


def _write_shared_clock_24(use24: bool) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(STATE_DIR), prefix=".clock_format.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump({"use24Hour": bool(use24)}, fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, CLOCK_FORMAT_FILE)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def load_config() -> dict[str, Any]:
    if not CONFIG_FILE.is_file():
        cfg = default_config()
    else:
        try:
            raw = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                _backup_corrupt(CONFIG_FILE)
                cfg = default_config()
            else:
                cfg = normalize_config(raw)
        except Exception:
            _backup_corrupt(CONFIG_FILE)
            cfg = default_config()
    shared_24 = _read_shared_clock_24()
    if shared_24 is not None:
        cfg["clock_24"] = shared_24
    return cfg


def _parse_bool(raw: str) -> bool | None:
    low = raw.strip().lower()
    if low in ("1", "true", "yes", "on"):
        return True
    if low in ("0", "false", "no", "off"):
        return False
    return None


def _decode_b64(raw: str) -> str:
    return base64.b64decode(raw.strip().encode("ascii"), validate=True).decode("utf-8")


def _response(cfg: dict[str, Any], *, ok: bool = True, error: str = "") -> dict[str, Any]:
    out = dict(cfg)
    out["ok"] = ok
    if error:
        out["error"] = error
    return out


def main(argv: list[str]) -> int:
    args = list(argv)
    use_b64 = False
    if "--b64" in args:
        use_b64 = True
        args.remove("--b64")
    cmd = args[0] if args else "get"

    if cmd == "get":
        print(json.dumps(_response(load_config()), separators=(",", ":")))
        return 0

    if cmd == "reset":
        with _config_lock():
            cfg = default_config()
            _atomic_write(cfg)
        print(json.dumps(_response(cfg), separators=(",", ":")))
        return 0

    if cmd == "reset-links":
        with _config_lock():
            cfg = load_config()
            cfg["quick_links"] = [dict(item) for item in DEFAULT_LINKS]
            _atomic_write(cfg)
        print(json.dumps(_response(cfg), separators=(",", ":")))
        return 0

    if cmd == "set" and len(args) >= 3:
        key = args[1].strip()
        val = args[2].strip()
        with _config_lock():
            cfg = load_config()
            if key == "temp_unit":
                up = val.upper()
                if up not in ALLOWED_TEMP_UNITS:
                    print(json.dumps(_response(cfg, ok=False, error="temp_unit must be C or F"), separators=(",", ":")))
                    return 2
                cfg["temp_unit"] = up
            elif key == "poster_side":
                low = val.lower()
                if low not in ALLOWED_POSTER_SIDES:
                    print(json.dumps(_response(cfg, ok=False, error="poster_side must be left or right"), separators=(",", ":")))
                    return 2
                cfg["poster_side"] = low
            elif key in ("clock_24", "close_on_launch", "compact_cards"):
                bval = _parse_bool(val)
                if bval is None:
                    print(json.dumps(_response(cfg, ok=False, error=f"invalid boolean for {key}"), separators=(",", ":")))
                    return 2
                cfg[key] = bval
                if key == "clock_24":
                    _write_shared_clock_24(bval)
            elif key.startswith("modules."):
                mk = key.split(".", 1)[1]
                if mk not in MODULE_KEYS:
                    print(json.dumps(_response(cfg, ok=False, error=f"unknown module: {mk}"), separators=(",", ":")))
                    return 2
                bval = _parse_bool(val)
                if bval is None:
                    print(json.dumps(_response(cfg, ok=False, error=f"invalid boolean for {key}"), separators=(",", ":")))
                    return 2
                cfg["modules"][mk] = bval
            else:
                print(json.dumps(_response(cfg, ok=False, error=f"unknown key: {key}"), separators=(",", ":")))
                return 2
            _atomic_write(cfg)
        print(json.dumps(_response(cfg), separators=(",", ":")))
        return 0

    if cmd == "add-link" and len(args) >= 5:
        try:
            raw_label = _decode_b64(args[1]) if use_b64 else args[1]
            raw_url = _decode_b64(args[2]) if use_b64 else args[2]
        except Exception:
            print(json.dumps(_response(load_config(), ok=False, error="invalid encoded text"), separators=(",", ":")))
            return 2
        icon = args[3].strip().lower()
        color = args[4].strip().lower()
        url = validate_url(raw_url)
        if url is None:
            print(json.dumps(_response(load_config(), ok=False, error="URL must start with http:// or https://"), separators=(",", ":")))
            return 2
        with _config_lock():
            cfg = load_config()
            if len(cfg["quick_links"]) >= MAX_LINKS:
                print(json.dumps(_response(cfg, ok=False, error=f"Maximum of {MAX_LINKS} quick links reached"), separators=(",", ":")))
                return 2
            label = _sanitize_label(raw_label, fallback=urllib.parse.urlparse(url).netloc or "Link")
            if icon not in ALLOWED_ICONS:
                icon = "globe"
            if color not in ALLOWED_COLORS:
                color = "sky"
            cfg["quick_links"].append(
                {"id": uuid.uuid4().hex[:10], "label": label, "url": url, "icon": icon, "color": color}
            )
            _atomic_write(cfg)
        print(json.dumps(_response(cfg), separators=(",", ":")))
        return 0

    if cmd == "update-link" and len(args) >= 6:
        lid = args[1].strip()
        try:
            raw_label = _decode_b64(args[2]) if use_b64 else args[2]
            raw_url = _decode_b64(args[3]) if use_b64 else args[3]
        except Exception:
            print(json.dumps(_response(load_config(), ok=False, error="invalid encoded text"), separators=(",", ":")))
            return 2
        icon = args[4].strip().lower()
        color = args[5].strip().lower()
        url = validate_url(raw_url)
        if url is None:
            print(json.dumps(_response(load_config(), ok=False, error="URL must start with http:// or https://"), separators=(",", ":")))
            return 2
        with _config_lock():
            cfg = load_config()
            found = False
            for item in cfg["quick_links"]:
                if item.get("id") == lid:
                    item["label"] = _sanitize_label(raw_label, fallback=item.get("label", "Link"))
                    item["url"] = url
                    item["icon"] = icon if icon in ALLOWED_ICONS else item.get("icon", "globe")
                    item["color"] = color if color in ALLOWED_COLORS else item.get("color", "sky")
                    found = True
                    break
            if not found:
                print(json.dumps(_response(cfg, ok=False, error="link not found"), separators=(",", ":")))
                return 2
            _atomic_write(cfg)
        print(json.dumps(_response(cfg), separators=(",", ":")))
        return 0

    if cmd == "delete-link" and len(args) >= 2:
        lid = args[1].strip()
        with _config_lock():
            cfg = load_config()
            if len(cfg["quick_links"]) <= MIN_LINKS:
                print(json.dumps(_response(cfg, ok=False, error="At least 1 quick link is required"), separators=(",", ":")))
                return 2
            kept = [item for item in cfg["quick_links"] if item.get("id") != lid]
            if not kept:
                print(json.dumps(_response(cfg, ok=False, error="At least 1 quick link is required"), separators=(",", ":")))
                return 2
            cfg["quick_links"] = kept
            _atomic_write(cfg)
        print(json.dumps(_response(cfg), separators=(",", ":")))
        return 0

    print(json.dumps(_response(load_config(), ok=False, error=f"unknown command: {cmd}"), separators=(",", ":")))
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
