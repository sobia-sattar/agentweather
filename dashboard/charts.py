"""Plotly figures in one visual system: one axis per chart, thin marks, recessive grid."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
GREY, INK, MUTED, GRID = "#8b98a5", "#17212b", "#5b6875", "#e8ecf0"
SEQUENTIAL = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
DIVERGING = [[0, "#1b64be"], [0.5, "#efefef"], [1, "#dc3c3d"]]
STATUS = {"good": "#0aac23", "warning": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d"}
CONFIG = {"displayModeBar": False, "responsive": True}


def style(fig: go.Figure, height=260, unit="", legend=False, hover="x unified") -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=8, r=12, t=30 if legend else 10, b=8), hovermode=hover,
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      font=dict(family="Figtree, sans-serif", size=13, color=MUTED), bargap=0.25,
                      hoverlabel=dict(bgcolor="#ffffff", bordercolor="#dde3e9", font=dict(color=INK, size=13)),
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None))
    fig.update_xaxes(showgrid=False, linecolor="#cfd6dd", ticks="", title=None, automargin=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, ticks="", title=None, automargin=True,
                     ticksuffix=f" {unit}" if unit and len(unit) <= 2 else "")
    return fig


def forecast_line(fc: pd.DataFrame, history: pd.Series, col: str, unit: str, height=230) -> go.Figure:
    """Last 24 observed hours in grey, the next 24 in blue with the 80 % interval."""
    fig = go.Figure()
    band = [i.get(col) for i in fc["intervals"]]
    if all(band) and col != "precipitation":
        fig.add_scatter(x=[*fc["time"], *fc["time"][::-1]], y=[*[b[1] for b in band], *[b[0] for b in band][::-1]],
                        fill="toself", fillcolor="rgba(37,125,224,0.14)", line=dict(width=0), hoverinfo="skip",
                        name="80% interval")
    if len(history) and col == "precipitation":
        fig.add_bar(x=history.index, y=history, marker=dict(color=GREY, cornerradius=4), name="Observed",
                    hovertemplate="%{y:.2f} " + unit)
    elif len(history):
        fig.add_scatter(x=history.index, y=history, mode="lines", line=dict(color=GREY, width=2), name="Observed",
                        hovertemplate="%{y:.1f} " + unit)
    if col == "precipitation":
        fig.add_bar(x=fc["time"], y=fc[col], marker=dict(color=BLUE, cornerradius=4), name="Forecast",
                    hovertemplate="%{y:.2f} " + unit)
    else:
        fig.add_scatter(x=fc["time"], y=fc[col], mode="lines", line=dict(color=BLUE, width=2.5), name="Forecast",
                        hovertemplate="%{y:.1f} " + unit)
    fig.update_xaxes(tickformat="%H:%M", nticks=6)
    if col in ("precipitation", "uv_index", "humidity"):
        fig.update_yaxes(rangemode="tozero")
    return style(fig, height, unit)


def lines(series: dict[str, tuple[pd.Series, str]], unit="", height=300, points=False) -> go.Figure:
    fig = go.Figure()
    for name, (s, color) in series.items():
        fig.add_scatter(x=s.index, y=s, mode="lines+markers" if points else "lines", name=name,
                        line=dict(color=color, width=2), marker=dict(size=8), hovertemplate="%{y:.2f} " + unit)
    return style(fig, height, unit, legend=len(series) > 1)


def ranked_bars(labels, values, highlight=None, unit="", height=None, fmt=".2f") -> go.Figure:
    """Horizontal bars, best first. One colour, with the reference bars greyed."""
    colors = [BLUE if highlight is None or lab in highlight else "#b9c3cc" for lab in labels]
    fig = go.Figure(go.Bar(y=labels, x=values, orientation="h", marker=dict(color=colors, cornerradius=4),
                           text=[f"{v:{fmt}}" for v in values], textposition="outside", cliponaxis=False,
                           textfont=dict(color=INK), hovertemplate="%{y}: %{x:" + fmt + "} " + unit + "<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    style(fig, height or 60 + 34 * len(labels), hover="closest")
    fig.update_xaxes(showticklabels=False, linecolor="rgba(0,0,0,0)", range=[0, max([*values, 1e-9]) * 1.16])
    fig.update_yaxes(tickfont=dict(color=INK), gridcolor="rgba(0,0,0,0)")
    return fig


def month_hour_heatmap(series: pd.Series, unit: str) -> go.Figure:
    table = series.groupby([series.index.month, series.index.hour]).mean().unstack()
    months = [pd.Timestamp(2024, m, 1).strftime("%b") for m in table.index]
    fig = go.Figure(go.Heatmap(z=table.to_numpy(), x=[f"{h:02d}:00" for h in table.columns], y=months, xgap=2, ygap=2,
                               colorscale=[[i / 4, c] for i, c in enumerate(SEQUENTIAL)],
                               colorbar=dict(thickness=10, outlinewidth=0, title=unit),
                               hovertemplate="%{y} %{x}: %{z:.1f} " + unit + "<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    fig = style(fig, 360, hover="closest")
    return fig.update_xaxes(nticks=8)


def correlation(df: pd.DataFrame, labels: dict) -> go.Figure:
    c = df.corr()
    names = [labels.get(x, x) for x in c.columns]
    fig = go.Figure(go.Heatmap(z=c.to_numpy(), x=names, y=names, zmin=-1, zmax=1, colorscale=DIVERGING, xgap=2, ygap=2,
                               text=c.round(2).to_numpy(), texttemplate="%{text}", textfont=dict(size=11),
                               colorbar=dict(thickness=10, outlinewidth=0),
                               hovertemplate="%{x} and %{y}: %{z:.2f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed")
    return style(fig, 420, hover="closest")


def histogram(series: pd.Series, unit: str) -> go.Figure:
    fig = go.Figure(go.Histogram(x=series, nbinsx=40, marker=dict(color=BLUE, cornerradius=3),
                                 hovertemplate="%{x} " + unit + ": %{y} hours<extra></extra>"))
    return style(fig, 300, hover="closest")


def shap_strip(features: list[dict], names) -> go.Figure:
    """Each dot is one sampled forecast hour: position is the push on the forecast, colour the input's rank."""
    fig, rng = go.Figure(), np.random.default_rng(0)
    for row, f in enumerate(features):
        value = pd.Series(f["value"])
        fig.add_scatter(x=f["shap"], y=row + rng.uniform(-0.28, 0.28, len(value)), mode="markers", showlegend=False,
                        marker=dict(size=8, color=value.rank(pct=True), colorscale=[[0, "#1b64be"], [0.5, "#cfd6dd"],
                                    [1, "#dc3c3d"]], cmin=0, cmax=1, opacity=0.8, showscale=row == 0,
                                    colorbar=dict(thickness=10, outlinewidth=0, tickvals=[0.05, 0.95],
                                                  ticktext=["Low input", "High input"])),
                        customdata=value, hovertemplate=names(f["name"]) + " = %{customdata:.2f}<br>effect %{x:+.2f}"
                        "<extra></extra>")
    fig = style(fig, 70 + 36 * len(features), hover="closest")
    fig.update_yaxes(tickvals=list(range(len(features))), ticktext=[names(f["name"]) for f in features],
                     range=[len(features) - 0.4, -0.6], tickfont=dict(color=INK), gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(zeroline=True, zerolinecolor="#cfd6dd", gridcolor=GRID, showgrid=True)
    return fig
