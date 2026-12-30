"""Writes docs/RESULTS.md from stored results, so no number in it is typed by hand."""
from __future__ import annotations

from .config import ROOT, TARGETS, config, state_dir
from .ledger import Ledger, iso, now_utc
from .util import read_json


def _f(v, digits=3):
    return "n/a" if v is None else f"{v:.{digits}f}"


def _table(head: list[str], rows: list[list]) -> str:
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows]) + "\n"


def headline(rep: dict) -> str:
    """The short results table shown in the README and the report."""
    rows = []
    for t, r in rep["targets"].items():
        if t in ("wind_u", "wind_v"):
            continue
        s = r["scores"][r["winner"]]["test"]
        prob = t == "rain_prob"
        rows.append([TARGETS[t].label, r["winner"], f"Brier {_f(s['brier'])}" if prob else _f(s["rmse"], 2), _f(s["mae"], 2),
                     _f(s["r2"], 2), f"{r['test_skill_vs_24h_ago'] * 100:.0f}%"])
    w = rep.get("wind_direction_mae")
    if w:
        rows.append(["Wind direction", "blend of components", "n/a", f"{w['model']:.0f}°", "n/a",
                     f"{(1 - w['model'] / w['seasonal_naive']) * 100:.0f}%"])
    a, b = rep["windows"]["test"]
    return (_table(["Metric", "Model", "RMSE", "MAE", "R²", "Error below the same hour yesterday"], rows)
            + f"\nTest period {a[:10]} to {b[:10]}, not used to choose models or cut-offs. Training run `{rep['training_id']}`.\n")


def alert_summary(rep: dict) -> str:
    """AQI alerts by lead time and the heavy-rain watch, for the report."""
    aqi, watch = rep.get("alert_by_lead", {}).get("aqi", {}), rep.get("rain_watch")
    text = _table(["'Likely' AQI alerts, hours ahead", "Precision", "Recall"], [
        [k, _f(v["precision"], 2), _f(v["recall"], 2)] for k, v in aqi.items()])
    if watch:
        t = watch["test"]
        text += (f"\nHeavy-rain watch (published forecast of {watch['cut']} mm or more in 24 hours): on the test year it caught {t['hits']} of "
                 f"{t['events']} windows with an hour above {t['threshold']} mm, with {t['false_alarms']} false alarms. Those windows fall on "
                 f"only {t['days']} separate days, so the rates are rough.\n")
    return text


def _refresh(path, text: str, name: str = "results") -> None:
    start, end = f"<!-- {name}: written by `python -m agentweather results` -->", f"<!-- /{name} -->"
    page = path.read_text(encoding="utf-8") if path.exists() else ""
    if start in page and end in page:
        path.write_text(page[:page.index(start)] + f"{start}\n{text}{end}" + page[page.index(end) + len(end):], encoding="utf-8")


