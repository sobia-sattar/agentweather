"""LLM access with retries, model fallback, a daily budget and full prompt/response logging.

Returns None when no usable answer was produced; callers then use their deterministic text.
"""
from __future__ import annotations

import re
import time

import requests

from .config import config, secret
from .ledger import Ledger, iso, now_utc

NUMBER = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)?")


def ask(ledger: Ledger, run_id: str, agent: str, system: str, user: str, check=None, max_tokens: int = 1500,
        attempts: int = 2) -> tuple[str, str] | None:
    """`check(text)` returns a problem description or None. A rejected answer is logged and never used."""
    cfg, key = config()["llm"], secret("GROQ_API_KEY")
    prompt = f"[system]\n{system}\n\n[user]\n{user}"

    def record(model, response, status, started, tokens=None, error=None):
        ledger.insert("llm_calls", run_id=run_id, agent=agent, called_at=iso(now_utc()), model=model, prompt=prompt,
                      response=response, status=status, latency_ms=(time.perf_counter() - started) * 1000,
                      tokens=tokens, error=error)

    if not key:
        record(None, None, "skipped", time.perf_counter(), error="GROQ_API_KEY is not set")
        return None
    for model in cfg["models"]:
        used = int(ledger.query("SELECT COUNT(*) n FROM llm_calls WHERE model=? AND called_at>=?",
                                (model, f"{now_utc():%Y-%m-%d}")).n[0])
        if used >= cfg["daily_request_budget"]:
            record(None, None, "skipped", time.perf_counter(), error=f"daily budget reached for {model}")
            continue
        for attempt in range(1, attempts + 1):
            started = time.perf_counter()
            try:
                resp = requests.post(f"{cfg['base_url']}/chat/completions", timeout=cfg["timeout_seconds"],
                                     headers={"Authorization": f"Bearer {key}"},
                                     json={"model": model, "temperature": 0.3, "max_completion_tokens": max_tokens,
                                           "reasoning_effort": "low",
                                           "messages": [{"role": "system", "content": system},
                                                        {"role": "user", "content": user}]})
                if not resp.ok:
                    record(model, resp.text[:500], "error", started, error=f"HTTP {resp.status_code}")
                    if resp.status_code not in (408, 429, 500, 502, 503, 504):
                        break
                    time.sleep(min(float(resp.headers.get("retry-after") or 2 ** attempt), 20))
                    continue
                data = resp.json()
                text = (data["choices"][0]["message"]["content"] or "").strip()
                tokens = data.get("usage", {}).get("total_tokens")
            except (requests.RequestException, KeyError, IndexError, ValueError) as exc:
                record(model, None, "error", started, error=f"{type(exc).__name__}: {exc}"[:300])
                time.sleep(2 ** attempt)
                continue
            problem = "empty answer" if not text else (check(text) if check else None)
            record(model, text, "rejected" if problem else "ok", started, tokens, problem)
            if not problem:
                return text, model
    return None


def ungrounded_numbers(text: str, facts: str, tolerance: float = 0.51) -> list[str]:
    """Numbers in the text that do not appear in the facts, allowing for rounding."""
    known = [float(n.replace(",", ".")) for n in NUMBER.findall(facts)]
    return [n for n in NUMBER.findall(text)
            if not any(abs(float(n.replace(",", ".")) - k) <= tolerance for k in known)]
