"""Training pipeline.

    train ........ | validation (1 year) | test (1 year) ........ | gate (45 days)
    fit candidates | pick the winner     | report, never select   | champion vs challenger

1. Every candidate is ranked on `validation` by rolling-origin evaluation: the first half is forecast by
   a model fitted on `train`, the second half by one refitted on `train` plus the first half. This
   mirrors the daily retraining and lets sources with a short archive show their worth.
2. The winner, refitted on `train` and `validation`, is scored on `test`. That plays no part in any choice.
3. The winner is refitted on everything before `gate`: that is the challenger.
4. Champion and challenger both forecast `gate`, which neither has seen (the champion was
   trained earlier, so its cutoff is older still). The challenger must win to be promoted.
"""
from __future__ import annotations

import logging
import time
import warnings
from datetime import timedelta

import numpy as np
import pandas as pd

from .config import TARGETS, config, state_dir
from .drift import calibrate
from .evaluation import by_horizon, direction_mae, event_scores, score
from .explain import explain_target
from .features import HISTORY_HOURS, Dataset
from .hazards import HAZARDS, THRESHOLDS, heat_index, tune_cuts, tune_watch
from .ledger import Ledger, iso, now_utc
from .models.base import FAMILIES, candidates, make
from .registry import ModelRegistry
from .util import write_json

log = logging.getLogger(__name__)
INTERVAL = (0.1, 0.9)
LEADS = ((0, 6), (6, 12), (12, 24))


def splits(index: pd.DatetimeIndex) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    """Chronological windows with a purge gap. With short history the windows shrink pro rata."""
    cfg = config()["training"]
    start, end = index[0] + timedelta(hours=HISTORY_HOURS), index[-1]
    hours = (end - start) / timedelta(hours=1)
    val, test, gate = (cfg[k] * 24 for k in ("validation_days", "test_days", "gate_days"))
    if val + test + gate > 0.65 * hours:
        shrink = 0.65 * hours / (val + test + gate)
        val, test, gate = (int(x * shrink) for x in (val, test, gate))
    purge = timedelta(hours=cfg["purge_hours"])
    gate_start = end - timedelta(hours=gate)
    test_start = gate_start - timedelta(hours=test)
    val_start = test_start - timedelta(hours=val)
    return {"train": (start, val_start - purge), "validation": (val_start, test_start - purge),
            "test": (test_start, gate_start - purge), "gate": (gate_start, end)}


def primary(target: str, s: dict) -> float:
    value = s[TARGETS[target].score]
    return float("inf") if value is None else value


def pick(target: str, validation: dict[str, dict]) -> str:
    """Lowest validation score. For rain amounts a handful of storm hours decide RMSE, so models within
    1 % of the best count as tied, and the one with the lowest mean error wins."""
    best = min(validation, key=lambda n: primary(target, validation[n]))
    if target != "precipitation" or validation[best]["mae"] is None:
        return best
    limit = 1.01 * primary(target, validation[best])
    return min((n for n in validation if primary(target, validation[n]) <= limit), key=lambda n: validation[n]["mae"])


