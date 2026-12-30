"""Weather Report Agent: a news-style bulletin, checked against the forecast before it is stored.

It publishes once a day and again whenever a new alert appears."""
from __future__ import annotations

import json
import re

import numpy as np
import pandas as pd

from ..config import config
from ..hazards import HAZARDS, aqi_category
from ..ledger import iso, now_utc
from ..llm import ask, providers, ungrounded_numbers
from .context import Context, clock, local

REPORT_EVERY_HOURS = 24
SYSTEM = """You are the weather editor of a respected newspaper. Write a bulletin for the next 24 hours from the JSON
facts only. First line: a headline of at most 12 words, without markup. Then a blank line, then three short
paragraphs in plain prose: the overall picture; air quality, humidity, UV and wind; rain and practical advice.
Mention every active alert. Use only numbers that appear in the facts, and round sensibly. Give times in the 24-hour form of the facts,
such as 19:00. Never invent causes,
places, records or comparisons. 130 to 180 words. No lists, no markdown."""
COMPASS = ["north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west"]


def facts(ctx: Context, run_id: str) -> dict:
    f = ctx.ledger.forecast(run_id)
    if f.empty:
        raise LookupError("no forecast in the ledger for this run")
    at = lambda col, fn: clock(f["target_time"].iloc[int(fn(f[col].to_numpy(float)))])
    rad = np.deg2rad(f["wind_direction"])
    mean_dir = np.degrees(np.arctan2(np.sin(rad).mean(), np.cos(rad).mean())) % 360
    alerts = ctx.ledger.query("SELECT hazard, severity, certainty, message FROM alerts WHERE run_id=?", (run_id,))
    start, end = local(f["target_time"].iloc[0]), local(f["target_time"].iloc[-1])
    return {
        "city": config()["city"]["name"], "period": f"{start:%A %d %B %H:%M} to {end:%A %d %B %H:%M} local time",
        "temperature_c": {"low": round(f.temperature.min()), "low_at": at("temperature", np.argmin),
                          "high": round(f.temperature.max()), "high_at": at("temperature", np.argmax)},
        "humidity_percent": {"low": round(f.humidity.min()), "high": round(f.humidity.max())},
        "air_quality_index": {"average": round(f.aqi.mean()), "peak": round(f.aqi.max()),
                              "peak_at": at("aqi", np.argmax), "category_at_peak": aqi_category(f.aqi.max())},
        "uv_index": {"peak": round(f.uv_index.max(), 1), "peak_at": at("uv_index", np.argmax)},
        "wind_kmh": {"average": round(f.wind_speed.mean()), "strongest": round(f.wind_speed.max()),
                     "mostly_from": COMPASS[int((mean_dir + 22.5) // 45) % 8]},
        "rain": {"total_mm": round(f.precipitation.sum(), 1), "highest_hourly_chance_percent": round(f.rain_prob.max() * 100)},
        "alerts": alerts.to_dict("records")}


UNITS = [(r"(?:°\s*C|degrees|°)", "temperature_c"), (r"(?:%|per\s?cent|percent)", "percent"), (r"km/h", "wind_kmh"),
         (r"mm\b", "rain")]


NUMBER_WITH = r"(\d+(?:\.\d+)?)(?:\s*(?:°\s*C?)?\s*(?:to|and|-|–)\s*(\d+(?:\.\d+)?))?\s*"
AQI_NUMBER = r"(?:AQI|[Aa]ir quality index|[Aa]ir-quality index)\D{0,40}?(\d+)"


def _with_unit(text: str, unit: str) -> str:
    """Numbers in the text that carry this unit: "18°C", "18 to 27 degrees", "between 40 and 80 percent"."""
    return " ".join(g for m in re.finditer(NUMBER_WITH + unit, text) for g in m.groups() if g)


def clock_24h(text: str) -> str:
    """"2 pm" and "2:30 p.m." as "14:00" and "14:30", so they can be compared with the facts."""
    def swap(m):
        hour = int(m[1]) % 12 + (12 if m[3].lower().startswith("p") else 0)
        return f"{hour:02d}:{m[2] or '00'}"
    return re.sub(r"\b(1[0-2]|0?[1-9])(?::([0-5]\d))?\s*([ap]\.?m\b\.?)", swap, text, flags=re.I)


def wrong_numbers(text: str, x: dict) -> list[str]:
    """Numbers the bulletin got wrong. A number with a unit must match a fact with that unit, in the
    figures or in an alert, so a humidity or AQI of 87 cannot excuse 'a high of 87 degrees'."""
    text = clock_24h(text)
    times = set(re.findall(r"\b\d\d:\d\d\b", json.dumps(x)))
    odd = sorted(set(re.findall(r"\b\d\d:\d\d\b", text)) - times)
    if odd:
        return [f"{t} is not a time in the facts" for t in odd]
    alerts = " ".join(a["message"] for a in x["alerts"])
    facts_by_kind = {k: json.dumps(x[k]) for k in ("temperature_c", "wind_kmh", "rain")}
    facts_by_kind["percent"] = json.dumps([x["humidity_percent"], x["rain"]["highest_hourly_chance_percent"]])
    wrong = ungrounded_numbers(text, json.dumps(x, ensure_ascii=False) + " 24")
    for unit, kind in UNITS:
        wrong += ungrounded_numbers(_with_unit(text, unit), facts_by_kind[kind] + " " + _with_unit(alerts, unit))
    in_alerts = _with_unit(alerts, "AQI") + " " + " ".join(re.findall(r"above the (\d+) limit", alerts))
    for value in re.findall(AQI_NUMBER, text):
        wrong += ungrounded_numbers(value, json.dumps(x["air_quality_index"]) + " " + in_alerts)
    return sorted(set(wrong))


def template(x: dict) -> str:
    t, a, u, w, r, h = (x[k] for k in ("temperature_c", "air_quality_index", "uv_index", "wind_kmh", "rain",
                                       "humidity_percent"))
    wet = r["highest_hourly_chance_percent"] >= 30
    air = "Clean air" if a["peak"] <= 50 else f"Air quality {a['category_at_peak']}"
    head = f"{x['city']}: {'rain possible' if wet else 'mostly dry'}, high of {t['high']}°C. {air}"
    p1 = (f"{x['city']} can expect {'a chance of rain' if wet else 'mostly dry weather'} over the next 24 hours. Temperatures "
          f"will range from {t['low']}°C around {t['low_at']} to {t['high']}°C around {t['high_at']}.")
    p2 = (f"The air quality index should average {a['average']} and peak at {a['peak']} around {a['peak_at']}, which is "
          f"rated {a['category_at_peak']}. Humidity will vary between {h['low']} and {h['high']} percent. The UV index "
          f"peaks at {u['peak']} around {u['peak_at']}. Winds will come mostly from the {w['mostly_from']}, averaging "
          f"{w['average']} km/h and reaching {w['strongest']} km/h.")
    p3 = (f"The highest hourly chance of rain is {r['highest_hourly_chance_percent']} percent, with about "
          f"{r['total_mm']} mm forecast in total.")
    p3 += " " + " ".join(m["message"] for m in x["alerts"]) if x["alerts"] else " No weather alerts are in force."
    return f"{head}\n\n{p1}\n\n{p2}\n\n{p3}"


def with_headline(text: str, x: dict) -> str:
    """Small models often skip the headline. Then the factual one from the template is put on top."""
    first = text.partition("\n")[0]
    return text if len(first.split()) <= 18 else f"{template(x).partition(chr(10))[0]}\n\n{text}"


def reason_to_publish(ctx: Context, run_id: str) -> str | None:
    if ctx.new_report:
        return "requested"
    last = ctx.ledger.query("SELECT run_id, issued_at, author FROM reports ORDER BY issued_at DESC, rowid DESC LIMIT 1")
    if last.empty:
        return "first report"
    if pd.Timestamp(last.issued_at[0]) <= pd.Timestamp(now_utc()) - pd.Timedelta(hours=REPORT_EVERY_HOURS):
        return "daily report due"
    if last.author[0] == "template" and providers():
        since = iso(pd.Timestamp(now_utc()) - pd.Timedelta(hours=6))
        tried = ctx.ledger.query("SELECT COUNT(*) n FROM llm_calls WHERE agent='report' AND status!='skipped' AND called_at>=?",
                                 (since,)).n[0]
        if not tried:
            return "a language model is available again"
    kinds = lambda r: set(ctx.ledger.query("SELECT hazard, severity, certainty FROM alerts WHERE run_id=?", (r,))
                          .itertuples(index=False, name=None))
    new = kinds(run_id) - kinds(last.run_id[0])
    return f"new alert: {', '.join(sorted(HAZARDS[h].label.lower() for h, _, _ in new))}" if new else None


def report(ctx: Context, run_id: str) -> dict:
    if ctx.ledger.forecast(run_id).empty:
        raise LookupError("no forecast in the ledger for this run")
    reason = reason_to_publish(ctx, run_id)
    if reason is None:
        return {"decision": "Kept the current report: published within a day and no new alert", "detail": {"published": False}}
    x = facts(ctx, run_id)
    source = json.dumps(x, ensure_ascii=False)

    def check(text):
        text = with_headline(text, x)
        head, _, body = text.partition("\n")
        if len(body.split()) < 60 or len(head.split()) > 18:
            return "wrong shape: needs a headline and a full bulletin"
        wrong = wrong_numbers(text, x)
        return f"numbers not in the facts: {wrong}" if wrong else None

    answer = ask(ctx.ledger, run_id, "report", SYSTEM, source, check)
    text, author = (with_headline(answer[0], x), answer[1]) if answer else (template(x), "template")
    head, _, body = text.partition("\n")
    ctx.ledger.insert("reports", run_id=run_id, issued_at=iso(now_utc()), headline=head.strip(" #*"),
                      body=body.strip(), author=author)
    return {"decision": f"Published ({reason}), written by {author}", "detail": {"published": True, "headline": head.strip(" #*"),
                                                                             "words": len(body.split())}}
