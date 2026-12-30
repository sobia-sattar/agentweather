import json

import numpy as np
import pandas as pd
import pytest

from agentweather import llm
from agentweather.agents import run_agents
from agentweather.agents import graph as graph_module
from agentweather.agents.context import Context
from agentweather.agents.report import facts, template, wrong_numbers
from agentweather.hazards import detect, heat_index
from agentweather.ledger import FORECAST_COLUMNS, iso
from agentweather.registry import ModelRegistry
from agentweather.training import train


@pytest.fixture
def ctx(data, ledger, state):
    registry = ModelRegistry()
    train(data, ledger, registry, None, {"persistence", "seasonal_naive", "climatology", "ridge", "logistic"})
    return Context(data, ledger, registry)


def frame(**cols):
    base = dict(aqi=60, temperature=25, humidity=50, precipitation=0, uv_index=3, wind_speed=10, wind_direction=200, rain_prob=0)
    df = pd.DataFrame({k: np.full(24, float(cols.get(k, v))) if np.isscalar(cols.get(k, v)) else cols[k] for k, v in base.items()})
    df["target_time"] = pd.date_range("2026-07-01", periods=24, freq="h", tz="UTC")
    df["intervals"] = [cols.get("intervals", {})] * 24
    return df


def test_full_graph_leaves_a_complete_trail(ctx):
    run_id, outcomes = run_agents(ctx)
    assert list(outcomes) == ["forecast", "alert", "report", "drift"]
    assert {o["status"] for o in outcomes.values()} == {"ok"}
    fc = ctx.ledger.forecast(run_id)
    assert len(fc) == 24 and fc[FORECAST_COLUMNS].notna().all().all()
    assert fc.target_time.iloc[0] == ctx.data.index[-1] + pd.Timedelta(hours=1)
    for r in fc.itertuples():
        for k, (lo, hi) in r.intervals.items():
            assert lo <= getattr(r, k) <= hi
    trail = ctx.ledger.query("SELECT agent, latency_ms, decision FROM agent_runs WHERE run_id=?", (run_id,))
    assert len(trail) == 4 and (trail.latency_ms > 0).all() and trail.decision.notna().all()
    assert ctx.ledger.query("SELECT status FROM llm_calls").status.eq("skipped").all()     # no key: said so
    assert ctx.ledger.query("SELECT author FROM reports").author[0] == "template"


def test_missing_models_degrade_to_baseline(data, ledger, state):
    run_id, outcomes = run_agents(Context(data, ledger, ModelRegistry()))
    assert outcomes["forecast"]["status"] == "degraded" and len(ledger.forecast(run_id)) == 24
    assert "fallback" in ledger.forecast(run_id).sources[0]["aqi"]


def test_failed_forecast_skips_to_drift(ctx, monkeypatch):
    calls = []

    def boom(*_):
        calls.append(1)
        raise RuntimeError("model store offline")
    monkeypatch.setattr(graph_module, "forecast", boom)
    run_id, outcomes = run_agents(ctx)
    assert list(outcomes) == ["forecast", "drift"] and len(calls) == 2
    row = ctx.ledger.query("SELECT * FROM agent_runs WHERE agent='forecast'").iloc[-1]
    assert row.status == "failed" and row.attempts == 2 and "offline" in row.error
    assert ctx.ledger.query("SELECT status FROM runs WHERE run_id=?", (run_id,)).status[0] == "failed"


@pytest.mark.parametrize("cols,expected", [
    ({}, []),
    ({"aqi": 100}, []), ({"aqi": 101}, [("aqi", "Advisory")]), ({"aqi": 151}, [("aqi", "Warning")]),
    ({"aqi": 201}, [("aqi", "Severe")]), ({"aqi": 301}, [("aqi", "Emergency")]),
    ({"uv_index": 7.9}, []), ({"uv_index": 8}, [("uv_index", "Advisory")]), ({"uv_index": 11}, [("uv_index", "Warning")]),
    ({"wind_speed": 62}, [("wind_speed", "Warning")]), ({"precipitation": 20}, [("precipitation", "Severe")]),
    ({"temperature": 38, "humidity": 60}, [("heat", "Emergency")]),
    ({"temperature": 5}, [("cold", "Advisory")]), ({"temperature": -1}, [("cold", "Warning")]),
    ({"humidity": 96}, [("humidity", "Advisory")]), ({"humidity": 11}, [("dry_air", "Warning")]),
])
def test_alert_thresholds(cols, expected):
    assert [(a["hazard"], a["severity"]) for a in detect(frame(**cols))] == expected


def test_alert_window_and_possible_alerts():
    aqi = np.full(24, 80.0)
    aqi[5:9] = [120, 180, 160, 110]
    a = detect(frame(aqi=aqi))[0]
    assert (a["hours"], a["peak"], a["start_time"].hour, a["end_time"].hour, a["peak_time"].hour) == (4, 180, 5, 8, 6)
    b = detect(frame(aqi=90, intervals={"aqi": [60, 170]}))[0]
    assert (b["severity"], b["certainty"]) == ("Warning", "possible")


