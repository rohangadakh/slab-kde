#!/usr/bin/env python3
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import fcntl
import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Iterator

__author__ = "Rohan Gadakh"


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


STATE_DIR = _xdg_dir("XDG_STATE_HOME", Path.home() / ".local" / "state") / "slab-light"
STATE_FILE = STATE_DIR / "timer_state.json"
LOCK_FILE = STATE_DIR / ".timer.lock"

DEFAULT_STATE: dict[str, Any] = {
    "updated_ms": 0,
    "mode": "stopwatch",
    "running": False,
    "sw_accum_ms": 0,
    "sw_started_ms": 0,
    "sw_laps": [],
    "timer_total_sec": 1500,
    "timer_remaining_sec": 1500,
    "timer_end_ms": 0,
    "timer_preset_min": 25,
    "notified_end_ms": 0,
}


def _now_ms() -> int:
    return int(time.time() * 1000)


@contextmanager
def _state_lock() -> Iterator[None]:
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


def _atomic_write(data: dict[str, Any]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(STATE_DIR), prefix=".timer_state.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, separators=(",", ":"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, STATE_FILE)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


_CORRUPT_BACKUPS: list[str] = []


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


def load_state() -> dict[str, Any]:
    data = dict(DEFAULT_STATE)
    if STATE_FILE.is_file():
        try:
            raw = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for key in DEFAULT_STATE:
                    if key in raw:
                        data[key] = raw[key]
            else:
                _preserve_corrupt(STATE_FILE)
        except Exception:
            _preserve_corrupt(STATE_FILE)
    return data


def derive(state: dict[str, Any], now: int) -> dict[str, Any]:
    out = dict(state)
    out["now_ms"] = now
    running = bool(state.get("running"))
    started = int(state.get("sw_started_ms") or 0)
    accum = int(state.get("sw_accum_ms") or 0)
    sw_elapsed = accum + (max(0, now - started) if running and started > 0 and state.get("mode") == "stopwatch" else 0)
    out["sw_elapsed_ms"] = sw_elapsed
    end_ms = int(state.get("timer_end_ms") or 0)
    remaining = int(state.get("timer_remaining_sec") or 0)
    if running and state.get("mode") == "timer" and end_ms > 0:
        remaining = max(0, int(round((end_ms - now) / 1000.0)))
    out["timer_live_remaining_sec"] = remaining
    due = running and state.get("mode") == "timer" and end_ms > 0 and now >= end_ms
    out["due_end_ms"] = end_ms if due and int(state.get("notified_end_ms") or 0) != end_ms else 0
    return out


def _mutate(fn) -> dict[str, Any]:
    with _state_lock():
        state = load_state()
        fn(state)
        state["updated_ms"] = _now_ms()
        _atomic_write(state)
        return derive(state, _now_ms())


def _fmt_clock(ms: int) -> str:
    total = max(0, int(ms // 1000))
    return f"{total // 60:02d}:{total % 60:02d}"


def cmd_get() -> dict[str, Any]:
    with _state_lock():
        state = load_state()
        now = _now_ms()
        out = derive(state, now)
        out["ok"] = True
        out["sw_display"] = _fmt_clock(out["sw_elapsed_ms"])
        out["timer_display"] = _fmt_clock(int(out["timer_live_remaining_sec"]) * 1000)
        out["lap_count"] = len(state.get("sw_laps") or [])
        return out


def cmd_start_sw(s: dict[str, Any]) -> None:
    if s.get("running") and s.get("mode") == "stopwatch" and int(s.get("sw_started_ms") or 0) > 0:
        return
    s["mode"] = "stopwatch"
    s["running"] = True
    s["sw_started_ms"] = _now_ms()


def cmd_pause_sw(s: dict[str, Any]) -> None:
    if s.get("mode") == "stopwatch" and s.get("running"):
        started = int(s.get("sw_started_ms") or 0)
        s["sw_accum_ms"] = int(s.get("sw_accum_ms") or 0) + max(0, _now_ms() - started)
        s["sw_started_ms"] = 0
    s["running"] = False


def cmd_lap_sw(s: dict[str, Any]) -> None:
    if s.get("mode") != "stopwatch" or not s.get("running"):
        return
    now = _now_ms()
    total = int(s.get("sw_accum_ms") or 0) + max(0, now - int(s.get("sw_started_ms") or 0))
    laps = list(s.get("sw_laps") or [])
    prev = int(laps[-1].get("total", 0)) if laps else 0
    laps.append({"total": total, "split": total - prev})
    s["sw_laps"] = laps


def cmd_reset_sw(s: dict[str, Any]) -> None:
    s["sw_accum_ms"] = 0
    s["sw_started_ms"] = 0
    s["sw_laps"] = []
    if s.get("mode") == "stopwatch":
        s["running"] = False


def cmd_set_mode(s: dict[str, Any], mode: str) -> None:
    s["mode"] = mode
    s["running"] = False
    s["sw_started_ms"] = 0
    s["timer_end_ms"] = 0


def cmd_set_preset(s: dict[str, Any], minutes: int) -> None:
    minutes = max(1, int(minutes))
    s["timer_preset_min"] = minutes
    s["timer_total_sec"] = minutes * 60
    s["timer_remaining_sec"] = minutes * 60
    s["timer_end_ms"] = 0
    s["running"] = False


def cmd_start_tmr(s: dict[str, Any]) -> None:
    remaining = int(s.get("timer_remaining_sec") or 0)
    if remaining <= 0:
        remaining = int(s.get("timer_preset_min") or 25) * 60
        s["timer_remaining_sec"] = remaining
        s["timer_total_sec"] = remaining
    s["mode"] = "timer"
    s["running"] = True
    s["timer_end_ms"] = _now_ms() + remaining * 1000
    s["notified_end_ms"] = 0


def cmd_pause_tmr(s: dict[str, Any]) -> None:
    if s.get("mode") == "timer" and s.get("running"):
        end_ms = int(s.get("timer_end_ms") or 0)
        s["timer_remaining_sec"] = max(0, int(round((end_ms - _now_ms()) / 1000.0)))
        s["timer_end_ms"] = 0
    s["running"] = False


def cmd_reset_tmr(s: dict[str, Any]) -> None:
    s["timer_remaining_sec"] = int(s.get("timer_preset_min") or 25) * 60
    s["timer_total_sec"] = int(s.get("timer_preset_min") or 25) * 60
    s["timer_end_ms"] = 0
    s["notified_end_ms"] = 0
    if s.get("mode") == "timer":
        s["running"] = False


def cmd_mark_notified(s: dict[str, Any], end_ms: int) -> bool:
    claimed = int(s.get("notified_end_ms") or 0) != end_ms and int(s.get("timer_end_ms") or 0) == end_ms
    if claimed:
        s["notified_end_ms"] = end_ms
        s["running"] = False
        s["timer_remaining_sec"] = 0
    return claimed


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "get"
    if cmd == "get":
        print(json.dumps(cmd_get(), separators=(",", ":")))
        return 0
    actions = {
        "start-sw": lambda s: cmd_start_sw(s),
        "pause-sw": lambda s: cmd_pause_sw(s),
        "lap-sw": lambda s: cmd_lap_sw(s),
        "reset-sw": lambda s: cmd_reset_sw(s),
        "start-tmr": lambda s: cmd_start_tmr(s),
        "pause-tmr": lambda s: cmd_pause_tmr(s),
        "reset-tmr": lambda s: cmd_reset_tmr(s),
    }
    if cmd in actions:
        out = _mutate(actions[cmd])
        out["ok"] = True
        print(json.dumps(out, separators=(",", ":")))
        return 0
    if cmd == "set-mode" and len(argv) >= 2 and argv[1] in ("stopwatch", "timer"):
        out = _mutate(lambda s: cmd_set_mode(s, argv[1]))
        out["ok"] = True
        print(json.dumps(out, separators=(",", ":")))
        return 0
    if cmd == "set-preset" and len(argv) >= 2:
        try:
            minutes = int(argv[1])
        except ValueError:
            minutes = 25
        out = _mutate(lambda s: cmd_set_preset(s, minutes))
        out["ok"] = True
        print(json.dumps(out, separators=(",", ":")))
        return 0
    if cmd == "mark-notified" and len(argv) >= 2:
        try:
            end_ms = int(argv[1])
        except ValueError:
            end_ms = 0
        claimed = False
        with _state_lock():
            state = load_state()
            claimed = cmd_mark_notified(state, end_ms)
            state["updated_ms"] = _now_ms()
            _atomic_write(state)
        print(json.dumps({"ok": True, "claimed": claimed, "end_ms": end_ms}, separators=(",", ":")))
        return 0
    print(json.dumps({"ok": False, "error": f"unknown command: {cmd}"}, separators=(",", ":")))
    return 2


if __name__ == "__main__":
    raise SystemExit(main(__import__("sys").argv[1:]))
