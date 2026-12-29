"""Forecast Ledger: the SQLite store every agent reads from and writes to.

Agents never hand results to each other in memory only. Each one writes its output under
a run_id and the next agent reads it back, so any decision can be traced afterwards.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .config import config, state_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
  run_id TEXT PRIMARY KEY, started_at TEXT, finished_at TEXT, kind TEXT, status TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS forecasts(
  run_id TEXT, mode TEXT, issued_at TEXT, target_time TEXT, horizon INTEGER,
  aqi REAL, temperature REAL, humidity REAL, precipitation REAL, uv_index REAL, wind_speed REAL,
  wind_direction REAL, rain_prob REAL, intervals TEXT, sources TEXT,
  PRIMARY KEY(run_id, target_time));
CREATE INDEX IF NOT EXISTS ix_forecast_time ON forecasts(target_time);
CREATE TABLE IF NOT EXISTS agent_runs(
  id INTEGER PRIMARY KEY, run_id TEXT, agent TEXT, started_at TEXT, latency_ms REAL, attempts INTEGER,
  status TEXT, decision TEXT, detail TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS llm_calls(
  id INTEGER PRIMARY KEY, run_id TEXT, agent TEXT, called_at TEXT, model TEXT, prompt TEXT, response TEXT,
  status TEXT, latency_ms REAL, tokens INTEGER, error TEXT);
CREATE TABLE IF NOT EXISTS api_calls(
  id INTEGER PRIMARY KEY, called_at TEXT, service TEXT, endpoint TEXT, attempt INTEGER, status TEXT,
  http_status INTEGER, latency_ms REAL, error TEXT);
CREATE TABLE IF NOT EXISTS alerts(
  id INTEGER PRIMARY KEY, run_id TEXT, issued_at TEXT, hazard TEXT, severity TEXT, certainty TEXT,
  start_time TEXT, end_time TEXT, peak REAL, message TEXT, author TEXT,
  sensitive_message TEXT, workers_message TEXT);
CREATE TABLE IF NOT EXISTS reports(
  run_id TEXT PRIMARY KEY, issued_at TEXT, headline TEXT, body TEXT, author TEXT);
CREATE TABLE IF NOT EXISTS drift_events(
  id INTEGER PRIMARY KEY, run_id TEXT, checked_at TEXT, kind TEXT, subject TEXT, value REAL, threshold REAL,
  drifted INTEGER, detail TEXT, action TEXT);
CREATE TABLE IF NOT EXISTS retrain_requests(
  id INTEGER PRIMARY KEY, run_id TEXT, requested_at TEXT, reason TEXT, status TEXT, resolved_at TEXT);
CREATE TABLE IF NOT EXISTS model_performance(
  id INTEGER PRIMARY KEY, training_id TEXT, recorded_at TEXT, target TEXT, model TEXT, split TEXT,
  rmse REAL, mae REAL, r2 REAL, brier REAL, n INTEGER);
CREATE TABLE IF NOT EXISTS promotions(
  id INTEGER PRIMARY KEY, training_id TEXT, decided_at TEXT, target TEXT, challenger TEXT, champion TEXT,
  challenger_score REAL, champion_score REAL, promoted INTEGER, reason TEXT);
CREATE TABLE IF NOT EXISTS failure_log(
  id INTEGER PRIMARY KEY, failed_at TEXT, source TEXT, name TEXT, run_id TEXT, status TEXT, error TEXT);
CREATE TABLE IF NOT EXISTS station_observations(
  observed_at TEXT, source TEXT, payload TEXT, PRIMARY KEY(observed_at, source));
"""

ADDED_COLUMNS = [("drift_events", "action"), ("alerts", "sensitive_message"), ("alerts", "workers_message")]
# Failed calls in these tables are copied to failure_log: table -> (source, name column, time column).
FAILURES = {"agent_runs": ("agent", "agent", "started_at"), "llm_calls": ("llm", "agent", "called_at"),
            "api_calls": ("api", "service", "called_at")}

FORECAST_COLUMNS = ["aqi", "temperature", "humidity", "precipitation", "uv_index", "wind_speed",
                    "wind_direction", "rain_prob"]


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def iso(ts) -> str:
    ts = pd.Timestamp(ts)
    ts = ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