def test_heat_index_against_nws_table():
    f = lambda t, r: float(heat_index((t - 32) * 5 / 9, r)) * 9 / 5 + 32
    assert f(90, 50) == pytest.approx(95, abs=1) and f(100, 60) == pytest.approx(129, abs=1.5) and f(70, 50) < 72


def fake_llm(monkeypatch, replies):
    seen = []

    class Reply:
        def __init__(self, item):
            self.status_code = item if isinstance(item, int) else 200
            self.ok, self.text, self.headers = self.status_code < 400, str(item), {}
            self.body = {"choices": [{"message": {"content": item}}], "usage": {"total_tokens": 9}}

        def json(self):
            return self.body

    def post(url, json=None, **_):
        seen.append(json["model"])
        return Reply(replies.pop(0))
    monkeypatch.setattr(llm.requests, "post", post)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    return seen


def test_llm_falls_back_to_second_model(ledger, monkeypatch):
    seen = fake_llm(monkeypatch, [429, 503, "hello"])
    assert llm.ask(ledger, "r", "report", "s", "u") == ("hello", "openai/gpt-oss-20b")
    assert seen == ["openai/gpt-oss-120b"] * 2 + ["openai/gpt-oss-20b"]
    log = ledger.query("SELECT status, prompt, response FROM llm_calls ORDER BY id")
    assert list(log.status) == ["error", "error", "ok"] and "[user]\nu" in log.prompt[0]


def test_invented_numbers_are_rejected(ctx, monkeypatch):
    fake_llm(monkeypatch, ["Big news\n\n" + "Temperatures hit 87 degrees tomorrow. " * 15] * 60)
    run_id, _ = run_agents(ctx)
    assert ctx.ledger.query("SELECT author FROM reports WHERE run_id=?", (run_id,)).author[0] == "template"
    assert "rejected" in set(ctx.ledger.query("SELECT status FROM llm_calls WHERE agent='report'").status)


def test_numbers_are_checked_against_the_right_metric(ctx):
    run_id, _ = run_agents(ctx)
    x = facts(ctx, run_id)
    for key, new in {"temperature_c": {"low": 18, "high": 27}, "humidity_percent": {"low": 40, "high": 87},
                     "wind_kmh": {"average": 12, "strongest": 20}, "air_quality_index": {"average": 150, "peak": 171},
                     "rain": {"total_mm": 0.4, "highest_hourly_chance_percent": 9}}.items():
        x[key].update(new)
    x["alerts"] = []
    ok = ("From 18 to 27 degrees, humidity between 40 and 87 percent, a 9% chance of rain, about 0.4 mm. The air "
          "quality index peaks at 171. Winds reach 20 km/h.")
    assert wrong_numbers(ok, x) == []
    assert wrong_numbers("A high of 87 degrees.", x) == ["87"]
    assert wrong_numbers("Winds of 40 km/h.", x) == ["40"]
    assert wrong_numbers("The AQI will hit 87.", x) == ["87"]
    assert wrong_numbers(template(x), x) == []
    x["alerts"] = [{"message": "Advisory: unhealthy air expected, reaching about 87 AQI. Above the 101 limit. A heat index of 44.2 °C."}]
    assert wrong_numbers("A high of 87 degrees.", x) == ["87"]            # an AQI in an alert is no excuse
    assert wrong_numbers("It will feel like 44 degrees. The AQI may reach 87.", x) == []


def test_grounded_report_is_published(ctx, monkeypatch):
    monkeypatch.setattr(graph_module, "alert", lambda *_: {"decision": "none"})
    run_id, _ = run_agents(ctx)
    fake_llm(monkeypatch, [template(facts(ctx, run_id))] * 9)
    with ctx.ledger.connect() as db:
        db.execute("DELETE FROM reports")                # due again
    second, _ = run_agents(ctx)
    assert ctx.ledger.query("SELECT author FROM reports WHERE run_id=?", (second,)).author[0].startswith("openai/")


def test_daily_budget_stops_requests(ledger, monkeypatch):
    seen = fake_llm(monkeypatch, ["x"] * 5)
    now = iso(pd.Timestamp.now(tz="UTC"))
    for m in ("openai/gpt-oss-120b", "openai/gpt-oss-20b"):
        ledger.insert_many("llm_calls", [dict(run_id="r", agent="a", called_at=now, model=m, status="ok")] * 90)
    assert llm.ask(ledger, "r", "a", "s", "u") is None and not seen


def test_every_metric_has_a_hazard_rule_and_three_audiences():
    from agentweather.agents.alert import templates
    from agentweather.hazards import AUDIENCES
    worst = frame(aqi=210, temperature=42, humidity=96, precipitation=25, uv_index=12, wind_speed=95)
    found = detect(worst)
    assert {a["hazard"] for a in found} == {"aqi", "heat", "humidity", "precipitation", "uv_index", "wind_speed"}
    for a in found:
        text = templates(a)
        assert set(text) == set(AUDIENCES) and len(set(text.values())) == 3
        assert all(t.startswith(a["severity"]) for t in text.values())


