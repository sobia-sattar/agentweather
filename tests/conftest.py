"""Test fixtures. The weather here is SYNTHETIC and used only to exercise code paths; no metric
from it is ever reported as model performance."""
import os
import sys
import tempfile

os.environ["AGENTWEATHER_STATE_DIR"] = tempfile.mkdtemp()
if "live" not in sys.argv:                 # unit tests never touch real services
    for key in ("GROQ_API_KEY", "LOCAL_LLM_URL", "HOPSWORKS_API_KEY", "OPENWEATHER_API_KEY", "AQICN_TOKEN"):
        os.environ[key] = ""

import numpy as np
import pandas as pd
import pytest

from agentweather.features import Dataset, solar_elevation
from agentweather.ledger import Ledger
from agentweather.quality import prepare


def synthetic(days=420, end="2026-06-30 12:00", seed=0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    idx = pd.date_range(end=pd.Timestamp(end, tz="UTC"), periods=days * 24, freq="h", name="time")
    n, sun = len(idx), solar_elevation(idx)
    ar = lambda s, a=0.95: pd.Series(rng.normal(0, s, n)).ewm(alpha=1 - a).mean().to_numpy() * 4
    season = np.sin(2 * np.pi * (idx.dayofyear.to_numpy() - 100) / 365)
    temp = 26 + 6 * season + 7 * sun + ar(1)
    hum = np.clip(65 - 20 * sun + ar(3), 5, 100)
    rain = np.where(rng.random(n) < 0.03, rng.exponential(2, n), 0)
    pm = np.clip(60 - 20 * season + ar(8), 2, None)
    return pd.DataFrame({"temperature": temp, "humidity": hum, "dew_point": temp - (100 - hum) / 5,
                         "pressure": 1008 - 5 * season + ar(0.5), "cloud_cover": np.clip(40 + ar(15), 0, 100),
                         "precipitation": rain, "wind_speed": np.clip(14 + ar(2), 0, None),
                         "wind_direction": (230 + ar(10)) % 360, "wind_gusts": np.clip(25 + ar(2), 0, None), "aqi": pm * 2, "pm2_5": pm,
                         "pm10": pm * 1.8, "ozone": 60 + 40 * sun, "no2": 20 + ar(2), "uv_index": 11 * sun}, index=idx)


@pytest.fixture(scope="session")
def raw():
    return synthetic()


@pytest.fixture(scope="session")
def data(raw):
    inputs, truth, _ = prepare(raw)
    return Dataset.build(inputs, truth)


@pytest.fixture
def ledger(tmp_path):
    return Ledger(tmp_path / "ledger.db")


@pytest.fixture
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTWEATHER_STATE_DIR", str(tmp_path))
    return tmp_path
