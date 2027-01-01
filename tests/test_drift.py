import numpy as np
import pandas as pd

from agentweather.agents.context import Context
from agentweather.agents.graph import run_agents
from agentweather.drift import data_drift, model_drift, psi
from agentweather.features import Dataset
from agentweather.ledger import iso, now_utc
from agentweather.registry import ModelRegistry
from agentweather.quality import prepare


def test_psi_separates_same_from_shifted():
    rng = np.random.default_rng(0)
    a = rng.normal(0, 1, 5000)
    assert psi(a, rng.normal(0, 1, 2000)) < 0.05 < 0.5 < psi(a, rng.normal(1.5, 1, 2000))


def shifted(raw):
    df = raw.copy()
    df.iloc[-14 * 24:, df.columns.get_indexer(["temperature", "pm2_5", "aqi", "wind_speed"])] *= 2.2
    df["temperature"] = df["temperature"].clip(upper=54)
    return Dataset.build(*prepare(df)[:2])


def test_shifted_data_triggers_one_retrain(raw, ledger, state):
    data = shifted(raw)
    hits = {e["subject"] for e in data_drift(data) if e["drifted"]}
    assert {"aqi", "pm2_5", "wind_speed"} <= hits
    trained = []
    ctx = Context(data, ledger, ModelRegistry())
    _, first = run_agents(ctx, lambda: trained.append(1) or {})
    _, second = run_agents(ctx, lambda: trained.append(1) or {})
    assert first["drift"]["detail"]["retrain"] and "retrain" in first
    assert not second["drift"]["detail"]["retrain"] and "already requested" in second["drift"]["decision"]
    assert len(trained) == 1
    log = ledger.query("SELECT * FROM drift_events WHERE drifted=1")
    assert {"retraining requested"} < set(log.action) and log[["checked_at", "subject", "kind", "value", "threshold"]].notna().all().all()
    assert first["drift"]["detail"]["alert_team"] and not second["drift"]["detail"]["alert_team"]     # told once


def forecasts(data, error):
    idx = data.index[-100:]
    df = pd.DataFrame({c: data.truth[c].reindex(idx).to_numpy() for c in
                       ["aqi", "temperature", "humidity", "precipitation", "uv_index", "wind_speed"]})
    df["temperature"] += error
    return df.assign(target_time=idx, issued_at=idx, horizon=1, mode="live")


def test_model_drift_ratio(data):
    find = lambda ev: next(e for e in ev if e["subject"] == "temperature")
    assert not find(model_drift(forecasts(data, 1.0), data, {"temperature": 1.0}))["drifted"]
    bad = find(model_drift(forecasts(data, 3.0), data, {"temperature": 1.0}))
    assert bad["drifted"] and abs(bad["value"] - 3) < 0.01
    few = find(model_drift(forecasts(data, 3.0).tail(10), data, {"temperature": 1.0}))
    assert not few["drifted"] and few["value"] is None


def test_team_hears_about_a_retraining_for_drift_found_earlier(data, ledger, monkeypatch):
    """Seen on 31 December 2026: the first finding came up in a training run, which tells nobody."""
    from agentweather.agents import drift as module
    event = {"kind": "model", "subject": "temperature", "value": 1.6, "threshold": 1.35,
             "drifted": 1, "detail": "{}"}
    monkeypatch.setattr(module, "data_drift", lambda *_: [])
    monkeypatch.setattr(module, "model_drift", lambda *_: [dict(event)])
    ctx = Context(data, ledger, ModelRegistry())
    now = iso(now_utc())
    ledger.insert("runs", run_id="t", started_at=now, finished_at=now, kind="training", status="ok")
    first = module.drift(ctx, ledger.start_run("agents"))["detail"]
    second = module.drift(ctx, ledger.start_run("agents"))["detail"]
    assert (first["retrain"], first["alert_team"], second["alert_team"]) == (False, True, False)
    with ledger.connect() as db:
        db.execute("DELETE FROM runs WHERE run_id='t'")                      # the pause after training is over
    third = module.drift(ctx, ledger.start_run("agents"))["detail"]
    assert third["retrain"] and third["alert_team"]


def test_a_trace_of_rain_in_a_dry_month_is_not_drift():
    """Seen on 1 January 2027: 0.009 mm of live error counted as 28 times the error expected for January."""
    from agentweather.agents.drift import expected_error
    rain = {"expected_rmse": 0.425, "expected_rmse_by_month": {"1": 0.0003, "7": 0.656, "12": 0.0}}
    assert 0.009 / expected_error(rain, 1) < 1.35 and 0.009 / expected_error(rain, 12) < 1.35
    assert expected_error(rain, 7) == 0.656 and expected_error({"expected_rmse": 0.8}, 1) == 0.8 and expected_error(None, 1) is None
