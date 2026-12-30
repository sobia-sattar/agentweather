"""python -m agentweather <backfill | train | hourly | replay | results | eda | verify | ready | status>"""
from __future__ import annotations

import argparse
import json
import logging
import os

import pandas as pd

from .agents.context import Context
from .agents.graph import run_agents
from .config import TARGETS, state_dir
from .ledger import Ledger
from .pipeline import backfill, build_dataset, ingest, replay, training_dataset
from .registry import ModelRegistry
from .store import FeatureStore


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="agentweather")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("backfill", help="download history and build features").add_argument("--start")
    t = sub.add_parser("train", help="train, compare and promote models")
    t.add_argument("--no-ingest", action="store_true", help="use stored data only")
    t.add_argument("--targets", nargs="*")
    t.add_argument("--models", nargs="*", help="limit the candidate models")
    h = sub.add_parser("hourly", help="ingest, then run the four agents")
    h.add_argument("--no-ingest", action="store_true")
    h.add_argument("--retrain", choices=["local", "signal"], default="local",
                   help="local: retrain here on drift; signal: write retrain=true to GITHUB_OUTPUT")
    h.add_argument("--skip-if-fresh", action="store_true", help="do nothing if this hour already has a forecast")
    h.add_argument("--new-report", action="store_true", help="publish a bulletin even if none is due")
    r = sub.add_parser("replay", help="issue out-of-sample forecasts for recent days")
    r.add_argument("--days", type=int, default=14)
    sub.add_parser("results", help="write docs/RESULTS.md from stored results")
    sub.add_parser("eda", help="write docs/EDA.md and its figures")
    sub.add_parser("verify", help="test every connected service with real operations")
    sub.add_parser("ready", help="exit 0 when every target has a usable model")
    sub.add_parser("status", help="show the latest run")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s", handlers=[
        logging.StreamHandler(), logging.FileHandler(state_dir() / "agentweather.log", encoding="utf-8")])

    try:
        run(args)
    except Exception:
        logging.exception("%s failed", args.command)      # keep the reason in the log file too
        raise


def has_forecast_for_this_hour(ledger: Ledger) -> bool:
    latest = ledger.latest_forecast()
    return not latest.empty and latest["issued_at"].iloc[0] >= pd.Timestamp.now(tz="UTC").floor("h")


def run(args) -> None:
    store, ledger, registry = FeatureStore(), Ledger(), ModelRegistry()
    if args.command == "backfill":
        data = backfill(store, ledger, args.start)
        print(f"{len(data.index)} hours, {data.index[0]} to {data.index[-1]}")
    elif args.command == "train":
        from .training import train
        data = build_dataset(store) if args.no_ingest else ingest(store, ledger)[0]
        data, source = training_dataset(store, data)
        print(f"Training data from the {source}")
        run_id = ledger.start_run("training")
        try:
            result = train(data, ledger, registry, args.targets, set(args.models) if args.models else None)
        except BaseException as exc:
            ledger.finish_run(run_id, "failed", {"error": str(exc)[:300]})
            raise
        ledger.finish_run(run_id, "ok", {"training_id": result["training_id"], "data_source": source})
        store.mirror_logs(ledger)
        for name, r in result["targets"].items():
            print(f"{name:14} {r['winner']:18} promoted={r['gate']['promoted']} ({r['gate']['reason']})")
    elif args.command == "hourly" and args.skip_if_fresh and has_forecast_for_this_hour(ledger):
        print("This hour already has a forecast")
    elif args.command == "hourly":
        data, station = (build_dataset(store), {}) if args.no_ingest else ingest(store, ledger)

        def retrain():
            from .training import train
            return {"training_id": train(data, ledger, registry)["training_id"]}
        run_id, outcomes = run_agents(Context(data, ledger, registry, station, new_report=args.new_report),
                                      retrain if args.retrain == "local" else None)
        store.sync(), registry.sync()
        store.mirror_logs(ledger)
        ledger.prune()
        print(json.dumps({"run_id": run_id, **{k: [v["status"], v["decision"]] for k, v in outcomes.items()}}, indent=1))
        if os.getenv("GITHUB_OUTPUT"):
            wants = outcomes["drift"]["detail"].get("retrain", False)
            team = outcomes["drift"]["detail"].get("alert_team", False)
            with open(os.environ["GITHUB_OUTPUT"], "a") as f:
                f.write(f"retrain={'true' if wants else 'false'}\ndrift={'true' if team else 'false'}\n"
                        f"drift_message={(outcomes['drift']['decision'] or '').splitlines()[0]}\n")
        failed = [k for k, v in outcomes.items() if v["status"] == "failed"]
        if failed:
            raise SystemExit(f"Agents failed: {', '.join(failed)}")
    elif args.command == "verify":
        from .verify import verify
        checks = verify(store, ledger, registry, build_dataset(store))
        raise SystemExit(1 if any(s["status"] == "failed" for s in checks["services"].values()) else 0)
    elif args.command == "ready":
        missing = [t for t in TARGETS if not registry.usable(t)]
        print(f"No usable model for: {', '.join(missing)}" if missing else "All models ready")
        raise SystemExit(1 if missing else 0)
    elif args.command == "eda":
        from .eda import write_eda
        print(write_eda(build_dataset(store).truth))
    elif args.command == "results":
        from .results import write_results
        print(write_results(ledger))
    elif args.command == "replay":
        print(f"{replay(build_dataset(store), ledger, registry, args.days)} forecasts replayed")
    else:
        print(ledger.query("SELECT run_id, agent, status, decision FROM agent_runs ORDER BY id DESC LIMIT 5").to_string())


if __name__ == "__main__":
    main()
