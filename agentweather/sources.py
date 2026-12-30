"""API clients.

Open-Meteo supplies the hourly backbone (history and the last few days) because neither
OpenWeather's free plan nor AQICN offers free multi-year hourly history. OpenWeather and
AQICN supply independent station readings of current conditions, stored each hour.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np
import pandas as pd

from .config import config, secret
from .http import ApiError, get_json
from .ledger import Ledger, iso, now_utc

WEATHER = {"temperature_2m": "temperature", "relative_humidity_2m": "humidity", "dew_point_2m": "dew_point",
           "surface_pressure": "pressure", "cloud_cover": "cloud_cover", "precipitation": "precipitation",
           "wind_speed_10m": "wind_speed", "wind_direction_10m": "wind_direction", "wind_gusts_10m": "wind_gusts"}
AIR = {"us_aqi": "aqi", "pm2_5": "pm2_5", "pm10": "pm10", "ozone": "ozone", "nitrogen_dioxide": "no2",
       "uv_index": "uv_index"}
RAW_COLUMNS = [*WEATHER.values(), *AIR.values()]

HISTORY_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
RECENT_URL = "https://api.open-meteo.com/v1/forecast"
GUIDANCE_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"


def _hourly(service, url, variables, extra, ledger) -> pd.DataFrame:
    c = config()["city"]
    params = {"latitude": c["latitude"], "longitude": c["longitude"], "hourly": ",".join(variables),
              "timezone": "GMT", **extra}
    data = get_json(service, url, params, ledger).get("hourly")
    if not data or "time" not in data:
        raise ApiError(f"{service} returned no hourly block")
    missing = [v for v in variables if v not in data]
    if missing:
        raise ApiError(f"{service} response lacks {missing}")
    frame = pd.DataFrame({name: pd.to_numeric(pd.Series(data[v]), errors="coerce").to_numpy(float)
                          for v, name in variables.items()}, index=pd.to_datetime(data["time"], utc=True))
    frame.index.name = "time"
    return frame


def fetch_history(start: date, end: date, ledger: Ledger | None = None) -> pd.DataFrame:
    """Hourly history, requested in half-year chunks."""
    parts, cursor = [], start
    while cursor <= end:
        stop = min(cursor + timedelta(days=182), end)
        span = {"start_date": cursor.isoformat(), "end_date": stop.isoformat()}
        weather = _hourly("open-meteo-history", HISTORY_URL, WEATHER, {**span, "wind_speed_unit": "kmh"}, ledger)
        air = _hourly("open-meteo-air", AIR_URL, AIR, span, ledger)
        parts.append(weather.join(air, how="outer"))
        cursor = stop + timedelta(days=1)
    frame = pd.concat(parts)
    return frame[~frame.index.duplicated(keep="last")].sort_index()


def fetch_recent(past_days: int, ledger: Ledger | None = None) -> pd.DataFrame:
    """The last few days up to the current hour. Future hours are dropped: they are forecasts."""
    span = {"past_days": past_days, "forecast_days": 1}
    weather = _hourly("open-meteo-recent", RECENT_URL, WEATHER, {**span, "wind_speed_unit": "kmh"}, ledger)
    air = _hourly("open-meteo-air", AIR_URL, AIR, span, ledger)
    frame = weather.join(air, how="outer").sort_index()
    return frame[frame.index <= pd.Timestamp(now_utc()).floor("h")]


def fetch_openweather(ledger: Ledger | None = None) -> dict | None:
    key = secret("OPENWEATHER_API_KEY")
    if not key:
        return None
    c = config()["city"]
    d = get_json("openweather", "https://api.openweathermap.org/data/2.5/weather",
                 {"lat": c["latitude"], "lon": c["longitude"], "units": "metric", "appid": key}, ledger)
    wind = d.get("wind", {})
    return {"observed_at": iso(pd.Timestamp(d["dt"], unit="s", tz="UTC")), "temperature": d["main"]["temp"],
            "feels_like": d["main"].get("feels_like"), "humidity": d["main"]["humidity"],
            "pressure": d["main"].get("pressure"), "wind_speed": round(wind.get("speed", 0) * 3.6, 1),
            "wind_direction": wind.get("deg"), "precipitation": d.get("rain", {}).get("1h", 0.0),
            "description": d["weather"][0]["description"], "place": d.get("name")}


STATION_KM, STATION_HOURS = 60, 6


def distance_km(lat1, lon1, lat2, lon2) -> float:
    a, b, c, d = np.radians([float(lat1), float(lon1), float(lat2), float(lon2)])
    return float(6371 * 2 * np.arcsin(np.sqrt(np.sin((c - a) / 2) ** 2 + np.cos(a) * np.cos(c) * np.sin((d - b) / 2) ** 2)))


def _aqicn(path: str, params: dict, ledger: Ledger | None):
    d = get_json("aqicn", f"https://api.waqi.info/{path}", {**params, "token": secret("AQICN_TOKEN")}, ledger)
    if d.get("status") != "ok":
        raise ApiError(f"aqicn status {d.get('status')}: {d.get('data')}")
    return d["data"]


def aqicn_stations(ledger: Ledger | None = None) -> list[dict]:
    """Stations within STATION_KM of the city, nearest first. AQICN's own "nearest station" feed is not used: for
    Karachi it answered with a station in Ahmedabad, India."""
    lat, lon = config()["city"]["latitude"], config()["city"]["longitude"]
    found = _aqicn("map/bounds/", {"latlng": f"{lat - 0.7},{lon - 0.7},{lat + 0.7},{lon + 0.7}"}, ledger)
    out = []
    for r in found:
        km = distance_km(lat, lon, r["lat"], r["lon"])
        try:
            aqi = float(r["aqi"])       # a silent station reports "-"
        except (TypeError, ValueError):
            aqi = None
        if km <= STATION_KM:
            out.append({"uid": r["uid"], "aqi": aqi, "km": round(km, 1), "place": r["station"]["name"],
                        "observed_at": iso(r["station"]["time"])})
    return sorted(out, key=lambda s: s["km"])


def fetch_aqicn(ledger: Ledger | None = None) -> dict | None:
    """The nearest station in the city with a recent reading, or None when none is reporting."""
    if not secret("AQICN_TOKEN"):
        return None
    oldest = iso(pd.Timestamp(now_utc()) - timedelta(hours=STATION_HOURS))
    live = [s for s in aqicn_stations(ledger) if s["aqi"] is not None and s["observed_at"] >= oldest]
    if not live:
        return None
    d = _aqicn(f"feed/@{live[0]['uid']}/", {}, ledger)
    return {**live[0], "dominant": d.get("dominentpol"), "pollutants": {k: v.get("v") for k, v in d.get("iaqi", {}).items()}}


GUIDANCE = {"temperature_2m": "temperature", "relative_humidity_2m": "humidity", "precipitation": "precipitation",
            "cloud_cover": "cloud_cover", "surface_pressure": "pressure", "wind_speed_10m": "wind_speed",
            "wind_direction_10m": "wind_direction"}


def fetch_guidance(start: date, end: date, ledger: Ledger | None = None) -> pd.DataFrame:
    """Archived weather-model forecasts, indexed by the hour they describe.

    Columns ending in _d1 were issued at least 24 hours before that hour, _d2 at least 48 hours."""
    names = {f"{api}_previous_day{d}": f"{name}_d{d}" for d in (1, 2) for api, name in GUIDANCE.items()}
    parts, cursor = [], start
    while cursor <= end:
        stop = min(cursor + timedelta(days=182), end)
        parts.append(_hourly("open-meteo-guidance", GUIDANCE_URL, names,
                             {"start_date": cursor.isoformat(), "end_date": stop.isoformat(), "wind_speed_unit": "kmh"},
                             ledger))
        cursor = stop + timedelta(days=1)
    frame = pd.concat(parts)
    for d in (1, 2):
        frame[f"wind_u_d{d}"], frame[f"wind_v_d{d}"] = wind_components(frame[f"wind_speed_d{d}"],
                                                                       frame.pop(f"wind_direction_d{d}"))
    return frame


OW_POLLUTION = {"pm2_5": "ow_pm2_5", "pm10": "ow_pm10", "o3": "ow_ozone", "no2": "ow_no2"}
STATION = {"openweather": {"temperature": "ow_temperature", "humidity": "ow_humidity", "wind_speed": "ow_wind_speed",
                           "precipitation": "ow_precipitation"}, "aqicn": {"aqi": "aqicn_aqi"}}
FUSED_COLUMNS = [*OW_POLLUTION.values(), *STATION["openweather"].values(), *STATION["aqicn"].values()]


def fetch_openweather_pollution(start: pd.Timestamp, end: pd.Timestamp, ledger: Ledger | None = None) -> pd.DataFrame:
    """Hourly pollutant history from OpenWeather (free, from November 2020). Empty without a key."""
    key, rows = secret("OPENWEATHER_API_KEY"), []
    if not key:
        return pd.DataFrame(columns=list(OW_POLLUTION.values()))
    c, cursor = config()["city"], start
    while cursor < end:
        stop = min(cursor + timedelta(days=180), end)
        rows += get_json("openweather-air", "https://api.openweathermap.org/data/2.5/air_pollution/history",
                         {"lat": c["latitude"], "lon": c["longitude"], "start": int(cursor.timestamp()),
                          "end": int(stop.timestamp()), "appid": key}, ledger).get("list", [])
        cursor = stop
    frame = pd.DataFrame([{name: r["components"].get(k) for k, name in OW_POLLUTION.items()} for r in rows],
                         index=pd.to_datetime([r["dt"] for r in rows], unit="s", utc=True), dtype=float)
    frame = frame.where(frame >= 0)                      # OpenWeather marks gaps with -9999
    frame.index = frame.index.floor("h")
    return frame[~frame.index.duplicated(keep="last")]


def fuse(base: pd.DataFrame, pollution: pd.DataFrame, station: dict) -> pd.DataFrame:
    """One record per hour. Open-Meteo defines the main columns; OpenWeather and AQICN are kept as
    separate columns, so a bias between sources stays visible to the models instead of being averaged away."""
    out = base.join(pollution.reindex(columns=list(OW_POLLUTION.values())), how="left")
    out = out.reindex(columns=[*base.columns, *(c for c in FUSED_COLUMNS if c not in base)])
    for source, reading in station.items():
        hour = pd.Timestamp(reading["observed_at"]).round("h")
        if hour not in out.index:
            hour = pd.Timestamp(reading["observed_at"]).floor("h")
        if hour in out.index:
            for key, col in STATION[source].items():
                if reading.get(key) is not None:
                    out.loc[hour, col] = float(reading[key])
    return out


def wind_components(speed, direction):
    """Meteorological direction (where the wind comes from) to u, v."""
    rad = np.deg2rad(direction)
    return -np.asarray(speed) * np.sin(rad), -np.asarray(speed) * np.cos(rad)


def wind_direction(u, v):
    return (np.degrees(np.arctan2(-np.asarray(u), -np.asarray(v))) + 360) % 360
