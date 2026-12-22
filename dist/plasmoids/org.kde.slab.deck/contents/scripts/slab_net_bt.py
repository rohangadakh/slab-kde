#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path
from typing import Any


def _c_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    return env


def _run(cmd: list[str], timeout: float = 4.0) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False, env=_c_env())
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except Exception as exc:
        return 1, "", str(exc)


def _nmcli_args(args: list[str], opts: list[str] | None = None) -> list[str]:
    return ["nmcli", *(opts or []), "--", *list(args)]


def _nmcli(args: list[str], opts: list[str] | None = None, timeout: float = 4.0) -> tuple[int, str, str]:
    return _run(_nmcli_args(args, opts), timeout=timeout)


def _split_nmcli_line(line: str) -> list[str]:
    parts: list[str] = []
    cur: list[str] = []
    esc = False
    for ch in line:
        if esc:
            cur.append(ch)
            esc = False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    return parts


def _qdbus_bin() -> str | None:
    return shutil.which("qdbus6") or shutil.which("qdbus-qt6") or shutil.which("qdbus")


def _night_config_temps() -> tuple[int, int]:
    day_temp, night_temp = 6500, 4500
    cfg_home = os.environ.get("XDG_CONFIG_HOME", "").strip()
    cfg = (Path(cfg_home) if cfg_home else Path.home() / ".config") / "kwinrc"
    try:
        section = ""
        for raw in cfg.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw.strip()
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
                continue
            if section == "NightColor" and "=" in line:
                key, _, val = line.partition("=")
                try:
                    if key.strip() == "DayTemperature":
                        day_temp = int(val.strip())
                    elif key.strip() == "NightTemperature":
                        night_temp = int(val.strip())
                except ValueError:
                    pass
    except Exception:
        pass
    return day_temp, night_temp


def _night_light_state() -> dict[str, Any]:
    day_temp, night_temp = _night_config_temps()
    state: dict[str, Any] = {
        "available": False,
        "running": False,
        "inhibited": False,
        "enabled": False,
        "daylight": True,
        "mode": 1,
        "current_temperature": day_temp,
        "target_temperature": day_temp,
        "day_temperature": day_temp,
        "night_temperature": night_temp,
        "night_light": False,
    }
    qb = _qdbus_bin()
    if not qb:
        return state
    rc, out, _ = _run(
        [qb, "org.kde.KWin", "/org/kde/KWin/NightLight", "org.freedesktop.DBus.Properties.GetAll", "org.kde.KWin.NightLight"],
        timeout=2.0,
    )
    if rc != 0:
        return state

    for line in out.splitlines():
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if key in ("available", "running", "inhibited", "enabled", "daylight"):
            state[key] = val.lower() == "true"
        elif key in ("currentTemperature", "targetTemperature", "mode"):
            try:
                state[{"currentTemperature": "current_temperature", "targetTemperature": "target_temperature", "mode": "mode"}[key]] = int(val)
            except ValueError:
                pass
    state["night_light"] = int(state["current_temperature"]) < int(state["day_temperature"])
    return state


def _get_night_light() -> bool:
    return bool(_night_light_state().get("night_light"))


def _night_state_path() -> Path:
    runtime = os.environ.get("XDG_RUNTIME_DIR", "").strip()
    if runtime:
        return Path(runtime) / "slab-nightlight-state.json"
    state_home = os.environ.get("XDG_STATE_HOME", "").strip()
    base = (Path(state_home) if state_home else Path.home() / ".local" / "state") / "slab-light"
    try:
        base.mkdir(parents=True, exist_ok=True, mode=0o700)
    except OSError:
        pass
    return base / "nightlight-state.json"


