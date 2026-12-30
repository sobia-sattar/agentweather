"""AgentWeather dashboard. Reads stored results only: it never trains, predicts or invents values."""
from __future__ import annotations

import html
import io
import json
import os
import shutil
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "dashboard")]
st.set_page_config(page_title="AgentWeather Karachi", page_icon=":material/partly_cloudy_day:", layout="wide")


def setting(name: str) -> str | None:
    try:
        return st.secrets.get(name) or os.getenv(name)
    except Exception:
        return os.getenv(name)


@st.cache_data(ttl=600, show_spinner="Loading the latest results")
def sync_state(repo: str) -> str:
    """On a hosted dashboard, download the `state` branch the hourly workflow publishes."""
    target = Path("/tmp/agentweather_state")
    resp = requests.get(f"https://codeload.github.com/{repo}/zip/refs/heads/state", timeout=60)
    resp.raise_for_status()
    fresh = target.with_name(f"{target.name}_{int(time.time())}")
    zipfile.ZipFile(io.BytesIO(resp.content)).extractall(fresh)
    source = next(p for p in fresh.iterdir() if p.is_dir())
    shutil.rmtree(target, ignore_errors=True)
    shutil.move(str(source), target)
    shutil.rmtree(fresh, ignore_errors=True)
    return str(target)


repo = setting("AGENTWEATHER_REPO")
if repo and not (ROOT / "state" / "ledger.db").exists():
    try:
        os.environ["AGENTWEATHER_STATE_DIR"] = sync_state(repo)
    except requests.RequestException as exc:
        st.error(f"Could not download results from {repo}: {type(exc).__name__}. Check that the hourly workflow has run.")
        st.stop()

import charts as c                                                     # noqa: E402
from agentweather.config import TARGETS, config, state_dir             # noqa: E402
from agentweather.drift import match_actuals                           # noqa: E402
from agentweather.hazards import AUDIENCES, HAZARDS, aqi_category                 # noqa: E402
from agentweather.ledger import Ledger                                 # noqa: E402
from agentweather.util import read_json                                # noqa: E402

TZ, CITY = config()["city"]["timezone"], config()["city"]["name"]
METRICS = ["aqi", "temperature", "precipitation", "humidity", "uv_index", "wind_speed"]
UNIT = {k: TARGETS[k].unit for k in METRICS} | {"aqi": ""}
LABEL = {k: t.label for k, t in TARGETS.items()} | {"pm2_5": "PM2.5", "pm10": "PM10", "pressure": "Pressure",
         "cloud_cover": "Cloud cover", "dew_point": "Dew point", "ozone": "Ozone", "heat": "Heat index"}
MODEL = {"persistence": "Persistence (baseline)", "seasonal_naive": "Same hour yesterday (baseline)",
         "climatology": "Climatology (baseline)", "ridge": "Ridge regression", "logistic": "Logistic regression",
         "random_forest": "Random forest", "gradient_boosting": "Gradient boosting", "sarimax": "SARIMAX", "lstm": "LSTM",
         "guided_ridge": "Guided ridge", "guided_logistic": "Guided logistic", "guided_boosting": "Guided boosting",
         "blend": "Blend (forest + guided)", "aqi_blend": "AQI blend (measured hours + guided)",
         "rain_blend": "Rain blend (zero when rain is unlikely)"}
STALE_HOURS = 3
COMPASS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
SEVERITY = {"Advisory": "warning", "Warning": "serious", "Severe": "critical", "Emergency": "critical"}

st.html("""<style>
.block-container{padding-top:5rem;max-width:1240px}
.hero{display:flex;flex-wrap:wrap;gap:12px 40px;align-items:flex-end;justify-content:space-between;margin-bottom:6px}
.hero .t{font-size:76px;font-weight:600;line-height:1;letter-spacing:-.03em}
.hero .s{color:#5b6875;font-size:16px;margin-top:8px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:14px 0 6px}
.tile{background:#fff;border:1px solid #dde3e9;border-radius:10px;padding:14px 16px}
.tile .l{color:#5b6875;font-size:14px}.tile .v{font-size:27px;font-weight:600;margin:3px 0}
.tile .n{color:#5b6875;font-size:13.5px}
.alert{background:#fff;border:1px solid #dde3e9;border-radius:10px;padding:13px 16px;margin-bottom:10px}
.tag{display:inline-flex;align-items:center;gap:7px;font-weight:600}
.tag i{width:10px;height:10px;border-radius:50%;display:inline-block}
.alert p{margin:5px 0 0;line-height:1.5}
.bulletin h3{font-size:23px;line-height:1.25;margin:0 0 10px;padding:0}.bulletin p{line-height:1.62;margin:0 0 11px;max-width:68ch}
.by{color:#5b6875;font-size:13.5px}
</style>""")


