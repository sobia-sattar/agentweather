"""Feature engineering for direct multi-horizon forecasting.

A row is a pair (origin t, horizon h). Every feature is known at t: `origin_features` looks
only backwards, and `target-aligned` values sit at t+h-24, t+h-48..., which are at or before t
because h <= 24. tests/test_features.py proves this by corrupting the future.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np
import pandas as pd

from .config import HORIZON, TARGETS, WET_HOUR_MM, config
from .sources import FUSED_COLUMNS

CORE = ["aqi", "pm2_5", "pm10", "ozone", "temperature", "humidity", "dew_point", "pressure", "cloud_cover",
        "precipitation", "uv_index", "wind_speed", "wind_u", "wind_v"]
FEATURE_VERSION = 2              # raise when features change: older models are then retired, not misused
HISTORY_HOURS = 24 * 8          # hours before the first usable origin


def solar_elevation(times: pd.DatetimeIndex) -> np.ndarray:
    """Sine of the sun's elevation, clipped at the horizon (NOAA approximation)."""
    c = config()["city"]
    doy = times.dayofyear.to_numpy() + times.hour.to_numpy() / 24
    g = 2 * np.pi * (doy - 1) / 365.25
    decl = (0.006918 - 0.399912 * np.cos(g) + 0.070257 * np.sin(g) - 0.006758 * np.cos(2 * g)
            + 0.000907 * np.sin(2 * g))
    eqt = 229.18 * (0.000075 + 0.001868 * np.cos(g) - 0.032077 * np.sin(g) - 0.014615 * np.cos(2 * g)
                    - 0.040849 * np.sin(2 * g))
    angle = np.radians((times.hour.to_numpy() * 60 + eqt + 4 * c["longitude"]) / 4 - 180)
    lat = np.radians(c["latitude"])
    return np.clip(np.sin(lat) * np.sin(decl) + np.cos(lat) * np.cos(decl) * np.cos(angle), 0, None)


def calendar(times: pd.DatetimeIndex) -> pd.DataFrame:
    local = times.tz_convert(config()["city"]["timezone"])
    hour, doy = 2 * np.pi * local.hour / 24, 2 * np.pi * local.dayofyear / 365.25
    return pd.DataFrame({"hour_sin": np.sin(hour), "hour_cos": np.cos(hour), "doy_sin": np.sin(doy),
                         "doy_cos": np.cos(doy), "month": local.month, "weekday": local.dayofweek, "solar": solar_elevation(times)}, index=times)


WIND = {"wind_speed", "wind_u", "wind_v"}


def wind_scale(inputs: pd.DataFrame) -> pd.Series:
    """Mean wind over the previous 30 days. Wind is modelled relative to this level, because the source's
    wind level changed when its weather model was upgraded (config: data.breaks)."""
    level = inputs["wind_speed"].rolling(720, min_periods=96).mean()
    return level.clip(lower=1.0).fillna(inputs["wind_speed"].expanding().mean().clip(lower=1.0)).fillna(1.0)


