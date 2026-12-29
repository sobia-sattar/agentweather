"""Validation and causal imputation.

Two rules prevent leakage: gaps in model inputs are filled only from earlier hours, and
gaps in targets are never filled (those rows are left out of training and scoring).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import pandas as pd

from .sources import FUSED_COLUMNS, RAW_COLUMNS, wind_components

LIMITS = {"temperature": (-10, 55), "humidity": (0, 100), "dew_point": (-40, 40), "pressure": (850, 1100),
          "cloud_cover": (0, 100), "precipitation": (0, 200), "wind_speed": (0, 250), "wind_direction": (0, 360),
          "wind_gusts": (0, 350), "aqi": (0, 1000), "pm2_5": (0, 2000), "pm10": (0, 6000), "ozone": (0, 1000),
          "no2": (0, 2000), "uv_index": (0, 20)}


@dataclass
class QualityReport:
    rows: int
    start: str
    end: str
    missing_hours: int
    duplicate_hours: int
    out_of_range: dict
    missing_values: dict
    imputed: dict
    still_missing: dict

    def to_dict(self) -> dict:
        return asdict(self)


def validate(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Regular hourly index, impossible values removed. No filling."""
    absent = [c for c in RAW_COLUMNS if c not in raw]
    if absent:
        raise ValueError(f"missing columns: {absent}")
    if raw.empty:
        raise ValueError("no observations")
    duplicates = int(raw.index.duplicated().sum())
    df = raw[~raw.index.duplicated(keep="last")].sort_index().reindex(columns=[*RAW_COLUMNS, *FUSED_COLUMNS])
    df = df.astype(float)
    full = pd.date_range(df.index[0], df.index[-1], freq="h", name="time")
    gaps = len(full) - len(df)
    df = df.reindex(full)
    bad = {}
    for col, (lo, hi) in LIMITS.items():
        mask = (df[col] < lo) | (df[col] > hi)
        if mask.any():
            bad[col] = int(mask.sum())
            df.loc[mask, col] = float("nan")
    return df, {"missing_hours": gaps, "duplicate_hours": duplicates, "out_of_range": bad}


def impute(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Causal fill: carry forward up to 3 h, then the same hour on up to 7 earlier days."""
    out, filled = df.copy(), {}
    for col in df:
        before = int(out[col].isna().sum())
        if not before:
            continue
        if col != "precipitation":          # never smear a shower into later hours
            out[col] = out[col].ffill(limit=3)
        for day in range(1, 8):
            if not out[col].isna().any():
                break
            out[col] = out[col].fillna(out[col].shift(24 * day))
        filled[col] = before - int(out[col].isna().sum())
    return out, filled


def prepare(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, QualityReport]:
    """Returns (inputs with causal fills, targets untouched, report)."""
    checked, notes = validate(raw)
    inputs, filled = impute(checked)
    for frame in (checked, inputs):
        frame["wind_u"], frame["wind_v"] = wind_components(frame["wind_speed"], frame["wind_direction"])
    report = QualityReport(
        rows=len(checked), start=str(checked.index[0]), end=str(checked.index[-1]),
        missing_values={c: int(n) for c, n in checked[RAW_COLUMNS].isna().sum().items() if n},
        imputed=filled, still_missing={c: int(n) for c, n in inputs[RAW_COLUMNS].isna().sum().items() if n}, **notes)
    return inputs, checked, report
