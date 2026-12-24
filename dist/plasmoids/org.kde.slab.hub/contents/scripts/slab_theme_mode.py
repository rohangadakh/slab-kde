#!/usr/bin/env python3
from __future__ import annotations

import configparser
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import unquote

__author__ = "Rohan Gadakh"

MODES = ("light", "dark")
SLAB_LIGHT_NAMES = ("slab-light-studio-4k.png", "slab-light-editorial-4k.png")
SLAB_DARK_NAMES = ("slab-dark-studio-4k.png", "slab-dark-editorial-4k.png")


def _state_dir() -> Path:
    raw = os.environ.get("XDG_STATE_HOME", "").strip()
    base = Path(raw) if raw else Path.home() / ".local" / "state"
    return base / "slab-light"


def _state_path() -> Path:
    return _state_dir() / "theme_mode.json"


def get_mode() -> str:
    path = _state_path()
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            mode = str(data.get("mode", "")).strip().lower()
            if mode in MODES:
                return mode
        except Exception:
            return "light"
    return "light"


def _write_mode(mode: str) -> None:
    directory = _state_dir()
    directory.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".theme_mode.", suffix=".tmp", dir=str(directory))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps({"mode": mode}) + "\n")
        os.replace(tmp_name, _state_path())
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _c_env() -> dict[str, str]:
    env = os.environ.copy()
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    return env


def _run(cmd: list[str], dry_run: bool, switched: list[str], label: str, timeout: float = 3.0) -> None:
    if dry_run:
        switched.append(f"{label}:planned")
        return
    if not cmd or shutil.which(cmd[0]) is None:
        switched.append(f"{label}:skipped")
        return
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False, env=_c_env())
        switched.append(f"{label}:{'ok' if proc.returncode == 0 else 'skipped'}")
    except Exception:
        switched.append(f"{label}:skipped")


def _kwrite(file_name: str, group: str, key: str, value: str, dry_run: bool, switched: list[str], label: str) -> None:
    binary = shutil.which("kwriteconfig6") or shutil.which("kwriteconfig5")
    if binary is None:
        switched.append(f"{label}:skipped")
        return
    _run([binary, "--file", file_name, "--group", group, "--key", key, value], dry_run, switched, label)


def _notify_icon_change(dry_run: bool, switched: list[str]) -> None:
    binary = shutil.which("dbus-send")
    if binary is None:
        switched.append("icon-notify:skipped")
        return
    if dry_run:
        switched.append("icon-notify:planned")
        return
    ok = True
    for group in range(6):
        try:
            proc = subprocess.run(
                [binary, "--session", "--type=signal", "/KIconLoader", "org.kde.KIconLoader.iconChanged", f"int32:{group}"],
                capture_output=True,
                text=True,
                timeout=3.0,
                check=False,
                env=_c_env(),
            )
            ok = ok and proc.returncode == 0
        except Exception:
            ok = False
    switched.append("icon-notify:ok" if ok else "icon-notify:skipped")


def _qdbus_bin() -> str | None:
    return shutil.which("qdbus6") or shutil.which("qdbus-qt6") or shutil.which("qdbus")


def _active_wallpaper_refs() -> list[str]:
    raw_home = os.environ.get("XDG_CONFIG_HOME", "").strip()
    cfg_path = (Path(raw_home) if raw_home else Path.home() / ".config") / "plasma-org.kde.plasma.desktop-appletsrc"
    refs: list[str] = []
    if not cfg_path.is_file():
        return refs
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    try:
        parser.read(cfg_path, encoding="utf-8")
    except Exception:
        return refs
    import re

    pattern = re.compile(r"^\[Containments\]\[\d+\]\[Wallpaper\]\[org\.kde\.image\]\[General\]$")
    for section in parser.sections():
        normalized = section if section.startswith("[") else "[" + section
        if not normalized.endswith("]"):
            normalized += "]"
        if not pattern.match(normalized):
            continue
        if not parser.has_option(section, "Image"):
            continue
        for part in str(parser.get(section, "Image")).split(","):
            val = part.strip()
            if val.startswith("file://"):
                val = unquote(val[7:])
            if val and val not in refs:
                refs.append(val)
    return refs