def table(sql: str, params=()) -> pd.DataFrame:
    return Ledger().query(sql, params)


def when(col: pd.Series, fmt="%d %b %H:%M") -> pd.Series:
    return pd.to_datetime(col, utc=True, format="ISO8601").dt.tz_convert(TZ).dt.strftime(fmt)


@st.cache_data(ttl=300)
def observations(stamp: float) -> pd.DataFrame:
    path = state_dir() / "store" / "observations.parquet"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_parquet(path)
    return df.tz_convert(TZ)


def obs() -> pd.DataFrame:
    path = state_dir() / "store" / "observations.parquet"
    return observations(path.stat().st_mtime if path.exists() else 0)


def latest() -> pd.DataFrame:
    fc = Ledger().latest_forecast()
    fc["time"] = fc["target_time"].dt.tz_convert(TZ)
    return fc


def tag(text: str, status: str) -> str:
    return f'<span class="tag"><i style="background:{c.STATUS[status]}"></i>{html.escape(text)}</span>'


def show(fig):
    st.plotly_chart(fig, config=c.CONFIG, width="stretch")


def report_json() -> dict:
    return read_json(state_dir() / "training_report.json", {}) or {}


def feature_name(raw: str) -> str:
    guided = {"guidance_rain_max_7h": "Forecast rain, peak within 3 h", "guidance_rain_mean_7h": "Forecast rain, mean within 3 h",
              "guidance_rain_total_24h": "Forecast rain, 24 h total", "guidance_wet_hours_24h": "Forecast wet hours, 24 h",
              "guidance_error_24h": "Recent error of the weather forecast"}
    if raw in guided:
        return guided[raw]
    if raw.startswith("guidance_"):
        key = raw.removeprefix("guidance_")
        return f"Weather forecast: {LABEL.get(key, key).lower()}"
    base = next((k for k in sorted(LABEL, key=len, reverse=True) if raw.startswith(k)), None)
    rest = raw[len(base):] if base else raw
    words = {"_now": " now", "target_hour_sin": "Hour of day (sine)", "target_hour_cos": "Hour of day (cosine)",
             "target_doy_sin": "Season (sine)", "target_doy_cos": "Season (cosine)", "target_solar": "Sun height",
             "horizon": "Hours ahead", "wet_hours_24h": "Wet hours, last 24 h", "wet_hours_168h": "Wet hours, last 7 d",
             "dew_point_depression": "Temperature minus dew point"}
    if raw in words:
        return words[raw]
    rest = (rest.replace("_same_hour_1d_ago", ", same hour yesterday").replace("_same_hour_2d_ago", ", same hour 2 days ago")
            .replace("_same_hour_7d_ago", ", same hour a week ago").replace("_same_hour_7d_mean", ", same hour 7-day mean")
            .replace("_change_", " change over ").replace("_mean_", " mean over ").replace("_std_", " spread over ")
            .replace("_max_", " max over ").replace("_now", " now"))
    return (LABEL.get(base, "") + rest).replace("_", " ")


def advice(a, audience: str) -> str:
    """The part of an audience message after the shared first sentence, which the card already shows."""
    text = getattr(a, f"{audience}_message") or getattr(HAZARDS[a.hazard], audience)
    lead = a.message.split(". ")[0] + ". "
    return text.removeprefix(lead)


def need_forecast() -> pd.DataFrame:
    fc = latest()
    if fc.empty:
        st.info("No forecast yet. Run `python -m agentweather backfill`, `train`, then `hourly`.")
        st.stop()
    return fc


