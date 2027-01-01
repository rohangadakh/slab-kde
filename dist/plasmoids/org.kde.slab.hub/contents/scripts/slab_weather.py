#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import tempfile
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


def _xdg_dir(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw) if raw else fallback


CACHE_DIR = _xdg_dir("XDG_CACHE_HOME", Path.home() / ".cache") / "slab-light"
STATE_DIR = _xdg_dir("XDG_STATE_HOME", Path.home() / ".local" / "state") / "slab-light"
WEATHER_CACHE = CACHE_DIR / "weather.json"
GEO_CACHE = CACHE_DIR / "geo.json"
CITY_OVERRIDE_FILE = STATE_DIR / "weather_city.json"
LEGACY_CITY_OVERRIDE_FILE = CACHE_DIR / "weather_city.json"

WMO_TABLE: dict[int, tuple[str, str, str]] = {
    0: ("Clear Sky", "clear-day", "clear-night"),
    1: ("Mainly Clear", "clear-day", "clear-night"),
    2: ("Partly Cloudy", "partly-cloudy-day", "partly-cloudy-night"),
    3: ("Overcast", "overcast", "overcast"),
    45: ("Fog", "fog", "fog"),
    48: ("Rime Fog", "fog", "fog"),
    51: ("Light Drizzle", "drizzle", "drizzle"),
    53: ("Drizzle", "drizzle", "drizzle"),
    55: ("Dense Drizzle", "drizzle", "drizzle"),
    56: ("Freezing Drizzle", "drizzle", "drizzle"),
    57: ("Freezing Drizzle", "drizzle", "drizzle"),
    61: ("Light Rain", "rain", "rain"),
    63: ("Rain", "rain", "rain"),
    65: ("Heavy Rain", "heavy-rain", "heavy-rain"),
    66: ("Freezing Rain", "rain", "rain"),
    67: ("Heavy Rain", "heavy-rain", "heavy-rain"),
    71: ("Light Snow", "snow", "snow"),
    73: ("Snow", "snow", "snow"),
    75: ("Heavy Snow", "snow", "snow"),
    77: ("Snow Grains", "snow", "snow"),
    80: ("Rain Showers", "rain", "rain"),
    81: ("Showers", "rain", "rain"),
    82: ("Heavy Showers", "heavy-rain", "heavy-rain"),
    85: ("Snow Showers", "snow", "snow"),
    86: ("Heavy Snow", "snow", "snow"),
    95: ("Thunderstorm", "thunderstorm", "thunderstorm"),
    96: ("Thunderstorm", "thunderstorm", "thunderstorm"),
    99: ("Severe Storm", "thunderstorm", "thunderstorm"),
}


