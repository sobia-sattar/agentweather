"""Checks added by the final audit."""
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from agentweather import registry as registry_module
from agentweather import store as store_module
from agentweather import verify as verify_module
from agentweather.agents.alert import alert
from agentweather.agents.context import Context
from agentweather.agents.drift import drift
from agentweather.agents.forecast import forecast
from agentweather.agents.report import report
from agentweather.config import ROOT, TARGETS
from agentweather.features import Dataset
from agentweather.ledger import Ledger, iso
from agentweather.models.base import make
from agentweather.quality import prepare
from agentweather.registry import ModelRegistry
from agentweather.store import FeatureStore
from agentweather.training import splits

ALL = ["persistence", "seasonal_naive", "ridge", "random_forest", "gradient_boosting", "sarimax", "lstm"]


@pytest.fixture(scope="module")
def twins(raw):
    """The same history twice; in the second, everything after the training window is garbage."""
    clean = Dataset.build(*prepare(raw)[:2])
    end = clean.index.searchsorted(splits(clean.index)["train"][1])
    dirty = raw.copy()
    dirty.iloc[end + 1:] = np.random.default_rng(3).uniform(1, 90, dirty.iloc[end + 1:].shape)
    return clean, Dataset.build(*prepare(dirty)[:2]), end


@pytest.mark.parametrize("name", ALL)
def test_fitting_never_uses_validation_or_test_data(twins, name):
    clean, dirty, end = twins
    fit = clean.origins(None, clean.index[end], 17)
    assert fit.max() + 24 <= end
    probe = np.array([end - 400, end - 24])
    a = make(name, "temperature").fit(clean, fit).predict(clean, probe)
    b = make(name, "temperature").fit(dirty, fit).predict(clean, probe)
    np.testing.assert_allclose(a, b, rtol=1e-6)


@pytest.mark.parametrize("name", ALL)
def test_prediction_never_uses_the_future(twins, name):
    clean, dirty, end = twins
    model = make(name, "aqi").fit(clean, clean.origins(None, clean.index[end], 17))
    p = model.predict(clean, np.array([end]))
    np.testing.assert_allclose(p, model.predict(dirty, np.array([end])), rtol=1e-5)
    assert p.shape == (1, 24)


def test_target_definitions(data):
    o = np.array([1000])
    for t in TARGETS:
        y = data.y(t, o)[0]
        rows = data.truth.iloc[1001:1025]
        assert list(rows.index) == list(pd.date_range(data.index[1000] + pd.Timedelta(hours=1), periods=24, freq="h"))
        want = (rows["precipitation"] >= 0.1).astype(float) if t == "rain_prob" else rows[t]
        np.testing.assert_array_equal(y, want.to_numpy())


def test_agents_share_state_through_disk_alone(data, state):
    """Each agent gets a fresh Ledger object on the same file: nothing passes in memory."""
    run_id = Ledger().start_run("agents")
    forecast(Context(data, Ledger(), ModelRegistry()), run_id)
    alert(Context(data, Ledger(), ModelRegistry()), run_id)
    report(Context(data, Ledger(), ModelRegistry()), run_id)
    out = drift(Context(data, Ledger(), ModelRegistry()), run_id)
    book = Ledger()
    assert len(book.forecast(run_id)) == 24 and len(book.query("SELECT * FROM reports WHERE run_id=?", (run_id,))) == 1
    assert set(book.query("SELECT kind FROM drift_events WHERE run_id=?", (run_id,)).kind) == {"data", "model"}
    assert out["detail"]["checked"] >= 8


def test_no_retrain_right_after_training(raw, ledger, state):
    from tests.test_drift import shifted
    now = iso(pd.Timestamp.now(tz="UTC"))
    ledger.insert("runs", run_id="t", started_at=now, finished_at=now, kind="training", status="ok")
    out = drift(Context(shifted(raw), ledger, ModelRegistry()), "r")
    assert not out["detail"]["retrain"] and "were retrained" in out["decision"]


def test_dashboard_imports_need_no_ml_packages():
    """The hosted dashboard installs dashboard/requirements.txt only."""
    code = """
import re, sys
class Block:
    def find_spec(self, name, path=None, target=None):
        if name.split('.')[0] in ('langgraph', 'torch', 'sklearn', 'statsmodels', 'shap', 'joblib', 'hopsworks'):
            raise ImportError('blocked: ' + name)
sys.meta_path.insert(0, Block())
src = open('dashboard/app.py', encoding='utf-8').read()
for line in re.findall(r'^from agentweather.*import [^#\\n]+', src, re.M):
    exec(line)
print('ok')"""
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    assert out.stdout.strip() == "ok", out.stderr[-500:]