def classify_wallpaper(ref: str) -> str:
    lowered = ref.lower()
    name = Path(ref).name.lower()
    if name in SLAB_DARK_NAMES or "slab-dark" in lowered or "slabdark" in lowered:
        return "dark"
    if name in SLAB_LIGHT_NAMES or "slablight" in lowered or "slab-light" in lowered:
        return "light"
    return "custom"


def _wallpaper_candidates(target: str) -> list[Path]:
    names = SLAB_DARK_NAMES if target == "dark" else SLAB_LIGHT_NAMES
    pkg = "SlabDark" if target == "dark" else "SlabLight"
    slug = "slab-dark" if target == "dark" else "slab-light"
    data_home = Path(os.environ.get("XDG_DATA_HOME", "").strip() or Path.home() / ".local" / "share")
    candidates: list[Path] = []
    for base in (data_home / "wallpapers" / pkg, data_home / "wallpapers" / slug):
        for name in names:
            candidates.append(base / name)
        for name in names:
            candidates.append(base / "contents" / "images" / name)
    script_path = Path(__file__).resolve()
    for parent in script_path.parents:
        for rel in (Path("dist") / "wallpapers" / pkg, Path("dist") / "wallpapers" / slug, Path("wallpapers") / pkg):
            base = parent / rel
            for name in names:
                candidates.append(base / name)
            candidates.append(base / "contents" / "images" / ("1920x1080.png" if target == "dark" else "1920x1080.png"))
    found: list[Path] = []
    seen: set[str] = set()
    for cand in candidates:
        key = str(cand)
        if key in seen:
            continue
        seen.add(key)
        if cand.is_file():
            found.append(cand)
    return found


def _swap_wallpaper(target: str, dry_run: bool, switched: list[str]) -> None:
    refs = _active_wallpaper_refs()
    if not refs:
        switched.append("wallpaper:skipped")
        return
    current = classify_wallpaper(refs[0])
    if current == "custom" or current == target:
        switched.append("wallpaper:kept")
        return
    candidates = _wallpaper_candidates(target)
    if not candidates:
        switched.append("wallpaper:skipped")
        return
    dest = str(candidates[0])
    if dry_run:
        switched.append("wallpaper:planned")
        return
    binary = shutil.which("plasma-apply-wallpaperimage")
    if binary is not None:
        try:
            proc = subprocess.run([binary, dest], capture_output=True, text=True, timeout=3.0, check=False, env=_c_env())
            if proc.returncode == 0:
                switched.append("wallpaper:ok")
                return
        except Exception:
            pass
    qdbus = _qdbus_bin()
    if qdbus is not None:
        uri = Path(dest).resolve().as_uri()
        js = (
            "var allDesktops = desktops();"
            "for (var i = 0; i < allDesktops.length; i++) {"
            "  var d = allDesktops[i];"
            "  d.wallpaperPlugin = 'org.kde.image';"
            "  d.currentConfigGroup = ['Wallpaper', 'org.kde.image', 'General'];"
            "  d.writeConfig('Image', " + json.dumps(uri) + ");"
            "}"
        )
        try:
            proc = subprocess.run(
                [qdbus, "org.kde.plasmashell", "/PlasmaShell", "org.kde.PlasmaShell.evaluateScript", js],
                capture_output=True,
                text=True,
                timeout=3.0,
                check=False,
                env=_c_env(),
            )
            switched.append("wallpaper:ok" if proc.returncode == 0 else "wallpaper:skipped")
            return
        except Exception:
            pass
    switched.append("wallpaper:skipped")


def _kvantum_config(target: str, dry_run: bool, switched: list[str], label: str) -> None:
    theme = "SlabDark" if target == "dark" else "SlabLight"
    if dry_run:
        switched.append(f"{label}:planned")
        return
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    cfg_path = (Path(raw) if raw else Path.home() / ".config") / "Kvantum" / "kvantum.kvconfig"
    try:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.optionxform = str
        if cfg_path.is_file():
            parser.read(cfg_path, encoding="utf-8")
        if not parser.has_section("General"):
            parser.add_section("General")
        parser.set("General", "theme", theme)
        with open(cfg_path, "w", encoding="utf-8", newline="\n") as handle:
            parser.write(handle)
        switched.append(f"{label}:ok")
    except Exception:
        switched.append(f"{label}:skipped")


