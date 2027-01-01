"""Drift Agent: checks data and live model error, alerts the team and decides whether to retrain.

The team alert is a GitHub issue opened by the hourly workflow from this agent's outcome, plus the
dashboard's Drift page."""
from __future__ import annotations

from datetime import timedelta

from ..config import TARGETS, config
from ..drift import data_drift, model_drift
from ..ledger import iso, now_utc
from .context import Context


def expected_error(meta: dict | None, month: int) -> float | None:
    """Validation error for this calendar month, so a hard season does not look like drift. It never counts as
    less than a quarter of the yearly error: in a dry month rain error is near zero and a trace would look like drift."""
    year = (meta or {}).get("expected_rmse")
    by_month = ((meta or {}).get("expected_rmse_by_month") or {}).get(str(month))
    if by_month is None or not year:
        return by_month or year
    return max(by_month, year / 4)


def name(key: str) -> str:
    return TARGETS[key].label if key in TARGETS else key.replace("_", " ").replace("pm2 5", "PM2.5")


def drift(ctx: Context, run_id: str) -> dict:
    cfg = config()["drift"]
    end = ctx.data.index[-1]
    expected = {t: expected_error(ctx.registry.meta(t), end.month)
                for t in ("aqi", "temperature", "humidity", "precipitation", "uv_index", "wind_speed")}
    past = ctx.ledger.forecasts_since(end - timedelta(days=cfg["model_window_days"]))
    past = past[past["target_time"] <= end]
    events = data_drift(ctx.data) + model_drift(past, ctx.data, expected)
    data_hits = [e["subject"] for e in events if e["kind"] == "data" and e["drifted"]]
    model_hits = [e["subject"] for e in events if e["kind"] == "model" and e["drifted"]]
    reasons = []
    if model_hits:
        reasons.append(f"live error above limit for {', '.join(map(name, model_hits))}")
    if len(data_hits) >= cfg["min_drifted_features"]:
        reasons.append(f"data drift in {', '.join(map(name, data_hits))}")
    retrain, note = bool(reasons), "; ".join(reasons)
    if retrain:
        since = iso(now_utc() - timedelta(hours=cfg["retrain_cooldown_hours"]))
        recent = ctx.ledger.query("SELECT requested_at FROM retrain_requests WHERE requested_at>=?", (since,))
        trained = ctx.ledger.query("SELECT finished_at FROM runs WHERE kind='training' AND status='ok' AND finished_at>=?",
                                   (since,))
        if len(trained):
            retrain, note = False, f"{note}; models were retrained in the last {cfg['retrain_cooldown_hours']} hours"
        elif len(recent):
            retrain, note = False, f"{note}; retraining already requested in the last {cfg['retrain_cooldown_hours']} hours"
        else:
            ctx.ledger.insert("retrain_requests", run_id=run_id, requested_at=iso(now_utc()), reason=note,
                              status="open", resolved_at=None)
    before = ctx.ledger.query("SELECT kind, subject FROM drift_events WHERE drifted=1 AND "
                              "run_id=(SELECT run_id FROM drift_events ORDER BY id DESC LIMIT 1)")
    fresh = {(e["kind"], e["subject"]) for e in events if e["drifted"]} - set(before.itertuples(index=False, name=None))
    taken = "retraining requested" if retrain else (f"held: {note.split('; ')[-1]}" if note else "logged, below the retraining rule")
    ctx.ledger.insert_many("drift_events", [dict(run_id=run_id, checked_at=iso(now_utc()), **e,
                                                 action=taken if e["drifted"] else "none") for e in events])
    # A retraining is always announced: the first finding may have come up in a run that sends no messages
    checked = sum(e["value"] is not None for e in events)
    decision = f"Retrain: {note}" if retrain else (f"Hold: {note}" if note else "No action: within limits")
    return {"decision": decision, "detail": {"retrain": retrain, "checked": checked, "data_drift": data_hits,
                                             "model_drift": model_hits, "alert_team": bool(fresh) or retrain}}