def train(data: Dataset, ledger: Ledger, registry: ModelRegistry | None = None, targets=None,
          include: set[str] | None = None) -> dict:
    cfg, registry = config()["training"], registry or ModelRegistry()
    windows = splits(data.index)
    training_id = f"train-{now_utc():%Y%m%dT%H%M%S}"
    step, estep = cfg["train_origin_step"], cfg["eval_origin_step"]
    fit_origins = data.origins(*windows["train"], step)
    evals = {k: data.origins(*windows[k], estep) for k in ("validation", "test")}
    gate = data.origins(*windows["gate"], 3)
    refit_origins = data.origins(windows["train"][0], windows["gate"][0] - timedelta(hours=1), step)
    report = {"training_id": training_id, "trained_at": iso(now_utc()),
              "windows": {k: [iso(a), iso(b)] for k, (a, b) in windows.items()},
              "origins": {"train": len(fit_origins), **{k: len(v) for k, v in evals.items()}, "gate": len(gate)},
              "targets": {}}
    # Rolling origin: each fold is forecast by a model that has seen only what came before it.
    v_start, v_end = windows["validation"]
    middle, purge = v_start + (v_end - v_start) / 2, timedelta(hours=cfg["purge_hours"])
    early = data.index[evals["validation"]] < middle
    folds = [(fit_origins, evals["validation"][early]),
             (data.origins(windows["train"][0], middle - purge, step), evals["validation"][~early])]
    test_fit = data.origins(windows["train"][0], v_end, step)
    report["origins"]["test_fit"] = len(test_fit)
    test_predictions, test_upper, explanations = {}, {}, {}
    alert_validation, alert_test = {}, {}          # from the model that stays in production, which may not be the winner

    for target in targets or TARGETS:
        rows, scores, preds = [], {}, {}
        truth = {k: data.y(target, o) for k, o in evals.items()}
        for name in candidates(target, data.guidance is not None):
            if include and name not in include:
                continue
            began = time.perf_counter()
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    rolling = [make(name, target).fit(data, seen).predict(data, ahead) for seen, ahead in folds]
                    final = make(name, target).fit(data, test_fit)
                    preds[name] = {"validation": np.concatenate(rolling), "test": final.predict(data, evals["test"])}
            except Exception as exc:          # one broken family must not cost us the run
                log.exception("%s/%s failed", target, name)
                report.setdefault("failures", []).append({"target": target, "model": name, "error": str(exc)[:300]})
                continue
            scores[name] = {k: {**score(target, truth[k], p), "by_horizon": by_horizon(truth[k], p)}
                            for k, p in preds[name].items()}
            seconds = time.perf_counter() - began
            log.info("%-13s %-18s val=%.4f test=%.4f (%.0fs)", target, name, primary(target, scores[name]["validation"]),
                     primary(target, scores[name]["test"]), seconds)
            rows += [dict(training_id=training_id, recorded_at=iso(now_utc()), target=target, model=name, split=k,
                          **{m: s[m] for m in ("rmse", "mae", "r2", "brier", "n")}) for k, s in scores[name].items()]
        ledger.insert_many("model_performance", rows)

        winner = pick(target, {n: s["validation"] for n, s in scores.items()})
        baseline = min((n for n in scores if FAMILIES[n] == "Baseline"),
                       key=lambda n: primary(target, scores[n]["validation"]))
        test_predictions[target] = preds[winner]["test"]
        base_test = primary(target, scores[baseline]["test"])
        skill = 1 - primary(target, scores[winner]["test"]) / base_test if base_test else None
        yesterday = scores.get("seasonal_naive")
        vs_yesterday = 1 - primary(target, scores[winner]["test"]) / primary(target, yesterday["test"]) \
            if yesterday and primary(target, yesterday["test"]) else None
        residual = truth["validation"] - preds[winner]["validation"]
        interval = {"low": np.nanquantile(residual, INTERVAL[0], axis=0).tolist(),
                    "high": np.nanquantile(residual, INTERVAL[1], axis=0).tolist()}
        test_upper[target] = preds[winner]["test"] + interval["high"]
        inside = ((truth["test"] >= preds[winner]["test"] + interval["low"])
                  & (truth["test"] <= preds[winner]["test"] + interval["high"]))[~np.isnan(truth["test"])]

        challenger = make(winner, target).fit(data, refit_origins)
        decision = _gate(data, gate, target, challenger, registry)
        ledger.insert("promotions", training_id=training_id, decided_at=iso(now_utc()), target=target,
                      **{k: decision[k] for k in ("challenger", "champion", "challenger_score", "champion_score",
                                                  "promoted", "reason")})
        if decision["promoted"]:
            registry.register(target, challenger, {
                "training_id": training_id, "trained_at": iso(now_utc()), "trained_to": iso(windows["gate"][0]),
                "gate": decision["challenger_metrics"], "test": {k: v for k, v in scores[winner]["test"].items()
                                                                if k != "by_horizon"},
                "expected_rmse": scores[winner]["validation"]["rmse"],
                "expected_rmse_by_month": _monthly(data, evals["validation"], truth["validation"],
                                                   preds[winner]["validation"]), "interval": interval})
        serving = winner if decision["promoted"] else registry.meta(target)["model"]
        serving = serving if serving in preds else winner
        alert_validation[target], alert_test[target] = preds[serving]["validation"], preds[serving]["test"]
        report["targets"][target] = {
            "serving": serving,
            "scores": scores, "winner": winner, "family": FAMILIES[winner], "best_baseline": baseline,
            "test_skill_vs_baseline": skill, "test_skill_vs_24h_ago": vs_yesterday, "interval_coverage_test": float(inside.mean()), "gate": decision}
        try:
            explanations[target] = explain_target(data, target, winner, test_fit, evals["test"])
        except Exception as exc:
            log.exception("explanation for %s failed", target)
            explanations[target] = {"error": str(exc)[:300]}

    test = evals["test"]
    if {"wind_u", "wind_v"} <= set(test_predictions):
        u, v = data.y("wind_u", test), data.y("wind_v", test)
        report["wind_direction_mae"] = {
            "model": direction_mae(u, v, test_predictions["wind_u"], test_predictions["wind_v"]),
            "seasonal_naive": direction_mae(u, v, data.anchor("wind_u", test), data.anchor("wind_v", test))}
    report["alert_quality"] = {t: event_scores(data.y(t, test), test_predictions[t], limit)
                               for t, limit in THRESHOLDS.items() if t in test_predictions}
    if {"temperature", "humidity"} <= set(test_predictions):
        report["alert_quality"]["heat"] = event_scores(
            heat_index(data.y("temperature", test), data.y("humidity", test)),
            heat_index(test_predictions["temperature"], test_predictions["humidity"]), THRESHOLDS["heat"])
    # Hours covered by any alert: 'likely', or 'possible' when only the interval's upper end crosses.
    report["alert_coverage"] = {t: event_scores(data.y(t, test), test_upper[t], limit)
                                for t, limit in THRESHOLDS.items() if t in test_upper}
    if {"temperature", "humidity"} <= set(test_upper):
        report["alert_coverage"]["heat"] = event_scores(
            heat_index(data.y("temperature", test), data.y("humidity", test)),
            heat_index(test_upper["temperature"], test_predictions["humidity"]), THRESHOLDS["heat"])
    # Alert cut-offs: chosen on validation, then scored once on the untouched test year.
    report["alert_cuts"], report["alert_quality_tuned"], report["alert_by_lead"] = {}, {}, {}
    for key, limit in THRESHOLDS.items():
        need = ("temperature", "humidity") if key == "heat" else (key,)
        if not set(need) <= set(alert_validation):
            continue
        series = lambda source, need=need: heat_index(*map(source, need)) if len(need) == 2 else source(need[0])
        cuts = tune_cuts(HAZARDS[key], series(lambda n: data.y(n, evals["validation"])), series(alert_validation.get))
        report["alert_cuts"][key] = cuts
        i, y, p = HAZARDS[key].limits.index(limit), series(lambda n: data.y(n, test)), series(alert_test.get)
        report["alert_quality_tuned"][key] = {k: {**event_scores(y, p, limit, cuts[k][i]), "cut": cuts[k][i]}
                                              for k in ("likely", "possible")}
        report["alert_by_lead"][key] = {
            **{f"{a + 1} to {b} h": event_scores(y[:, a:b], p[:, a:b], limit, cuts["likely"][i]) for a, b in LEADS},
            "any hour of the next 24": event_scores(np.nanmax(y, axis=1), np.nanmax(p, axis=1), limit, cuts["likely"][i])}
    report["rain_watch"] = _rain_watch(data, evals)
    report["drift_thresholds"] = calibrate(data)
    write_json(state_dir() / "training_report.json", report)
    write_json(state_dir() / "explanations.json", explanations)
    with ledger.connect() as db:
        db.execute("UPDATE retrain_requests SET status='done', resolved_at=? WHERE status='open'", (iso(now_utc()),))
    return report