class FakeHopsworks:
    """In-memory stand-in with the client's method names. Proves our calls, not the service."""
    name = "stand-in"

    def __init__(self, tmp):
        self.groups, self.models, self.tmp, self.python = {}, {}, tmp, self

    get_feature_store = get_model_registry = lambda self: self

    def get_or_create_feature_group(self, name, version, description, primary_key, event_time, online_enabled):
        box = self.groups

        class Group:
            id = 1 if name in box else None

            @property
            def columns(self):
                return [SimpleNamespace(name=c, type="double" if t == "float64" else "string" if t == "string" else "other")
                        for c, t in box[name].dtypes.items()]

            def append_features(self, features):
                for f in features:
                    box[name][f.name] = float("nan") if f.type == "double" else pd.NA

            def insert(self, df, write_options=None):
                assert {primary_key[0], event_time} <= set(df)
                assert name not in box or set(df) == set(box[name]), "columns do not match the table"
                key = [*primary_key, event_time]
                old = [box[name]] if name in box else []
                box[name] = pd.concat([*old, df]).drop_duplicates(key, keep="last")

            def read(self):
                return box[name].copy()
        return Group()

    def create_model(self, name, metrics, description):
        import shutil
        outer = self

        class Model:
            version = len(outer.models) + 1

            def save(self, path, keep_original_files):
                shutil.copytree(path, outer.tmp / name)
                outer.models[name] = self

            def download(self, local_path=None):
                return str(outer.tmp / name)
        return Model()

    def get_models(self, name):
        return [self.models[name]] if name in self.models else []


def test_hopsworks_round_trip(data, raw, tmp_path, monkeypatch):
    fake = FakeHopsworks(tmp_path / "remote")
    monkeypatch.setattr(store_module, "hopsworks_project", lambda: fake)
    monkeypatch.setattr(registry_module, "hopsworks_project", lambda: fake)
    monkeypatch.setenv("AGENTWEATHER_STATE_DIR", str(tmp_path / "a"))
    FeatureStore().upsert("observations", raw)
    model = make("ridge", "temperature").fit(data, data.origins(step=50))
    ModelRegistry().register("temperature", model, {"trained_to": "x", "gate": {"rmse": 1.0}})
    monkeypatch.setenv("AGENTWEATHER_STATE_DIR", str(tmp_path / "b"))      # a machine with nothing on disk
    pd.testing.assert_frame_equal(FeatureStore().read("observations"), raw, check_freq=False)
    restored = ModelRegistry().load("temperature")
    o = np.array([5000])
    np.testing.assert_allclose(restored.predict(data, o), model.predict(data, o))


def test_a_key_added_later_sends_history_models_and_new_columns(data, raw, state, monkeypatch, tmp_path):
    from agentweather import pipeline
    store, book = FeatureStore(), Ledger()
    store.upsert("observations", raw)                                     # no key yet: local only
    ModelRegistry().register("temperature", make("ridge", "temperature").fit(data, data.origins(step=50)),
                             {"trained_to": "x", "gate": {"rmse": 1.0}})
    fake = FakeHopsworks(tmp_path / "remote")
    for module in (store_module, registry_module, verify_module):
        monkeypatch.setattr(module, "hopsworks_project", lambda: fake)
    store.upsert("observations", raw.iloc[-48:])                          # first hourly run with the key
    assert len(store.read_remote("observations")) == len(raw)
    store.upsert("observations", raw.iloc[-48:].assign(ow_pm2_5=40.0))    # a second source is connected
    back = store.read_remote("observations")
    assert back.ow_pm2_5.notna().sum() == 48 and len(back) == len(raw)
    store.upsert("guidance", raw[["temperature"]].rename(columns={"temperature": "temperature_d1"}))
    trained, source = pipeline.training_dataset(store, pipeline.build_dataset(store))
    assert source == "Hopsworks Feature Store" and len(trained.index) == len(raw)
    store.upsert("features", data.features)
    run = book.start_run("agents")
    forecast(Context(data, book, ModelRegistry()), run)
    book.insert("llm_calls", run_id=run, agent="report", called_at=iso(raw.index[-1]), status="ok")
    detail = verify_module._hopsworks(store, book, ModelRegistry(), data)
    assert "same forecast" in detail["model registry"] and "24 rows" in detail["feature group forecasts"]
    assert ModelRegistry().sync() == {"temperature": True} and fake.models["agentweather_temperature"].version == 1


