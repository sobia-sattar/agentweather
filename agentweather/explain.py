"""SHAP explanations.

SHAP is computed on the gradient-boosting model of each target. When another model won the
target, that is a surrogate explanation, and both the output and the dashboard label it
as one.
"""
from __future__ import annotations

import numpy as np
import shap

from .features import Dataset
from .models.base import make

SAMPLES = 400


def explain_target(data: Dataset, target: str, winner: str, fit_origins, sample_origins) -> dict:
    explained = "guided_boosting" if winner.endswith("blend") or winner.startswith("guided_") else "gradient_boosting"
    surrogate = winner != explained
    model = make(explained, target).fit(data, fit_origins)
    cube, names = model.cube(data, sample_origins)
    rng = np.random.default_rng(0)
    rows = cube.reshape(-1, cube.shape[-1])
    rows = rows[rng.choice(len(rows), min(SAMPLES, len(rows)), replace=False)]
    values = shap.TreeExplainer(model.model).shap_values(rows)
    values = np.asarray(values[1] if isinstance(values, list) else values)
    if values.ndim == 3:
        values = values[..., 1]
    importance = np.abs(values).mean(axis=0)
    top = np.argsort(importance)[::-1][:12]
    return {"model": explained, "winner": winner, "surrogate": surrogate, "samples": len(rows),
            "features": [{"name": names[i], "importance": importance[i],
                          "shap": values[:150, i].tolist(), "value": np.nan_to_num(rows[:150, i]).tolist()} for i in top]}