def write_results(ledger: Ledger):
    rep = read_json(state_dir() / "training_report.json")
    if not rep:
        raise SystemExit("No training report. Run: python -m agentweather train")
    quality = read_json(state_dir() / "data_quality.json", {})
    out = [f"# Results for {config()['city']['name']}\n",
           f"Generated {iso(now_utc())} from training run `{rep['training_id']}` by `python -m agentweather results`.\n",
           "## Data\n", f"{quality.get('rows', 0):,} hours, {quality.get('start')} to {quality.get('end')}. "
           f"Missing hours: {quality.get('missing_hours')}. Missing values: {quality.get('missing_values') or 'none'}. "
           f"Out of range: {quality.get('out_of_range') or 'none'}.\n",
           "## Evaluation windows\n", _table(["Window", "From", "To", "Forecast origins"], [
               [k, *v, rep["origins"].get(k)] for k, v in rep["windows"].items()]),
           "## Selected models, test window\n"]
    out.append(_table(["Metric", "Model", "RMSE", "MAE", "R²", "Brier", "Best baseline", "Gain over best baseline", "Gain over 24 h ago", "80% interval holds"], [
        [TARGETS[t].label, r["winner"], *(_f(r["scores"][r["winner"]]["test"][k]) for k in ("rmse", "mae", "r2", "brier")),
         r["best_baseline"], "n/a" if r["test_skill_vs_baseline"] is None else f"{r['test_skill_vs_baseline'] * 100:.1f}%",
         "n/a" if r.get("test_skill_vs_24h_ago") is None else f"{r['test_skill_vs_24h_ago'] * 100:.1f}%",
         "n/a" if t == "rain_prob" else f"{r['interval_coverage_test'] * 100:.0f}%"] for t, r in rep["targets"].items()]))
    if rep.get("wind_direction_mae"):
        w = rep["wind_direction_mae"]
        out.append(f"Wind direction mean absolute error: {_f(w['model'], 1)}° (same hour yesterday: {_f(w['seasonal_naive'], 1)}°).\n")
    out.append("## All candidates\n")
    out.append(_table(["Metric", "Model", "Validation RMSE", "Test RMSE", "Test MAE", "Test R²", "Test Brier"], [
        [TARGETS[t].label, n + (" (selected)" if n == r["winner"] else ""), _f(s["validation"]["rmse"]), *(_f(s["test"][k]) for k in ("rmse", "mae", "r2", "brier"))]
        for t, r in rep["targets"].items() for n, s in sorted(r["scores"].items(), key=lambda x: x[1]["validation"]["rmse"])]))
    out.append("## Alert quality, test window\n")
    out.append(_table(["Metric", "Threshold", "Actual hours", "Hits", "Misses", "False alarms", "Precision", "Recall"], [
        ["Heat index" if t == "heat" else TARGETS[t].label, q["threshold"], q["events"], q["hits"], q["misses"], q["false_alarms"], _f(q["precision"], 2), _f(q["recall"], 2)]
        for t, q in rep["alert_quality"].items()]))
    if rep.get("alert_coverage"):
        out.append("Counting 'possible' alerts too (upper end of the 80% interval crosses the threshold):\n")
        out.append(_table(["Metric", "Threshold", "Actual hours", "Covered", "Missed", "False alarms", "Precision", "Recall"], [
            ["Heat index" if t == "heat" else TARGETS[t].label, q["threshold"], q["events"], q["hits"], q["misses"],
             q["false_alarms"], _f(q["precision"], 2), _f(q["recall"], 2)] for t, q in rep["alert_coverage"].items()]))
    if rep.get("alert_quality_tuned"):
        out.append("Alerts as issued, with cut-offs chosen on the validation year only:\n")
        out.append(_table(["Metric", "Certainty", "Limit", "Alert when forecast reaches", "Actual hours", "Hits", "Misses",
                           "False alarms", "Precision", "Recall"], [
            ["Heat index" if t == "heat" else TARGETS[t].label, kind, v["threshold"], v["cut"], v["events"], v["hits"],
             v["misses"], v["false_alarms"], _f(v["precision"], 2), _f(v["recall"], 2)]
            for t, both in rep["alert_quality_tuned"].items() for kind, v in both.items()]))
    if rep.get("alert_by_lead"):
        out.append("'Likely' alerts by how far ahead they look, same cut-offs:\n")
        out.append(_table(["Metric", "Lead time", "Events", "Hits", "Misses", "False alarms", "Precision", "Recall"], [
            ["Heat index" if t == "heat" else TARGETS[t].label, lead, v["events"], v["hits"], v["misses"], v["false_alarms"],
             _f(v["precision"], 2), _f(v["recall"], 2)] for t, d in rep["alert_by_lead"].items() for lead, v in d.items()]))
    if rep.get("rain_watch"):
        w = rep["rain_watch"]
        out.append(f"Heavy-rain watch: issued for the whole next 24 hours when the published weather forecast adds up to {w['cut']} mm or "
                   f"more. An event is a 24-hour window with an hour of {w['test']['threshold']} mm or more. The cut-off comes from validation.\n")
        out.append(_table(["Window", "Events", "On separate days", "Hits", "Misses", "False alarms", "Precision", "Recall"], [
            [k, v["events"], v["days"], v["hits"], v["misses"], v["false_alarms"], _f(v["precision"], 2), _f(v["recall"], 2)]
            for k, v in w.items() if k != "cut"]))
    q = ledger.query
    for title, sql in (
        ("Agent performance", "SELECT agent, COUNT(*) runs, SUM(status='ok') ok, SUM(status='degraded') degraded, SUM(status='failed') failed, "
                              "ROUND(AVG(latency_ms)/1000,2) avg_seconds FROM agent_runs GROUP BY agent"),
        ("LLM calls", "SELECT COALESCE(model,'none') model, status, COUNT(*) calls, COALESCE(MAX(error),'') example_problem FROM llm_calls GROUP BY model, status"),
        ("Service calls", "SELECT service, COUNT(*) calls, SUM(status!='ok') failed FROM api_calls GROUP BY service"),
        ("Failure log", "SELECT source, name, status, COUNT(*) failures, MAX(error) example FROM failure_log GROUP BY source, name, status"),
        ("Latest drift check", "SELECT kind, subject, ROUND(value,3) value, ROUND(threshold,3) threshold, drifted, action FROM drift_events WHERE run_id=(SELECT run_id FROM drift_events ORDER BY id DESC LIMIT 1)"),
        ("Retraining requests", "SELECT requested_at, reason, status FROM retrain_requests ORDER BY id DESC LIMIT 10")):
        df = q(sql)
        out += [f"## {title}\n", _table(list(df), df.fillna("n/a").values.tolist()) if len(df) else "None recorded.\n"]
    path = ROOT / "docs" / "RESULTS.md"
    path.write_text("\n".join(out), encoding="utf-8")
    for page in (ROOT / "README.md", ROOT / "docs" / "REPORT.md"):
        _refresh(page, headline(rep))
        _refresh(page, alert_summary(rep), "alerts")
    return path