def _night_load_state() -> dict[str, Any]:
    try:
        data = json.loads(_night_state_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _night_save_state(data: dict[str, Any]) -> None:
    try:
        path = _night_state_path()
        if data:
            path.write_text(json.dumps(data), encoding="utf-8")
        elif path.exists():
            path.unlink()
    except Exception:
        pass


def cmd_night_toggle() -> dict[str, Any]:
    qb = _qdbus_bin()
    before = _night_light_state()
    if not qb or not before.get("available"):
        return {"ok": False, "error": "KWin NightLight unavailable", **before}
    day_temp = int(before["day_temperature"])
    warm = int(before["current_temperature"]) < day_temp
    saved = _night_load_state()
    ok = False
    err = ""
    if warm:
        if saved.get("preview"):
            rc, _, err = _run([qb, "org.kde.KWin", "/org/kde/KWin/NightLight", "org.kde.KWin.NightLight.stopPreview"], timeout=3.0)
            ok = rc == 0
            if ok:
                saved = {}
        else:
            rc, out, err = _run([qb, "org.kde.KWin", "/org/kde/KWin/NightLight", "org.kde.KWin.NightLight.inhibit"], timeout=3.0)
            if rc == 0:
                try:
                    saved = {"cookie": int(out.strip().splitlines()[0])}
                    ok = True
                except Exception:
                    err = "Inhibit returned no cookie"
    else:
        if saved.get("cookie") is not None:
            rc, _, err = _run([qb, "org.kde.KWin", "/org/kde/KWin/NightLight", "org.kde.KWin.NightLight.uninhibit", str(saved["cookie"])], timeout=3.0)
            ok = rc == 0
            if ok:
                saved = {}
        else:
            target = int(before["night_temperature"])
            rc, _, err = _run([qb, "org.kde.KWin", "/org/kde/KWin/NightLight", "org.kde.KWin.NightLight.preview", str(target)], timeout=3.0)
            ok = rc == 0
            if ok:
                saved = {"preview": True}
    _night_save_state(saved)
    after = _night_light_state()
    return {"ok": ok, "error": err if not ok else "", **after}


def cmd_night_status() -> dict[str, Any]:
    state = _night_light_state()
    return {"ok": bool(state.get("available")), **state}


def _get_power_profile() -> str:
    pp = shutil.which("powerprofilesctl")
    if pp:
        rc, out, _ = _run([pp, "get"], timeout=2.0)
        if rc == 0 and out:
            return out.splitlines()[0].strip()
    qb = _qdbus_bin()
    if qb:
        for svc, path, iface in (
            ("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles", "org.freedesktop.UPower.PowerProfiles"),
            ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles", "net.hadess.PowerProfiles"),
        ):
            rc, out, _ = _run([qb, "--system", svc, path, "org.freedesktop.DBus.Properties.Get", iface, "ActiveProfile"], timeout=2.0)
            if rc == 0 and out.strip():
                return out.splitlines()[0].strip().strip('"')
    sys_prof = Path("/sys/firmware/acpi/platform_profile")
    if sys_prof.is_file():
        try:
            return sys_prof.read_text(encoding="utf-8").strip().strip('"')
        except Exception:
            pass
    return "balanced"


def _get_power_profiles() -> list[str]:
    known = ("power-saver", "balanced", "performance")
    gdb = shutil.which("gdbus")
    if gdb:
        for svc, path, iface in (
            ("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles", "org.freedesktop.UPower.PowerProfiles"),
            ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles", "net.hadess.PowerProfiles"),
        ):
            rc, out, _ = _run(
                [gdb, "call", "--system", "--dest", svc, "--object-path", path, "--method", "org.freedesktop.DBus.Properties.Get", iface, "Profiles"],
                timeout=3.0,
            )
            if rc == 0 and out:
                found = [name for name in re.findall(r"'([a-z\-]+)'", out) if name in known]
                if found:
                    return list(dict.fromkeys(found))
    pp = shutil.which("powerprofilesctl")
    if pp:
        rc, out, _ = _run([pp, "list"], timeout=2.0)
        if rc == 0 and out:
            found = []
            for line in out.splitlines():
                token = line.strip().split()[0].rstrip(":") if line.strip() else ""
                if token in known and token not in found:
                    found.append(token)
            if found:
                return found
    return list(known)


def cmd_power_cycle() -> dict[str, Any]:
    supported = _get_power_profiles()
    order = [name for name in ("balanced", "performance", "power-saver") if name in supported] or supported
    cur = _get_power_profile().lower()
    idx = order.index(cur) if cur in order else 0
    nxt = order[(idx + 1) % len(order)]
    ok = False
    err = ""
    pp = shutil.which("powerprofilesctl")
    if pp:
        rc, _, err = _run([pp, "set", nxt], timeout=3.0)
        ok = rc == 0
    if not ok:
        gdb = shutil.which("gdbus")
        if gdb:
            for svc, path, iface in (
                ("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles", "org.freedesktop.UPower.PowerProfiles"),
                ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles", "net.hadess.PowerProfiles"),
            ):
                rc, _, err = _run(
                    [gdb, "call", "--system", "--dest", svc, "--object-path", path, "--method", "org.freedesktop.DBus.Properties.Set", iface, "ActiveProfile", f"<'{nxt}'>"],
                    timeout=3.0,
                )
                if rc == 0:
                    ok = True
                    break
    return {"ok": ok, "power_profile": _get_power_profile(), "power_profiles": supported, "error": err}


def _get_brightness() -> tuple[bool, int]:
    bl_root = Path("/sys/class/backlight")
    if bl_root.is_dir():
        for dev in sorted(bl_root.iterdir()):
            b_file = dev / "brightness"
            m_file = dev / "max_brightness"
            if b_file.is_file() and m_file.is_file():
                try:
                    cur = int(b_file.read_text(encoding="utf-8").strip())
                    mx = int(m_file.read_text(encoding="utf-8").strip())
                    if mx > 0:
                        return True, max(0, min(100, round((cur / mx) * 100)))
                except Exception:
                    pass
    return False, 100


def _wifi_iface() -> str:
    if not shutil.which("nmcli"):
        return ""
    rc, out, _ = _nmcli(["device", "status"], opts=["-t", "-f", "DEVICE,TYPE"], timeout=3.0)
    if rc != 0:
        return ""
    for line in out.splitlines():
        cols = _split_nmcli_line(line)
        if len(cols) >= 2 and cols[1].strip() == "wifi":
            return cols[0].strip()
    return ""


def _wifi_available() -> bool:
    return bool(_wifi_iface())


def _wifi_radio_enabled() -> bool:
    if not shutil.which("nmcli"):
        return False
    rc, out, _ = _nmcli(["radio", "wifi"], timeout=3.0)
    return rc == 0 and out.strip().lower() == "enabled"


def _saved_wifi_ssids() -> set[str]:
    rc, out, _ = _nmcli(["connection", "show"], opts=["-t", "-f", "NAME,TYPE"], timeout=3.0)
    saved: set[str] = set()
    if rc != 0:
        return saved
    for line in out.splitlines():
        cols = _split_nmcli_line(line)
        if len(cols) >= 2 and "wireless" in cols[1]:
            saved.add(cols[0])
    return saved


def _connection_uuid(ssid: str) -> str:
    rc, out, _ = _nmcli(["connection", "show"], opts=["-t", "-f", "UUID,TYPE"], timeout=3.0)
    if rc != 0:
        return ""
    for line in out.splitlines():
        cols = _split_nmcli_line(line)
        if len(cols) < 2 or "wireless" not in cols[1]:
            continue
        uuid = cols[0].strip()
        rc2, prof_ssid, _ = _nmcli(["connection", "show", "uuid", uuid], opts=["-g", "802-11-wireless.ssid"], timeout=2.0)
        if rc2 == 0 and prof_ssid.strip() == ssid:
            return uuid
    return ""


def _wifi_security(ssid: str) -> str | None:
    rc, out, _ = _nmcli(["dev", "wifi", "list", "--rescan", "no"], opts=["-t", "-f", "SSID,SECURITY"], timeout=4.0)
    if rc != 0:
        return None
    for line in out.splitlines():
        cols = _split_nmcli_line(line)
        if len(cols) >= 2 and cols[0].strip() == ssid:
            return cols[1].strip()
    return None


def _key_mgmt_for(security: str) -> str:
    sec = security.lower()
    if "sae" in sec or ("wpa3" in sec and "wpa2" not in sec):
        return "sae"
    return "wpa-psk"


def _wifi_networks(rescan: bool = False) -> dict[str, Any]:
    available = _wifi_available()
    if not available:
        return {"ok": True, "wifi_available": False, "wifi_enabled": False, "networks": []}
    enabled = _wifi_radio_enabled()
    if not enabled:
        return {"ok": True, "wifi_available": True, "wifi_enabled": False, "networks": []}

    saved = _saved_wifi_ssids()
    rc, out, err = _nmcli(
        ["dev", "wifi", "list", "--rescan", "yes" if rescan else "no"],
        opts=["-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY,ACTIVE"],
        timeout=8.0 if rescan else 4.0,
    )
    if rc != 0:
        return {"ok": False, "wifi_available": True, "wifi_enabled": enabled, "error": err or "nmcli failed", "networks": []}

    by_ssid: dict[str, dict[str, Any]] = {}
    for line in out.splitlines():
        cols = _split_nmcli_line(line)
        if len(cols) < 5:
            continue
        in_use_raw, ssid, sig_raw, sec_raw, active_raw = cols[0], cols[1].strip(), cols[2].strip(), cols[3].strip(), cols[4].strip()
        if not ssid:
            continue
        try:
            sig = int(sig_raw)
        except Exception:
            sig = 0
        in_use = (in_use_raw.strip() == "*") or (active_raw.strip().lower() == "yes")
        secured = bool(sec_raw and sec_raw != "--")
        entry = {
            "ssid": ssid,
            "signal": max(0, min(100, sig)),
            "security": sec_raw if secured else "Open",
            "secured": secured,
            "in_use": in_use,
            "saved": ssid in saved or in_use,
        }
        prev = by_ssid.get(ssid)
        if prev is None:
            by_ssid[ssid] = entry
        else:
            if in_use and not prev["in_use"]:
                by_ssid[ssid] = entry
            elif in_use == prev["in_use"] and entry["signal"] > prev["signal"]:
                by_ssid[ssid] = entry

    networks = sorted(by_ssid.values(), key=lambda x: (not x["in_use"], -x["signal"], x["ssid"].lower()))
    return {"ok": True, "wifi_available": True, "wifi_enabled": True, "networks": networks}


def _parse_bt_devices(raw: str) -> list[tuple[str, str]]:
    res: list[tuple[str, str]] = []
    for line in raw.splitlines():
        m = re.match(r"^Device\s+([0-9A-Fa-f:]{17})\s+(.+)$", line.strip())
        if m:
            res.append((m.group(1).upper(), m.group(2).strip()))
    return res


def _bt_kind_from_meta(icon_hint: str, name: str) -> str:
    low_i = icon_hint.lower()
    low_n = name.lower()
    if "headphone" in low_i or "headset" in low_i or "audio" in low_i or any(k in low_n for k in ("buds", "pod", "head", "wh-", "wf-", "jbl", "sony", "bose", "speaker", "audio")):
        return "audio-headphones"
    if "phone" in low_i or any(k in low_n for k in ("phone", "pixel", "iphone", "galaxy", "oneplus", "xiaomi")):
        return "phone"
    if "mouse" in low_i or "mouse" in low_n or "mx master" in low_n:
        return "input-mouse"
    if "keyboard" in low_i or "keyboard" in low_n or "keychron" in low_n:
        return "input-keyboard"
    if "computer" in low_i or "laptop" in low_n or "desktop" in low_n:
        return "computer"
    return "bluetooth"


def _bt_info_icon(mac: str) -> str:
    rc, out, _ = _run(["bluetoothctl", "info", mac], timeout=2.0)
    if rc != 0:
        return ""
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("Icon:"):
            return s.split(":", 1)[1].strip()
    return ""


def _bt_state() -> tuple[bool, bool]:
    if not shutil.which("bluetoothctl"):
        return False, False
    rc, out, _ = _run(["bluetoothctl", "show"], timeout=3.0)
    if rc != 0 or not out or "No default controller available" in out:
        return False, False
    powered = False
    for line in out.splitlines():
        if line.strip().startswith("Powered:"):
            powered = line.split(":", 1)[1].strip().lower() == "yes"
            break
    return True, powered


def _bt_devices_list() -> dict[str, Any]:
    avail, powered = _bt_state()
    if not avail:
        return {"ok": True, "bt_available": False, "bt_enabled": False, "devices": []}
    if not powered:
        return {"ok": True, "bt_available": True, "bt_enabled": False, "devices": []}

    _, out_all, _ = _run(["bluetoothctl", "devices"], timeout=3.0)
    _, out_paired, _ = _run(["bluetoothctl", "devices", "Paired"], timeout=3.0)
    _, out_conn, _ = _run(["bluetoothctl", "devices", "Connected"], timeout=3.0)

    paired_macs = {mac for mac, _ in _parse_bt_devices(out_paired)}
    conn_macs = {mac for mac, _ in _parse_bt_devices(out_conn)}

    devices: list[dict[str, Any]] = []
    seen: set[str] = set()
    for mac, name in _parse_bt_devices(out_all):
        if mac in seen:
            continue
        seen.add(mac)
        is_paired = mac in paired_macs
        is_conn = mac in conn_macs
        icon_hint = _bt_info_icon(mac) if (is_paired or is_conn) else ""
        devices.append(
            {
                "mac": mac,
                "name": name,
                "kind": _bt_kind_from_meta(icon_hint, name),
                "paired": is_paired,
                "connected": is_conn,
            }
        )

    devices.sort(key=lambda d: (not d["connected"], not d["paired"], d["name"].lower()))
    return {"ok": True, "bt_available": True, "bt_enabled": True, "devices": devices}


def cmd_status() -> dict[str, Any]:
    wifi_available = _wifi_available()
    wifi_en = wifi_available and _wifi_radio_enabled()
    wifi_ssid = ""
    wifi_sig = 0
    if wifi_en:
        rc, out, _ = _nmcli(["dev", "wifi", "list", "--rescan", "no"], opts=["-t", "-f", "IN-USE,SSID,SIGNAL"], timeout=3.0)
        if rc == 0:
            for line in out.splitlines():
                cols = _split_nmcli_line(line)
                if len(cols) >= 3 and cols[0].strip() == "*":
                    wifi_ssid = cols[1].strip()
                    try:
                        wifi_sig = int(cols[2].strip())
                    except Exception:
                        wifi_sig = 0
                    break

    bt_avail, bt_en = _bt_state()
    bt_conn_names: list[str] = []
    if bt_avail and bt_en:
        _, out_conn, _ = _run(["bluetoothctl", "devices", "Connected"], timeout=2.5)
        bt_conn_names = [name for _, name in _parse_bt_devices(out_conn)]

    bright_avail, bright_pct = _get_brightness()
    return {
        "ok": True,
        "wifi_available": wifi_available,
        "wifi_enabled": wifi_en,
        "wifi_connected": bool(wifi_en and wifi_ssid),
        "wifi_ssid": wifi_ssid,
        "wifi_signal": wifi_sig,
        "bt_available": bt_avail,
        "bt_enabled": bt_en,
        "bt_connected_count": len(bt_conn_names),
        "bt_connected_name": bt_conn_names[0] if bt_conn_names else "",
        "night_light": _get_night_light(),
        "power_profile": _get_power_profile(),
        "power_profiles": _get_power_profiles(),
        "brightness_available": bright_avail,
        "brightness": bright_pct,
    }


def cmd_wifi_toggle(state: str = "") -> dict[str, Any]:
    if not _wifi_available():
        return {"ok": False, "wifi_available": False, "wifi_enabled": False, "error": "No Wi-Fi adapter"}
    cur = _wifi_radio_enabled()
    target = state if state in ("on", "off") else ("off" if cur else "on")
    rc, _, err = _nmcli(["radio", "wifi", target], timeout=4.0)
    return {"ok": rc == 0, "wifi_available": True, "wifi_enabled": _wifi_radio_enabled(), "error": err}


def cmd_wifi_connect(ssid: str) -> dict[str, Any]:
    if not _wifi_available():
        return {"ok": False, "wifi_available": False, "error": "No Wi-Fi adapter"}
    if not _wifi_radio_enabled():
        _nmcli(["radio", "wifi", "on"], timeout=4.0)
    iface = _wifi_iface()
    uuid = _connection_uuid(ssid)
    if uuid:
        args = ["connection", "up", "uuid", uuid]
        if iface:
            args += ["ifname", iface]
        rc, out, err = _nmcli(args, timeout=25.0)
    else:
        args = ["device", "wifi", "connect", ssid]
        if iface:
            args += ["ifname", iface]
        rc, out, err = _nmcli(args, timeout=25.0)
    msg = (err or out).lower()
    need_pw = rc != 0 and any(k in msg for k in ("password", "secrets", "802-11-wireless-security", "psk"))
    return {"ok": rc == 0, "need_password": need_pw, "error": err or out}


def _prompt_password(ssid: str) -> tuple[bool, bool, str]:
    env = os.environ.copy()
    if not env.get("WAYLAND_DISPLAY") and not env.get("DISPLAY"):
        return False, False, ""
    kdialog = shutil.which("kdialog")
    if kdialog:
        try:
            proc = subprocess.run(
                [kdialog, "--title", "Wi-Fi Password", "--password", f"Password for {ssid}"],
                capture_output=True,
                text=True,
                timeout=180.0,
                check=False,
                env=env,
            )
            if proc.returncode == 0:
                return True, False, proc.stdout.rstrip("\n")
            return False, True, ""
        except Exception:
            pass
    zenity = shutil.which("zenity")
    if zenity:
        try:
            proc = subprocess.run(
                [zenity, "--password", "--title=Wi-Fi Password", f"--text=Password for {ssid}"],
                capture_output=True,
                text=True,
                timeout=180.0,
                check=False,
                env=env,
            )
            if proc.returncode == 0:
                return True, False, proc.stdout.rstrip("\n")
            return False, True, ""
        except Exception:
            pass
    return False, False, ""


def _secret_dir() -> Path | None:
    runtime = os.environ.get("XDG_RUNTIME_DIR", "").strip()
    cache_home = os.environ.get("XDG_CACHE_HOME", "").strip() or str(Path.home() / ".cache")
    candidates: list[Path] = []
    if runtime:
        candidates.append(Path(runtime) / "slab-light" / "wifi")
    candidates.append(Path(cache_home) / "slab-light" / "wifi")
    for cand in candidates:
        try:
            cand.mkdir(parents=True, exist_ok=True, mode=0o700)
            st = os.lstat(cand)
        except OSError:
            continue
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid():
            continue
        try:
            os.chmod(cand, 0o700)
        except OSError:
            pass
        return cand
    return None


def _activate_with_password(uuid: str, password: str, iface: str = "") -> tuple[bool, str]:
    sec_dir = _secret_dir()
    fd, sec_name = tempfile.mkstemp(dir=str(sec_dir) if sec_dir else None, prefix=".wifi-", suffix=".sec")
    sec_path = Path(sec_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("802-11-wireless-security.psk:" + password + "\n")
            fh.flush()
        args = ["connection", "up", "uuid", uuid]
        if iface:
            args += ["ifname", iface]
        args += ["passwd-file", str(sec_path)]
        rc, out, err = _nmcli(args, timeout=30.0)
        return rc == 0, (err or out)
    finally:
        try:
            sec_path.unlink()
        except OSError:
            pass


def cmd_wifi_connect_prompt(ssid: str) -> dict[str, Any]:
    if not _wifi_available():
        return {"ok": False, "wifi_available": False, "error": "No Wi-Fi adapter"}
    if not _wifi_radio_enabled():
        _nmcli(["radio", "wifi", "on"], timeout=4.0)

    iface = _wifi_iface()
    uuid = _connection_uuid(ssid)
    security = _wifi_security(ssid)
    secret_error = ("password", "secrets", "802-11-wireless-security", "psk", "key")

    if uuid:
        args = ["connection", "up", "uuid", uuid]
        if iface:
            args += ["ifname", iface]
        rc, out, err = _nmcli(args, timeout=25.0)
        if rc == 0:
            return {"ok": True, "ssid": ssid, "prompted": False}
        msg = (err or out).lower()
        if not any(k in msg for k in secret_error):
            return {"ok": False, "ssid": ssid, "error": err or out}
    elif security is None or security in ("", "--", "Open"):
        args = ["device", "wifi", "connect", ssid]
        if iface:
            args += ["ifname", iface]
        rc, out, err = _nmcli(args, timeout=25.0)
        if rc == 0:
            return {"ok": True, "ssid": ssid, "prompted": False}
        msg = (err or out).lower()
        if not any(k in msg for k in secret_error):
            return {"ok": False, "ssid": ssid, "error": err or out}

    prompted, cancelled, password = _prompt_password(ssid)
    if cancelled:
        return {"ok": False, "ssid": ssid, "cancelled": True}
    if not prompted:
        return {"ok": False, "ssid": ssid, "error": "Install kdialog or zenity to enter a Wi-Fi password."}
    if not password:
        return {"ok": False, "ssid": ssid, "error": "Password required"}

    if not uuid:
        if not iface:
            return {"ok": False, "ssid": ssid, "error": "No Wi-Fi adapter"}
        rc, out, err = _nmcli(["connection", "add", "type", "wifi", "con-name", ssid, "ifname", iface, "ssid", ssid], timeout=10.0)
        if rc != 0:
            return {"ok": False, "ssid": ssid, "error": err or out}
        uuid = _connection_uuid(ssid)
        if not uuid:
            return {"ok": False, "ssid": ssid, "error": "Failed to create Wi-Fi profile"}
        _nmcli(["connection", "modify", "uuid", uuid, "wifi-sec.key-mgmt", _key_mgmt_for(security or "")], timeout=10.0)

    ok, info = _activate_with_password(uuid, password, iface)
    return {"ok": ok, "ssid": ssid, "prompted": True, "error": "" if ok else info}


def cmd_wifi_disconnect(ssid: str) -> dict[str, Any]:
    uuid = _connection_uuid(ssid)
    if uuid:
        rc, out, err = _nmcli(["connection", "down", "uuid", uuid], timeout=8.0)
    else:
        iface = _wifi_iface()
        if not iface:
            return {"ok": False, "error": "No Wi-Fi adapter"}
        rc, out, err = _nmcli(["device", "disconnect", iface], timeout=8.0)
    return {"ok": rc == 0, "error": err or out}


def cmd_bt_toggle(state: str = "") -> dict[str, Any]:
    avail, powered = _bt_state()
    target = state if state in ("on", "off") else ("off" if powered else "on")
    if target == "on":
        _run(["rfkill", "unblock", "bluetooth"], timeout=3.0)
    avail, powered = _bt_state()
    if not avail:
        return {"ok": False, "bt_available": False, "bt_enabled": False, "error": "No Bluetooth controller"}
    rc, _, err = _run(["bluetoothctl", "power", target], timeout=4.0)
    _, new_powered = _bt_state()
    return {"ok": rc == 0, "bt_available": True, "bt_enabled": new_powered, "error": err}


def cmd_bt_scan() -> dict[str, Any]:
    avail, powered = _bt_state()
    if avail and powered:
        _run(["bluetoothctl", "--timeout", "4", "scan", "on"], timeout=6.0)
    return _bt_devices_list()


def cmd_bt_scan_stop() -> dict[str, Any]:
    avail, powered = _bt_state()
    if avail and powered:
        rc, _, err = _run(["bluetoothctl", "scan", "off"], timeout=3.0)
        return {"ok": rc == 0, "error": err}
    return {"ok": True, "error": ""}


def cmd_bt_connect(mac: str) -> dict[str, Any]:
    rc, out, err = _run(["bluetoothctl", "connect", mac], timeout=10.0)
    return {"ok": rc == 0, "error": err or out}


def cmd_bt_disconnect(mac: str) -> dict[str, Any]:
    rc, out, err = _run(["bluetoothctl", "disconnect", mac], timeout=6.0)
    return {"ok": rc == 0, "error": err or out}


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("wifi-list")
    sub.add_parser("wifi-rescan")
    wt = sub.add_parser("wifi-toggle")
    wt.add_argument("state", nargs="?", default="")
    wc = sub.add_parser("wifi-connect")
    wc.add_argument("ssid")
    wcp = sub.add_parser("wifi-connect-prompt")
    wcp.add_argument("ssid")
    wd = sub.add_parser("wifi-disconnect")
    wd.add_argument("ssid")
    sub.add_parser("bt-list")
    bt = sub.add_parser("bt-toggle")
    bt.add_argument("state", nargs="?", default="")
    sub.add_parser("bt-scan")
    sub.add_parser("bt-scan-stop")
    bc = sub.add_parser("bt-connect")
    bc.add_argument("mac")
    bd = sub.add_parser("bt-disconnect")
    bd.add_argument("mac")
    sub.add_parser("power-cycle")
    sub.add_parser("night-toggle")
    sub.add_parser("night-status")

    args = parser.parse_args()
    if args.cmd == "status":
        res = cmd_status()
    elif args.cmd == "wifi-list":
        res = _wifi_networks(rescan=False)
    elif args.cmd == "wifi-rescan":
        res = _wifi_networks(rescan=True)
    elif args.cmd == "wifi-toggle":
        res = cmd_wifi_toggle(args.state)
    elif args.cmd == "wifi-connect":
        res = cmd_wifi_connect(args.ssid)
    elif args.cmd == "wifi-connect-prompt":
        res = cmd_wifi_connect_prompt(args.ssid)
    elif args.cmd == "wifi-disconnect":
        res = cmd_wifi_disconnect(args.ssid)
    elif args.cmd == "bt-list":
        res = _bt_devices_list()
    elif args.cmd == "bt-toggle":
        res = cmd_bt_toggle(args.state)
    elif args.cmd == "bt-scan":
        res = cmd_bt_scan()
    elif args.cmd == "bt-scan-stop":
        res = cmd_bt_scan_stop()
    elif args.cmd == "bt-connect":
        res = cmd_bt_connect(args.mac)
    elif args.cmd == "bt-disconnect":
        res = cmd_bt_disconnect(args.mac)
    elif args.cmd == "power-cycle":
        res = cmd_power_cycle()
    elif args.cmd == "night-toggle":
        res = cmd_night_toggle()
    elif args.cmd == "night-status":
        res = cmd_night_status()
    else:
        res = {"ok": False, "error": "Unknown command"}

    print(json.dumps(res, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
