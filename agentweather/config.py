"""Configuration, paths, secrets and the definition of every forecast target."""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

HORIZON = 24


@lru_cache
def config() -> dict:
    return yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))


def state_dir() -> Path:
    path = Path(os.getenv("AGENTWEATHER_STATE_DIR") or ROOT / "state")
    path.mkdir(parents=True, exist_ok=True)
    return path


def secret(name: str) -> str | None:
    value = (os.getenv(name) or "").strip()
    return value or None


@dataclass(frozen=True)
class Target:
    key: str
    label: str
    unit: str
    low: float
    high: float
    anchor: str | None      # tabular models learn the change from this reference
    kind: str = "regression"

    @property
    def score(self) -> str:
        """Selection metric; lower is better."""
        return "brier" if self.kind == "probability" else "rmse"


TARGETS: dict[str, Target] = {t.key: t for t in [
    Target("aqi", "AQI", "US AQI", 0, 500, "current"),
    Target("temperature", "Temperature", "°C", -10, 55, "daily"),
    Target("humidity", "Humidity", "%", 0, 100, "daily"),
    Target("precipitation", "Precipitation", "mm", 0, 200, None),
    Target("uv_index", "UV index", "", 0, 20, "daily"),
    Target("wind_speed", "Wind speed", "km/h", 0, 200, "daily"),
    Target("wind_u", "Wind (west-east)", "km/h", -200, 200, "daily"),
    Target("wind_v", "Wind (south-north)", "km/h", -200, 200, "daily"),
    Target("rain_prob", "Rain probability", "", 0, 1, None, "probability"),
]}
WET_HOUR_MM = 0.1