def test_our_tables_fit_the_real_hopsworks_client(raw, data, state):
    """The real client's own schema code accepts every table, without contacting the service."""
    engine = pytest.importorskip("hsfs.engine.python").Engine()
    seen = {}

    class Group:
        id, columns = None, []

        def insert(self, df, write_options=None):
            clean = engine._convert_to_default_dataframe(df)
            seen["schema"] = {f.name: f.type for f in engine._parse_schema_feature_group(clean, "DELTA")}
    book = Ledger()
    run = book.start_run("agents")
    forecast(Context(data, book, ModelRegistry()), run)
    for frame in (raw, data.features, book.query("SELECT * FROM forecasts")):
        frame = frame.assign(city="Karachi", event_time=pd.Timestamp.now(tz="UTC"))
        FeatureStore._insert(Group(), frame)
        assert len(seen["schema"]) == frame.shape[1] and seen["schema"]["event_time"] == "timestamp"
        assert set(seen["schema"].values()) <= {"double", "bigint", "string", "timestamp"}


def test_hopsworks_outage_does_not_stop_the_pipeline(raw, state, monkeypatch):
    def down():
        raise ConnectionError("offline")
    monkeypatch.setattr(store_module, "hopsworks_project", down)
    assert len(FeatureStore().upsert("observations", raw)) == len(raw)


def test_forecasts_and_logs_reach_the_feature_store_once(data, state, monkeypatch, tmp_path):
    from agentweather.agents import run_agents
    fake, book = FakeHopsworks(tmp_path / "remote"), Ledger()
    monkeypatch.setattr(store_module, "hopsworks_project", lambda: fake)
    run_agents(Context(data, book, ModelRegistry()))
    store = FeatureStore()
    assert store.mirror_logs(book) > 24
    assert len(fake.groups["agentweather_forecasts"]) == 24
    assert {"agent_runs", "llm_calls", "drift_events", "reports"} <= set(fake.groups["agentweather_logs"].log)
    assert store.mirror_logs(book) == 0


def test_sources_are_fused_into_one_hourly_record(raw, monkeypatch):
    from agentweather import sources
    idx = raw.index[-3:]
    monkeypatch.setenv("OPENWEATHER_API_KEY", "k")
    reply = {"list": [{"dt": int(t.timestamp()), "components": {"pm2_5": 40.0, "pm10": -9999, "o3": 5, "no2": 6}} for t in idx]}
    monkeypatch.setattr(sources, "get_json", lambda *a, **k: reply)
    pollution = sources.fetch_openweather_pollution(idx[0], idx[-1])
    station = {"openweather": {"observed_at": iso(idx[-1] + pd.Timedelta(minutes=12)), "temperature": 21.5},
               "aqicn": {"observed_at": iso(idx[-1] - pd.Timedelta(minutes=10)), "aqi": 175}}
    out = sources.fuse(raw, pollution, station)
    assert len(out) == len(raw) and list(out["ow_pm2_5"].iloc[-3:]) == [40, 40, 40] and out["ow_pm10"].isna().all()
    assert out["ow_temperature"].iloc[-1] == 21.5 and out["aqicn_aqi"].iloc[-1] == 175
    d = Dataset.build(*prepare(out)[:2])
    assert d.features["ow_pm2_5_now"].iloc[-1] == 40 and d.features["aqicn_aqi_now"].iloc[-1] == 175


def test_second_hourly_trigger_skips_a_finished_hour(data, state):
    from agentweather.cli import has_forecast_for_this_hour
    book = Ledger()
    assert not has_forecast_for_this_hour(book)
    run_id = book.start_run("agents")
    forecast(Context(data, book, ModelRegistry()), run_id)          # issued for a past hour
    assert not has_forecast_for_this_hour(book)
    with book.connect() as db:
        db.execute("UPDATE forecasts SET issued_at=?", (iso(pd.Timestamp.now(tz="UTC").floor("h")),))
    assert has_forecast_for_this_hour(book)


def test_old_ledgers_are_upgraded(tmp_path):
    import sqlite3
    db = sqlite3.connect(tmp_path / "old.db")
    db.execute("CREATE TABLE drift_events(id INTEGER PRIMARY KEY, run_id TEXT)")
    db.commit()
    db.close()
    assert "action" in Ledger(tmp_path / "old.db").query("SELECT * FROM drift_events").columns


def test_eda_writes_a_section_per_metric(data, tmp_path, monkeypatch):
    from agentweather import eda
    monkeypatch.setattr(eda, "ROOT", tmp_path)
    text = eda.write_eda(data.truth).read_text(encoding="utf-8")
    assert all(f"## {TARGETS[m].label}" in text and (tmp_path / "docs/eda" / f"{m}.png").exists() for m in eda.METRICS)


