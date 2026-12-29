"""One HTTP entry point: retries with backoff, and a ledger row for every attempt."""
from __future__ import annotations

import re
import time

import requests

from .ledger import Ledger, iso, now_utc

RETRYABLE = {408, 429, 500, 502, 503, 504}
_SECRET = re.compile(r"((?:appid|token|key|api_key)=)[^&\s]+", re.I)


class ApiError(RuntimeError):
    pass


def redact(text: str) -> str:
    return _SECRET.sub(r"\1***", text)


def get_json(service: str, url: str, params: dict, ledger: Ledger | None = None, attempts: int = 4,
             timeout: float = 60, backoff: float = 2.0) -> dict:
    error = "no attempt made"
    for attempt in range(1, attempts + 1):
        started, code, retry = time.perf_counter(), None, True
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            code = resp.status_code
            if resp.ok:
                payload = resp.json()
                _log(ledger, service, url, attempt, "ok", code, started, None)
                return payload
            error = redact(f"HTTP {code}: {resp.text[:200]}")
            retry = code in RETRYABLE
        except (requests.RequestException, ValueError) as exc:
            error = redact(f"{type(exc).__name__}: {exc}")[:300]
        _log(ledger, service, url, attempt, "error", code, started, error)
        if not retry or attempt == attempts:
            break
        time.sleep(backoff ** attempt)
    raise ApiError(f"{service} failed: {error}")


def _log(ledger, service, url, attempt, status, code, started, error):
    if ledger:
        ledger.insert("api_calls", called_at=iso(now_utc()), service=service, endpoint=url, attempt=attempt,
                      status=status, http_status=code, latency_ms=(time.perf_counter() - started) * 1000, error=error)
