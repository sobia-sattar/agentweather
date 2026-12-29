import joblib
import numpy as np
import pytest

from agentweather.models.base import candidates, make
from agentweather.models.sarimax import CONTEXT_HOURS, _model
from agentweather.registry import ModelRegistry
from agentweather.training import splits, train


@pytest.fixture(scope="module")
def origins(data):
    w = splits(data.index)
    return data.origins(*w["train"], 11), data.origins(*w["test"], 29)


@pytest.mark.parametrize("target,name", [("temperature", n) for n in candidates("temperature")]
                         + [("rain_prob", n) for n in candidates("rain_prob")])
def test_every_model_fits_predicts_and_reloads(data, origins, tmp_path, target, name):
    fit, test = origins
    model = make(name, target).fit(data, fit)
    p = model.predict(data, test)
    assert p.shape == (len(test), 24) and np.isfinite(p).all()
    if target == "rain_prob":
        assert p.min() >= 0 and p.max() <= 1
    joblib.dump(model, tmp_path / "m")
    np.testing.assert_allclose(joblib.load(tmp_path / "m").predict(data, test), p, rtol=1e-5)
    live = model.predict(data, np.array([len(data.index) - 1]))       # forecast from the newest hour
    assert np.isfinite(live).all()


def test_trained_model_beats_baseline(data, origins):
    fit, test = origins
    y = data.y("temperature", test)
    rmse = lambda n: np.sqrt(np.nanmean((make(n, "temperature").fit(data, fit).predict(data, test) - y) ** 2))
    assert rmse("ridge") < rmse("seasonal_naive") and rmse("gradient_boosting") < rmse("seasonal_naive")


def test_fast_sarimax_equals_refiltering(data, origins):
    fit, test = origins
    m, test = make("sarimax", "temperature").fit(data, fit), test[:12]
    fast, s = m.raw(data, test), data.series("temperature") / m.scale
    first = test.min() + 1 - CONTEXT_HOURS
    slow = np.asarray(_model(s[first:test[-1] + 1]).filter(m.params).forecast(24)) * m.scale
    np.testing.assert_allclose(fast[-1], slow, rtol=1e-6)


def test_training_promotes_first_model_then_demands_improvement(data, ledger, state):
    registry, fast = ModelRegistry(), {"seasonal_naive", "ridge"}
    first = train(data, ledger, registry, ["temperature"], fast)
    assert first["targets"]["temperature"]["gate"]["promoted"] and registry.champions() == {"temperature": 1}
    second = train(data, ledger, registry, ["temperature"], fast)["targets"]["temperature"]["gate"]
    assert not second["promoted"] and registry.champions() == {"temperature": 1}     # same model, no gain
    assert list(ledger.query("SELECT promoted FROM promotions").promoted) == [1, 0]
    perf = ledger.query("SELECT DISTINCT model, split FROM model_performance")
    assert len(perf) == 4


def test_better_challenger_replaces_champion(data, ledger, state):
    registry = ModelRegistry()
    train(data, ledger, registry, ["temperature"], {"persistence"})
    r = train(data, ledger, registry, ["temperature"], {"persistence", "ridge"})["targets"]["temperature"]["gate"]
    assert r["promoted"] and registry.meta("temperature")["model"] == "ridge"


def test_one_broken_family_does_not_stop_training(data, ledger, state, monkeypatch):
    from agentweather.models.tabular import RidgeModel
    monkeypatch.setattr(RidgeModel, "fit", lambda *a: 1 / 0)
    r = train(data, ledger, ModelRegistry(), ["temperature"], {"seasonal_naive", "ridge"})
    assert r["failures"][0]["model"] == "ridge" and r["targets"]["temperature"]["winner"] == "seasonal_naive"
