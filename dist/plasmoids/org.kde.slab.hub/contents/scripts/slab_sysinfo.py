#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import pwd
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

__author__ = "Rohan Gadakh"


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


CACHE_DIR = _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache") / "slab-light"
SYSINFO_CACHE = CACHE_DIR / "sysinfo_cache.json"
CPU_SAMPLE_CACHE = CACHE_DIR / "cpu_sample.json"


def _c_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    return env


def _write_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, separators=(",", ":"))
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            tmp_path.unlink()
        except OSError:
            pass
        raise


def _read_json(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _read_os_name() -> str:
    os_release = Path("/etc/os-release")
    if not os_release.is_file():
        return "Linux"
    kv: dict[str, str] = {}
    for line in os_release.read_text(encoding="utf-8", errors="ignore").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip().strip('"')
    name = kv.get("NAME", "").replace(" Linux", "").strip()
    ver = kv.get("VERSION_ID", "").strip()
    if name and ver:
        return f"{name} {ver}"
    pretty = kv.get("PRETTY_NAME", "").strip()
    if pretty:
        return pretty.split("(")[0].strip()
    return "Linux"


def _read_uptime() -> str:
    try:
        raw = Path("/proc/uptime").read_text(encoding="utf-8").split()[0]
        secs = max(0, int(float(raw)))
    except Exception:
        return "0m"
    mins = secs // 60
    hours = mins // 60
    days = hours // 24
    if days > 0:
        return f"{days}d {hours % 24}h"
    if hours > 0:
        return f"{hours}h {mins % 60}m"
    return f"{mins}m"


def _read_desktop_version() -> str:
    candidates = [
        Path("/usr/lib64/qt6/qml/org/kde/plasma/plasmoid/kde-qmlmodule.version"),
        Path("/usr/lib/qt6/qml/org/kde/plasma/plasmoid/kde-qmlmodule.version"),
        *sorted(Path("/usr/lib").glob("*/qt6/qml/org/kde/plasma/plasmoid/kde-qmlmodule.version")),
        Path("/usr/lib64/qt6/qml/org/kde/layershell/kde-qmlmodule.version"),
    ]
    for p in candidates:
        if p.is_file():
            raw = p.read_text(encoding="utf-8", errors="ignore").strip()
            parts = raw.split(".")
            if len(parts) >= 2:
                return f"Plasma {parts[0]}.{parts[1]}"
    if shutil.which("rpm"):
        try:
            res = subprocess.run(["rpm", "-q", "--qf", "%{VERSION}", "plasma-workspace"], capture_output=True, text=True, timeout=2.0, check=False, env=_c_env())
            if res.returncode == 0 and res.stdout.strip():
                parts = res.stdout.strip().split(".")
                if len(parts) >= 2:
                    return f"Plasma {parts[0]}.{parts[1]}"
        except Exception:
            pass
    if shutil.which("dpkg-query"):
        try:
            res = subprocess.run(["dpkg-query", "-W", "-f=${Version}", "plasma-workspace"], capture_output=True, text=True, timeout=2.0, check=False, env=_c_env())
            if res.returncode == 0 and res.stdout.strip():
                ver_raw = res.stdout.strip().split(":")[-1].split("-")[0]
                parts = ver_raw.split(".")
                if len(parts) >= 2:
                    return f"Plasma {parts[0]}.{parts[1]}"
        except Exception:
            pass
    ver = os.environ.get("KDE_SESSION_VERSION", "6")
    return f"Plasma {ver}"


def _read_packages() -> tuple[int, str]:
    if shutil.which("rpm"):
        try:
            res = subprocess.run(["rpm", "-qa"], capture_output=True, text=True, timeout=4.0, check=False, env=_c_env())
            if res.returncode == 0:
                cnt = len([ln for ln in res.stdout.splitlines() if ln.strip()])
                return cnt, f"{cnt:,} rpm"
        except Exception:
            pass
    if shutil.which("pacman"):
        try:
            res = subprocess.run(["pacman", "-Qq"], capture_output=True, text=True, timeout=4.0, check=False, env=_c_env())
            if res.returncode == 0:
                cnt = len([ln for ln in res.stdout.splitlines() if ln.strip()])
                return cnt, f"{cnt:,} pkg"
        except Exception:
            pass
    if shutil.which("dpkg-query"):
        try:
            res = subprocess.run(["dpkg-query", "-f", ".\n", "-W"], capture_output=True, text=True, timeout=4.0, check=False, env=_c_env())
            if res.returncode == 0:
                cnt = len(res.stdout.splitlines())
                return cnt, f"{cnt:,} deb"
        except Exception:
            pass
    return 0, "N/A"


def _get_cached_static() -> dict[str, Any]:
    cached = _read_json(SYSINFO_CACHE)
    if cached and (time.time() - float(cached.get("ts", 0))) < 3600:
        return cached
    pkg_count, pkg_label = _read_packages()
    payload = {
        "os": _read_os_name(),
        "desktop": _read_desktop_version(),
        "packages_count": pkg_count,
        "packages": pkg_label,
        "ts": time.time(),
    }
    _write_atomic(SYSINFO_CACHE, payload)
    return payload


def _find_avatar() -> str:
    home = Path.home()
    for name in (".face.icon", ".face"):
        p = home / name
        if p.is_file():
            return str(p)
    return ""


def get_specs() -> dict[str, Any]:
    pw = pwd.getpwuid(os.getuid())
    user = pw.pw_name or os.environ.get("USER", "user")
    gecos = (pw.pw_gecos or "").split(",")[0].strip()
    full_name = gecos if gecos else user
    host = socket.gethostname().split(".")[0]
    shell_name = Path(os.environ.get("SHELL") or pw.pw_shell or "/bin/bash").name
    static = _get_cached_static()
    return {
        "user": user,
        "full_name": full_name,
        "host": host,
        "os": static.get("os", "Linux"),
        "desktop": static.get("desktop", "Plasma 6"),
        "shell": shell_name,
        "uptime": _read_uptime(),
        "packages": static.get("packages", "N/A"),
        "packages_count": int(static.get("packages_count", 0)),
        "avatar": _find_avatar(),
    }


def _read_cpu_totals() -> tuple[int, int]:
    line = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0]
    nums = [int(x) for x in line.split()[1:9]]
    idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
    total = sum(nums)
    return total, total - idle


