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
from .base import Forecaster

SEED = config()["training"]["random_state"]


class Tabular(Forecaster):
    """One model over all horizons, with the horizon as a feature."""

    def estimator(self):
        raise NotImplementedError

    @property
    def probability(self):
        return TARGETS[self.target].kind == "probability"

    def fit(self, data, origins):
        cube, self.feature_names = data.tensor(self.target, origins)
        delta = (data.y(self.target, origins) - data.anchor(self.target, origins)) / data.scale(self.target, origins)
        ok = ~np.isnan(delta)
        self.model = self.estimator()
        self.model.fit(cube[ok], delta[ok].astype(int) if self.probability else delta[ok])
        return self

    def raw(self, data, origins):
        cube, _ = data.tensor(self.target, origins)
        flat = cube.reshape(-1, cube.shape[-1])
        if self.probability:
            return self.model.predict_proba(flat)[:, 1].reshape(len(origins), HORIZON)
        delta = self.model.predict(flat).reshape(len(origins), HORIZON)
        return delta * data.scale(self.target, origins) + data.anchor(self.target, origins)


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
        cube, self.feature_names = data.tensor(self.target, origins)
        delta = (data.y(self.target, origins) - data.anchor(self.target, origins)) / data.scale(self.target, origins)
        self.models = []
        for h in range(HORIZON):
            ok = ~np.isnan(delta[:, h])
            y = delta[ok, h].astype(int) if self.probability else delta[ok, h]
            self.models.append(self.estimator().fit(cube[ok, h], y))
        return self

    def raw(self, data, origins):
        cube, _ = data.tensor(self.target, origins)
        if self.probability:
            return np.stack([m.predict_proba(cube[:, h])[:, 1] for h, m in enumerate(self.models)], axis=1)
        delta = np.stack([m.predict(cube[:, h]) for h, m in enumerate(self.models)], axis=1)
        return delta * data.scale(self.target, origins) + data.anchor(self.target, origins)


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


MODELS = {m.name: m for m in (RidgeModel, Logistic, RandomForest, GradientBoosting)}
