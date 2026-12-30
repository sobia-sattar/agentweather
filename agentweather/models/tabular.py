"""Scikit-learn models over the (origin, horizon) feature cube."""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import (HistGradientBoostingClassifier, HistGradientBoostingRegressor, RandomForestClassifier,
                              RandomForestRegressor)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..config import HORIZON, TARGETS, config
from ..features import GUIDED
from .base import Forecaster

SEED = config()["training"]["random_state"]


class Tabular(Forecaster):
    """One model over all horizons, with the horizon as a feature."""

    def estimator(self):
        raise NotImplementedError

    @property
    def probability(self):
        return TARGETS[self.target].kind == "probability"

    def cube(self, data, origins):
        return data.tensor(self.target, origins)

    def anchor(self, data, origins):
        return data.anchor(self.target, origins)

    def fit(self, data, origins):
        cube, self.feature_names = self.cube(data, origins)
        delta = (data.y(self.target, origins) - self.anchor(data, origins)) / data.scale(self.target, origins)
        ok = ~np.isnan(delta)
        self.model = self.estimator()
        self.model.fit(cube[ok], delta[ok].astype(int) if self.probability else delta[ok])
        return self

    def raw(self, data, origins):
        cube, _ = self.cube(data, origins)
        flat = cube.reshape(-1, cube.shape[-1])
        if self.probability:
            return self.model.predict_proba(flat)[:, 1].reshape(len(origins), HORIZON)
        delta = self.model.predict(flat).reshape(len(origins), HORIZON)
        return delta * data.scale(self.target, origins) + self.anchor(data, origins)


class GradientBoosting(Tabular):
    name, family = "gradient_boosting", "Boosted trees"

    def estimator(self):
        args = dict(max_iter=300, learning_rate=0.05, max_leaf_nodes=31, min_samples_leaf=80, l2_regularization=5.0,
                    max_features=0.4, early_stopping=False, random_state=SEED)
        return HistGradientBoostingClassifier(**args) if self.probability else HistGradientBoostingRegressor(**args)


class RandomForest(Tabular):
    name, family = "random_forest", "Bagged trees"

    def estimator(self):
        args = dict(n_estimators=80, min_samples_leaf=25, max_features=0.25, max_samples=0.35, n_jobs=-1,
                    random_state=SEED)
        forest = RandomForestClassifier(**args) if self.probability else RandomForestRegressor(**args)
        return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), forest)


class PerHorizonLinear(Tabular):
    """A separate linear model for each of the 24 horizons."""
    family = "Linear"

    def fit(self, data, origins):
        cube, self.feature_names = self.cube(data, origins)
        delta = (data.y(self.target, origins) - self.anchor(data, origins)) / data.scale(self.target, origins)
        self.models = []
        for h in range(HORIZON):
            ok = ~np.isnan(delta[:, h])
            y = delta[ok, h].astype(int) if self.probability else delta[ok, h]
            self.models.append(self.estimator().fit(cube[ok, h], y))
        return self

    def raw(self, data, origins):
        cube, _ = self.cube(data, origins)
        if self.probability:
            return np.stack([m.predict_proba(cube[:, h])[:, 1] for h, m in enumerate(self.models)], axis=1)
        delta = np.stack([m.predict(cube[:, h]) for h, m in enumerate(self.models)], axis=1)
        return delta * data.scale(self.target, origins) + self.anchor(data, origins)


class RidgeModel(PerHorizonLinear):
    name = "ridge"

    def estimator(self):
        return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                             Ridge(alpha=100.0))


class Logistic(PerHorizonLinear):
    name = "logistic"

    def estimator(self):
        return make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                             LogisticRegression(C=0.01, max_iter=400))


class Guided:
    """Adds published weather-model forecasts and learns to correct them for Karachi.

    Fitted only on origins that have guidance (from 2024), so it never mixes the two regimes."""

    def cube(self, data, origins):
        base, names = data.tensor(self.target, origins)
        extra, extra_names = data.guidance_cube(self.target, origins)
        return np.concatenate([base, extra], axis=2), [*names, *extra_names]

    def anchor(self, data, origins):
        if self.target in GUIDED and self.target != "precipitation":
            extra, names = data.guidance_cube(self.target, origins)
            return extra[..., names.index(f"guidance_{self.target}")] * data.scale(self.target, origins)
        return data.anchor(self.target, origins)

    def fit(self, data, origins):
        usable = origins[data.has_guidance(origins)]
        if len(usable) < 300:
            raise ValueError(f"only {len(usable)} training origins have guidance")
        return super().fit(data, usable)


class GuidedBoosting(Guided, GradientBoosting):
    name = "guided_boosting"


class GuidedRidge(Guided, RidgeModel):
    name = "guided_ridge"


class GuidedLogistic(Guided, Logistic):
    name = "guided_logistic"


class Blend(Forecaster):
    """Plain average of the random forest (long history, no guidance) and the guided linear model.

    They fail in different ways, so the average is steadier than either."""
    name, family = "blend", "Ensemble"

    def fit(self, data, origins):
        linear = GuidedLogistic if TARGETS[self.target].kind == "probability" else GuidedRidge
        self.parts = [m(self.target).fit(data, origins) for m in (RandomForest, linear)]
        return self

    def raw(self, data, origins):
        return np.mean([m.predict(data, origins) for m in self.parts], axis=0)


class RollingAqi:
    """Adds the already measured part of the 24-hour particle means that the US AQI is built from."""

    def cube(self, data, origins):
        base, names = super().cube(data, origins)
        extra, extra_names = data.rolling_aqi(origins)
        return np.concatenate([base, extra], axis=2), [*names, *extra_names]


class RollingForest(RollingAqi, RandomForest):
    """Learns errors relative to how much of the 24-hour mean is still open, which grows with the horizon."""
    SPREAD = (np.arange(1, HORIZON + 1) + 4) / (HORIZON + 4)

    def fit(self, data, origins):
        cube, self.feature_names = self.cube(data, origins)
        delta = (data.y(self.target, origins) - self.anchor(data, origins)) / self.SPREAD
        ok = ~np.isnan(delta)
        self.model = self.estimator().fit(cube[ok], delta[ok])
        return self

    def raw(self, data, origins):
        cube, _ = self.cube(data, origins)
        delta = self.model.predict(cube.reshape(-1, cube.shape[-1])).reshape(len(origins), HORIZON)
        return delta * self.SPREAD + self.anchor(data, origins)


class RollingRidge(RollingAqi, GuidedRidge):
    pass


class AqiBlend(Blend):
    """Blend that knows how the AQI is computed."""
    name = "aqi_blend"

    def fit(self, data, origins):
        self.parts = [m(self.target).fit(data, origins) for m in (RollingForest, RollingRidge)]
        return self


class RainBlend(Blend):
    """Average of the blend and guided boosting, and no rain at all where rain is unlikely.

    Regression spreads small amounts over dry hours. The rain-probability blend decides which hours are dry."""
    name, DRY_BELOW = "rain_blend", 0.15

    def fit(self, data, origins):
        self.parts = [m(self.target).fit(data, origins) for m in (Blend, GuidedBoosting)]
        self.chance = Blend("rain_prob").fit(data, origins)
        return self

    def raw(self, data, origins):
        return np.where(self.chance.predict(data, origins) >= self.DRY_BELOW, super().raw(data, origins), 0.0)


MODELS = {m.name: m for m in (Blend, AqiBlend, RainBlend, RidgeModel, Logistic, RandomForest, GradientBoosting, GuidedBoosting, GuidedRidge,
                              GuidedLogistic)}