def test_alert_llm_must_answer_for_all_audiences(ctx, monkeypatch):
    from agentweather.agents import alert as alert_module
    monkeypatch.setattr(alert_module, "detect", lambda f, cuts=None: detect(frame(aqi=160)))
    a = detect(frame(aqi=160))[0]
    good = json.dumps({k: "Calm. " + v for k, v in alert_module.templates(a).items()})
    fake_llm(monkeypatch, ["no json here", good, *["x"] * 60])
    run_id, _ = run_agents(ctx)
    row = ctx.ledger.query("SELECT * FROM alerts WHERE run_id=?", (run_id,)).iloc[0]
    assert row.author.startswith("openai/") and "N95" in row.workers_message and "asthma" in row.sensitive_message
    assert ctx.ledger.query("SELECT COUNT(*) n FROM failure_log WHERE source='llm' AND name='alert'").n[0] == 1


def test_report_is_daily_or_after_a_new_alert(ctx, monkeypatch):
    from agentweather.agents import alert as alert_module
    hazards = [frame()]
    monkeypatch.setattr(alert_module, "detect", lambda f, cuts=None: detect(hazards[0]))
    published = lambda: run_agents(ctx)[1]["report"]
    assert "first report" in published()["decision"]
    assert not published()["detail"]["published"]                       # same day, nothing new
    hazards[0] = frame(aqi=160)
    assert "new alert: unhealthy air" in published()["decision"]
    assert not published()["detail"]["published"]                       # same alert again
    with ctx.ledger.connect() as db:
        db.execute("UPDATE reports SET issued_at='2020-01-01T00:00:00Z'")
    assert "daily report due" in published()["decision"]


def test_local_model_takes_over_and_is_told_what_was_wrong(ledger, monkeypatch):
    sent = []
    replies = ["too hot: 99", "fine"]

    class Reply:
        ok, status_code, headers, text = True, 200, {}, ""

        def json(self):
            return {"choices": [{"message": {"content": replies.pop(0)}}]}

    def post(url, json=None, **_):
        sent.append((url, json))
        return Reply()
    monkeypatch.setattr(llm.requests, "post", post)
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("LOCAL_LLM_URL", "http://localhost:11434/v1/")
    out = llm.ask(ledger, "r", "report", "s", "u", lambda t: "99 is not in the facts" if "99" in t else None)
    assert out == ("fine", "qwen2.5:3b") and sent[0][0] == "http://localhost:11434/v1/chat/completions"
    assert "99 is not in the facts" in sent[1][1]["messages"][-1]["content"] and "reasoning_effort" not in sent[0][1]
    assert list(ledger.query("SELECT status FROM llm_calls ORDER BY id").status) == ["rejected", "ok"]


def test_template_report_is_upgraded_once_a_model_is_available(ctx, monkeypatch):
    run_agents(ctx)
    assert not run_agents(ctx)[1]["report"]["detail"]["published"]
    fake_llm(monkeypatch, ["useless"] * 60)
    assert "language model is available" in run_agents(ctx)[1]["report"]["decision"]
    assert not run_agents(ctx)[1]["report"]["detail"]["published"]          # failed again: wait, do not loop


def test_bulletin_without_a_headline_gets_the_factual_one(ctx, monkeypatch):
    monkeypatch.setattr(graph_module, "alert", lambda *_: {"decision": "none"})
    run_id, _ = run_agents(ctx)
    good = template(facts(ctx, run_id))
    headline, _, body = good.partition("\n")
    with ctx.ledger.connect() as db:
        db.execute("DELETE FROM reports")
    fake_llm(monkeypatch, [" ".join(body.split())] * 9)
    second, _ = run_agents(ctx)
    row = ctx.ledger.query("SELECT * FROM reports WHERE run_id=?", (second,)).iloc[0]
    assert row.author.startswith("openai/") and row.headline == headline and row.body == " ".join(body.split())


def test_clock_times_in_a_bulletin_must_match_the_facts():
    from agentweather.agents.report import clock_24h, wrong_numbers
    assert clock_24h("from 11 am to 5 pm, 12 am, 12:30 p.m.") == "from 11:00 to 17:00, 00:00, 12:30"
    x = {"temperature_c": {"high": 23, "high_at": "Thu 15:00"}, "wind_kmh": {}, "humidity_percent": {"low": 13},
         "rain": {"highest_hourly_chance_percent": 5}, "air_quality_index": {},
         "alerts": [{"message": "Advisory: very dry air expected Thu 11:00 to Thu 19:00."}]}
    assert not wrong_numbers("A high of 23°C at 3 pm. Very dry air from 11 am to 7 pm.", x)
    assert "17:00" in wrong_numbers("Very dry air from 11 am to 5 pm.", x)[0]        # seen in a real run
