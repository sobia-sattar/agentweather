"""What an agent may touch, and the wrapper that times, retries and records every agent."""
from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field

import pandas as pd

from ..config import config
from ..features import Dataset
from ..ledger import Ledger, iso, now_utc
from ..registry import ModelRegistry

log = logging.getLogger(__name__)


@dataclass
class Context:
    data: Dataset
    ledger: Ledger
    registry: ModelRegistry
    station: dict = field(default_factory=dict)      # latest OpenWeather / AQICN readings
    origin: int | None = None                        # position of the forecast origin; default: latest hour
    mode: str = "live"
    new_report: bool = False                         # publish a bulletin even if none is due

    @property
    def position(self) -> int:
        return len(self.data.index) - 1 if self.origin is None else self.origin


def local(ts) -> pd.Timestamp:
    return pd.Timestamp(ts).tz_convert(config()["city"]["timezone"])


def clock(ts) -> str:
    return f"{local(ts):%a %H:%M}"


def execute(name: str, fn, ctx: Context, run_id: str, attempts: int = 2, pause: float = 1.0) -> dict:
    """fn(ctx, run_id) returns {"status", "decision", "detail"}. Never raises: a failed agent is
    recorded and the graph carries on, because the later agents can work from the ledger."""
    started_at, started, error = iso(now_utc()), time.perf_counter(), None
    result = {"status": "failed", "decision": None, "detail": {}}
    for attempt in range(1, attempts + 1):
        try:
            result = {"status": "ok", "detail": {}, **fn(ctx, run_id)}
            break
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"[:500]
            log.exception("%s failed (attempt %d)", name, attempt)
            if attempt < attempts:
                time.sleep(pause)
    ctx.ledger.insert("agent_runs", run_id=run_id, agent=name, started_at=started_at,
                      latency_ms=(time.perf_counter() - started) * 1000, attempts=attempt, status=result["status"],
                      decision=result["decision"], detail=result["detail"], error=error)
    return result
