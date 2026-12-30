"""Runs every dashboard page headless, on an empty state and on a populated one."""
import json

import pytest
from streamlit.testing.v1 import AppTest

from agentweather.agents import run_agents
from agentweather.agents.context import Context
from agentweather.config import ROOT
from agentweather.pipeline import replay
from agentweather.registry import ModelRegistry
from agentweather.store import FeatureStore
from agentweather.training import train

PAGES = ["today", "history_page", "models_page", "explain_page", "drift_page", "agents_page"]


def render(tmp_path, page):
    source = (ROOT / "dashboard" / "app.py").read_text(encoding="utf-8")
    source = source.replace("Path(__file__).resolve().parent.parent", f"Path({json.dumps(str(ROOT))})")
    body, _ = source.split("page = st.navigation(")
    script = tmp_path / f"{page}.py"
    script.write_text(body + f"\nfreshness()\n{page}()\n", encoding="utf-8")
    return AppTest.from_file(str(script), default_timeout=60).run()


@pytest.mark.parametrize("page", PAGES)
def test_pages_explain_an_empty_state(state, page):
    app = render(state, page)
    assert not app.exception and app.info


def test_pages_with_results(state, raw, data, ledger):
    from agentweather.ledger import Ledger, iso, now_utc
    from agentweather.quality import prepare
    from agentweather.util import write_json
    store, book, registry = FeatureStore(), Ledger(), ModelRegistry()
    store.upsert("observations", raw)
    write_json(state / "data_quality.json", prepare(raw)[2].to_dict())
    train(data, book, registry, None, {"persistence", "seasonal_naive", "climatology", "ridge", "logistic"})
    replay(data, book, registry, 3)
    run_agents(Context(data, book, registry))
    for page in PAGES:
        app = render(state, page)
        assert not app.exception, (page, app.exception)
        assert not app.error, page
        assert any("Observations to" in c.value and "Karachi time" in c.value for c in app.caption), page
        assert any("hours old" in w.value for w in app.warning), page           # the test data ends in June
    with book.connect() as db:
        db.execute("UPDATE forecasts SET issued_at=? WHERE mode='live'", (iso(now_utc()),))
    for page in PAGES:
        assert not any("hours old" in w.value for w in render(state, page).warning), page
