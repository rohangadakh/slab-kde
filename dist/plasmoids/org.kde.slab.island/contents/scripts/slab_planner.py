#!/usr/bin/env python3
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any, Iterator

__author__ = "Rohan Gadakh"


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


DATA_DIR = _xdg_dir("XDG_DATA_HOME", Path.home() / ".local" / "share") / "slab-light"
TASKS_FILE = DATA_DIR / "tasks.json"
EVENTS_FILE = DATA_DIR / "events.json"
LOCK_FILE = DATA_DIR / ".planner.lock"

_TIME_RE = re.compile(r"^(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$", re.IGNORECASE)
_LEADING_TIME_RE = re.compile(r"^(\d{1,2}(?::\d{2}\s*(?:am|pm)?|\s*(?:am|pm)))\s+(.+)$", re.IGNORECASE)
_CORRUPT_BACKUPS: list[str] = []


def _atomic_write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


@contextmanager
def _data_lock() -> Iterator[None]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    fd = os.open(LOCK_FILE, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _preserve_corrupt(path: Path) -> str:
    if not path.is_file():
        return ""
    try:
        raw = path.read_bytes()
    except OSError:
        return ""
    for existing in sorted(path.parent.glob(f"{path.stem}.corrupt-*{path.suffix}")):
        try:
            if existing.read_bytes() == raw:
                if str(existing) not in _CORRUPT_BACKUPS:
                    _CORRUPT_BACKUPS.append(str(existing))
                return str(existing)
        except OSError:
            continue
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dest = path.with_name(f"{path.stem}.corrupt-{stamp}{path.suffix}")
    counter = 2
    while dest.exists():
        dest = path.with_name(f"{path.stem}.corrupt-{stamp}-{counter}{path.suffix}")
        counter += 1
    try:
        shutil.copy2(path, dest)
    except OSError:
        return ""
    _CORRUPT_BACKUPS.append(str(dest))
    return str(dest)


def normalize_time_str(raw: str) -> str:
    s = raw.strip().lower()
    if not s:
        return ""
    m = _TIME_RE.match(s)
    if not m:
        return ""
    hh = int(m.group(1))
    mm = int(m.group(2)) if m.group(2) is not None else 0
    ampm = (m.group(3) or "").lower()
    if mm < 0 or mm > 59:
        return ""
    if ampm:
        if hh < 1 or hh > 12:
            return ""
        if ampm == "am":
            hh = 0 if hh == 12 else hh
        else:
            hh = 12 if hh == 12 else hh + 12
    elif hh < 0 or hh > 23:
        return ""
    return f"{hh:02d}:{mm:02d}"


def extract_time_and_title(raw_time: str, raw_title: str) -> tuple[str, str]:
    clean_title = raw_title.strip()
    explicit = normalize_time_str(raw_time)
    if explicit:
        return (explicit, clean_title)
    if not raw_time.strip():
        m = _LEADING_TIME_RE.match(clean_title)
        if m:
            parsed = normalize_time_str(m.group(1))
            if parsed:
                return (parsed, m.group(2).strip())
    return ("", clean_title)


def _load_tasks() -> list[dict[str, Any]]:
    if TASKS_FILE.is_file():
        try:
            raw = json.loads(TASKS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return raw
        except Exception:
            _preserve_corrupt(TASKS_FILE)
    return []


def _load_events() -> dict[str, list[dict[str, Any]]]:
    if EVENTS_FILE.is_file():
        try:
            raw = json.loads(EVENTS_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                normalized: dict[str, list[dict[str, Any]]] = {}
                for k, items in raw.items():
                    if not isinstance(items, list):
                        continue
                    norm_list: list[dict[str, Any]] = []
                    for ev in items:
                        if not isinstance(ev, dict):
                            continue
                        item = dict(ev)
                        item["time"] = normalize_time_str(str(item.get("time", "")))
                        item["title"] = str(item.get("title", "")).strip()
                        item["notified"] = bool(item.get("notified", False))
                        norm_list.append(item)
                    if norm_list:
                        normalized[str(k)] = norm_list
                return normalized
        except Exception:
            _preserve_corrupt(EVENTS_FILE)
    return {}


def _full_payload() -> dict[str, Any]:
    tasks = _load_tasks()
    events = _load_events()
    payload: dict[str, Any] = {"tasks": tasks, "events": events}
    if _CORRUPT_BACKUPS:
        payload["corrupt_backup"] = _CORRUPT_BACKUPS[-1]
        payload["corrupt_backups"] = list(_CORRUPT_BACKUPS)
    return payload


def _dispatch_notification(ev_date: str, ev_time: str, title: str) -> bool:
    summary = title or "Calendar Reminder"
    body = f"{ev_time} · {ev_date}" if ev_time else f"All day · {ev_date}"
    ns_bin = shutil.which("notify-send")
    if ns_bin:
        try:
            res = subprocess.run(
                [ns_bin, "-a", "Slab Calendar", "-i", "view-calendar-upcoming-events", summary, body],
                capture_output=True,
                text=True,
                timeout=2.0,
                check=False,
            )
            if res.returncode == 0:
                return True
        except Exception:
            pass
    gd_bin = shutil.which("gdbus")
    if gd_bin:
        try:
            res = subprocess.run(
                [
                    gd_bin,
                    "call",
                    "--session",
                    "--dest",
                    "org.freedesktop.Notifications",
                    "--object-path",
                    "/org/freedesktop/Notifications",
                    "--method",
                    "org.freedesktop.Notifications.Notify",
                    "Slab Calendar",
                    "0",
                    "view-calendar-upcoming-events",
                    summary,
                    body,
                    "[]",
                    "{}",
                    "5000",
                ],
                capture_output=True,
                text=True,
                timeout=2.0,
                check=False,
            )
            if res.returncode == 0:
                return True
        except Exception:
            pass
    return False


def _parse_now_arg(raw_now: str) -> datetime:
    s = raw_now.strip().replace(" ", "T")
    for fmt in ("%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            pass
    return datetime.now()


def _run_check_due(args: list[str]) -> dict[str, Any]:
    notify = False
    dry_run = False
    now_dt = datetime.now()
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == "--notify":
            notify = True
        elif arg == "--dry-run":
            dry_run = True
        elif arg == "--now" and i + 1 < len(args):
            now_dt = _parse_now_arg(args[i + 1])
            i += 1
        i += 1

    now_date = now_dt.strftime("%Y-%m-%d")
    now_hhmm = now_dt.strftime("%H:%M")
    dispatched = 0
    failed = 0
    with _data_lock():
        events = _load_events()
        day_list = events.get(now_date, [])
        due: list[dict[str, str]] = []
        for ev in day_list:
            if bool(ev.get("notified", False)):
                continue
            ev_time = normalize_time_str(str(ev.get("time", "")))
            if ev_time == "" or ev_time <= now_hhmm:
                item = {
                    "date": now_date,
                    "id": str(ev.get("id", "")),
                    "time": ev_time,
                    "title": str(ev.get("title", "")),
                }
                due.append(item)
                if dry_run:
                    continue
                if notify:
                    if _dispatch_notification(item["date"], item["time"], item["title"]):
                        ev["notified"] = True
                        dispatched += 1
                    else:
                        failed += 1
                else:
                    ev["notified"] = True
        if due and not dry_run:
            _atomic_write_json(EVENTS_FILE, events)

    result: dict[str, Any] = {"due": due, "count": len(due)}
    if notify:
        result["dispatched"] = dispatched
        result["failed"] = failed
    return result


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("-h", "--help", "help"):
        print("Usage: slab_planner.py [command] [args]")
        print("Commands: load|list|get-tasks, check-due [now_ms], add-task <text>, toggle-task <id>, delete-task <id>, add-event <date> <HH:MM> <title>, delete-event <date> <id>")
        return 0
    if not argv or argv[0] in ("load", "list", "get-tasks"):
        print(json.dumps(_full_payload()))
        return 0

    cmd = argv[0]
    if cmd == "check-due":
        print(json.dumps(_run_check_due(argv[1:])))
        return 0
    if cmd == "add-task" and len(argv) >= 2:
        text = " ".join(argv[1:]).strip()
        if text:
            with _data_lock():
                tasks = _load_tasks()
                tasks.insert(
                    0,
                    {
                        "id": uuid.uuid4().hex[:10],
                        "text": text,
                        "done": False,
                        "created_at": int(time.time()),
                    },
                )
                _atomic_write_json(TASKS_FILE, tasks)
    elif cmd == "toggle-task" and len(argv) >= 2:
        tid = argv[1].strip()
        with _data_lock():
            tasks = _load_tasks()
            for t in tasks:
                if str(t.get("id", "")) == tid:
                    t["done"] = not bool(t.get("done", False))
                    break
            _atomic_write_json(TASKS_FILE, tasks)
    elif cmd == "delete-task" and len(argv) >= 2:
        tid = argv[1].strip()
        with _data_lock():
            tasks = [t for t in _load_tasks() if str(t.get("id", "")) != tid]
            _atomic_write_json(TASKS_FILE, tasks)
    elif cmd == "add-event" and len(argv) >= 4:
        date_key = argv[1].strip()
        raw_time = argv[2].strip()
        raw_title = " ".join(argv[3:]).strip()
        norm_time, clean_title = extract_time_and_title(raw_time, raw_title)
        if date_key and clean_title:
            with _data_lock():
                events = _load_events()
                day_list = list(events.get(date_key, []))
                day_list.append(
                    {
                        "id": uuid.uuid4().hex[:10],
                        "time": norm_time,
                        "title": clean_title,
                        "notified": False,
                        "created_at": int(time.time()),
                    }
                )
                day_list.sort(key=lambda ev: (str(ev.get("time", "")) == "", str(ev.get("time", "")), int(ev.get("created_at", 0))))
                events[date_key] = day_list
                _atomic_write_json(EVENTS_FILE, events)
    elif cmd == "delete-event" and len(argv) >= 3:
        date_key = argv[1].strip()
        eid = argv[2].strip()
        with _data_lock():
            events = _load_events()
            if date_key in events:
                kept = [ev for ev in events[date_key] if str(ev.get("id", "")) != eid]
                if kept:
                    events[date_key] = kept
                else:
                    events.pop(date_key, None)
                _atomic_write_json(EVENTS_FILE, events)
    else:
        print(json.dumps({"error": f"Unknown or invalid command: {cmd}"}))
        return 1

    print(json.dumps(_full_payload()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
