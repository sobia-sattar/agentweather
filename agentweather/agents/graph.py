"""LangGraph wiring.

    forecast -> alert -> report -> drift -> (retrain | END)

Graph state carries only the run_id and each agent's outcome. Forecasts, alerts and drift
results travel through the Forecast Ledger. If the Forecast Agent fails, alert and report are
skipped and the Drift Agent still runs.
"""
from __future__ import annotations

import operator
from typing import Annotated, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from .alert import alert
from .context import Context, execute
from .drift import drift
from .forecast import forecast
from .report import report


class State(TypedDict):
    run_id: str
    outcomes: Annotated[dict, operator.or_]


def build(ctx: Context, retrain: Callable[[], dict] | None = None):
    def node(name, fn):
        return lambda state: {"outcomes": {name: execute(name, fn, ctx, state["run_id"])}}

    def retrain_node(state):
        def work(_ctx, _run):
            summary = retrain()
            return {"decision": "Retraining finished", "detail": summary}
        return {"outcomes": {"retrain": execute("retrain", work, ctx, state["run_id"], attempts=1)}}

    graph = StateGraph(State)
    for name, fn in (("forecast", forecast), ("alert", alert), ("report", report), ("drift", drift)):
        graph.add_node(name, node(name, fn))
    graph.add_node("retrain", retrain_node)
    graph.add_edge(START, "forecast")
    graph.add_conditional_edges("forecast", lambda s: "drift" if s["outcomes"]["forecast"]["status"] == "failed"
                                else "alert", ["alert", "drift"])
    graph.add_edge("alert", "report")
    graph.add_edge("report", "drift")
    graph.add_conditional_edges("drift", lambda s: "retrain" if retrain
                                and s["outcomes"]["drift"]["detail"].get("retrain") else END, ["retrain", END])
    graph.add_edge("retrain", END)
    return graph.compile()


def run_agents(ctx: Context, retrain: Callable[[], dict] | None = None) -> tuple[str, dict]:
    """Pass `retrain` to retrain in this process. Without it (GitHub Actions) the caller reads the
    drift outcome and starts the training workflow."""
    run_id = ctx.ledger.start_run("agents")
    outcomes = build(ctx, retrain).invoke({"run_id": run_id, "outcomes": {}})["outcomes"]
    statuses = {k: v["status"] for k, v in outcomes.items()}
    overall = "failed" if statuses.get("forecast") == "failed" else \
        ("degraded" if set(statuses.values()) - {"ok"} else "ok")
    ctx.ledger.finish_run(run_id, overall, statuses)
    return run_id, outcomes
