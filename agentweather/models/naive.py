"""Baselines every trained model has to beat."""
import numpy as np
import pandas as pd

from ..config import HORIZON
from .base import Forecaster


class Persistence(Forecaster):
    """The next 24 hours equal the latest value."""
    name, family, is_baseline = "persistence", "Baseline", True

    def fit(self, data, origins):
        return self

    def raw(self, data, origins):
        return np.repeat(data.series(self.target)[origins][:, None], HORIZON, axis=1)


class SeasonalNaive(Persistence):
    """Each hour equals the same hour yesterday."""
    name = "seasonal_naive"

    def raw(self, data, origins):
        return data.series(self.target)[origins[:, None] + np.arange(1, HORIZON + 1) - 24]


class Climatology(Persistence):
    """Average for the calendar month and hour, learned from training data."""
    name = "climatology"

    def _keys(self, data, origins):
        times = pd.date_range(data.index[0], periods=len(data.index) + HORIZON, freq="h")
        pos = np.asarray(origins)[:, None] + np.arange(1, HORIZON + 1)
        return times.month.to_numpy()[pos] - 1, times.hour.to_numpy()[pos]

    def fit(self, data, origins):
        y = data.y(self.target, origins)
        ok = ~np.isnan(y)
        month, hour = self._keys(data, origins)
        total, count = np.zeros((12, 24)), np.zeros((12, 24))
        np.add.at(total, (month[ok], hour[ok]), y[ok])
        np.add.at(count, (month[ok], hour[ok]), 1)
        overall = y[ok].mean()
        self.table = (total + overall * 5) / (count + 5)      # shrink thin cells to the mean
        return self

    def raw(self, data, origins):
        return self.table[self._keys(data, origins)]


MODELS = {m.name: m for m in (Persistence, SeasonalNaive, Climatology)}
