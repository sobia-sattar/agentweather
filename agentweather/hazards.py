"""Hazard rules. Severity comes from published scales and is never decided by an LLM.

AQI: US EPA categories. UV: WHO index bands. Heat: US NWS heat index.
Wind: Beaufort 7, 8 and 10. Rain: common intensity classes (heavy above 7.6 mm/h).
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
    advice: str


HAZARDS = {h.key: h for h in [
    Hazard("aqi", "Unhealthy air", "AQI", (101, 151, 201, 301),
           "Limit time outdoors, keep windows closed and wear a well-fitted N95 mask outside. Children, older people "
           "and anyone with heart or lung disease should stay indoors."),
    Hazard("heat", "Dangerous heat", "°C heat index", (32, 41, 48, 54),
           "Drink water often, stay in the shade at midday and never leave anyone in a parked car. Confusion or "
           "fainting in the heat is an emergency."),
    Hazard("uv_index", "Strong sun", "UV index", (8, 11, None, None),
           "Avoid direct sun around midday. Wear a hat, sunglasses and SPF 30 or higher sunscreen."),
    Hazard("wind_speed", "Strong wind", "km/h", (50, 62, 89, None),
           "Secure loose objects and keep away from trees, billboards and power lines. Small boats should stay in "
           "harbour."),
    Hazard("precipitation", "Heavy rain", "mm/h", (4, 7.6, 20, 50),
           "Avoid underpasses and flooded roads, and keep clear of power lines and open drains."),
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


def level(hazard: Hazard, value: float) -> int:
    """-1 for no hazard, otherwise an index into LEVELS."""
    hit = [i for i, limit in enumerate(hazard.limits) if limit is not None and value >= limit]
    return max(hit, default=-1)


def detect(forecast: pd.DataFrame) -> list[dict]:
    """Alerts in a 24-hour forecast: 'likely' from the central forecast, 'possible' when only the
    upper end of the 80 % interval reaches Warning level or above."""
    high = lambda col: np.array([(i.get(col) or [None, None])[1] or np.nan for i in forecast["intervals"]], float)
    central = {"heat": heat_index(forecast["temperature"], forecast["humidity"]),
               **{k: forecast[k].to_numpy(float) for k in HAZARDS if k != "heat"}}
    upper = {"heat": heat_index(high("temperature"), forecast["humidity"]),
             **{k: high(k) for k in HAZARDS if k != "heat"}}
    alerts = []
    for key, hazard in HAZARDS.items():
        for certainty, values, floor in (("likely", central[key], 0), ("possible", upper[key], 1)):
            values = np.nan_to_num(np.asarray(values, float), nan=-1e9)
            levels = np.array([level(hazard, v) for v in values])
            if levels.max() < floor:
                continue
            hours = np.flatnonzero(levels >= floor)
            alerts.append({"hazard": key, "severity": LEVELS[levels.max()], "certainty": certainty,
                           "start_time": forecast["target_time"].iloc[hours[0]],
                           "end_time": forecast["target_time"].iloc[hours[-1]],
                           "peak": round(float(values.max()), 1),
                           "peak_time": forecast["target_time"].iloc[int(values.argmax())], "hours": len(hours)})
            break
    return sorted(alerts, key=lambda a: (a["certainty"] != "likely", -LEVELS.index(a["severity"])))