# ---------------------------------------------------------------- pages
def today():
    fc, history = need_forecast(), obs()
    now = history.iloc[-1] if len(history) else None
    issued = fc["issued_at"].iloc[0].tz_convert(TZ)
    age = (pd.Timestamp.now(tz=TZ) - issued).total_seconds() / 3600
    station = table("SELECT source, payload FROM station_observations WHERE observed_at>=? GROUP BY source "
                    "HAVING observed_at=MAX(observed_at)",
                    ((pd.Timestamp.now(tz="UTC") - pd.Timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%SZ"),))
    station = {r.source: json.loads(r.payload) for r in station.itertuples()}
    ow, aq = station.get("openweather", {}), station.get("aqicn", {})

    temp = ow.get("temperature", now["temperature"] if now is not None else None)
    air = (aq.get("aqi") if "km" in aq else None) or (now["aqi"] if now is not None else None)
    temp_text = "No reading" if temp is None or temp != temp else f"{temp:.0f}°C"
    air = None if air is None or air != air else air
    aqi_state = "warning" if air is None or 50 < air <= 100 else "good" if air <= 50 else "serious" if air <= 150 else "critical"
    air_text = "No current AQI reading" if air is None else f"Air quality {aqi_category(air)}, AQI {air:.0f}"
    air_source = f"AQICN station {aq.get('place')}, {aq['km']:g} km from the centre" if aq.get("aqi") and "km" in aq else "CAMS model via Open-Meteo"
    sky = (ow.get("description") or "").capitalize()
    source = "OpenWeather" if ow else f"Open-Meteo analysis for {history.index[-1]:%H:%M}" if len(history) else ""
    st.html(f"""<div class="hero"><div><div class="t">{temp_text}</div>
      <div class="s">{html.escape(CITY)} now{', ' + html.escape(sky.lower()) if sky else ''}. {html.escape(source)}.</div></div>
      <div>{tag(air_text, aqi_state)}
      <div class="s">{html.escape(air_source)}. Forecast issued {issued:%a %d %b, %H:%M} {'' if age < STALE_HOURS else f'({age:.0f} hours ago)'}</div></div></div>""")

    def hour(col, pick):
        return f"{fc['time'].iloc[int(getattr(np, pick)(fc[col]))]:%H:%M}"
    direction = fc.wind_direction.iloc[int(fc.wind_speed.argmax())]
    tiles = [("AQI, peak", f"{fc.aqi.max():.0f}", f"{aqi_category(fc.aqi.max()).capitalize()}, {hour('aqi', 'argmax')}"),
             ("Temperature", f"{fc.temperature.min():.0f} to {fc.temperature.max():.0f} °C", f"Warmest at {hour('temperature', 'argmax')}"),
             ("Rain", f"{fc.rain_prob.max() * 100:.0f}%", f"Highest hourly chance. {fc.precipitation.sum():.1f} mm in total"),
             ("Humidity", f"{fc.humidity.min():.0f} to {fc.humidity.max():.0f}%", f"Highest at {hour('humidity', 'argmax')}"),
             ("UV index, peak", f"{fc.uv_index.max():.1f}", f"At {hour('uv_index', 'argmax')}"),
             ("Wind, strongest", f"{fc.wind_speed.max():.0f} km/h", f"From {COMPASS[int((direction + 22.5) // 45) % 8]}, {hour('wind_speed', 'argmax')}")]
    st.html('<div class="tiles">' + "".join(f'<div class="tile"><div class="l">{a}</div><div class="v">{b}</div>'
                                            f'<div class="n">{d}</div></div>' for a, b, d in tiles) + "</div>")

    left, right = st.columns([3, 2], gap="large")
    run = fc["run_id"].iloc[0]
    with left:
        rep = table("SELECT * FROM reports ORDER BY issued_at DESC, rowid DESC LIMIT 1")
        st.subheader("Weather report")
        if rep.empty:
            st.info("The Weather Report Agent has not published a bulletin yet.")
        else:
            r = rep.iloc[0]
            body = "".join(f"<p>{html.escape(p)}</p>" for p in r.body.split("\n") if p.strip())
            by = "Written from a fixed template because no LLM answer was usable" if r.author == "template" \
                else f"Written by {r.author} and its numbers checked against the forecast"
            st.html(f'<div class="bulletin"><h3>{html.escape(r.headline)}</h3>{body}<div class="by">{html.escape(by)}. Published {when(rep.issued_at).iloc[0]}, renewed daily and after a new alert.</div></div>')
    with right:
        st.subheader("Alerts")
        al = table("SELECT * FROM alerts WHERE run_id=?", (run,))
        if al.empty:
            st.html(f'<div class="alert">{tag("No alerts", "good")}<p>No hazard threshold is crossed in the next 24 hours.</p></div>')
        for a in al.itertuples():
            title = f"{a.severity}: {HAZARDS[a.hazard].label}" + ("" if a.certainty == "likely" else " (possible)")
            st.html(f'<div class="alert">{tag(title, SEVERITY[a.severity])}<p>{html.escape(a.message)}</p>'
                    + "".join(f"<p><b>{AUDIENCES[k]}:</b> {html.escape(advice(a, k))}</p>" for k in ("sensitive", "workers"))
                    + "</div>")
        st.caption("Automated guidance, not an official warning. For emergencies follow the Pakistan Meteorological "
                   "Department and local authorities.")

    st.subheader("Next 24 hours")
    st.caption("Grey is the last 24 hours, blue the forecast, and the shaded band the range that should hold the "
               "actual value about 8 times in 10.")
    past = history.iloc[-24:] if len(history) else history
    for row in (METRICS[:3], METRICS[3:]):
        for col, k in zip(st.columns(3), row):
            with col.container(border=True):
                st.markdown(f"**{LABEL[k]}**" + (f" ({UNIT[k]})" if UNIT[k] else ""))
                show(c.forecast_line(fc, past[k].dropna() if len(past) else pd.Series(dtype=float), k, UNIT[k]))
    a, b = st.columns(2)
    with a.container(border=True):
        st.markdown("**Rain probability**")
        rain = pd.Series(fc.rain_prob.to_numpy() * 100, index=fc["time"])
        fig = c.lines({"Chance of rain": (rain, c.BLUE)}, "%", 230)
        fig.update_yaxes(range=[0, max(20, rain.max() * 1.15)])
        show(fig)
    with b.container(border=True):
        st.markdown("**Wind direction** (degrees the wind blows from)")
        fig = c.lines({"Direction": (pd.Series(fc.wind_direction.to_numpy(), index=fc["time"]), c.BLUE)}, "°", 230)
        fig.update_yaxes(range=[0, 360], tickvals=[0, 90, 180, 270, 360], ticktext=["N", "E", "S", "W", "N"], ticksuffix="")
        show(fig)
    with st.expander("Hourly table"):
        t = fc[["time", *METRICS, "rain_prob", "wind_direction"]].copy()
        t["time"], t["rain_prob"] = t["time"].dt.strftime("%a %H:%M"), (t["rain_prob"] * 100).round(1)
        t.columns = ["Time", *[f"{LABEL[m]} {UNIT[m]}".strip() for m in METRICS], "Rain %", "Wind from °"]
        st.dataframe(t, hide_index=True, width="stretch")
        st.download_button("Download CSV", t.to_csv(index=False), "agentweather_forecast.csv", "text/csv")


def history_page():
    df = obs()
    st.title("History")
    if df.empty:
        st.info("No observations stored yet.")
        return
    st.caption(f"{len(df):,} hourly records from {df.index[0]:%d %b %Y} to {df.index[-1]:%d %b %Y}, from Open-Meteo.")
    a, b = st.columns([1, 2])
    metric = a.selectbox("Metric", [*METRICS, "pm2_5", "pm10", "pressure", "cloud_cover"], format_func=LABEL.get)
    first, last = df.index[0].date(), df.index[-1].date()
    span = b.slider("Period", first, last, (first, last), format="DD MMM YYYY")
    part = df.loc[str(span[0]):str(span[1])]
    unit, s = UNIT.get(metric, ""), part[metric].dropna()
    if s.empty:
        st.info("No values in this period.")
        return
    rule = "h" if len(s) < 24 * 21 else "D"
    values = s if rule == "h" else (s.resample("D").sum() if metric == "precipitation" else s.resample("D").mean())
    if metric in config()["data"].get("breaks", {}):
        st.caption(f"The source upgraded its weather model on {config()['data']['breaks'][metric]}, which lowered this metric's "
                   "level. The step is in the data source, not the weather.")
    st.subheader(f"{LABEL[metric]}, {'hourly' if rule == 'h' else 'daily total' if metric == 'precipitation' else 'daily mean'}")
    show(c.lines({LABEL[metric]: (values, c.BLUE)}, unit))
    a, b = st.columns(2, gap="large")
    with a:
        st.subheader("By month and hour")
        show(c.month_hour_heatmap(s, unit))
    with b:
        st.subheader("Distribution")
        show(c.histogram(s, unit))
        st.dataframe(s.describe(percentiles=[.05, .5, .95]).round(2).to_frame().T.drop(columns="count"), hide_index=True,
                     width="stretch")
    a, b = st.columns([3, 2], gap="large")
    with a:
        st.subheader("How the metrics move together")
        show(c.correlation(part[["aqi", "pm2_5", "temperature", "humidity", "wind_speed", "pressure", "uv_index",
                                 "precipitation"]], LABEL))
    with b:
        st.subheader("Data quality")
        q = read_json(state_dir() / "data_quality.json")
        if q:
            st.metric("Hours missing from the source", q["missing_hours"])
            rows = [{"Variable": LABEL.get(k, k), "Missing": q["missing_values"].get(k, 0), "Filled for inputs": q["imputed"].get(k, 0),
                     "Out of range": q["out_of_range"].get(k, 0)} for k in {*q["missing_values"], *q["out_of_range"]}]
            if rows:
                st.dataframe(pd.DataFrame(rows).sort_values("Missing", ascending=False), hide_index=True, width="stretch")
            else:
                st.write("No missing or out-of-range values.")
            st.caption("Fills use earlier hours only. Gaps in the quantity being forecast are never filled.")


def models_page():
    rep = report_json()
    st.title("Models")
    if not rep:
        st.info("No training report yet. Run `python -m agentweather train`.")
        return
    w = rep["windows"]
    d = lambda k: " to ".join(pd.Timestamp(x).strftime("%d %b %Y") for x in w[k])
    st.caption(f"Trained {pd.Timestamp(rep['trained_at']).tz_convert(TZ):%d %b %Y %H:%M}. Candidates are ranked on {d('validation')}, "
               f"refitted as time moves on, and the winners are reported on {d('test')}. History starts in August 2022.")
    rows, folder = [], state_dir() / "models"
    champions = read_json(folder / "champions.json", {}) or {}
    for k, r in rep["targets"].items():
        live = read_json(folder / k / f"v{champions.get(k)}" / "meta.json", {}) or {}
        s = r["scores"][r["winner"]]["test"]
        rows.append({"Metric": LABEL[k], "Best on validation": MODEL[r["winner"]],
                     "In production": f"{MODEL[live['model']]}, v{live['version']}" if live else "None", "RMSE": s["rmse"], "MAE": s["mae"], "R²": s["r2"],
                     "Brier": s["brier"], "Gain over 24 h ago": None if r.get("test_skill_vs_24h_ago") is None else r["test_skill_vs_24h_ago"] * 100,
                     "Gain over best baseline": None if r["test_skill_vs_baseline"] is None else r["test_skill_vs_baseline"] * 100,
                     "80% interval holds": r["interval_coverage_test"] * 100 if k != "rain_prob" else None})
    st.subheader("Selected models, scored on the test year")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={
        **{k: st.column_config.NumberColumn(format="%.3f") for k in ("RMSE", "MAE", "R²", "Brier")},
        **{k: st.column_config.NumberColumn(format="%.0f%%") for k in ("Gain over 24 h ago", "Gain over best baseline", "80% interval holds")}})
    st.caption("A new winner goes into production only after it also beats the current model on the latest 45 days.")
    if rep.get("wind_direction_mae"):
        x = rep["wind_direction_mae"]
        st.caption(f"Wind direction: mean error {x['model']:.0f}° against {x['seasonal_naive']:.0f}° for the same hour yesterday "
                   "(hours with wind of 5 km/h or more).")

    target = st.selectbox("Compare models for", list(rep["targets"]), format_func=LABEL.get)
    r, key = rep["targets"][target], TARGETS[target].score
    a, b = st.columns(2, gap="large")
    ranked = sorted(r["scores"], key=lambda n: r["scores"][n]["test"][key])
    with a:
        st.subheader(f"{'Brier score' if key == 'brier' else 'RMSE'} on the test year")
        st.caption("Lower is better. Baselines are grey.")
        show(c.ranked_bars([MODEL[n] for n in ranked], [r["scores"][n]["test"][key] for n in ranked],
                           {MODEL[n] for n in ranked if "(baseline)" not in MODEL[n]}, fmt=".3f"))
    with b:
        st.subheader("Error by hours ahead")
        st.caption("RMSE of the selected model and the best baseline.")
        pair = {MODEL[r["winner"]]: c.BLUE, MODEL[r["best_baseline"]]: c.ORANGE}
        show(c.lines({n: (pd.Series(r["scores"][k]["test"]["by_horizon"], index=range(1, 25)), pair[n])
                      for k, n in ((r["winner"], MODEL[r["winner"]]), (r["best_baseline"], MODEL[r["best_baseline"]]))}))
    full = pd.DataFrame([{"Model": MODEL[n], "Split": s.capitalize(), "RMSE": v["rmse"], "MAE": v["mae"], "R²": v["r2"],
                          "Brier": v["brier"]} for n, x in r["scores"].items() for s, v in x.items()])
    with st.expander("All scores for this metric"):
        st.dataframe(full, hide_index=True, width="stretch")

    st.subheader("Champion and challenger decisions")
    p = table("SELECT decided_at, target, challenger, champion, challenger_score, champion_score, promoted, reason "
              "FROM promotions ORDER BY id DESC LIMIT 60")
    p["decided_at"], p["target"], p["promoted"] = when(p["decided_at"]), p["target"].map(LABEL), p["promoted"].astype(bool)
    p["challenger"] = p["challenger"].map(MODEL)
    p.columns = ["When", "Metric", "Challenger", "Champion", "Challenger score", "Champion score", "Promoted", "Reason"]
    st.dataframe(p, hide_index=True, width="stretch")
    perf = table("SELECT recorded_at, target, MIN(rmse) rmse FROM model_performance WHERE split='test' GROUP BY training_id, target")
    if perf["recorded_at"].nunique() > len(rep["targets"]):
        st.subheader("Best test RMSE at each training run")
        h = perf[perf.target == target]
        show(c.lines({"RMSE": (pd.Series(h.rmse.to_numpy(), index=pd.to_datetime(h.recorded_at)), c.BLUE)}, points=True, height=240))
    if rep.get("alert_quality"):
        st.subheader("Alert quality on the test year")
        st.caption("Compares hours forecast to cross each alert threshold with hours that did.")
        if rep.get("alert_quality_tuned"):
            st.caption("Forecasts smooth out peaks, so alerts trigger at a cut-off below the official limit. Cut-offs were chosen on the "
                       "validation year and scored once here.")
            q = pd.DataFrame([{"Metric": LABEL[k], "Certainty": kind.capitalize(), "Limit": v["threshold"], "Alerts at": v["cut"],
                               "Actual hours": v["events"], "Hits": v["hits"], "Misses": v["misses"], "False alarms": v["false_alarms"],
                               "Precision": v["precision"], "Recall": v["recall"],
                               "Recall without tuning": rep["alert_quality"].get(k, {}).get("recall") if kind == "likely" else None}
                              for k, both in rep["alert_quality_tuned"].items() for kind, v in both.items()])
        else:
            q = pd.DataFrame([{"Metric": LABEL[k], "Limit": v["threshold"], "Actual hours": v["events"], "Hits": v["hits"],
                               "Misses": v["misses"], "False alarms": v["false_alarms"], "Precision": v["precision"], "Recall": v["recall"]}
                              for k, v in rep["alert_quality"].items()])
        st.dataframe(q, hide_index=True, width="stretch", column_config={
            k: st.column_config.NumberColumn(format="%.2f") for k in ("Precision", "Recall", "Recall without tuning")})
    two = {k: st.column_config.NumberColumn(format="%.2f") for k in ("Precision", "Recall")}
    if rep.get("alert_by_lead"):
        st.markdown("**The same 'likely' alerts by lead time**")
        st.dataframe(pd.DataFrame([{"Metric": LABEL[k], "Lead time": lead, "Events": v["events"], "Hits": v["hits"], "Misses": v["misses"],
                                    "False alarms": v["false_alarms"], "Precision": v["precision"], "Recall": v["recall"]}
                                   for k, d in rep["alert_by_lead"].items() for lead, v in d.items() if v["events"]]),
                     hide_index=True, width="stretch", column_config=two)
    if rep.get("rain_watch"):
        w = rep["rain_watch"]
        st.markdown("**Heavy-rain watch for the next 24 hours**")
        st.caption(f"Issued when the published weather forecast adds up to {w['cut']} mm or more. The hour of a downpour cannot be predicted "
                   "from this data, but the day often can. There are few such days, so these rates are rough.")
        st.dataframe(pd.DataFrame([{"Period": k.capitalize(), "24 h windows with heavy rain": v["events"], "On separate days": v["days"],
                                    "Hits": v["hits"], "Misses": v["misses"], "False alarms": v["false_alarms"],
                                    "Precision": v["precision"], "Recall": v["recall"]} for k, v in w.items() if k != "cut"]),
                     hide_index=True, width="stretch", column_config=two)


def explain_page():
    data = read_json(state_dir() / "explanations.json", {}) or {}
    st.title("What drives the forecasts")
    if not data:
        st.info("Explanations are created during training.")
        return
    target = st.selectbox("Metric", list(data), format_func=LABEL.get)
    e = data[target]
    if "error" in e:
        st.error(f"The explanation failed: {e['error']}")
        return
    if e["surrogate"]:
        st.info(f"{MODEL[e['winner']]} makes this forecast. SHAP here explains the {MODEL[e['model']].lower()} model trained on the same "
                "data, so read it as what the data supports, not as the selected model's own reasoning.")
    a, b = st.columns([2, 3], gap="large")
    unit = UNIT.get(target, "") or ("log-odds" if target == "rain_prob" else "")
    with a:
        st.subheader("Average effect on the forecast")
        st.caption(f"Mean absolute SHAP value{f' in {unit}' if unit else ''}, relative to the starting reference.")
        show(c.ranked_bars([feature_name(f["name"]) for f in e["features"]], [f["importance"] for f in e["features"]], height=480))
    with b:
        st.subheader("Direction of the effect")
        st.caption("Each dot is one sampled forecast hour. Right pushes the forecast up, left pushes it down.")
        show(c.shap_strip(e["features"], feature_name))


def drift_page():
    st.title("Drift")
    ev = table("SELECT * FROM drift_events WHERE run_id=(SELECT run_id FROM drift_events ORDER BY id DESC LIMIT 1)")
    if ev.empty:
        st.info("The Drift Agent has not run yet.")
        return
    dec = table("SELECT started_at, decision FROM agent_runs WHERE agent='drift' ORDER BY id DESC LIMIT 1")
    if len(dec):
        st.markdown(f"**Latest decision, {when(dec.started_at).iloc[0]}:** {dec.decision.iloc[0]}")
    a, b = st.columns(2, gap="large")
    for col, kind, title, note in ((a, "data", "Data drift", "PSI of the last 14 days against the same season in earlier years. The limit is what ordinary fortnights reach."),
                                   (b, "model", "Model drift", "Forecast error over the last 7 days divided by the usual validation error for this time of year. 1.0 means as expected.")):
        with col:
            st.subheader(title)
            st.caption(note)
            t = ev[ev.kind == kind].copy()
            t["State"] = np.where(t.value.isna(), "Not enough data", np.where(t.drifted == 1, "Drifted", "Within limit"))
            t["subject"] = t.subject.map(lambda x: LABEL.get(x, x))
            st.dataframe(t[["subject", "value", "threshold", "State"]].rename(columns={"subject": "Metric", "value": "PSI" if kind == "data" else "Error ratio", "threshold": "Limit"}),
                         hide_index=True, width="stretch", column_config={k: st.column_config.NumberColumn(format="%.2f") for k in ("PSI", "Error ratio", "Limit")})
    st.subheader("Forecast against what happened")
    fc = Ledger().query("SELECT * FROM forecasts WHERE target_time>=?", ((pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=21)).strftime("%Y-%m-%dT%H:%M:%SZ"),))
    from agentweather.ledger import _parse
    df = obs()
    m = match_actuals(_parse(fc), df.tz_convert("UTC")) if len(df) and len(fc) else pd.DataFrame()
    if m.empty:
        st.info("No past forecasts to score yet.")
    else:
        x, y = st.columns(2)
        metric = x.selectbox("Metric", METRICS, format_func=LABEL.get)
        lead = y.select_slider("Hours ahead", [6, 12, 18, 24], 24)
        part = m[(m.target == metric) & (m.horizon <= lead) & (m.horizon > lead - 6)].sort_values(["target_time", "issued_at"]).drop_duplicates("target_time", keep="last")
        idx = part.target_time.dt.tz_convert(TZ)
        show(c.lines({"Actual": (pd.Series(part.actual.to_numpy(), index=idx), c.GREY), "Forecast": (pd.Series(part.forecast.to_numpy(), index=idx), c.BLUE)}, UNIT[metric]))
        n = int((part["mode"] == "replay").sum())
        if n:
            st.caption(f"{n} of these {len(part)} hours come from replayed forecasts: issued afterwards for past times, by models that had not seen those times.")
    h = table("SELECT checked_at, kind, subject, value, threshold, action FROM drift_events WHERE drifted=1 ORDER BY id DESC LIMIT 200")
    st.subheader("Drift events")
    if h.empty:
        st.write("No drift has been recorded.")
    else:
        h["checked_at"], h["subject"] = when(h.checked_at), h.subject.map(lambda x: LABEL.get(x, x))
        h.columns = ["When", "Type", "Metric", "Score", "Limit", "Action taken"]
        st.dataframe(h, hide_index=True, width="stretch")
    r = table("SELECT requested_at, reason, status, resolved_at FROM retrain_requests ORDER BY id DESC LIMIT 20")
    if len(r):
        st.subheader("Retraining requests")
        r.columns = ["Requested", "Reason", "Status", "Resolved"]
        st.dataframe(r, hide_index=True, width="stretch")


def agents_page():
    st.title("Agents")
    runs = table("SELECT * FROM agent_runs WHERE run_id IN (SELECT run_id FROM runs WHERE kind='agents') ORDER BY id DESC LIMIT 800")
    if runs.empty:
        st.info("The agents have not run yet.")
        return
    st.caption("Forecast, Alert, Report and Drift run in that order. Each reads the previous agent's output from the Forecast Ledger.")
    tiles = ""
    for name, label in (("forecast", "Forecast Agent"), ("alert", "Alert Agent"), ("report", "Weather Report Agent"), ("drift", "Drift Agent")):
        part = runs[runs.agent == name]
        if part.empty:
            continue
        r = part.iloc[0]
        state = {"ok": "good", "degraded": "warning"}.get(r.status, "critical")
        tiles += (f'<div class="tile"><div class="l">{label}</div><div style="margin:6px 0">{tag(r.status.capitalize(), state)}</div>'
                  f'<div class="n">{html.escape(r.decision or r.error or "")}</div><div class="n" style="margin-top:6px">'
                  f'{r.latency_ms / 1000:.1f} s, {(part.status == "ok").mean() * 100:.0f}% clean over {len(part)} runs</div></div>')
    st.html(f'<div class="tiles">{tiles}</div>')
    tabs = st.tabs(["Activity", "Failed calls", "LLM calls", "Service calls"])
    with tabs[0]:
        t = runs[["started_at", "agent", "status", "decision", "latency_ms", "attempts", "run_id"]].copy()
        t["started_at"], t["agent"], t["latency_ms"] = when(t.started_at), t.agent.str.capitalize(), (t.latency_ms / 1000).round(2)
        t.columns = ["When", "Agent", "Status", "Decision", "Seconds", "Attempts", "Run"]
        st.dataframe(t, hide_index=True, width="stretch")
        chosen = st.selectbox("Trace one run", runs.run_id.unique())
        for r in runs[runs.run_id == chosen].iloc[::-1].itertuples():
            with st.expander(f"{r.agent.capitalize()}: {r.decision or r.error}"):
                st.json(json.loads(r.detail or "{}"))
    with tabs[1]:
        bad = table("SELECT failed_at t, source, name, status, error FROM failure_log ORDER BY id DESC LIMIT 300")
        if bad.empty:
            st.write("Nothing has failed in the logged period.")
        else:
            bad["t"], bad["source"] = when(bad.t), bad.source.map({"llm": "LLM call", "api": "Service call", "agent": "Agent"})
            bad.columns = ["When", "Type", "Name", "Status", "Reason"]
            st.dataframe(bad, hide_index=True, width="stretch")
    with tabs[2]:
        calls = table("SELECT * FROM llm_calls ORDER BY id DESC LIMIT 200")
        if calls.empty:
            st.write("No LLM calls yet.")
        elif (calls.status == "skipped").all():
            st.info(f"All {len(calls)} LLM requests were skipped: {calls.error.iloc[0]}. Alerts and reports use fixed templates until one is available.")
        else:
            t = calls[["called_at", "agent", "model", "status", "latency_ms", "tokens", "error"]].copy()
            t["called_at"], t["latency_ms"] = when(t.called_at), (t.latency_ms / 1000).round(2)
            t.columns = ["When", "Agent", "Model", "Status", "Seconds", "Tokens", "Problem"]
            st.dataframe(t, hide_index=True, width="stretch")
        for r in calls[calls.status != "skipped"].head(8).itertuples():
            with st.expander(f"{when(pd.Series([r.called_at])).iloc[0]}, {r.agent}, {r.model}, {r.status}"):
                st.markdown("**Prompt**")
                st.code(r.prompt, language=None, wrap_lines=True)
                st.markdown("**Response**")
                st.code(r.response or r.error or "", language=None, wrap_lines=True)
    with tabs[3]:
        s = table("SELECT service, COUNT(*) calls, SUM(status!='ok') failed, AVG(latency_ms)/1000 secs, MAX(called_at) last FROM api_calls GROUP BY service")
        if s.empty:
            st.write("No service calls logged yet.")
        else:
            s["last"] = when(s["last"])
            s.columns = ["Service", "Calls", "Failed", "Average seconds", "Last call"]
            st.dataframe(s, hide_index=True, width="stretch", column_config={"Average seconds": st.column_config.NumberColumn(format="%.2f")})
        checks = read_json(state_dir() / "service_checks.json", {}) or {}
        if checks:
            st.markdown(f"**Connected services, checked {when(pd.Series([checks['checked_at']])).iloc[0]}**")
            st.dataframe(pd.DataFrame([{"Service": n, "Status": v["status"].capitalize(),
                                        "Detail": "; ".join(f"{a}: {b}" for a, b in v["detail"].items())}
                                       for n, v in checks["services"].items()]), hide_index=True, width="stretch")



def freshness():
    """On every page: how old the data, forecast and models are, and a warning when that is too old."""
    fc, df, rep = Ledger().latest_forecast(), obs(), report_json()
    if fc.empty or df.empty:
        return
    stamp = lambda t: f"{pd.Timestamp(t).tz_convert(TZ):%a %d %b, %H:%M}"
    age = (pd.Timestamp.now(tz="UTC") - fc["issued_at"].iloc[0]).total_seconds() / 3600
    parts = [f"Observations to {stamp(df.index[-1])}", f"Forecast issued {stamp(fc['issued_at'].iloc[0])}"]
    if rep.get("trained_at"):
        parts.append(f"Models last trained {stamp(rep['trained_at'])}")
    st.caption(" · ".join(parts) + f" · {CITY} time")
    if age >= STALE_HOURS:
        st.warning(f"This forecast is {age:.0f} hours old, so its first hours have passed. New ones are due hourly, but GitHub often "
                   "starts timed runs late. The Agents page shows the last run.")
    trained = (pd.Timestamp.now(tz="UTC") - pd.Timestamp(rep["trained_at"])).total_seconds() / 3600 if rep.get("trained_at") else 0
    if trained >= 48:
        st.warning(f"The models were last trained {trained / 24:.0f} days ago. Training is due daily.")


page = st.navigation([
    st.Page(today, title="Today", icon=":material/partly_cloudy_day:", default=True),
    st.Page(history_page, title="History", icon=":material/show_chart:", url_path="history"),
    st.Page(models_page, title="Models", icon=":material/leaderboard:", url_path="models"),
    st.Page(explain_page, title="Drivers", icon=":material/tune:", url_path="drivers"),
    st.Page(drift_page, title="Drift", icon=":material/monitoring:", url_path="drift"),
    st.Page(agents_page, title="Agents", icon=":material/hub:", url_path="agents"),
], position="top")
freshness()
page.run()