def _konsole_profile(target: str, dry_run: bool, switched: list[str]) -> None:
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    cfg_path = (Path(raw) if raw else Path.home() / ".config") / "konsolerc"
    wanted = "Slab Dark.profile" if target == "dark" else "Slab Light.profile"
    if dry_run:
        switched.append("konsole:planned")
        return
    if not cfg_path.is_file():
        switched.append("konsole:skipped")
        return
    try:
        binary = shutil.which("kwriteconfig6") or shutil.which("kwriteconfig5")
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.optionxform = str
        parser.read(cfg_path, encoding="utf-8")
        if parser.has_section("UiSettings"):
            cur_ui_cs = parser.get("UiSettings", "ColorScheme", fallback="").strip()
            if cur_ui_cs in ("SlabLight", "SlabDark") and binary is not None:
                _run([binary, "--file", "konsolerc", "--group", "UiSettings", "--key", "ColorScheme", "--delete"], dry_run, switched, "konsole-ui-colorscheme")
        text = cfg_path.read_text(encoding="utf-8", errors="ignore")
        if not any(name in text for name in ("Slab Dark.profile", "Slab Light.profile", "SlabDark.profile", "SlabLight.profile")):
            switched.append("konsole:skipped")
            return
        if binary is None:
            switched.append("konsole:skipped")
            return
        _run([binary, "--file", "konsolerc", "--group", "Desktop Entry", "--key", "DefaultProfile", wanted], False, switched, "konsole")
    except Exception:
        switched.append("konsole:skipped")


import re

_GTK_MARKER_RE = re.compile(
    r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/.*?/\* END SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/[ \t]*\r?\n?",
    re.S,
)
_GTK_COLORS_IMPORT_RE = re.compile(
    r"""^[ \t]*@import\s+(?:url\(\s*(['"]?)colors\.css\1\s*\)|(['"])colors\.css\2)\s*;[ \t]*$""",
    re.M,
)
_GTK_RAW_SLAB_START = "@define-color window_bg_color "
_GTK_RAW_SLAB_END_RE = re.compile(r"scrollbar slider:hover\s*\{[^}]*\}[ \t]*\r?\n?", re.S)


def _gtk_is_raw_slab_css(content: str) -> bool:
    return (
        "@define-color headerbar_bg_color #FFE066;" in content
        and ".sidebar, placessidebar {" in content
        and "entry:focus, searchentry:focus {" in content
    )


def _gtk_has_slab_override(content: str) -> bool:
    return bool(_GTK_MARKER_RE.search(content)) or _gtk_is_raw_slab_css(content)


def _gtk_strip_raw_slab(content: str) -> str:
    start = content.find(_GTK_RAW_SLAB_START)
    if start < 0:
        return content
    end_match = _GTK_RAW_SLAB_END_RE.search(content, start)
    if end_match is None:
        return content
    return content[:start] + content[end_match.end() :]


def _gtk_upsert_override(content: str, target: str, *, include_colors_import: bool = False) -> str:
    slug = "slab-dark" if target == "dark" else "slab-light"
    normalized = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", content.replace("\r\n", "\n"))
    cleaned = _GTK_MARKER_RE.sub("", normalized)
    if _gtk_is_raw_slab_css(cleaned):
        cleaned = _gtk_strip_raw_slab(cleaned)
    colors_line = ""
    colors_match = _GTK_COLORS_IMPORT_RE.search(cleaned)
    if colors_match is not None:
        colors_line = colors_match.group(0).strip()
        cleaned = _GTK_COLORS_IMPORT_RE.sub("", cleaned)
    elif include_colors_import:
        colors_line = "@import 'colors.css';"
    block = "\n".join(
        [
            "/* BEGIN SLAB OVERRIDE */",
            f'@import url("{slug}-override.css");',
            "/* END SLAB OVERRIDE */",
        ]
    )
    user_imports: list[str] = []
    body_lines: list[str] = []
    in_header = True
    for line in cleaned.splitlines():
        stripped = line.strip()
        if in_header and not stripped:
            continue
        if in_header and stripped.startswith("@import "):
            user_imports.append(stripped)
            continue
        in_header = False
        body_lines.append(line)
    while body_lines and not body_lines[-1].strip():
        body_lines.pop()
    parts: list[str] = []
    if colors_line:
        parts.append(colors_line)
    parts.append(block)
    if user_imports:
        parts.extend(user_imports)
    out = "\n".join(parts)
    if body_lines:
        out += "\n\n" + "\n".join(body_lines)
    return out + "\n"