def test_models_survive_a_change_in_the_wind_level(raw):
    """The source halves its wind level between training and testing: ridge must still beat yesterday's value."""
    df = raw.copy()
    cut = int(len(df) * 0.6)
    df.iloc[cut:, df.columns.get_indexer(["wind_speed", "wind_gusts"])] *= 0.5
    d = Dataset.build(*prepare(df)[:2])
    fit, test = d.origins(None, d.index[cut - 1], 7), d.origins(d.index[cut + 800], None, 11)
    y = d.y("wind_speed", test)
    err = {n: np.sqrt(np.nanmean((make(n, "wind_speed").fit(d, fit).predict(d, test) - y) ** 2))
           for n in ("ridge", "seasonal_naive")}
    assert err["ridge"] < err["seasonal_naive"]


def test_model_from_an_older_feature_set_is_retired_not_misused(data, state, monkeypatch):
    registry = ModelRegistry()
    registry.register("temperature", make("ridge", "temperature").fit(data, data.origins(step=80)), {"trained_to": "x"})
    assert registry.usable("temperature")
    monkeypatch.setattr(registry_module, "FEATURE_VERSION", 99)
    assert registry.load("temperature") is None and (state / "models/temperature/v1/model.joblib").exists()


@pytest.mark.parametrize("name", ["ci", "hourly", "train", "dashboard"])
def test_workflows_are_valid_and_carry_no_secrets(name):
    import yaml
    text = (ROOT / ".github" / "workflows" / f"{name}.yml").read_text()
    flow = yaml.safe_load(text)
    assert next(iter(flow["jobs"].values()))["steps"] and "permissions" in flow
    assert "gsk_" not in text and "schedule" in flow.get(True, {}) or name == "ci"


def test_surplus_timers_stop_early(state, tmp_path):
    import json
    from datetime import datetime, timezone
    sys.path.insert(0, str(ROOT / "scripts"))
    from due import due
    now = datetime(2026, 12, 30, 14, 40, tzinfo=timezone.utc)
    assert due("hourly", now, tmp_path) and due("train", now, tmp_path)              # nothing stored yet
    book = Ledger()
    for issued, needed in (("2026-12-30T13:59:00Z", True), ("2026-12-30T14:07:00Z", False)):
        book.insert("forecasts", run_id=issued, mode="live", issued_at=issued, target_time="2026-12-30T15:00:00Z", horizon=1)
        from agentweather.config import state_dir
        assert due("hourly", now, state_dir()) is needed
    for trained, needed in (("2026-12-30T09:30:00Z", False), ("2026-12-29T20:50:00Z", True)):
        (tmp_path / "training_report.json").write_text(json.dumps({"trained_at": trained}))
        assert due("train", now, tmp_path) is needed


def test_only_live_stations_in_the_city_count(monkeypatch):
    """AQICN's nearest-station feed once answered for Karachi with Ahmedabad, India."""
    from agentweather import sources
    from agentweather.ledger import now_utc
    monkeypatch.setenv("AQICN_TOKEN", "t")
    fresh, old = iso(now_utc()), iso(pd.Timestamp(now_utc()) - pd.Timedelta(days=3))
    far = {"uid": 1, "aqi": "145", "lat": 23.03, "lon": 72.5, "station": {"name": "Ahmedabad", "time": fresh}}
    stale = {"uid": 2, "aqi": "90", "lat": 24.86, "lon": 67.01, "station": {"name": "Silent", "time": old}}
    blank = {"uid": 3, "aqi": "-", "lat": 24.87, "lon": 67.02, "station": {"name": "Blank", "time": fresh}}
    live = {"uid": 4, "aqi": "120", "lat": 24.95, "lon": 67.1, "station": {"name": "Karachi East", "time": fresh}}
    found = [far, stale, blank]
    monkeypatch.setattr(sources, "get_json", lambda name, url, *a, **k: {
        "status": "ok", "data": found if "bounds" in url else {"iaqi": {"pm25": {"v": 120}}, "dominentpol": "pm25"}})
    assert sources.fetch_aqicn() is None
    found.append(live)
    reading = sources.fetch_aqicn()
    assert reading["place"] == "Karachi East" and reading["aqi"] == 120 and reading["km"] < 20 and reading["pollutants"] == {"pm25": 120}
    assert 550 < sources.distance_km(24.8607, 67.0011, 23.03, 72.5) < 620
