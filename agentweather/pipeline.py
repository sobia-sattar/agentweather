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
    raw = store.read("observations")
    if raw is None:
        raise SystemExit("No observations yet. Run: python -m agentweather backfill")
    inputs, truth, quality = prepare(raw)
    write_json(state_dir() / "data_quality.json", quality.to_dict())
    return Dataset.build(inputs, truth)


def backfill(store: FeatureStore, ledger: Ledger, start: str | None = None) -> Dataset:
    """Download the full history once, then top up with the last few days."""
    first = date.fromisoformat(start or str(config()["data"]["history_start"]))
    history = sources.fetch_history(first, now_utc().date() - timedelta(days=2), ledger)
    store.upsert("observations", history)
    store.upsert("observations", sources.fetch_recent(config()["data"]["refresh_days"], ledger))
    data = build_dataset(store)
    store.upsert("features", data.features)
    return data


def _refresh(store: FeatureStore, ledger: Ledger, old: pd.DataFrame) -> Dataset:
    days = config()["data"]["refresh_days"]
    behind = (pd.Timestamp(now_utc()) - old.index[-1]).days + 2
    if behind > 90:
        store.upsert("observations", sources.fetch_history(old.index[-1].date(), now_utc().date() - timedelta(days=2),
                                                           ledger))
        recent = days
    else:
        recent = max(days, behind)
    store.upsert("observations", sources.fetch_recent(recent, ledger))
    data = build_dataset(store)
    store.upsert("features", data.features.iloc[-24 * max(days, behind):])
    return data


def ingest(store: FeatureStore, ledger: Ledger) -> tuple[Dataset, dict]:
    """Hourly refresh. Reaches back to the last stored hour after an outage. During one, data up to
    6 hours old is still used; anything older fails loudly."""
    old = store.read("observations")
    if old is None:
        data = backfill(store, ledger)
    else:
        try:
            data = _refresh(store, ledger, old)
        except sources.ApiError as exc:
            age = pd.Timestamp(now_utc()) - old.index[-1]
            if age > timedelta(hours=MAX_STALE_HOURS):
                raise
            log.warning("weather API down, using stored data %s old: %s", age, exc)
            data = build_dataset(store)
    station = {}
    for name, fetch in (("openweather", sources.fetch_openweather), ("aqicn", sources.fetch_aqicn)):
        try:
            reading = fetch(ledger)
        except Exception as exc:          # a second opinion only: never blocks the forecast
            log.warning("%s unavailable: %s", name, exc)
            continue
        if reading:
            station[name] = reading
            ledger.insert("station_observations", observed_at=reading["observed_at"], source=name, payload=reading)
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
