"""Forecast guidance and alert cut-offs: useful, and free of leakage. Weather here is synthetic."""
import numpy as np
import pandas as pd
import pytest

from agentweather.agents.alert import templates
from agentweather.features import FRESH_HOURS, GUIDED, Dataset
from agentweather.hazards import HAZARDS, detect, tune_cuts
from agentweather.models.base import candidates, make
from agentweather.quality import prepare
from agentweather.training import splits

NAMES = [("rain_prob", "guided_boosting"), ("rain_prob", "guided_logistic"), ("temperature", "guided_ridge"),
         ("temperature", "guided_boosting"), ("wind_speed", "guided_ridge"), ("aqi", "guided_boosting"),
         ("rain_prob", "blend"), ("aqi", "blend"), ("aqi", "aqi_blend"),
         ("precipitation", "rain_blend")]


def make_guidance(inputs):
    rng, out = np.random.default_rng(5), {}
    for d, noise in ((1, 0.3), (2, 0.5)):
        for v in GUIDED:
            out[f"{v}_d{d}"] = inputs[v] + rng.normal(0, noise * inputs[v].std(), len(inputs))
        out[f"precipitation_d{d}"] = out[f"precipitation_d{d}"].clip(lower=0)
    return pd.DataFrame(out, index=inputs.index)


@pytest.fixture(scope="module")
def guided(raw):
    inputs, truth, _ = prepare(raw)
    g = make_guidance(inputs)
    g.iloc[:500] = np.nan                                   # the archive starts later than the observations
    return Dataset.build(inputs, truth, g)


@pytest.mark.parametrize("target,name", NAMES)
def test_guidance_not_yet_published_is_never_used(guided, raw, target, name):
    """Spoil every observation after t, and every guidance value whose run was not out by t."""
    t = 8000
    w = splits(guided.index)
    model = make(name, target).fit(guided, guided.origins(*w["train"], 3))
    spoiled, g = raw.copy(), guided.guidance.iloc[:len(raw)].copy()
    rng = np.random.default_rng(1)
    spoiled.iloc[t + 1:] = rng.uniform(1, 90, spoiled.iloc[t + 1:].shape)
    d1 = [c for c in g if c.endswith("_d1")]
    d2 = [c for c in g if c.endswith("_d2")]
    g.iloc[t + FRESH_HOURS + 1:, g.columns.get_indexer(d1)] = 1e4      # started less than 8 h before t
    g.iloc[t + 25:, g.columns.get_indexer(d2)] = 1e4
    inputs, truth, _ = prepare(spoiled)
    dirty = Dataset.build(inputs, truth, g)
    np.testing.assert_allclose(model.predict(guided, np.array([t])), model.predict(dirty, np.array([t])), rtol=1e-5)


def test_guided_rain_beats_unguided(guided):
    w = splits(guided.index)
    fit, test = guided.origins(*w["train"], 3), guided.origins(*w["test"], 13)
    y = guided.y("rain_prob", test)
    brier = lambda n: np.nanmean((make(n, "rain_prob").fit(guided, fit).predict(guided, test) - y) ** 2)
    assert brier("guided_boosting") < 0.9 * brier("gradient_boosting")


def test_missing_guidance_still_gives_a_forecast(guided, data):
    w = splits(guided.index)
    model = make("guided_ridge", "temperature").fit(guided, guided.origins(*w["train"], 3))
    p = model.predict(data, np.array([len(data.index) - 1]))           # dataset without guidance
    assert np.isfinite(p).all() and p.shape == (1, 24)
    with pytest.raises(ValueError):
        make("guided_ridge", "temperature").fit(data, data.origins(step=50))


def test_guided_models_only_compete_when_guidance_exists():
    assert not any(n.startswith("guided") for n in candidates("aqi"))
    assert {"guided_logistic", "guided_boosting"} < set(candidates("rain_prob", True))


def test_cuts_raise_recall_and_respect_order():
    rng = np.random.default_rng(0)
    truth = rng.gamma(9, 11, 20000)
    smooth = 60 + 0.4 * truth + rng.normal(0, 6, len(truth))           # a forecast that flattens peaks
    cuts = tune_cuts(HAZARDS["aqi"], truth, smooth)
    recall = lambda c: ((smooth >= c) & (truth >= 151)).sum() / (truth >= 151).sum()
    assert recall(cuts["likely"][1]) > recall(151) and cuts["possible"][1] <= cuts["likely"][1] < 151
    assert cuts["likely"][0] < cuts["likely"][1] and cuts["likely"][3] == 301      # too few events: official limit kept


