"""Shared interface and the list of candidate models."""
from __future__ import annotations

import numpy as np

from ..config import TARGETS
from ..features import Dataset


class Forecaster:
    """Fits one target and returns a (origins, 24) array."""
    name = family = "base"
    is_baseline = False

    def __init__(self, target: str):
        self.target = target

    def fit(self, data: Dataset, origins: np.ndarray) -> "Forecaster":
        raise NotImplementedError

    def raw(self, data: Dataset, origins: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def predict(self, data: Dataset, origins: np.ndarray) -> np.ndarray:
        spec = TARGETS[self.target]
        return np.clip(self.raw(data, np.asarray(origins)), spec.low, spec.high)


FAMILIES = {
    "persistence": "Baseline", "seasonal_naive": "Baseline", "climatology": "Baseline",
    "ridge": "Linear", "logistic": "Linear", "random_forest": "Bagged trees",
    "gradient_boosting": "Boosted trees", "sarimax": "Statistical", "lstm": "Deep learning",
    "guided_ridge": "Linear", "guided_logistic": "Linear", "guided_boosting": "Boosted trees", "blend": "Ensemble",
    "aqi_blend": "Ensemble", "rain_blend": "Ensemble",
}


def make(name: str, target: str) -> Forecaster:
    # Imported on demand so that serving a tree model never needs PyTorch.
    if name in ("persistence", "seasonal_naive", "climatology"):
        from . import naive as module
    elif name in ("ridge", "logistic", "random_forest", "gradient_boosting") or name.endswith("blend") or name.startswith("guided_"):
        from . import tabular as module
    elif name == "sarimax":
        from . import sarimax as module
    elif name == "lstm":
        from . import deep as module
    else:
        raise KeyError(name)
    return module.MODELS[name](target)


def candidates(target: str, guidance: bool = False) -> list[str]:
    extra = (["guided_logistic" if TARGETS[target].kind == "probability" else "guided_ridge", "guided_boosting", "blend"]
             if guidance else [])
    extra += {"aqi": ["aqi_blend"], "precipitation": ["rain_blend"]}.get(target, []) if guidance else []
    if TARGETS[target].kind == "probability":
        return ["persistence", "seasonal_naive", "climatology", "logistic", "random_forest", "gradient_boosting", "lstm",
                *extra]
    return ["persistence", "seasonal_naive", "ridge", "random_forest", "gradient_boosting", "sarimax", "lstm", *extra]