def get_meters() -> dict[str, Any]:
    prev = _read_json(CPU_SAMPLE_CACHE)
    t2, a2 = _read_cpu_totals()
    if prev and isinstance(prev.get("total"), int) and isinstance(prev.get("active"), int):
        dt = t2 - prev["total"]
        da = a2 - prev["active"]
        if dt > 0:
            cpu_pct = max(0, min(100, round((da / dt) * 100)))
        else:
            time.sleep(0.05)
            t2, a2 = _read_cpu_totals()
            dt = max(1, t2 - prev["total"])
            da = max(0, a2 - prev["active"])
            cpu_pct = max(0, min(100, round((da / dt) * 100)))
    else:
        time.sleep(0.05)
        t3, a3 = _read_cpu_totals()
        dt = max(1, t3 - t2)
        da = max(0, a3 - a2)
        cpu_pct = max(0, min(100, round((da / dt) * 100)))
        t2, a2 = t3, a3
    _write_atomic(CPU_SAMPLE_CACHE, {"total": t2, "active": a2, "ts": time.time()})

    mem_vals: dict[str, int] = {}
    for ln in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        if ":" in ln:
            k, rest = ln.split(":", 1)
            parts = rest.strip().split()
            if parts:
                mem_vals[k.strip()] = int(parts[0])
    mem_total = max(1, mem_vals.get("MemTotal", 1))
    mem_avail = mem_vals.get("MemAvailable", mem_vals.get("MemFree", 0) + mem_vals.get("Buffers", 0) + mem_vals.get("Cached", 0))
    mem_used = max(0, mem_total - mem_avail)
    ram_pct = max(0, min(100, round((mem_used / mem_total) * 100)))

    st = os.statvfs("/")
    disk_total = max(1, st.f_blocks * st.f_frsize)
    disk_avail = st.f_bavail * st.f_frsize
    disk_used = max(0, (st.f_blocks - st.f_bfree) * st.f_frsize)
    disk_denom = max(1, disk_used + disk_avail)
    disk_pct = max(0, min(100, round((disk_used / disk_denom) * 100)))

    return {
        "cpu": cpu_pct,
        "ram": ram_pct,
        "disk": disk_pct,
        "ram_gb": round(mem_used / (1024 * 1024), 1),
        "ram_total_gb": round(mem_total / (1024 * 1024), 1),
        "disk_gb": round(disk_used / (1024 ** 3), 1),
        "disk_total_gb": round(disk_total / (1024 ** 3), 1),
        "disk_free_gb": round(disk_avail / (1024 ** 3), 1),
        "cpu_freq_ghz": _read_cpu_freq_ghz(),
        "temp_c": _read_cpu_temp_c(),
        "uptime": _read_uptime(),
    }


def _read_cpu_freq_ghz() -> float | None:
    for cand in (
        Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq"),
        Path("/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_cur_freq"),
    ):
        try:
            khz = int(cand.read_text(encoding="utf-8").strip())
            if khz > 0:
                return round(khz / 1000000, 2)
        except Exception:
            pass
    return None


def _read_cpu_temp_c() -> float | None:
    for zone in sorted(Path("/sys/class/thermal").glob("thermal_zone*/temp")):
        try:
            kind_path = zone.parent / "type"
            kind = kind_path.read_text(encoding="utf-8").strip().lower() if kind_path.is_file() else ""
            if kind and not any(k in kind for k in ("cpu", "core", "x86", "soc", "pkg")):
                continue
            millic = int(zone.read_text(encoding="utf-8").strip())
            celsius = millic / 1000.0
            if 20.0 <= celsius <= 120.0:
                return round(celsius, 1)
        except Exception:
            continue
    for cand in sorted(Path("/sys/class/hwmon").glob("hwmon*/temp*_input")):
        try:
            millic = int(cand.read_text(encoding="utf-8").strip())
            celsius = millic / 1000.0
            if 20.0 <= celsius <= 120.0:
                return round(celsius, 1)
        except Exception:
            continue
    return None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--specs", action="store_true")
    parser.add_argument("--meters", action="store_true")
    parser.add_argument("--manifest", default="")
    args = parser.parse_args()
    if args.manifest:
        mp = Path(args.manifest)
        if mp.is_file():
            print(mp.read_text(encoding="utf-8").strip())
        else:
            print('{"widgets":[]}')
        return 0
    if args.meters and not args.specs:
        print(json.dumps(get_meters(), separators=(",", ":")))
        return 0
    if args.specs and not args.meters:
        print(json.dumps(get_specs(), separators=(",", ":")))
        return 0
    print(json.dumps({"specs": get_specs(), "meters": get_meters()}, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
