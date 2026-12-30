import numpy as np
import pandas as pd
import pytest
import requests

from agentweather import http, sources
from agentweather.quality import prepare
from agentweather.store import FeatureStore


class Reply:
    def __init__(self, code=200, body=None, text=""):
        self.status_code, self.ok, self._body, self.text, self.headers = code, code < 400, body, text, {}

    def json(self):
        return self._body


def test_imputation_uses_only_the_past(raw):
    broken = raw.copy()
    broken.iloc[1000:1010, broken.columns.get_loc("temperature")] = np.nan
    inputs, truth, report = prepare(broken)
    later = broken.copy()
    later.iloc[1010:] = later.iloc[1010:] * 1.5
    again, _, _ = prepare(later)
    pd.testing.assert_series_equal(inputs["temperature"].iloc[:1010], again["temperature"].iloc[:1010])
    assert inputs["temperature"].iloc[1000:1010].notna().all()
    assert truth["temperature"].iloc[1000:1010].isna().all()          # targets are never filled
    assert report.imputed["temperature"] == 10


def test_bad_rows_are_caught(raw):
    bad = pd.concat([raw, raw.iloc[[5]]]).drop(raw.index[50])
    bad.iloc[7, bad.columns.get_loc("humidity")] = 400
    _, truth, report = prepare(bad)
    assert (report.duplicate_hours, report.missing_hours, report.out_of_range) == (1, 1, {"humidity": 1})
    assert len(truth) == len(raw)
    with pytest.raises(ValueError):
        prepare(raw.drop(columns="aqi"))


def test_wind_components_round_trip():
    direction = np.array([0, 45, 90, 180, 270, 359])
    assert np.allclose(sources.wind_direction(*sources.wind_components(10, direction)), direction)


def test_http_retries_then_succeeds_and_hides_keys(monkeypatch, ledger):
    replies = [Reply(503, text="busy"), requests.ConnectionError("https://x/?appid=SECRET&lat=1"), Reply(body={"a": 1})]

    def get(*_, **__):
        r = replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    monkeypatch.setattr(http.requests, "get", get)
    monkeypatch.setattr(http.time, "sleep", lambda s: None)
    assert http.get_json("svc", "https://x", {}, ledger) == {"a": 1}
    calls = ledger.query("SELECT status, error FROM api_calls ORDER BY id")
    assert list(calls.status) == ["error", "error", "ok"]
    assert "SECRET" not in " ".join(calls.error.fillna(""))


def test_http_does_not_retry_bad_key(monkeypatch, ledger):
    monkeypatch.setattr(http.requests, "get", lambda *a, **k: Reply(401, text="invalid key"))
    with pytest.raises(http.ApiError):
        http.get_json("svc", "https://x", {}, ledger)
    assert len(ledger.query("SELECT * FROM api_calls")) == 1


def test_recent_drops_future_hours(monkeypatch):
    now = pd.Timestamp.now(tz="UTC").floor("h")
    times = pd.date_range(now - pd.Timedelta(hours=3), now + pd.Timedelta(hours=5), freq="h")

    def fake(service, url, params, ledger=None):
        return {"hourly": {"time": [t.strftime("%Y-%m-%dT%H:%M") for t in times],
                           **{v: [1.0] * len(times) for v in params["hourly"].split(",")}}}
    monkeypatch.setattr(sources, "get_json", fake)
    frame = sources.fetch_recent(1)
    assert frame.index[-1] == now and set(sources.RAW_COLUMNS) <= set(frame)


def test_store_keeps_old_value_when_new_is_missing(state):
    idx = pd.date_range("2026-01-01", periods=3, freq="h", tz="UTC", name="time")
    store = FeatureStore()
    store.upsert("observations", pd.DataFrame({"a": [1.0, 2, 3]}, index=idx))
    out = store.upsert("observations", pd.DataFrame({"a": [9.0, np.nan]}, index=idx[1:]))
    assert list(out["a"]) == [1, 9, 3]


def test_outage_uses_recent_data_but_refuses_stale_data(state, ledger, monkeypatch, raw):
    from agentweather import pipeline

    def down(*_, **__):
        raise http.ApiError("down")
    monkeypatch.setattr(sources, "fetch_recent", down)
    monkeypatch.setattr(sources, "fetch_history", down)
    monkeypatch.setattr(sources, "fetch_guidance", down)
    store, now = FeatureStore(), pd.Timestamp.now(tz="UTC").floor("h")
    recent = raw.iloc[-600:].copy()
    recent.index = pd.date_range(end=now - pd.Timedelta(hours=3), periods=600, freq="h", name="time")
    store.upsert("observations", recent)
    data, _ = pipeline.ingest(store, ledger)
    assert len(data.index) == 600
    monkeypatch.setattr(pipeline, "MAX_STALE_HOURS", 1)
    with pytest.raises(http.ApiError):
        pipeline.ingest(store, ledger)


def test_ingest_extends_history(state, ledger, monkeypatch, raw):
    from agentweather import pipeline
    now = pd.Timestamp.now(tz="UTC").floor("h")
    full = raw.iloc[-600:].copy()
    full.index = pd.date_range(end=now, periods=600, freq="h", name="time")
    FeatureStore().upsert("observations", full.iloc[:-30])
    monkeypatch.setattr(sources, "fetch_recent", lambda days, ledger=None: full.iloc[-24 * days:])
    monkeypatch.setattr(sources, "fetch_guidance", lambda *a: (_ for _ in ()).throw(http.ApiError("down")))
    data, _ = pipeline.ingest(FeatureStore(), ledger)
    assert data.index[-1] == now and len(data.index) == 600
    assert FeatureStore().read("features").index[-1] == now