def test_early_alert_says_why():
    f = pd.DataFrame({"aqi": [140.0] * 24, "temperature": 25.0, "humidity": 50.0, "precipitation": 0.0, "uv_index": 3.0,
                      "wind_speed": 10.0, "target_time": pd.date_range("2026-07-01", periods=24, freq="h", tz="UTC"),
                      "intervals": [{}] * 24})
    cuts = {"aqi": {"likely": [100, 138, 201, 301], "possible": [95, 130, 201, 301]}}
    a = detect(f, cuts)[0]
    assert (a["severity"], a["certainty"], a["limit"]) == ("Warning", "likely", 151)
    assert "above the 151 limit" in templates(a)["public"] and detect(f)[0]["severity"] == "Advisory"


def test_rolling_validation_never_looks_ahead(data, ledger, state, monkeypatch):
    """Every fit must end at least 24 hours before the first forecast it is judged on."""
    from agentweather import training
    from agentweather.models.naive import SeasonalNaive
    from agentweather.registry import ModelRegistry
    checked = []

    def fit(self, d, o):
        self.last_seen = int(o.max()) + 24
        return self
    original = SeasonalNaive.predict

    def predict(self, d, o):
        checked.append((self.last_seen, int(np.min(o)), len(o)))
        return original(self, d, o)
    monkeypatch.setattr(SeasonalNaive, "fit", fit)
    monkeypatch.setattr(SeasonalNaive, "predict", predict)
    report = training.train(data, ledger, ModelRegistry(), ["temperature"], {"seasonal_naive"})
    assert len(checked) == 4 and all(last < first for last, first, _ in checked)      # 2 folds, test, gate
    assert checked[0][2] + checked[1][2] == report["origins"]["validation"]


def test_measured_part_of_the_aqi_mean(guided):
    """Worked out by hand: h hours ahead, the 24-hour mean still holds 24-h measured hours."""
    t, h = 6000, 5
    cube, names = guided.rolling_aqi(np.array([t]))
    pm = guided.inputs["pm2_5"].to_numpy()
    assert cube[0, h - 1, names.index("pm2_5_known")] == pytest.approx(pm[t + h - 23:t + 1].sum() / 24, rel=1e-5)
    assert cube[0, h - 1, names.index("pm2_5_if_now")] == pytest.approx(
        (pm[t + h - 23:t + 1].sum() + h * pm[t]) / 24, rel=1e-5)
    assert cube[0, 23, names.index("pm2_5_known")] == 0


def test_rain_blend_is_dry_when_rain_is_unlikely(guided):
    w = splits(guided.index)
    model = make("rain_blend", "precipitation").fit(guided, guided.origins(*w["train"], 3))
    o = guided.origins(*w["test"], 13)
    p, chance = model.predict(guided, o), model.chance.predict(guided, o)
    assert (p[chance < 0.15] == 0).all() and (p[chance >= 0.15] > 0).any()


def test_rain_ties_go_to_the_lower_mean_error():
    from agentweather.training import pick
    scores = {"a": {"rmse": 0.4334, "mae": 0.059}, "b": {"rmse": 0.4346, "mae": 0.046}, "c": {"rmse": 0.46, "mae": 0.01}}
    assert pick("precipitation", scores) == "b" and pick("temperature", scores) == "a"


def test_heavy_rain_watch_is_tuned_on_validation_and_issued_for_the_day(guided, state, ledger):
    from agentweather.agents.alert import alert, rain_watch, templates
    from agentweather.agents.context import Context
    from agentweather.agents.forecast import forecast
    from agentweather.hazards import tune_watch
    from agentweather.registry import ModelRegistry
    from agentweather.util import write_json
    total = np.array([0.0, 1, 2, 9, 12, 30] * 10)
    assert 2 < tune_watch(total, total >= 9) <= 9 and tune_watch(total, total > 100) is None
    ctx = Context(guided, ledger, ModelRegistry(), origin=9000)
    run_id = ledger.start_run("agents")
    forecast(ctx, run_id)
    frame, total = ledger.forecast(run_id), float(guided.rain_total(np.array([9000]))[0])
    assert total > 0 and not rain_watch(ctx, frame, total + 0.1) and not rain_watch(ctx, frame, None)
    found = rain_watch(ctx, frame, total - 0.1)[0]
    assert found["hours"] == 24 and all("next 24 hours" in m and "exact hour" in m for m in templates(found).values())
    assert not rain_watch(Context(guided, ledger, ModelRegistry()), frame, 0.1)      # no published forecast: stay silent
    write_json(state / "training_report.json", {"rain_watch": {"cut": total - 0.1}})
    alert(ctx, run_id)
    assert len(ledger.query("SELECT * FROM alerts WHERE run_id=? AND hazard='precipitation'", (run_id,))) == 1