def origin_features(inputs: pd.DataFrame) -> pd.DataFrame:
    """Backward-looking features for each hour. This is what the feature store holds."""
    scale = wind_scale(inputs)
    inputs = inputs.assign(**{c: inputs[c] / scale for c in WIND})
    out = {f"{c}_now": inputs[c] for c in CORE}
    for c in ["aqi", "temperature", "humidity", "wind_speed", "pressure", "precipitation", "uv_index"]:
        s = inputs[c]
        for lag in (1, 3, 6, 12):
            out[f"{c}_change_{lag}h"] = s - s.shift(lag)
        for window in (6, 24, 72, 168):
            out[f"{c}_mean_{window}h"] = s.rolling(window, min_periods=window // 2).mean()
        out[f"{c}_std_24h"] = s.rolling(24, min_periods=12).std()
        out[f"{c}_max_24h"] = s.rolling(24, min_periods=12).max()
    for c in FUSED_COLUMNS:               # second sources; missing until their keys are set
        s = inputs[c] if c in inputs else pd.Series(np.nan, index=inputs.index)
        out[f"{c}_now"], out[f"{c}_mean_24h"] = s, s.rolling(24, min_periods=6).mean()
    out["pressure_change_24h"] = inputs["pressure"].diff(24)
    out["dew_point_depression"] = inputs["temperature"] - inputs["dew_point"]
    out["wet_hours_24h"] = (inputs["precipitation"] >= WET_HOUR_MM).rolling(24, min_periods=12).sum()
    out["wet_hours_168h"] = (inputs["precipitation"] >= WET_HOUR_MM).rolling(168, min_periods=84).sum()
    return pd.DataFrame(out, index=inputs.index)


# US EPA breakpoints (2024) for 24-hour means in µg/m³
INDEX_LIMITS = (0, 50, 100, 150, 200, 300, 500)
PM_LIMITS = {"pm2_5": (0, 9, 35.4, 55.4, 125.4, 225.4, 325.4), "pm10": (0, 54, 154, 254, 354, 424, 604)}
ALIGNED = {"aqi": ["aqi", "pm2_5"], "temperature": ["temperature", "dew_point"], "humidity": ["humidity", "temperature"],
           "precipitation": ["precipitation", "cloud_cover", "humidity"], "uv_index": ["uv_index", "cloud_cover"],
           "wind_speed": ["wind_speed", "pressure"], "wind_u": ["wind_u", "wind_speed"],
           "wind_v": ["wind_v", "wind_speed"], "rain_prob": ["precipitation", "cloud_cover", "humidity"]}


def target_series(truth: pd.DataFrame, target: str) -> pd.Series:
    if target == "rain_prob":
        return (truth["precipitation"] >= WET_HOUR_MM).astype(float).where(truth["precipitation"].notna())
    return truth[target]


GUIDED = ["temperature", "humidity", "precipitation", "cloud_cover", "pressure", "wind_speed", "wind_u", "wind_v"]
FRESH_HOURS = 16        # weather models take hours to publish, so a day-old run is only trusted this far ahead


@dataclass
class Dataset:
    """Inputs, truth and everything models need to assemble rows, on one hourly index."""
    inputs: pd.DataFrame
    truth: pd.DataFrame
    features: pd.DataFrame
    guidance: pd.DataFrame | None = None        # on the same index extended by 24 hours

    @classmethod
    def build(cls, inputs: pd.DataFrame, truth: pd.DataFrame, guidance: pd.DataFrame | None = None) -> "Dataset":
        if guidance is not None:
            hours = pd.date_range(inputs.index[0], periods=len(inputs) + HORIZON, freq="h")
            guidance = guidance.reindex(hours)
        return cls(inputs, truth, origin_features(inputs), guidance)

    @cached_property
    def wind_level(self) -> np.ndarray:
        return wind_scale(self.inputs).to_numpy()

    def scale(self, target: str, origins: np.ndarray) -> np.ndarray:
        """Unit the target is learned in at each origin: (origins, 1)."""
        return self.wind_level[origins][:, None] if target in WIND else np.ones((len(origins), 1))

    @property
    def index(self) -> pd.DatetimeIndex:
        return self.inputs.index

    def origins(self, start=None, end=None, step: int = 1) -> np.ndarray:
        """Positions t with enough history, start <= t and t + 24 h <= end."""
        idx = self.index
        first = HISTORY_HOURS if start is None else max(HISTORY_HOURS, idx.searchsorted(pd.Timestamp(start)))
        last = len(idx) - HORIZON if end is None else idx.searchsorted(pd.Timestamp(end), side="right") - HORIZON
        return np.arange(first, max(first, last), step)

    def y(self, target: str, origins: np.ndarray) -> np.ndarray:
        """Truth, shape (origins, 24). NaN where unobserved."""
        values = target_series(self.truth, target).to_numpy(float)
        return values[origins[:, None] + np.arange(1, HORIZON + 1)]

    def series(self, target: str) -> np.ndarray:
        return target_series(self.inputs, target).to_numpy(float)

    def anchor(self, target: str, origins: np.ndarray) -> np.ndarray:
        """The simple reference tabular models learn a correction to."""
        s, h = self.series(target), np.arange(1, HORIZON + 1)
        kind = TARGETS[target].anchor
        if kind == "current":
            return np.repeat(s[origins][:, None], HORIZON, axis=1)
        if kind == "daily":
            return s[origins[:, None] + h - 24]
        return np.zeros((len(origins), HORIZON))

    def aligned(self, target: str, origins: np.ndarray) -> tuple[np.ndarray, list[str]]:
        """Values at the target's clock hour on earlier days: (origins, 24, k)."""
        pos = origins[:, None] + np.arange(1, HORIZON + 1)
        cols, names = [], []
        for var in ALIGNED[target]:
            s = self.inputs[var].to_numpy(float)
            days = np.stack([s[pos - 24 * d] for d in range(1, 8)])
            if var in WIND:
                days = days / self.wind_level[origins][None, :, None]
            cols += [days[0], days[1], days[6], np.mean(days, axis=0)]
            names += [f"{var}_same_hour_{x}" for x in ("1d_ago", "2d_ago", "7d_ago", "7d_mean")]
        return np.stack(cols, axis=-1), names

    def future_calendar(self, origins: np.ndarray) -> tuple[np.ndarray, list[str]]:
        extended = pd.date_range(self.index[0], periods=len(self.index) + HORIZON, freq="h")
        cal = calendar(extended)
        names = [f"target_{c}" for c in cal]
        return cal.to_numpy()[origins[:, None] + np.arange(1, HORIZON + 1)], names

    def tensor(self, target: str, origins: np.ndarray) -> tuple[np.ndarray, list[str]]:
        """Feature cube (origins, 24, k) for the tabular models."""
        base = self.features.to_numpy(float)[origins]
        base = np.repeat(base[:, None, :], HORIZON, axis=1)
        aligned, a_names = self.aligned(target, origins)
        cal, c_names = self.future_calendar(origins)
        horizon = np.broadcast_to(np.arange(1, HORIZON + 1)[None, :, None], (len(origins), HORIZON, 1))
        cube = np.concatenate([base, aligned, cal, horizon], axis=2).astype(np.float32)
        return cube, [*self.features.columns, *a_names, *c_names, "horizon"]

    def rolling_aqi(self, origins: np.ndarray) -> tuple[np.ndarray, list[str]]:
        """The part of each future AQI value that is already measured: (origins, 24, k).

        The US index is built from 24-hour mean PM2.5 and PM10. The mean for hour t+h covers 24-h hours up
        to t, which are known, and h future hours, which are assumed to stay at a recent level here."""
        o, h, out, index = np.asarray(origins), np.arange(1, HORIZON + 1), {}, {}
        for var, limits in PM_LIMITS.items():
            s = self.inputs[var].to_numpy(float)
            total = np.concatenate([[0.0], np.nancumsum(s)])
            known = total[o + 1][:, None] - total[o[:, None] + h - 23]
            day, last6 = (((total[o + 1] - total[o + 1 - n]) / n)[:, None] for n in (24, 6))
            means = {"now": (known + s[o][:, None] * h) / 24, "6h": (known + last6 * h) / 24}
            out |= {f"{var}_known": known / 24, f"{var}_if_day": np.repeat(day, HORIZON, axis=1),
                    **{f"{var}_if_{k}": v for k, v in means.items()}, f"{var}_kept_mean": known / np.maximum(24 - h, 1)}
            for k, v in (*means.items(), ("day", day)):
                index.setdefault(k, []).append(np.interp(v, limits, INDEX_LIMITS))
        offset = self.inputs["aqi"].to_numpy(float)[o][:, None] - np.maximum(*index["day"])
        out |= {f"aqi_if_{k}": np.maximum(*index[k]) + offset for k in ("now", "6h")}
        out["aqi_index_offset"] = np.repeat(offset, HORIZON, axis=1)
        return np.stack(list(out.values()), axis=-1).astype(np.float32), list(out)

    # -- weather-model guidance ----------------------------------------------
    def guidance_values(self, var: str, origins: np.ndarray) -> np.ndarray:
        """Forecast of `var` for t+1..t+24 that was already published at t: (origins, 24).

        A _d1 value for hour t+h comes from a run started by t+h-24. Up to h=16 that run is at least
        8 hours old at t, time enough to be published. Beyond that the _d2 value is used."""
        pos = origins[:, None] + np.arange(1, HORIZON + 1)
        d1, d2 = (self.guidance[f"{var}_d{d}"].to_numpy(float)[pos] for d in (1, 2))
        return np.where(np.arange(1, HORIZON + 1) <= FRESH_HOURS, d1, d2)

    def has_guidance(self, origins: np.ndarray) -> np.ndarray:
        if self.guidance is None:
            return np.zeros(len(origins), bool)
        return np.all([np.isfinite(self.guidance_values(v, origins)).all(axis=1) for v in GUIDED], axis=0)

    def rain_total(self, origins: np.ndarray) -> np.ndarray:
        """Rain over the next 24 hours in the weather forecast published at each origin, mm."""
        return self.guidance_values("precipitation", origins).sum(axis=1)

    def guidance_cube(self, target: str, origins: np.ndarray) -> tuple[np.ndarray, list[str]]:
        """Guidance features (origins, 24, k). A missing value becomes the same hour yesterday."""
        pos, cols, names = origins[:, None] + np.arange(1, HORIZON + 1) - 24, [], []
        for var in GUIDED:
            v = np.full(pos.shape, np.nan) if self.guidance is None else self.guidance_values(var, origins)
            v = np.where(np.isfinite(v), v, self.inputs[var].to_numpy(float)[pos])
            if var in WIND:
                v = v / self.wind_level[origins][:, None]
            cols.append(v)
            names.append(f"guidance_{var}")
        rain = cols[GUIDED.index("precipitation")]
        padded = np.pad(rain, ((0, 0), (3, 3)), mode="edge")
        around = np.lib.stride_tricks.sliding_window_view(padded, 7, axis=1)
        cols += [around.max(axis=2), around.mean(axis=2), np.repeat(rain.sum(axis=1)[:, None], HORIZON, axis=1),
                 np.repeat((rain >= WET_HOUR_MM).sum(axis=1)[:, None].astype(float), HORIZON, axis=1)]
        names += ["guidance_rain_max_7h", "guidance_rain_mean_7h", "guidance_rain_total_24h", "guidance_wet_hours_24h"]
        if target in GUIDED and self.guidance is not None:      # how far off guidance was over the last day
            miss = self.inputs[target] - self.guidance[f"{target}_d1"].iloc[:len(self.inputs)]
            bias = miss.rolling(24, min_periods=6).mean().fillna(0.0).to_numpy()[origins]
        else:
            bias = np.zeros(len(origins))
        if target in WIND:
            bias = bias / self.wind_level[origins]
        cols.append(np.repeat(bias[:, None], HORIZON, axis=1))
        names.append("guidance_error_24h")
        return np.stack(cols, axis=-1).astype(np.float32), names