def _http_json(url: str, timeout: float = 5.0) -> dict[str, Any]:
    req = urllib.request.Request(url, headers={"User-Agent": "SlabKDE-Weather/1.2.8"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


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
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _normalize_query(city: str) -> str:
    return " ".join(str(city).strip().casefold().split())


def _geo_cache_path(city: str) -> Path:
    digest = hashlib.sha256(_normalize_query(city).encode("utf-8")).hexdigest()[:16]
    return CACHE_DIR / f"geo_{digest}.json"


def _resolve_city(city: str) -> tuple[float, float, str]:
    normalized = _normalize_query(city)
    city_cache = _geo_cache_path(city)
    cached = _read_json(city_cache)
    if cached and cached.get("query") == normalized and "lat" in cached and "lon" in cached:
        try:
            return float(cached["lat"]), float(cached["lon"]), str(cached.get("city") or city)
        except (TypeError, ValueError):
            pass

    q = urllib.parse.quote(city)
    lang_param = "" if any(ord(ch) > 127 for ch in city) else "&language=en"
    data = _http_json(f"https://geocoding-api.open-meteo.com/v1/search?name={q}&count=1{lang_param}&format=json")
    results = data.get("results") or []
    if not results:
        raise RuntimeError(f"City not found: {city}")
    first = results[0]
    lat = float(first["latitude"])
    lon = float(first["longitude"])
    name = str(first.get("name", city))
    _write_atomic(city_cache, {"query": normalized, "lat": lat, "lon": lon, "city": name, "ts": time.time()})
    return lat, lon, name


def _resolve_auto_geo() -> tuple[float, float, str] | None:
    cached = _read_json(GEO_CACHE)
    if cached and "lat" in cached and "lon" in cached and (time.time() - float(cached.get("ts", 0))) < 86400:
        try:
            return float(cached["lat"]), float(cached["lon"]), str(cached.get("city", "Local"))
        except (TypeError, ValueError):
            pass

    for url in ("https://get.geojs.io/v1/ip/geo.json", "https://ipwho.is/"):
        try:
            data = _http_json(url, timeout=4.0)
            lat = data.get("latitude")
            lon = data.get("longitude")
            city = data.get("city") or data.get("region") or "Local"
            if lat is not None and lon is not None:
                lat_f, lon_f, city_s = float(lat), float(lon), str(city)
                _write_atomic(GEO_CACHE, {"lat": lat_f, "lon": lon_f, "city": city_s, "ts": time.time()})
                return lat_f, lon_f, city_s
        except Exception:
            continue

    if cached and "lat" in cached and "lon" in cached:
        try:
            return float(cached["lat"]), float(cached["lon"]), str(cached.get("city", "Local"))
        except (TypeError, ValueError):
            pass
    return None


def _needs_city_payload(city_query: str) -> dict[str, Any]:
    return {
        "ok": False,
        "needs_city": True,
        "stale": False,
        "city": "",
        "city_query": city_query,
        "temp": None,
        "temp_max": None,
        "temp_min": None,
        "feels_like": None,
        "humidity": None,
        "wind_kmh": None,
        "weather_code": 0,
        "is_day": 1,
        "condition": "Set City",
        "icon": "clear-day",
        "updated": "--:--",
        "ts": 0,
        "is_auto": True,
        "hourly": [],
    }


def _map_wmo(code: int, is_day: int) -> tuple[str, str]:
    cond, day_icon, night_icon = WMO_TABLE.get(code, ("Clear Sky", "clear-day", "clear-night"))
    return cond, (day_icon if int(is_day) == 1 else night_icon)


def _save_city_override(city: str) -> None:
    clean = city.strip()
    if clean:
        _write_atomic(CITY_OVERRIDE_FILE, {"city": clean, "ts": time.time()})
    else:
        for path in (CITY_OVERRIDE_FILE, LEGACY_CITY_OVERRIDE_FILE):
            try:
                path.unlink()
            except FileNotFoundError:
                pass


def _load_city_override() -> str:
    for path in (CITY_OVERRIDE_FILE, LEGACY_CITY_OVERRIDE_FILE):
        obj = _read_json(path)
        if obj and isinstance(obj.get("city"), str):
            val = obj["city"].strip()
            if val:
                return val
    return ""


def fetch_weather(city_override: str, force: bool) -> dict[str, Any]:
    effective_city = city_override.strip() or _load_city_override()
    existing = _read_json(WEATHER_CACHE)
    if (
        not force
        and existing
        and existing.get("ok")
        and (time.time() - float(existing.get("ts", 0))) < 900
        and str(existing.get("city_query", "")).strip().casefold() == effective_city.strip().casefold()
    ):
        return existing

    try:
        if effective_city:
            lat, lon, city_name = _resolve_city(effective_city)
        else:
            geo = _resolve_auto_geo()
            if geo is None:
                return _needs_city_payload(effective_city)
            lat, lon, city_name = geo

        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat:.4f}&longitude={lon:.4f}"
            "&current=temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day"
            "&hourly=temperature_2m,weather_code,is_day,precipitation_probability"
            "&daily=temperature_2m_max,temperature_2m_min"
            "&forecast_days=2&timezone=auto"
        )
        raw = _http_json(url, timeout=6.0)
        cur = raw["current"]
        cur_code = int(cur.get("weather_code", 0))
        cur_day = int(cur.get("is_day", 1))
        cond, icon_key = _map_wmo(cur_code, cur_day)

        hourly = raw.get("hourly", {})
        h_times = hourly.get("time", [])
        h_temps = hourly.get("temperature_2m", [])
        h_codes = hourly.get("weather_code", [])
        h_days = hourly.get("is_day", [])
        h_rain = hourly.get("precipitation_probability", [])

        cur_time_str = str(cur.get("time", ""))[:13]
        start_idx = 0
        for idx, t_str in enumerate(h_times):
            if str(t_str)[:13] >= cur_time_str:
                start_idx = idx
                break

        slots: list[dict[str, Any]] = []
        for offset in (3, 6, 9, 12):
            si = start_idx + offset
            if si < len(h_times):
                t_iso = str(h_times[si])
                hh_mm = t_iso[11:16] if len(t_iso) >= 16 else f"+{offset}h"
                sc = int(h_codes[si]) if si < len(h_codes) else cur_code
                sd = int(h_days[si]) if si < len(h_days) else cur_day
                s_cond, s_icon = _map_wmo(sc, sd)
                rain_val: int | None = None
                if si < len(h_rain) and h_rain[si] is not None:
                    try:
                        rain_val = max(0, min(100, round(float(h_rain[si]))))
                    except (TypeError, ValueError):
                        rain_val = None
                slots.append(
                    {
                        "label": f"+{offset}h",
                        "time": hh_mm,
                        "temp": round(float(h_temps[si])),
                        "icon": s_icon,
                        "condition": s_cond,
                        "rain_pct": rain_val,
                    }
                )

        daily = raw.get("daily", {})
        d_max = daily.get("temperature_2m_max", [])
        d_min = daily.get("temperature_2m_min", [])
        cur_temp = round(float(cur.get("temperature_2m", 0)))
        temp_max = round(float(d_max[0])) if d_max else max([cur_temp] + [round(float(x)) for x in h_temps[:24]] if h_temps else [cur_temp])
        temp_min = round(float(d_min[0])) if d_min else min([cur_temp] + [round(float(x)) for x in h_temps[:24]] if h_temps else [cur_temp])

        payload: dict[str, Any] = {
            "ok": True,
            "is_auto": not bool(effective_city),
            "stale": False,
            "city": city_name,
            "city_query": effective_city,
            "lat": round(lat, 4),
            "lon": round(lon, 4),
            "temp": cur_temp,
            "temp_max": temp_max,
            "temp_min": temp_min,
            "feels_like": round(float(cur.get("apparent_temperature", 0))),
            "humidity": round(float(cur.get("relative_humidity_2m", 0))),
            "wind_kmh": round(float(cur.get("wind_speed_10m", 0))),
            "weather_code": cur_code,
            "is_day": cur_day,
            "condition": cond,
            "icon": icon_key,
            "updated": datetime.datetime.now().strftime("%H:%M"),
            "ts": time.time(),
            "hourly": slots,
        }
        _write_atomic(WEATHER_CACHE, payload)
        return payload
    except Exception as exc:
        if existing and existing.get("ok") and str(existing.get("city_query", "")).strip().casefold() == effective_city.strip().casefold():
            stale = dict(existing)
            stale["stale"] = True
            return stale
        if not effective_city:
            payload = _needs_city_payload(effective_city)
            payload["error"] = str(exc)
            return payload
        return {
            "ok": False,
            "offline": True,
            "needs_city": False,
            "is_auto": False,
            "stale": False,
            "city": effective_city,
            "city_query": effective_city,
            "temp": None,
            "temp_c": None,
            "temp_max": None,
            "temp_min": None,
            "feels_like": None,
            "feels_like_c": None,
            "humidity": None,
            "wind_kmh": None,
            "weather_code": 0,
            "is_day": 1,
            "condition": "Offline",
            "icon": "clear-day",
            "updated": "--:--",
            "ts": 0,
            "error": str(exc),
            "is_auto": True,
        "hourly": [],
        }
def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--city", default="", help="Optional city override")
    parser.add_argument("--set-city", default=None, help="Persist city override (blank clears)")
    parser.add_argument("--force", action="store_true", help="Force network refresh")
    args = parser.parse_args()
    if args.set_city is not None:
        _save_city_override(args.set_city)
        target_city = args.set_city.strip()
    else:
        target_city = args.city.strip()
    result = fetch_weather(target_city, args.force)
    print(json.dumps(result, separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
