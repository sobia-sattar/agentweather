"""Feature store: local Parquet always, mirrored to Hopsworks when a key is set.

The local copy keeps the system running if Hopsworks is down; Hopsworks restores a machine
that has no local copy.
"""
from __future__ import annotations

import logging
from functools import lru_cache

import pandas as pd

from .config import config, secret, state_dir

log = logging.getLogger(__name__)
FEATURE_GROUPS = {"observations": "Hourly raw observations", "features": "Engineered features, one row per hour"}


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