def _gtk_find_override_source(mode: str, ver: str, config_home: Path, data_home: Path) -> Path | None:
    slug = "slab-dark" if mode == "dark" else "slab-light"
    candidates = [
        data_home / "slab-light" / "gtk" / f"{slug}-override.css",
    ]
    script_path = Path(__file__).resolve()
    for parent in script_path.parents:
        candidates.append(parent / "extras" / "gtk" / f"{slug}-override.css")
        candidates.append(parent / "dist" / "gtk" / (f"{ver}/gtk.css" if mode == "light" else "gtk-dark.css"))
    candidates.append(config_home / ver / f"{slug}-override.css")
    for cand in candidates:
        if cand.is_file():
            return cand
    return None


def _gtk_css(target: str, dry_run: bool, switched: list[str]) -> None:
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    config_home = Path(raw) if raw else Path.home() / ".config"
    data_home = Path(os.environ.get("XDG_DATA_HOME", "").strip() or Path.home() / ".local" / "share")
    touched = False
    for ver in ("gtk-3.0", "gtk-4.0"):
        gtk_dir = config_home / ver
        css_path = gtk_dir / "gtk.css"
        if not css_path.is_file():
            continue
        try:
            content = css_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if not _gtk_has_slab_override(content):
            continue
        sources = {m: _gtk_find_override_source(m, ver, config_home, data_home) for m in ("light", "dark")}
        if sources[target] is None:
            continue
        if dry_run:
            touched = True
            continue
        try:
            for m, src in sources.items():
                if src is None:
                    continue
                slug_m = "slab-dark" if m == "dark" else "slab-light"
                dst = gtk_dir / f"{slug_m}-override.css"
                if src.resolve() != dst.resolve():
                    payload = src.read_text(encoding="utf-8")
                    if not payload.endswith("\n"):
                        payload += "\n"
                    if not dst.is_file() or dst.read_text(encoding="utf-8", errors="ignore") != payload:
                        fd, tmp_name = tempfile.mkstemp(prefix=".slab-gtk-ovr.", suffix=".tmp", dir=str(gtk_dir))
                        try:
                            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                                handle.write(payload)
                            os.replace(tmp_name, dst)
                        except Exception:
                            try:
                                os.unlink(tmp_name)
                            except OSError:
                                pass
                            raise
            updated = _gtk_upsert_override(content, target, include_colors_import=(gtk_dir / "colors.css").is_file())
            fd, tmp_name = tempfile.mkstemp(prefix=".gtk.", suffix=".tmp", dir=str(gtk_dir))
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                    handle.write(updated)
                os.replace(tmp_name, css_path)
            except Exception:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
            touched = True
        except Exception:
            continue
    if dry_run:
        switched.append("gtk:planned" if touched else "gtk:skipped")
    else:
        switched.append("gtk:ok" if touched else "gtk:skipped")


def _gtk_settings_ini(target: str, dry_run: bool, switched: list[str]) -> None:
    raw = os.environ.get("XDG_CONFIG_HOME", "").strip()
    config_home = Path(raw) if raw else Path.home() / ".config"
    data_home = Path(os.environ.get("XDG_DATA_HOME", "").strip() or Path.home() / ".local" / "share")
    prefer_dark = "true" if target == "dark" else "false"
    gtk_theme = "Breeze-Dark" if target == "dark" else "Breeze"
    icon_theme = "slab-icons-dark" if target == "dark" else "slab-icons-light"
    theme_root_candidates = [Path("/usr/share/themes"), data_home / "themes", Path.home() / ".themes"]
    gtk_theme_exists = any((root / gtk_theme).is_dir() for root in theme_root_candidates)
    for ver in ("gtk-3.0", "gtk-4.0"):
        label = f"gtk-{ver}"
        if dry_run:
            switched.append(f"{label}:planned")
            continue
        ini_path = config_home / ver / "settings.ini"
        try:
            ini_path.parent.mkdir(parents=True, exist_ok=True)
            parser = configparser.ConfigParser(interpolation=None, strict=False)
            parser.optionxform = str
            if ini_path.is_file():
                parser.read(ini_path, encoding="utf-8")
            if not parser.has_section("Settings"):
                parser.add_section("Settings")
            parser.set("Settings", "gtk-application-prefer-dark-theme", prefer_dark)
            if parser.has_option("Settings", "gtk-theme-name") and gtk_theme_exists:
                parser.set("Settings", "gtk-theme-name", gtk_theme)
            if parser.has_option("Settings", "gtk-icon-theme-name"):
                parser.set("Settings", "gtk-icon-theme-name", icon_theme)
            fd, tmp_name = tempfile.mkstemp(prefix=".settings.", suffix=".tmp", dir=str(ini_path.parent))
            try:
                with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
                    parser.write(handle)
                os.replace(tmp_name, ini_path)
            except Exception:
                try:
                    os.unlink(tmp_name)
                except OSError:
                    pass
                raise
            switched.append(f"{label}:ok")
        except Exception:
            switched.append(f"{label}:skipped")
    qdbus = _qdbus_bin()
    if qdbus is not None:
        _run([qdbus, "org.kde.kded6", "/kded", "org.kde.kded6.loadModule", "kde_gtk_config"], dry_run, switched, "gtk-reload")


