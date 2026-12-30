"""Scores. Everything here works on (origins, 24) arrays with NaN for unobserved hours."""
from __future__ import annotations

import numpy as np

from .config import TARGETS


def score(target: str, y: np.ndarray, p: np.ndarray) -> dict:
    ok = ~np.isnan(y) & ~np.isnan(p)
    a, b = y[ok], p[ok]
    if not len(a):
        return {"n": 0, "rmse": None, "mae": None, "r2": None, "brier": None}
    err = b - a
    spread = float(((a - a.mean()) ** 2).sum())
    out = {"n": int(len(a)), "rmse": float(np.sqrt((err ** 2).mean())), "mae": float(np.abs(err).mean()),
           "r2": float(1 - (err ** 2).sum() / spread) if spread > 0 else None, "brier": None}
    if TARGETS[target].kind == "probability":
        out["brier"] = float((err ** 2).mean())
    return out


def by_horizon(y: np.ndarray, p: np.ndarray) -> list[float | None]:
    out = []
    for h in range(y.shape[1]):
        ok = ~np.isnan(y[:, h]) & ~np.isnan(p[:, h])
        out.append(float(np.sqrt(((y[ok, h] - p[ok, h]) ** 2).mean())) if ok.any() else None)
    return out


def direction_mae(u, v, pu, pv, min_speed: float = 5.0) -> float | None:
    """Mean angular error in degrees, ignoring near-calm hours where direction means little."""
    actual, forecast = np.arctan2(u, v), np.arctan2(pu, pv)
    ok = np.hypot(u, v) >= min_speed
    if not ok.any():
        return None
    diff = np.degrees(np.abs((forecast - actual + np.pi) % (2 * np.pi) - np.pi))[ok]
    return float(np.nanmean(diff))


def event_scores(y: np.ndarray, p: np.ndarray, threshold: float, cut: float | None = None) -> dict:
    """How well 'the forecast reaches `cut`' (default: the threshold) matches 'the threshold was crossed'."""
    ok = ~np.isnan(y) & ~np.isnan(p)
    actual, forecast = y[ok] >= threshold, p[ok] >= (threshold if cut is None else cut)
    tp, fp, fn = int((actual & forecast).sum()), int((~actual & forecast).sum()), int((actual & ~forecast).sum())
    return {"threshold": threshold, "events": tp + fn, "hits": tp, "false_alarms": fp, "misses": fn,
            "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None}
