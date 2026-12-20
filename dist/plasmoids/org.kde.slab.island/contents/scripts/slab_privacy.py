#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

__author__ = "Rohan Gadakh"


def _check_pipewire_camera() -> tuple[bool, str]:
    try:
        proc = subprocess.run(
            ["pw-dump"],
            capture_output=True,
            text=True,
            timeout=1.4,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout:
            return False, ""
        nodes = json.loads(proc.stdout)
        if not isinstance(nodes, list):
            return False, ""
        for item in nodes:
            if not isinstance(item, dict):
                continue
            info = item.get("info")
            if not isinstance(info, dict):
                continue
            props = info.get("props")
            if not isinstance(props, dict):
                continue
            mclass = str(props.get("media.class", ""))
            state = str(info.get("state", "")).lower()
            if mclass == "Video/Source" and state == "running":
                app = str(
                    props.get("node.description")
                    or props.get("node.nick")
                    or props.get("node.name")
                    or "Camera"
                )
                return True, app
        return False, ""
    except Exception:
        return False, ""


def _check_proc_v4l2() -> tuple[bool, str]:
    uid = os.getuid()
    v4l_dir = Path("/sys/class/video4linux")
    if not v4l_dir.is_dir():
        return False, ""
    video_devs = {f"/dev/{p.name}" for p in v4l_dir.iterdir() if p.name.startswith("video")}
    if not video_devs:
        return False, ""
    proc_root = Path("/proc")
    for pid_dir in proc_root.iterdir():
        if not pid_dir.name.isdigit():
            continue
        try:
            if pid_dir.stat().st_uid != uid:
                continue
            fd_dir = pid_dir / "fd"
            if not fd_dir.is_dir():
                continue
            for fd_entry in fd_dir.iterdir():
                try:
                    target = os.readlink(fd_entry)
                except OSError:
                    continue
                if target in video_devs:
                    comm = ""
                    try:
                        comm = (pid_dir / "comm").read_text(encoding="utf-8", errors="ignore").strip()
                    except OSError:
                        pass
                    return True, comm or "Camera"
        except OSError:
            continue
    return False, ""


def main() -> int:
    active, app = _check_pipewire_camera()
    if not active:
        active, app = _check_proc_v4l2()
    print(json.dumps({"camera_active": bool(active), "camera_app": str(app)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
