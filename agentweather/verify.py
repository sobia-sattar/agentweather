"""Check each connected service with real operations. Nothing here is simulated: a service without a key is
reported as not connected."""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

import joblib
import numpy as np

from . import sources
from .config import config, secret, state_dir
from .features import Dataset
from .ledger import Ledger, iso, now_utc
from .llm import ask
from .registry import ModelRegistry
from .store import FEATURE_GROUPS, FeatureStore, hopsworks_project
from .util import write_json


def _hopsworks(store: FeatureStore, ledger: Ledger, registry: ModelRegistry, data: Dataset) -> dict[str, str]:
    project, out = hopsworks_project(), {}
    if project is None:
        raise RuntimeError("the hopsworks client is not installed")
    out["login"] = f"project {project.name}"
    sent = store.sync()
    for name in FEATURE_GROUPS:
        if not sent.get(name):
            raise RuntimeError(f"writing {name} failed, see the log")
        local, remote = store.read(name), store.read_remote(name)
        common = local.index.intersection(remote.index)
        if len(common) < len(local):
            raise RuntimeError(f"{name}: {len(common)} of {len(local)} hours came back")
        cols = [c for c in local if c.lower() in remote]
        a, b = local.loc[common, cols].to_numpy(float), remote.loc[common, [c.lower() for c in cols]].to_numpy(float)
        if not np.allclose(a, b, equal_nan=True):
            raise RuntimeError(f"{name}: values changed on the way")
        out[f"feature group {name}"] = f"{len(common)} hours and {len(cols)} columns written, read back and identical"
    store.mirror_logs(ledger)
    for name in ("forecasts", "logs"):
        rows = len(store.log_group(project, name).read())
        if not rows:
            raise RuntimeError(f"no rows in {name}")
        out[f"feature group {name}"] = f"{rows} rows read back"
    pushed = registry.sync()
    if not pushed or not all(pushed.values()):
        raise RuntimeError(f"pushing models failed: {[t for t, ok in pushed.items() if not ok]}")
    target, origin = "temperature", np.array([len(data.index) - 1])
    found = project.get_model_registry().get_models(f"agentweather_{target}")
    folder = tempfile.mkdtemp()
    newest = max(found, key=lambda m: m.version)
    model = joblib.load(next(Path(newest.download(local_path=folder)).rglob("model.joblib")))
    same = np.allclose(model.predict(data, origin), registry.load(target).predict(data, origin))
    shutil.rmtree(folder, ignore_errors=True)
    if not same:
        raise RuntimeError("the downloaded model forecasts something else")
    out["model registry"] = f"{len(pushed)} models stored. {target} v{newest.version} downloaded, same forecast"
    return out


def _openweather(ledger: Ledger, data: Dataset) -> dict[str, str]:
    now = sources.fetch_openweather(ledger)
    end = data.index[-1]
    air = sources.fetch_openweather_pollution(data.index[-49], end, ledger)
    if air.empty:
        raise RuntimeError("no pollution history returned")
    return {"current": f"{now['temperature']} °C in {now['place']} at {now['observed_at']}", "air history": f"{len(air)} hours to {iso(air.index[-1])}"}


def _aqicn(ledger: Ledger) -> dict[str, str]:
    stations = sources.aqicn_stations(ledger)          # raises when the token is refused
    out = {"stations": f"{len(stations)} within {sources.STATION_KM} km" + "".join(
        f"; {s['place']} ({s['km']:g} km, last seen {s['observed_at']}, AQI {s['aqi'] if s['aqi'] is not None else 'none'})"
        for s in stations[:5])}
    named = sources._aqicn("search/", {"keyword": config()["city"]["name"]}, ledger)
    out["name search"] = "; ".join(f"{r['station']['name']} (AQI {r.get('aqi')}, last seen {r['time'].get('stime') or 'never'}, "
                                   f"{sources.distance_km(config()['city']['latitude'], config()['city']['longitude'], *r['station']['geo']):.0f} km)"
                                   for r in named[:6]) or "no station carries the city's name"
    now = sources.fetch_aqicn(ledger)
    out["current"] = f"AQI {now['aqi']:.0f} at {now['place']}, {now['km']:g} km away, {now['observed_at']}" if now else \
        f"no station in the city has reported in the last {sources.STATION_HOURS} hours, so AQI comes from CAMS"
    return out


def _groq(ledger: Ledger, run_id: str) -> dict[str, str]:
    answer = ask(ledger, run_id, "check", "Reply with one word.", "Say ready.", attempts=1)
    if not answer or not answer[1].startswith("openai/"):
        raise RuntimeError("no answer from Groq, see the LLM log")
    return {"answer": f"{answer[1]} replied"}


def verify(store: FeatureStore, ledger: Ledger, registry: ModelRegistry, data: Dataset) -> dict:
    run_id = ledger.start_run("check")
    checks = {"Hopsworks": ("HOPSWORKS_API_KEY", lambda: _hopsworks(store, ledger, registry, data)),
              "OpenWeather": ("OPENWEATHER_API_KEY", lambda: _openweather(ledger, data)),
              "AQICN": ("AQICN_TOKEN", lambda: _aqicn(ledger)),
              "Groq": ("GROQ_API_KEY", lambda: _groq(ledger, run_id))}
    result = {"checked_at": iso(now_utc()), "run": os.getenv("GITHUB_RUN_ID"), "services": {}}
    for name, (key, check) in checks.items():
        if not secret(key):
            result["services"][name] = {"status": "not connected", "detail": {"missing": key}}
            continue
        try:
            result["services"][name] = {"status": "ok", "detail": check()}
        except Exception as exc:
            text = str(exc).replace(secret(key), "***")
            result["services"][name] = {"status": "failed", "detail": {"error": f"{type(exc).__name__}: {text}"[:400]}}
    failed = [n for n, s in result["services"].items() if s["status"] == "failed"]
    ledger.finish_run(run_id, "failed" if failed else "ok", result)
    write_json(state_dir() / "service_checks.json", result)
    lines = ["| Service | Status | Detail |", "| --- | --- | --- |"]
    for name, s in result["services"].items():
        detail = "<br>".join(f"{k}: {v}" for k, v in s["detail"].items()).replace("|", "/")
        lines.append(f"| {name} | {s['status']} | {detail} |")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    return result
