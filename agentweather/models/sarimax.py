"""Seasonal ARIMA per target. Parameters come from training data; the Kalman filter then runs over
new observations, so each forecast starts from a current state without refitting."""
from __future__ import annotations

import warnings

import numpy as np
from statsmodels.tsa.statespace.sarimax import SARIMAX

from ..config import HORIZON
from .base import Forecaster

ORDER, SEASONAL = (2, 0, 1), (0, 1, 1, 24)
FIT_HOURS, CONTEXT_HOURS = 24 * 60, 24 * 14


def _model(y):
    return SARIMAX(y, order=ORDER, seasonal_order=SEASONAL, enforce_stationarity=False, enforce_invertibility=False)


class Sarimax(Forecaster):
    name, family = "sarimax", "Statistical"

    def fit(self, data, origins):
        end = int(origins.max()) + HORIZON + 1
        y = data.series(self.target)[max(0, end - FIT_HOURS):end]
        self.scale = float(np.nanstd(y)) or 1.0
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self.params = np.asarray(_model(y / self.scale).fit(disp=False, maxiter=60).params)
        return self

    def raw(self, data, origins):
        """One Kalman pass over the span, then project each origin's state forward.

        y(t+h|t) = Z T^(h-1) a(t+1|t), the same forecast as refiltering per origin, far faster."""
        s = data.series(self.target) / self.scale
        first = max(0, int(origins.min()) + 1 - CONTEXT_HOURS)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fit = _model(s[first:int(origins.max()) + 1]).filter(self.params)
        ssm = fit.model.ssm
        row, transition = np.atleast_2d(np.squeeze(ssm["design"])), np.squeeze(ssm["transition"])
        steps = [row]
        for _ in range(HORIZON - 1):
            steps.append(steps[-1] @ transition)
        out = (np.concatenate(steps) @ fit.predicted_state[:, origins - first + 1]).T
        yesterday = s[origins[:, None] + np.arange(1, HORIZON + 1) - 24]
        return np.where(np.isfinite(out), out, yesterday) * self.scale


MODELS = {"sarimax": Sarimax}
