"""Data drift (PSI + KS against the same season in earlier years) and model drift (live error).

Weather shifts with the seasons, so comparing this fortnight with the whole history would raise
an alarm every month. The reference is the same time of year instead, and the PSI threshold is
calibrated: how large does PSI get for ordinary past fortnights?
"""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from .config import config, state_dir
from .features import Dataset
from .util import read_json

MONITORED = ["aqi", "pm2_5", "temperature", "humidity", "pressure", "cloud_cover", "uv_index", "wind_speed"]


def psi(reference: np.ndarray, current: np.ndarray, bins: int = 10) -> float:
    reference, current = reference[~np.isnan(reference)], current[~np.isnan(current)]
    if len(reference) < 50 or len(current) < 24:
        return float("nan")
    edges = np.unique(np.quantile(reference, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:
        return float("nan")
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(reference, edges)[0] / len(reference) + 1e-3
    c = np.histogram(current, edges)[0] / len(current) + 1e-3
    return float(((c - r) * np.log(c / r)).sum())


def seasonal_reference(series: pd.Series, end: pd.Timestamp) -> np.ndarray:
    """Values within +-30 days of the same date in every earlier year."""
    half, parts = timedelta(days=config()["drift"]["reference_half_width_days"]), []
    known_break = config()["data"].get("breaks", {}).get(series.name)
    if known_break:                       # older values are on a different scale
        series = series[pd.Timestamp(known_break, tz="UTC"):]
    for years in range(1, 10):
        centre = end - pd.DateOffset(years=years)
        if series.empty or centre + half < series.index[0]:
            break
        parts.append(series[centre - half:centre + half].to_numpy())
    return np.concatenate(parts) if parts else np.array([])


def calibrate(data: Dataset) -> dict[str, float]:
    """95th percentile of PSI over past fortnights, never below the usual 0.25."""
    cfg = config()["drift"]
    window = timedelta(days=cfg["window_days"])
    first, last = data.index[0] + timedelta(days=365), data.index[-1] - window
    out = {}
    for col in MONITORED:
        values = [psi(seasonal_reference(data.truth[col], end), data.truth[col][end - window:end].to_numpy())
                  for end in pd.date_range(first, last, freq="10D")] if first < last else []
        values = [v for v in values if v == v]
        out[col] = max(cfg["psi_floor"], float(np.quantile(values, 0.95))) if values else cfg["psi_floor"]
    return out


def data_drift(data: Dataset) -> list[dict]:
    end = data.index[-1]
    window = timedelta(days=config()["drift"]["window_days"])
    limits = (read_json(state_dir() / "training_report.json", {}) or {}).get("drift_thresholds", {})
    events = []
    for col in MONITORED:
        reference = seasonal_reference(data.truth[col], end)
        current = data.truth[col][end - window:end].dropna().to_numpy()
        value = psi(reference, current)
        limit = limits.get(col, config()["drift"]["psi_floor"])
        if value != value:
            events.append(dict(kind="data", subject=col, value=None, threshold=limit, drifted=False,
                               detail={"note": "not enough data"}))
            continue
        reference = reference[~np.isnan(reference)]
        ks = ks_2samp(reference, current)
        events.append(dict(kind="data", subject=col, value=value, threshold=limit, drifted=bool(value > limit),
                           detail={"ks": round(float(ks.statistic), 4), "recent_mean": round(float(current.mean()), 2),
                                   "reference_mean": round(float(reference.mean()), 2)}))
    return events


def match_actuals(forecasts: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    """Long table of forecast and observed values for past hours."""
    if forecasts.empty:
        return pd.DataFrame(columns=["target", "issued_at", "target_time", "horizon", "forecast", "actual", "mode"])
    parts = []
    for col in ["aqi", "temperature", "humidity", "precipitation", "uv_index", "wind_speed"]:
        part = forecasts[["issued_at", "target_time", "horizon", "mode"]].assign(target=col, forecast=forecasts[col])
        part["actual"] = truth[col].reindex(forecasts["target_time"]).to_numpy()
        parts.append(part)
    return pd.concat(parts).dropna(subset=["forecast", "actual"])


def model_drift(forecasts: pd.DataFrame, data: Dataset, expected: dict[str, float]) -> list[dict]:
    """Live error over the last week against the error measured on the test year."""
    cfg = config()["drift"]
    recent = forecasts[forecasts["target_time"] > data.index[-1] - timedelta(days=cfg["model_window_days"])]
    matched, events = match_actuals(recent, data.truth), []
    for target, base in expected.items():
        part = matched[matched["target"] == target]
        if len(part) < cfg["model_min_samples"] or not base:
            events.append(dict(kind="model", subject=target, value=None, threshold=cfg["model_ratio_threshold"],
                               drifted=False, detail={"note": f"{len(part)} matched hours, "
                                                      f"{cfg['model_min_samples']} needed"}))
            continue
        rmse = float(np.sqrt(((part["forecast"] - part["actual"]) ** 2).mean()))
        ratio = rmse / base
        events.append(dict(kind="model", subject=target, value=ratio, threshold=cfg["model_ratio_threshold"],
                           drifted=bool(ratio > cfg["model_ratio_threshold"]),
                           detail={"live_rmse": round(rmse, 3), "expected_rmse": round(base, 3), "hours": len(part)}))
    return events