def _gsettings_sync(target: str, dry_run: bool, switched: list[str]) -> None:
    binary = shutil.which("gsettings")
    if binary is None:
        switched.append("gsettings:planned" if dry_run else "gsettings:skipped")
        return
    if dry_run:
        switched.append("gsettings-color-scheme:planned")
        switched.append("gsettings-gtk-theme:planned")
        switched.append("gsettings-icon-theme:planned")
        return
    try:
        proc = subprocess.run([binary, "list-schemas"], capture_output=True, text=True, timeout=3.0, check=False, env=_c_env())
        if proc.returncode != 0 or "org.gnome.desktop.interface" not in proc.stdout:
            switched.append("gsettings:skipped")
            return
    except Exception:
        switched.append("gsettings:skipped")
        return
    color_scheme = "prefer-dark" if target == "dark" else "prefer-light"
    _run([binary, "set", "org.gnome.desktop.interface", "color-scheme", color_scheme], False, switched, "gsettings-color-scheme")
    data_home = Path(os.environ.get("XDG_DATA_HOME", "").strip() or Path.home() / ".local" / "share")
    theme_candidates = ["Breeze-Dark", "adw-gtk3-dark", "Yaru-dark"] if target == "dark" else ["Breeze", "adw-gtk3", "Yaru"]
    chosen_theme = ""
    for candidate in theme_candidates:
        for root in (Path("/usr/share/themes"), data_home / "themes", Path.home() / ".themes"):
            if (root / candidate).is_dir():
                chosen_theme = candidate
                break
        if chosen_theme:
            break
    if chosen_theme:
        _run([binary, "set", "org.gnome.desktop.interface", "gtk-theme", chosen_theme], False, switched, "gsettings-gtk-theme")
    else:
        switched.append("gsettings-gtk-theme:skipped")
    icon_theme = "slab-icons-dark" if target == "dark" else "slab-icons-light"
    _run([binary, "set", "org.gnome.desktop.interface", "icon-theme", icon_theme], False, switched, "gsettings-icon-theme")


def _restart_portal(dry_run: bool, switched: list[str]) -> None:
    if dry_run:
        switched.append("portal-restart:planned")
        return
    cfg_home = os.environ.get("XDG_CONFIG_HOME", "").strip()
    if cfg_home and Path(cfg_home) != Path.home() / ".config":
        switched.append("portal-restart:skipped")
        return
    _run(["systemctl", "--user", "try-restart", "plasma-xdg-desktop-portal-kde.service"], False, switched, "portal-restart", timeout=4.0)


def _cursor_theme_exists(theme: str) -> bool:
    data_home = Path(os.environ.get("XDG_DATA_HOME", "").strip() or Path.home() / ".local" / "share")
    for root in (data_home / "icons", Path.home() / ".icons", Path("/usr/share/icons"), Path("/usr/local/share/icons")):
        if (root / theme).is_dir():
            return True
    return False


def _cursor_theme(target: str, dry_run: bool, switched: list[str]) -> None:
    cursor = "breeze_cursors" if target == "dark" else "Breeze_Light"
    if dry_run:
        switched.append("cursor:planned")
        return
    if not _cursor_theme_exists(cursor):
        switched.append("cursor:skipped")
        return
    apply_cursor = shutil.which("plasma-apply-cursortheme")
    if apply_cursor is not None:
        _run([apply_cursor, cursor], False, switched, "cursor")
        return
    _kwrite("kcminputrc", "Mouse", "cursorTheme", cursor, False, switched, "cursor")


