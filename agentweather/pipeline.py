"""The jobs behind the command line and GitHub Actions."""
from __future__ import annotations

import logging
from datetime import date, timedelta

import pandas as pd

from . import sources
from .agents.context import Context, execute
from .agents.forecast import forecast
from .config import config, state_dir
from .features import Dataset
from .ledger import Ledger, iso, now_utc
from .quality import prepare
from .registry import ModelRegistry
from .store import FeatureStore
from .util import write_json

log = logging.getLogger(__name__)
MAX_STALE_HOURS = 6          # beyond this a forecast from stored data would mislead


def build_dataset(store: FeatureStore) -> Dataset:
    return _build(store.read("observations"), store.read("guidance"))


def training_dataset(store: FeatureStore, local: Dataset) -> tuple[Dataset, str]:
    """Training reads features and targets from Hopsworks when it is connected and up to date."""
    try:
        raw = store.read_remote("observations")
        if raw is None:
            return local, "local store"
        data = _build(raw, store.read_remote("guidance"))
        if data.index[0] <= local.index[0] and data.index[-1] >= local.index[-1]:
            return data, "Hopsworks Feature Store"
        log.warning("Hopsworks holds %s to %s, behind the local store", data.index[0], data.index[-1])
    except Exception as exc:
        log.warning("Hopsworks read failed, training from the local store: %s", exc)
    return local, "local store"


def _build(raw: pd.DataFrame | None, guidance: pd.DataFrame | None) -> Dataset:
    if raw is None:
        raise SystemExit("No observations yet. Run: python -m agentweather backfill")
    inputs, truth, quality = prepare(raw)
    write_json(state_dir() / "data_quality.json", quality.to_dict())
    return Dataset.build(inputs, truth, guidance)


def backfill(store: FeatureStore, ledger: Ledger, start: str | None = None) -> Dataset:
    """Download the full history once, then top up with the last few days."""
    first = date.fromisoformat(start or str(config()["data"]["history_start"]))
    history = sources.fetch_history(first, now_utc().date() - timedelta(days=2), ledger)
    store.upsert("observations", history)
    store.upsert("observations", sources.fetch_recent(config()["data"]["refresh_days"], ledger))
    _fuse(store, ledger, {})
    _guidance(store, ledger)
    data = build_dataset(store)
    store.upsert("features", data.features)
    return data


def _fuse(store: FeatureStore, ledger: Ledger, station: dict) -> None:
    """Align OpenWeather and AQICN to the hourly records. Backfills OpenWeather history the first time."""
    base = store.read("observations")
    pollution = pd.DataFrame()
    try:
        known = base["ow_pm2_5"].last_valid_index() if "ow_pm2_5" in base else None
        since = base.index[0] if known is None else known - timedelta(days=2)
        pollution = sources.fetch_openweather_pollution(since, base.index[-1] + timedelta(hours=1), ledger)
    except Exception as exc:              # second sources never block the forecast
        log.warning("OpenWeather pollution unavailable: %s", exc)
    if len(pollution) or station:
        start = pollution.index.min() if len(pollution) else base.index[-48]
        part = base.loc[start:].drop(columns=sources.FUSED_COLUMNS, errors="ignore")
        store.upsert("observations", sources.fuse(part, pollution, station))


def _guidance(store: FeatureStore, ledger: Ledger) -> None:
    """Published day-ahead forecasts, reaching one day past the newest observation."""
    try:
        old = store.read("guidance")
        start = date.fromisoformat(str(config()["data"]["guidance_start"])) if old is None else \
            (old.index[-1] - timedelta(days=5)).date()
        store.upsert("guidance", sources.fetch_guidance(start, now_utc().date() + timedelta(days=2), ledger))
    except Exception as exc:              # guided models then fall back to yesterday's values
        log.warning("forecast guidance unavailable: %s", exc)


def _refresh(store: FeatureStore, ledger: Ledger, old: pd.DataFrame) -> tuple[Dataset, dict]:
    days = config()["data"]["refresh_days"]
    behind = (pd.Timestamp(now_utc()) - old.index[-1]).days + 2
    if behind > 90:
        store.upsert("observations", sources.fetch_history(old.index[-1].date(), now_utc().date() - timedelta(days=2),
                                                           ledger))
        recent = days
    else:
        recent = max(days, behind)
    store.upsert("observations", sources.fetch_recent(recent, ledger))
    station = _station(ledger)
    _fuse(store, ledger, station)
    _guidance(store, ledger)
    data = build_dataset(store)
    store.upsert("features", data.features.iloc[-24 * max(days, behind):])
    return data, station


def _station(ledger: Ledger) -> dict:
    station = {}
    for name, fetch in (("openweather", sources.fetch_openweather), ("aqicn", sources.fetch_aqicn)):
        try:
            reading = fetch(ledger)
        except Exception as exc:
            log.warning("%s unavailable: %s", name, exc)
            continue
        if reading:
            station[name] = reading
            ledger.insert("station_observations", observed_at=reading["observed_at"], source=name, payload=reading)
    return station


def ingest(store: FeatureStore, ledger: Ledger) -> tuple[Dataset, dict]:
    """Hourly refresh. Reaches back to the last stored hour after an outage. During one, data up to
    6 hours old is still used; anything older fails loudly."""
    old = store.read("observations")
    if old is None:
        data, station = backfill(store, ledger), _station(ledger)
    else:
        try:
            data, station = _refresh(store, ledger, old)
        except sources.ApiError as exc:
            age = pd.Timestamp(now_utc()) - old.index[-1]
            if age > timedelta(hours=MAX_STALE_HOURS):
                raise
            log.warning("weather API down, using stored data %s old: %s", age, exc)
            data, station = build_dataset(store), {}
    return data, station


def replay(data: Dataset, ledger: Ledger, registry: ModelRegistry, days: int, every: int = 6) -> int:
    """Issue forecasts for past origins with the current champions, marked mode='replay'.

    Origins start after every champion's training cutoff, so these are genuine out-of-sample
    forecasts. They give the Drift Agent and dashboard a track record before live ones build up."""
    cutoffs = [registry.meta(t)["trained_to"] for t in registry.champions()]
    if not cutoffs:
        raise SystemExit("Train first: python -m agentweather train")
    start = max(pd.Timestamp(max(cutoffs)), data.index[-1] - timedelta(days=days))
    done = 0
    for t in data.origins(start, None, every):
        run_id = ledger.start_run("replay")
        ctx = Context(data, ledger, registry, origin=int(t), mode="replay")
        done += execute("forecast", forecast, ctx, run_id)["status"] != "failed"
        ledger.finish_run(run_id, "ok", {"origin": iso(data.index[t])})
    return done
