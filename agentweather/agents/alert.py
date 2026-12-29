"""Alert Agent: rules decide the hazard and its severity, the LLM may only improve the wording."""
from __future__ import annotations

from ..hazards import HAZARDS, detect
from ..ledger import iso, now_utc
from ..llm import ask, ungrounded_numbers
from .context import Context, clock

SYSTEM = """You write public safety alerts for Karachi. Rewrite the given alert in at most 60 words of plain,
calm English. Keep the severity word, the time window and the peak value exactly as given. Keep every piece of
safety advice. Add no numbers, places, causes or advice of your own. Return only the alert text."""


def template(a: dict) -> str:
    h = HAZARDS[a["hazard"]]
    when = clock(a["start_time"]) if a["hours"] == 1 else f"{clock(a['start_time'])} to {clock(a['end_time'])}"
    lead = f"{a['severity']}: {h.label.lower()} expected" if a["certainty"] == "likely" else \
        f"{a['severity']}: {h.label.lower()} possible but not certain"
    return f"{lead} {when}, peaking near {a['peak']:g} {h.unit} at {clock(a['peak_time'])}. {h.advice}"


def alert(ctx: Context, run_id: str) -> dict:
    forecast = ctx.ledger.forecast(run_id)
    if forecast.empty:
        raise LookupError("no forecast in the ledger for this run")
    found = detect(forecast)
    previous = ctx.ledger.query("SELECT hazard, severity, certainty, start_time, end_time, peak, message, author "
                                "FROM alerts WHERE author!='template' AND issued_at=(SELECT MAX(issued_at) FROM alerts)")
    rows, authors = [], set()
    for a in found:
        text, author = template(a), "template"
        same = previous[(previous.hazard == a["hazard"]) & (previous.severity == a["severity"])
                        & (previous.certainty == a["certainty"]) & (previous.start_time == iso(a["start_time"]))
                        & (previous.end_time == iso(a["end_time"])) & (previous.peak == a["peak"])]
        if len(same):                       # unchanged alert: keep its wording, save a request
            text, author = same.message.iloc[0], same.author.iloc[0]
        else:
            def check(answer, fact=text, severity=a["severity"]):
                if severity.lower() not in answer.lower():
                    return "severity word missing"
                wrong = ungrounded_numbers(answer, fact, 0.01)
                return f"numbers not in the facts: {wrong}" if wrong else None
            answer = ask(ctx.ledger, run_id, "alert", SYSTEM, text, check, max_tokens=600)
            if answer:
                text, author = answer
        authors.add(author)
        rows.append(dict(run_id=run_id, issued_at=iso(now_utc()), hazard=a["hazard"], severity=a["severity"],
                         certainty=a["certainty"], start_time=iso(a["start_time"]), end_time=iso(a["end_time"]),
                         peak=a["peak"], message=text, author=author))
    ctx.ledger.insert_many("alerts", rows)
    decision = "No hazard thresholds crossed" if not rows else \
        "; ".join(f"{r['severity']}: {HAZARDS[r['hazard']].label.lower()} ({r['certainty']})" for r in rows)
    return {"decision": decision, "detail": {"alerts": len(rows), "authors": sorted(authors)}}