class Ledger:
    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else state_dir() / "ledger.db"
        with self.connect() as db:
            db.executescript(SCHEMA)
            for table, column in ADDED_COLUMNS:          # upgrade ledgers made by earlier versions
                if column not in {r[1] for r in db.execute(f"PRAGMA table_info({table})")}:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN {column} TEXT")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=30)
        try:
            with db:
                yield db
        finally:
            db.close()

    def insert(self, table: str, **row) -> None:
        self.insert_many(table, [row])

    def insert_many(self, table: str, rows: list[dict]) -> None:
        if not rows:
            return
        cols = list(rows[0])
        sql = f"INSERT OR REPLACE INTO {table}({','.join(cols)}) VALUES({','.join('?' * len(cols))})"
        with self.connect() as db:
            db.executemany(sql, [[_plain(r[c]) for c in cols] for r in rows])
        if table in FAILURES:
            source, name, when = FAILURES[table]
            self.insert_many("failure_log", [
                dict(failed_at=r[when], source=source, name=r[name], run_id=r.get("run_id"), status=r["status"],
                     error=r.get("error") or r.get("decision"))
                for r in rows if r.get("status") in ("error", "rejected", "failed", "degraded")])

    def query(self, sql: str, params: tuple = ()) -> pd.DataFrame:
        with self.connect() as db:
            return pd.read_sql_query(sql, db, params=params)

    # -- runs --------------------------------------------------------------
    def start_run(self, kind: str) -> str:
        run_id = f"{now_utc():%Y%m%dT%H%M%S}-{uuid.uuid4().hex[:6]}"
        self.insert("runs", run_id=run_id, started_at=iso(now_utc()), finished_at=None, kind=kind,
                    status="running", detail=None)
        return run_id

    def finish_run(self, run_id: str, status: str, detail: dict | None = None) -> None:
        with self.connect() as db:
            db.execute("UPDATE runs SET finished_at=?, status=?, detail=? WHERE run_id=?",
                       (iso(now_utc()), status, json.dumps(detail or {}), run_id))

    # -- forecasts ---------------------------------------------------------
    def save_forecast(self, run_id: str, issued_at, frame: pd.DataFrame, mode: str = "live") -> None:
        rows = []
        for h, (ts, r) in enumerate(frame.iterrows(), start=1):
            rows.append(dict(run_id=run_id, mode=mode, issued_at=iso(issued_at), target_time=iso(ts), horizon=h,
                             **{c: r[c] for c in FORECAST_COLUMNS},
                             intervals=json.dumps(r["intervals"]), sources=json.dumps(r["sources"])))
        self.insert_many("forecasts", rows)

    def forecast(self, run_id: str) -> pd.DataFrame:
        return _parse(self.query("SELECT * FROM forecasts WHERE run_id=? ORDER BY horizon", (run_id,)))

    def latest_forecast(self) -> pd.DataFrame:
        return _parse(self.query(
            "SELECT * FROM forecasts WHERE run_id=(SELECT run_id FROM forecasts WHERE mode='live' "
            "ORDER BY issued_at DESC, rowid DESC LIMIT 1) ORDER BY horizon"))

    def forecasts_since(self, since) -> pd.DataFrame:
        return _parse(self.query("SELECT * FROM forecasts WHERE target_time>=? ORDER BY target_time",
                                 (iso(since),)))

    # -- upkeep ------------------------------------------------------------
    def prune(self) -> None:
        keep = config()["ledger"]
        old_fc = iso(now_utc() - timedelta(days=keep["forecast_retention_days"]))
        old_log = iso(now_utc() - timedelta(days=keep["log_retention_days"]))
        with self.connect() as db:
            db.execute("DELETE FROM forecasts WHERE target_time<?", (old_fc,))
            for table, col in [("llm_calls", "called_at"), ("api_calls", "called_at"), ("agent_runs", "started_at"),
                               ("station_observations", "observed_at"), ("failure_log", "failed_at")]:
                db.execute(f"DELETE FROM {table} WHERE {col}<?", (old_log,))
        # No VACUUM: it renumbers rowids, and store.mirror_logs tracks its progress by rowid.


def _plain(v):
    if v is None or isinstance(v, (str, int, bytes)):
        return v
    if isinstance(v, (dict, list)):
        return json.dumps(v)
    v = float(v)
    return None if v != v else v


def _parse(df: pd.DataFrame) -> pd.DataFrame:
    for col in ("issued_at", "target_time"):
        df[col] = pd.to_datetime(df[col], utc=True)
    for col in ("intervals", "sources"):
        df[col] = [json.loads(x) if x else {} for x in df[col]]
    return df