def switch_mode(target: str, *, no_wallpaper: bool = False, dry_run: bool = False) -> dict[str, Any]:
    if target not in MODES:
        return {"ok": False, "mode": get_mode(), "error": f"Unknown mode: {target}", "switched": []}
    switched: list[str] = []
    scheme = "SlabDark" if target == "dark" else "SlabLight"
    slug = "slab-dark" if target == "dark" else "slab-light"
    lnf = "org.kde.slab-dark" if target == "dark" else "org.kde.slab-light"
    icons = "slab-icons-dark" if target == "dark" else "slab-icons-light"
    aurorae = f"__aurorae__svg__{slug}"
    if not dry_run:
        _write_mode(target)
    else:
        switched.append("state:planned")
    _kwrite("kdeglobals", "Icons", "Theme", icons, dry_run, switched, "icons")
    _notify_icon_change(dry_run, switched)
    _cursor_theme(target, dry_run, switched)
    apply_scheme = shutil.which("plasma-apply-colorscheme")
    if apply_scheme is not None:
        _run([apply_scheme, scheme], dry_run, switched, "colorscheme")
    else:
        _kwrite("kdeglobals", "General", "ColorScheme", scheme, dry_run, switched, "colorscheme")
    theme_binary = shutil.which("plasma-apply-desktoptheme")
    if theme_binary is not None:
        _run([theme_binary, slug], dry_run, switched, "plasma-style")
    kvantummanager = shutil.which("kvantummanager")
    if kvantummanager is not None:
        _run([kvantummanager, "--set", scheme], dry_run, switched, "kvantum")
    _kvantum_config(target, dry_run, switched, "kvantum-config")
    _kwrite("kdeglobals", "KDE", "LookAndFeelPackage", lnf, dry_run, switched, "lookandfeel")
    _kwrite("ksplashrc", "KSplash", "Theme", lnf, dry_run, switched, "splash")
    _kwrite("kscreenlockerrc", "Daemon", "Theme", lnf, dry_run, switched, "lockscreen")
    _kwrite("kwinrc", "org.kde.kdecoration2", "theme", aurorae, dry_run, switched, "aurorae")
    _kwrite("plasmanotifyrc", "Notifications", "PopupPosition", "TopRight", dry_run, switched, "notification-popup-position")
    qdbus = _qdbus_bin()
    if qdbus is not None:
        _run([qdbus, "org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure"], dry_run, switched, "kwin-reconfigure")
    _konsole_profile(target, dry_run, switched)
    _gtk_css(target, dry_run, switched)
    _gtk_settings_ini(target, dry_run, switched)
    _gsettings_sync(target, dry_run, switched)
    if no_wallpaper:
        switched.append("wallpaper:skipped")
    else:
        _swap_wallpaper(target, dry_run, switched)
    _restart_portal(dry_run, switched)
    return {"ok": True, "mode": target, "switched": switched, "dry_run": dry_run}


def main(argv: list[str]) -> int:
    if not argv:
        print(json.dumps({"mode": get_mode(), "ok": True}))
        return 0
    command = argv[0]
    args = argv[1:]
    no_wallpaper = "--no-wallpaper" in args
    dry_run = "--dry-run" in args
    positional = [arg for arg in args if not arg.startswith("--")]
    if command == "get":
        print(json.dumps({"mode": get_mode(), "ok": True}))
        return 0
    if command == "set":
        if not positional or positional[0] not in MODES:
            print(json.dumps({"ok": False, "error": "Usage: slab_theme_mode.py set <light|dark>"}))
            return 2
        result = switch_mode(positional[0], no_wallpaper=no_wallpaper, dry_run=dry_run)
        print(json.dumps(result))
        return 0 if result.get("ok") else 1
    if command == "toggle":
        target = "dark" if get_mode() == "light" else "light"
        result = switch_mode(target, no_wallpaper=no_wallpaper, dry_run=dry_run)
        print(json.dumps(result))
        return 0 if result.get("ok") else 1
    print(json.dumps({"ok": False, "error": f"Unknown command: {command}"}))
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
