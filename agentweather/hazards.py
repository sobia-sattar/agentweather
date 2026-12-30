"""Hazard rules. Severity comes from published scales and is never decided by an LLM.

AQI: US EPA categories. UV: WHO index bands. Heat: US NWS heat index.
Wind: Beaufort 7, 8 and 10. Rain: common intensity classes (heavy above 7.6 mm/h).
Cold and humidity limits are this project's own comfort and safety choices, not an official scale.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

LEVELS = ["Advisory", "Warning", "Severe", "Emergency"]


@dataclass(frozen=True)
class Hazard:
    key: str
    label: str
    unit: str
    limits: tuple            # one threshold per level, None to skip a level
    public: str
    sensitive: str
    workers: str
    sign: int = 1            # -1 when low values are the hazard


AUDIENCES = {"public": "General public", "sensitive": "Sensitive groups", "workers": "Outdoor workers"}
HAZARDS = {h.key: h for h in [
    Hazard("aqi", "Unhealthy air", "AQI", (101, 151, 201, 301),
           "Limit long or hard activity outdoors and keep windows closed.",
           "Children, older people, pregnant women and anyone with asthma, heart or lung disease should stay indoors "
           "and keep medicines close.",
           "Wear a well-fitted N95 mask, take breaks indoors and move heavy work to hours with cleaner air."),
    Hazard("heat", "Dangerous heat", "°C heat index", (32, 41, 48, 54),
           "Drink water often, stay in the shade at midday and never leave anyone in a parked car.",
           "Older people, babies and people with long-term illness should stay in a cool room. Check on neighbours who "
           "live alone.",
           "Work early or late, rest in the shade every hour and drink before you feel thirsty. Confusion or fainting "
           "is an emergency."),
    Hazard("cold", "Cold weather", "°C", (5, 0, None, None),
           "Wear warm layers and never burn coal or gas heaters in a closed room.",
           "Keep babies, older people and people with heart or lung disease warm, especially overnight.",
           "Wear gloves and layers, keep dry and take warm breaks.", -1),
    Hazard("uv_index", "Strong sun", "UV index", (8, 11, None, None),
           "Avoid direct sun around midday and wear a hat, sunglasses and SPF 30 or higher sunscreen.",
           "Keep babies and young children out of direct sun. Take extra care with fair skin or medicines that raise "
           "sun sensitivity.",
           "Cover arms and neck, reapply sunscreen every two hours and take midday breaks in the shade."),
    Hazard("wind_speed", "Strong wind", "km/h", (50, 62, 89, None),
           "Secure loose objects and keep away from trees, billboards and power lines.",
           "People who are unsteady on their feet should stay indoors. Blowing dust can trigger asthma.",
           "Stop work at height and crane lifts. Small boats should stay in harbour."),
    Hazard("precipitation", "Heavy rain", "mm/h", (4, 7.6, 20, 50),
           "Avoid underpasses and flooded roads and keep clear of open drains and power lines.",
           "Families in low-lying areas should move valuables and medicines up and be ready to leave early.",
           "Stop electrical and excavation work and stay out of trenches and drains."),
    Hazard("humidity", "Very humid air", "% humidity", (95, None, None, None),
           "Expect mist or damp surfaces. Drive slowly if visibility drops.",
           "Damp air can worsen asthma and joint pain. Keep rooms ventilated.",
           "Sweat evaporates slowly, so rest more often. Watch for slippery surfaces."),
    Hazard("dry_air", "Very dry air", "% humidity", (20, 12, None, None),
           "Drink more water and take care with open flames, which spread quickly.",
           "Dry air irritates the eyes, skin and airways. Keep inhalers close.",
           "Drink often and keep sparks and cigarettes away from dry material.", -1),
]}
# Thresholds used to score alert quality on the test year.
THRESHOLDS = {"aqi": 151, "uv_index": 8, "wind_speed": 50, "precipitation": 4, "heat": 41}


def aqi_category(value: float) -> str:
    for limit, name in ((50, "good"), (100, "moderate"), (150, "unhealthy for sensitive groups"), (200, "unhealthy"),
                        (300, "very unhealthy")):
        if value <= limit:
            return name
    return "hazardous"


def heat_index(temp_c, humidity):
    """NWS heat index (Rothfusz regression with the simple form for mild conditions), in °C."""
    t, r = np.asarray(temp_c, float) * 9 / 5 + 32, np.asarray(humidity, float)
    simple = 0.5 * (t + 61 + (t - 68) * 1.2 + r * 0.094)
    full = (-42.379 + 2.04901523 * t + 10.14333127 * r - 0.22475541 * t * r - 6.83783e-3 * t ** 2
            - 5.481717e-2 * r ** 2 + 1.22874e-3 * t ** 2 * r + 8.5282e-4 * t * r ** 2 - 1.99e-6 * t ** 2 * r ** 2)
    full = np.where((r < 13) & (t >= 80) & (t <= 112),
                    full - (13 - r) / 4 * np.sqrt(np.clip(17 - np.abs(t - 95), 0, None) / 17), full)
    full = np.where((r > 85) & (t >= 80) & (t <= 87), full + (r - 85) / 10 * (87 - t) / 5, full)
    return (np.where((simple + t) / 2 >= 80, full, simple) - 32) * 5 / 9


def level(hazard: Hazard, value: float, limits: tuple | None = None) -> int:
    """-1 for no hazard, otherwise an index into LEVELS."""
    hit = [i for i, limit in enumerate(limits or hazard.limits) if limit is not None and hazard.sign * value >= hazard.sign * limit]
    return max(hit, default=-1)


def tune_cuts(hazard: Hazard, truth: np.ndarray, forecast: np.ndarray, min_events: int = 60) -> dict[str, list]:
    """Forecast values at which to alert, chosen on validation data only.

    Forecasts smooth out peaks, so waiting for the forecast itself to pass a limit misses most
    events. For each level, 'likely' takes the cut with the best F1 score (misses and false alarms
    count alike) and 'possible' the best F2 (a miss counts more). The official limit is kept where
    validation holds too few events to judge."""
    out = {"likely": list(hazard.limits), "possible": list(hazard.limits)}
    ok = np.isfinite(truth) & np.isfinite(forecast)
    y, p = truth[ok], forecast[ok]
    for i, limit in enumerate(hazard.limits):
        if limit is None or hazard.sign < 0 or (y >= limit).sum() < min_events:
            continue
        cuts, event = np.linspace(0.6 * limit, limit, 81), y >= limit
        for kind, beta in (("likely", 1), ("possible", 2)):
            scores = []
            for cut in cuts:
                hit = ((p >= cut) & event).sum()
                wrong, missed = ((p >= cut) & ~event).sum(), ((p < cut) & event).sum()
                scores.append((1 + beta ** 2) * hit / max((1 + beta ** 2) * hit + beta ** 2 * missed + wrong, 1))
            out[kind][i] = round(float(cuts[int(np.argmax(scores))]), 2)
    for values in out.values():                       # a higher level never triggers before a lower one
        for i in range(1, len(values)):
            if values[i] is not None and values[i - 1] is not None:
                values[i] = max(values[i], values[i - 1] + 0.01)
    out["possible"] = [a if a is None else min(a, b) for a, b in zip(out["possible"], out["likely"])]
    return out


def tune_watch(total: np.ndarray, heavy: np.ndarray, min_events: int = 15) -> float | None:
    """Rain total in the published weather forecast above which a day-long heavy-rain watch is issued: the
    best F1 score on validation. None when validation holds too few such days."""
    if heavy.sum() < min_events:
        return None
    cuts = np.linspace(1, 20, 191)
    score = [2 * ((total >= c) & heavy).sum() / max((total >= c).sum() + heavy.sum(), 1) for c in cuts]
    return round(float(cuts[int(np.argmax(score))]), 1)


def detect(forecast: pd.DataFrame, cuts: dict | None = None) -> list[dict]:
    """Alerts in a 24-hour forecast: 'likely' from the central forecast, 'possible' when only the
    upper end of the 80 % interval reaches Warning level or above. With `cuts` from tune_cuts, the
    validated cut-offs replace the raw limits and the central forecast is used for both."""
    bound = lambda col, side: np.array([(i.get(col) or [None, None])[side] or np.nan for i in forecast["intervals"]], float)
    same = {"cold": "temperature", "dry_air": "humidity"}
    central = {"heat": heat_index(forecast["temperature"], forecast["humidity"]),
               **{k: forecast[same.get(k, k)].to_numpy(float) for k in HAZARDS if k != "heat"}}
    upper = {"heat": heat_index(bound("temperature", 1), forecast["humidity"]),
             **{k: bound(same.get(k, k), 0 if h.sign < 0 else 1) for k, h in HAZARDS.items() if k != "heat"}}
    alerts = []
    for key, hazard in HAZARDS.items():
        for certainty, values, floor in (("likely", central[key], 0), ("possible", upper[key], 1)):
            tuned = (cuts or {}).get(key)
            if tuned and tuned["likely"] != list(hazard.limits):
                values, limits = central[key], tuned[certainty]
            else:
                limits = hazard.limits
            values = np.nan_to_num(np.asarray(values, float), nan=-1e9 * hazard.sign)
            levels = np.array([level(hazard, v, limits) for v in values])
            if levels.max() < floor:
                continue
            hours, limit = np.flatnonzero(levels >= floor), hazard.limits[levels.max()]
            alerts.append({"hazard": key, "severity": LEVELS[levels.max()], "certainty": certainty,
                           "start_time": forecast["target_time"].iloc[hours[0]],
                           "end_time": forecast["target_time"].iloc[hours[-1]],
                           "peak": round(float((values * hazard.sign).max() * hazard.sign), 1),
                           "peak_time": forecast["target_time"].iloc[int((values * hazard.sign).argmax())], "hours": len(hours),
                           "limit": limit})
            break
    return sorted(alerts, key=lambda a: (a["certainty"] != "likely", -LEVELS.index(a["severity"])))