def _rain_watch(data: Dataset, evals: dict) -> dict | None:
    """Heavy rain cannot be placed in the right hour, but the day can be flagged from the published forecast."""
    if data.guidance is None:
        return None
    limit, out = THRESHOLDS["precipitation"], {}
    known = {k: o[data.has_guidance(o)] for k, o in evals.items()}
    heavy = {k: np.nanmax(data.y("precipitation", o), axis=1) if len(o) else np.zeros(0) for k, o in known.items()}
    cut = tune_watch(data.rain_total(known["validation"]), heavy["validation"] >= limit)
    if cut is None:
        return None
    for k, o in known.items():
        out[k] = {**event_scores(heavy[k], data.rain_total(o), limit, cut),
                  "days": len({data.index[t].date() for t in o[heavy[k] >= limit]})}
    return {"cut": cut, **out}


def _monthly(data: Dataset, origins: np.ndarray, y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    """RMSE by calendar month, pooled with the neighbouring months for stability."""
    month, error, out = data.index[origins].month.to_numpy(), (y - p) ** 2, {}
    for m in range(1, 13):
        near = np.isin(month, [(m - 2) % 12 + 1, m, m % 12 + 1])
        if near.sum() >= 30 and np.isfinite(error[near]).any():
            out[str(m)] = float(np.sqrt(np.nanmean(error[near])))
    return out


def _gate(data: Dataset, gate: np.ndarray, target: str, challenger, registry: ModelRegistry) -> dict:
    cfg, y = config()["training"], data.y(target, gate)
    new = score(target, y, challenger.predict(data, gate))
    out = {"challenger": challenger.name, "champion": None, "challenger_score": primary(target, new),
           "champion_score": None, "challenger_metrics": new, "promoted": True, "reason": "no champion for this feature set yet"}
    champion = registry.load(target)
    if champion is None:
        return out
    old = score(target, y, champion.predict(data, gate))
    out |= {"champion": f"{champion.name} v{registry.meta(target)['version']}", "champion_score": primary(target, old)}
    if target in ("precipitation", "rain_prob"):
        wet = int(np.nansum(data.truth["precipitation"].iloc[gate.min():] >= 0.1))
        if wet < cfg["min_wet_hours_for_rain_gate"]:
            return out | {"promoted": False, "reason": f"only {wet} wet hours in the gate window: cannot judge"}
    better = out["challenger_score"] < out["champion_score"] * (1 - cfg["promotion_margin"])
    return out | {"promoted": bool(better),
                  "reason": "beats the champion" if better else "does not beat the champion by the margin"}
