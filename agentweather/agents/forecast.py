"""Forecast Agent: 24-hour predictions for all metrics from the champion models."""
from __future__ import annotations

from datetime import timedelta

import numpy as np
import pandas as pd

from ..config import HORIZON, TARGETS
from ..models.base import make
from ..sources import wind_direction
from .context import Context


def forecast(ctx: Context, run_id: str) -> dict:
    data, origin = ctx.data, np.array([ctx.position])
    issued = data.index[ctx.position]
    values, sources, bands, fallbacks = {}, {}, {}, []
    for target in TARGETS:
        try:
            model = ctx.registry.load(target)
            if model is None:
                raise LookupError("no champion for the current feature set")
            prediction, meta = model.predict(data, origin)[0], ctx.registry.meta(target)
            if not np.isfinite(prediction).all():
                raise ValueError("non-finite forecast")
            sources[target] = f"{meta['model']} v{meta['version']}"
            bands[target] = (np.array(meta["interval"]["low"]), np.array(meta["interval"]["high"]))
        except Exception as exc:
            name = "persistence" if target == "rain_prob" else "seasonal_naive"
            prediction = make(name, target).predict(data, origin)[0]
            if not np.isfinite(prediction).all():
                raise RuntimeError(f"no usable forecast for {target}: {exc}") from exc
            sources[target] = f"{name} (fallback)"
            fallbacks.append({"target": target, "reason": f"{type(exc).__name__}: {exc}"[:200]})
        values[target] = prediction

    frame = pd.DataFrame({t: values[t] for t in ("aqi", "temperature", "humidity", "precipitation", "uv_index",
                                                 "wind_speed", "rain_prob")},
                         index=pd.date_range(issued + timedelta(hours=1), periods=HORIZON, freq="h"))
    frame["wind_direction"] = wind_direction(values["wind_u"], values["wind_v"])
    frame.loc[frame["precipitation"] < 0.05, "precipitation"] = 0.0
    frame = frame.round({"aqi": 0, "temperature": 1, "humidity": 0, "precipitation": 2, "uv_index": 1,
                         "wind_speed": 1, "wind_direction": 0, "rain_prob": 3})
    intervals = []
    for h in range(HORIZON):
        row = {}
        for t in ("aqi", "temperature", "humidity", "precipitation", "uv_index", "wind_speed"):
            if t in bands:
                spec = TARGETS[t]
                lo, hi = (float(np.clip(values[t][h] + b[h], spec.low, spec.high)) for b in bands[t])
                centre = float(frame[t].iloc[h])
                row[t] = [round(min(lo, centre), 2), round(max(hi, centre), 2)]
        intervals.append(row)
    frame["intervals"], frame["sources"] = intervals, [sources] * HORIZON
    ctx.ledger.save_forecast(run_id, issued, frame, ctx.mode)
    decision = "Champion models used for every metric" if not fallbacks else \
        f"Fallback used for {', '.join(f['target'] for f in fallbacks)}"
    return {"status": "degraded" if fallbacks else "ok", "decision": decision,
            "detail": {"issued_at": str(issued), "models": sources, "fallbacks": fallbacks}}
