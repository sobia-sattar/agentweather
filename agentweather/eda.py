"""Exploratory analysis of each metric before modelling. Writes docs/EDA.md and docs/eda/*.png."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
import numpy as np                       # noqa: E402
import pandas as pd                      # noqa: E402

from .config import ROOT, TARGETS, config  # noqa: E402

METRICS = ["aqi", "temperature", "precipitation", "humidity", "uv_index", "wind_speed"]
BLUE, INK, GRID = "#257de0", "#444f5a", "#e8ecf0"
SEASONS = {"Winter (Dec-Feb)": (12, 1, 2), "Pre-monsoon (Mar-May)": (3, 4, 5), "Monsoon (Jun-Sep)": (6, 7, 8, 9),
           "Post-monsoon (Oct-Nov)": (10, 11)}


def _axes(ax, title):
    ax.set_title(title, loc="left", fontsize=11, color="#17212b")
    ax.grid(axis="y", color=GRID)
    ax.set_axisbelow(True)
    ax.tick_params(colors=INK, labelsize=9)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)


def _figure(s: pd.Series, key: str, path) -> None:
    unit, rain = TARGETS[key].unit, key == "precipitation"
    fig, ax = plt.subplots(2, 2, figsize=(11, 6.4), constrained_layout=True)
    daily = s.resample("D").sum(min_count=12) if rain else s.resample("D").mean()
    ax[0, 0].plot(daily.index, daily, color=BLUE, lw=0.9)
    _axes(ax[0, 0], f"Daily {'total' if rain else 'mean'} ({unit})" if unit else "Daily mean")
    by_month = [s[s.index.month == m].dropna().to_numpy() for m in range(1, 13)]
    if rain:
        ax[0, 1].bar(range(1, 13), [100 * np.mean(x >= 0.1) if len(x) else 0 for x in by_month], color=BLUE, width=0.6)
        _axes(ax[0, 1], "Share of hours with rain, by month (%)")
    else:
        ax[0, 1].boxplot(by_month, showfliers=False, widths=0.55, patch_artist=True, medianprops=dict(color="#0e3d7e"),
                         boxprops=dict(facecolor="#cce3fd", edgecolor=BLUE), whiskerprops=dict(color=BLUE),
                         capprops=dict(color=BLUE))
        _axes(ax[0, 1], "Hourly values by month")
    ax[0, 1].set_xticks(range(1, 13), list("JFMAMJJASOND"))
    hour = s.groupby(s.index.hour)
    ax[1, 0].plot(hour.mean(), color=BLUE, lw=2)
    if not rain:
        ax[1, 0].fill_between(range(24), hour.quantile(0.1), hour.quantile(0.9), color=BLUE, alpha=0.14, lw=0)
    ax[1, 0].set_xticks(range(0, 24, 3), [f"{h:02d}:00" for h in range(0, 24, 3)])
    _axes(ax[1, 0], "Mean by hour of day" + ("" if rain else ", band = middle 80%"))
    lags = range(1, 73)
    ax[1, 1].bar(lags, [s.autocorr(k) for k in lags], color=BLUE, width=0.7)
    ax[1, 1].set_xticks(range(0, 73, 12))
    _axes(ax[1, 1], "Correlation with itself k hours earlier")
    fig.savefig(path, dpi=110)
    plt.close(fig)


def write_eda(truth: pd.DataFrame):
    df = truth.tz_convert(config()["city"]["timezone"])
    folder = ROOT / "docs" / "eda"
    folder.mkdir(parents=True, exist_ok=True)
    out = [f"# Exploratory analysis: {config()['city']['name']}\n",
           f"{len(df):,} hourly records, {df.index[0]:%d %b %Y} to {df.index[-1]:%d %b %Y}, local time. Every number and "
           "figure is generated from the stored observations by `python -m agentweather eda`.\n", "## Summary\n",
           "| Metric | Missing | Mean | SD | 5% | Median | 95% | Max | Skew |", "| --- |" + " --- |" * 8]
    for k in METRICS:
        s = df[k]
        q = s.quantile([.05, .5, .95]).to_list()
        out.append(f"| {TARGETS[k].label} | {s.isna().mean() * 100:.2f}% | {s.mean():.2f} | {s.std():.2f} | {q[0]:.2f} | "
                   f"{q[1]:.2f} | {q[2]:.2f} | {s.max():.2f} | {s.skew():.2f} |")
    out.append("")
    for k in METRICS:
        s = df[k]
        _figure(s, k, folder / f"{k}.png")
        hour, now, day = s.groupby(s.index.hour).mean(), s.autocorr(1), s.autocorr(24)
        season = {n: s[s.index.month.isin(m)].mean() for n, m in SEASONS.items()}
        high, low = max(season, key=season.get), min(season, key=season.get)
        unit = f" {TARGETS[k].unit}" if TARGETS[k].unit and k != "aqi" else ""
        out += [f"## {TARGETS[k].label}\n", f"![{TARGETS[k].label}](eda/{k}.png)\n",
                f"- Season: highest in {high} (mean {season[high]:.2f}{unit}), lowest in {low} ({season[low]:.2f}{unit}).",
                f"- Time of day: peaks at {hour.idxmax():02d}:00 ({hour.max():.2f}{unit}), lowest at {hour.idxmin():02d}:00 "
                f"({hour.min():.2f}{unit}).",
                f"- Memory: correlation is {now:.2f} with the previous hour and {day:.2f} with the same hour yesterday. "
                + ("The same hour yesterday is a strong baseline." if day > 0.8 else
                   "The same hour yesterday is a usable but weak baseline." if day > 0.4 else
                   "The same hour yesterday says little, so this metric is hard to predict from its own past.")]
        if k == "precipitation":
            wet = s >= 0.1
            out.append(f"- Rarity: rain falls in {wet.mean() * 100:.2f}% of hours. RMSE and R² are dominated by a few storms, so "
                       "rain probability is modelled as a separate yes/no target.")
        if k == "aqi":
            out.append(f"- Hazard: {(s > 100).mean() * 100:.1f}% of hours are above 100 and {(s > 150).mean() * 100:.1f}% above 150.")
        out.append("")
    corr = df[METRICS].corr().round(2)
    out += ["## Correlation between metrics\n", "| | " + " | ".join(TARGETS[m].label for m in METRICS) + " |",
            "| --- |" + " --- |" * len(METRICS)]
    out += [f"| {TARGETS[a].label} | " + " | ".join(f"{corr.loc[a, b]:.2f}" for b in METRICS) + " |" for a in METRICS]
    path = ROOT / "docs" / "EDA.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path
