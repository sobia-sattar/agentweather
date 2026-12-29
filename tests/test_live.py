"""Real calls. Run with: pytest -m live"""
import pytest

from agentweather import sources
from agentweather.config import secret
from agentweather.llm import ask

pytestmark = pytest.mark.live


def test_open_meteo(ledger):
    df = sources.fetch_recent(2, ledger)
    assert len(df) > 40 and df[["aqi", "temperature", "uv_index"]].notna().mean().min() > 0.8


def test_groq(ledger, monkeypatch):
    if not secret("GROQ_API_KEY"):
        pytest.skip("no key")
    assert ask(ledger, "live", "test", "Answer in one word.", "Say hello.")
