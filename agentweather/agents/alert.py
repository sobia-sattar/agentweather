"""Alert Agent: rules decide the hazard and its severity, the LLM may only improve the wording.

Each alert carries three messages: general public, sensitive groups and outdoor workers."""
from __future__ import annotations

import json

import numpy as np

from ..config import state_dir
from ..hazards import AUDIENCES, HAZARDS, LEVELS, detect
from ..ledger import iso, now_utc
from ..llm import ask, ungrounded_numbers
from ..util import read_json
from .context import Context, clock

SYSTEM = """You write public safety alerts for Karachi. The user sends JSON with three messages: public, sensitive and
workers. Rewrite each in at most 45 words of plain, calm English for that audience. Keep the severity word, the time
window and the peak value exactly as given in every message. Keep every piece of safety advice. Add no numbers, places,
causes or advice of your own. Return only JSON with the same three keys."""


def rain_watch(ctx: Context, forecast, cut: float | None) -> list[dict]:
    """A day-long watch when the published weather forecast adds up to a lot of rain. Validation showed that
    the day can be flagged, but not the hour."""
    here = np.array([ctx.position])
    if not cut or not ctx.data.has_guidance(here)[0]:
        return []
    total = float(ctx.data.rain_total(here)[0])
    if total < cut:
        return []
    times = forecast["target_time"]
    return [{"hazard": "precipitation", "severity": LEVELS[0], "certainty": "possible", "start_time": times.iloc[0],
             "end_time": times.iloc[-1], "peak": round(total, 1), "peak_time": times.iloc[0], "hours": len(times),
             "limit": HAZARDS["precipitation"].limits[0], "watch": True}]


def templates(a: dict) -> dict[str, str]:
    h = HAZARDS[a["hazard"]]
    if a.get("watch"):
        lead = (f"{a['severity']}: heavy rain possible in the next 24 hours. The weather forecast adds up to about "
                f"{a['peak']:g} mm. The exact hour cannot be predicted.")
        return {k: f"{lead} {getattr(h, k)}" for k in AUDIENCES}
    when = clock(a["start_time"]) if a["hours"] == 1 else f"{clock(a['start_time'])} to {clock(a['end_time'])}"
    lead = f"{a['severity']}: {h.label.lower()} expected" if a["certainty"] == "likely" else \
        f"{a['severity']}: {h.label.lower()} possible but not certain"
    edge = "reaching" if h.sign > 0 else "falling to"
    lead = f"{lead} {when}, {edge} about {a['peak']:g} {h.unit} at {clock(a['peak_time'])}."
    if h.sign * a["peak"] < h.sign * a.get("limit", a["peak"]):      # triggered by a validated cut-off below the limit
        lead += f" Forecasts this high often end up above the {a['limit']:g} limit."
    return {k: f"{lead} {getattr(h, k)}" for k in AUDIENCES}


def parse(answer: str) -> dict | None:
    try:
        out = json.loads(answer[answer.index("{"):answer.rindex("}") + 1])
    except ValueError:
        return None
    return out if isinstance(out, dict) and all(isinstance(out.get(k), str) for k in AUDIENCES) else None


def alert(ctx: Context, run_id: str) -> dict:
    forecast = ctx.ledger.forecast(run_id)
    if forecast.empty:
        raise LookupError("no forecast in the ledger for this run")
    previous = ctx.ledger.query("SELECT * FROM alerts WHERE author!='template' AND "
                                "run_id=(SELECT run_id FROM alerts ORDER BY id DESC LIMIT 1)")
    rows, authors = [], set()
    trained = read_json(state_dir() / "training_report.json", {}) or {}
    found = detect(forecast, trained.get("alert_cuts"))
    if not any(a["hazard"] == "precipitation" for a in found):
        found += rain_watch(ctx, forecast, (trained.get("rain_watch") or {}).get("cut"))
    for a in found:
        text, author = templates(a), "template"
        same = previous[(previous.hazard == a["hazard"]) & (previous.severity == a["severity"])
                        & (previous.certainty == a["certainty"]) & (previous.start_time == iso(a["start_time"]))
                        & (previous.end_time == iso(a["end_time"])) & (previous.peak == a["peak"])]
        if len(same):                       # unchanged alert: keep its wording, save a request
            r = same.iloc[0]
            text, author = dict(public=r.message, sensitive=r.sensitive_message, workers=r.workers_message), r.author
        else:
            def check(answer, facts=text, severity=a["severity"]):
                out = parse(answer)
                if out is None:
                    return "not JSON with public, sensitive and workers"
                for k in AUDIENCES:
                    if severity.lower() not in out[k].lower():
                        return f"severity word missing for {k}"
                    wrong = ungrounded_numbers(out[k], facts[k], 0.01)
                    if wrong:
                        return f"numbers not in the facts for {k}: {wrong}"
            answer = ask(ctx.ledger, run_id, "alert", SYSTEM, json.dumps(text, ensure_ascii=False), check)
            if answer:
                text, author = parse(answer[0]), answer[1]
        authors.add(author)
        rows.append(dict(run_id=run_id, issued_at=iso(now_utc()), hazard=a["hazard"], severity=a["severity"],
                         certainty=a["certainty"], start_time=iso(a["start_time"]), end_time=iso(a["end_time"]),
                         peak=a["peak"], message=text["public"], sensitive_message=text["sensitive"],
                         workers_message=text["workers"], author=author))
    ctx.ledger.insert_many("alerts", rows)
    decision = "No hazard thresholds crossed" if not rows else \
        "; ".join(f"{r['severity']}: {HAZARDS[r['hazard']].label.lower()} ({r['certainty']})" for r in rows)
    return {"decision": decision, "detail": {"alerts": len(rows), "authors": sorted(authors)}}
