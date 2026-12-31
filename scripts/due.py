"""Is a timed run still needed? GitHub starts timers late or not at all, so several are set for each job
and the surplus ones stop here within seconds, before anything is installed.

Usage: python scripts/due.py hourly | train     (writes run=true or run=false for the next job)
"""
import json
import os
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / "state"


def due(job: str, now: datetime, state: Path = STATE) -> bool:
    try:
        if job == "train":
            last = json.loads((state / "training_report.json").read_text(encoding="utf-8"))["trained_at"]
            return now - datetime.fromisoformat(last.replace("Z", "+00:00")) > timedelta(hours=12)
        with sqlite3.connect(state / "ledger.db") as db:
            last = db.execute("SELECT MAX(issued_at) FROM forecasts WHERE mode='live'").fetchone()[0]
        return last < now.strftime("%Y-%m-%dT%H:00:00Z")
    except (OSError, KeyError, TypeError, ValueError, sqlite3.Error):
        return True                                       # nothing stored yet, or unreadable: run


if __name__ == "__main__":
    needed = os.getenv("GITHUB_EVENT_NAME") != "schedule" or due(sys.argv[1], datetime.now(timezone.utc))
    print(f"{sys.argv[1]}: {'needed' if needed else 'already done'}")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write(f"run={'true' if needed else 'false'}\n")
