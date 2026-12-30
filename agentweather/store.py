"""Feature store: local Parquet always, mirrored to Hopsworks when a key is set.

The local copy keeps the system running if Hopsworks is down; Hopsworks restores a machine
that has no local copy.
"""
from __future__ import annotations

import logging
from functools import lru_cache

import pandas as pd

from .config import config, secret, state_dir
from .util import read_json, write_json

log = logging.getLogger(__name__)
LOG_TABLES = {"forecasts": "issued_at", "agent_runs": "started_at", "llm_calls": "called_at", "failure_log": "failed_at",
              "alerts": "issued_at", "reports": "issued_at", "drift_events": "checked_at",
              "retrain_requests": "requested_at", "promotions": "decided_at", "model_performance": "recorded_at"}
FEATURE_GROUPS = {"observations": "Hourly raw observations", "features": "Engineered features, one row per hour",
                  "guidance": "Day-ahead weather-model forecasts, by the hour they describe"}


@lru_cache
def hopsworks_project():
    if not secret("HOPSWORKS_API_KEY"):
        return None
    try:
        import hopsworks
    except ImportError:
        log.warning("HOPSWORKS_API_KEY is set but the client is missing: pip install -r requirements-hopsworks.txt")
        return None
    return hopsworks.login(api_key_value=secret("HOPSWORKS_API_KEY"), project=secret("HOPSWORKS_PROJECT"))


class FeatureStore:
    def __init__(self):
        self.dir = state_dir() / "store"
        self.dir.mkdir(exist_ok=True)

    def _path(self, name):
        return self.dir / f"{name}.parquet"

    def read(self, name: str) -> pd.DataFrame | None:
        if self._path(name).exists():
            return pd.read_parquet(self._path(name))
        try:
            group = self._group(name)
            if group is None:
                return None
            df = group.read()
            df = df.set_index(pd.to_datetime(df.pop("event_time"), utc=True).rename("time")).sort_index()
            df = df.drop(columns=["city"], errors="ignore")
            df.to_parquet(self._path(name))
            return df
        except Exception as exc:
            log.warning("Hopsworks read of %s failed: %s", name, exc)
            return None

    def upsert(self, name: str, new: pd.DataFrame) -> pd.DataFrame:
        """New rows win over old rows at the same hour, except where the new value is missing."""
        old = self.read(name)
        merged = new if old is None else new.combine_first(old)
        merged = merged.sort_index()
        merged.index.name = "time"
        tmp = self._path(name).with_suffix(".tmp")
        merged.to_parquet(tmp)
        tmp.replace(self._path(name))
        self._mirror(name, new)
        return merged

    def mirror_logs(self, ledger) -> int:
        """Copy new forecasts and log rows to Hopsworks. One group for forecasts, one for all logs, because
        the free plan runs a job per group. Progress is remembered, so an outage only delays the copy."""
        try:
            project = hopsworks_project()
            if project is None:
                return 0
            mark_file, sent = state_dir() / "hopsworks_sync.json", 0
            marks = read_json(mark_file, {})
            logs = []
            for table, when in LOG_TABLES.items():
                df = ledger.query(f"SELECT rowid AS row_no, * FROM {table} WHERE rowid>? ORDER BY rowid LIMIT 5000",
                                  (marks.get(table, 0),))
                if df.empty:
                    continue
                marks[table], sent = int(df.row_no.max()), sent + len(df)
                times = pd.to_datetime(df[when], utc=True)
                ids = table + "-" + df.row_no.astype(str)
                if table == "forecasts":
                    self._log_group(project, "forecasts", "Forecast Ledger: every forecast issued").insert(
                        df.drop(columns=["row_no", when]).assign(log_id=ids, event_time=times),
                        write_options={"wait_for_job": False})
                else:
                    logs.append(pd.DataFrame({"log_id": ids, "event_time": times, "log": table,
                                              "payload": [r.to_json() for _, r in df.iterrows()]}))
            if logs:
                self._log_group(project, "logs", "Agent, LLM, failure, drift, alert and report logs").insert(
                    pd.concat(logs, ignore_index=True), write_options={"wait_for_job": False})
            write_json(mark_file, marks)
            return sent
        except Exception as exc:
            log.warning("Hopsworks log copy failed, will retry next run: %s", exc)
            return 0

    @staticmethod
    def _log_group(project, name, description):
        return project.get_feature_store().get_or_create_feature_group(
            name=f"agentweather_{name}", version=1, description=description, primary_key=["log_id"],
            event_time="event_time", online_enabled=False)

    # -- Hopsworks ---------------------------------------------------------
    def _group(self, name: str, frame: pd.DataFrame | None = None):
        project = hopsworks_project()
        if project is None:
            return None
        return project.get_feature_store().get_or_create_feature_group(
            name=f"agentweather_{name}", version=1, description=FEATURE_GROUPS[name],
            primary_key=["city"], event_time="event_time", online_enabled=False)

    def _mirror(self, name: str, frame: pd.DataFrame) -> None:
        try:
            group = self._group(name)
            if group is None:
                return
            out = frame.copy()
            out.columns = [c.lower() for c in out.columns]
            out.insert(0, "event_time", out.index)
            out.insert(0, "city", config()["city"]["name"])
            group.insert(out.reset_index(drop=True), write_options={"wait_for_job": False})
        except Exception as exc:       # a mirror outage must not stop the hourly run
            log.warning("Hopsworks write of %s failed: %s", name, exc)
