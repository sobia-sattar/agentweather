# Final engineering audit

30 December 2026. Checked against the full 10Pearls brief (due 11 January 2027).

**Verdict: published, deployed and working on real Karachi data.** What is left is four outside services that need an account, and proof that GitHub's timers fire.

70 requirements: **60 PASS, 0 FAIL, 10 NOT TESTED**

- PASS: seen working in a real run or an automated test, named in the evidence.
- FAIL: required and not done.
- NOT TESTED: written, but never run for real.

The automated tests use synthetic weather. All accuracy figures come from real data in the GitHub training run of 30 December 2026. A PASS means the requirement is met, not that the model is strong: see the precipitation and AQI alert rows.

## Feature pipeline

| Requirement | Result | Evidence |
| --- | --- | --- |
| Fetch raw weather and pollutant data for the city | PASS | 61 real Open-Meteo calls from GitHub, 0 failures, 38,609 hours. The source is Open-Meteo, not the two APIs named in the brief |
| OpenWeather API | NOT TESTED | No key. Parsing covered by mocked tests. The service check is ready and reports "not connected" ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52790097785)) |
| AQICN API | NOT TESTED | No key. Same as above |
| Fuse sources into one record per hour | PASS | Automated test `test_sources_are_fused_into_one_hourly_record`. Real data so far holds one source |
| Documented imputation | PASS | REPORT section 2, automated test `test_imputation_uses_only_the_past`. Real data needed 1 fill |
| Time and derived features | PASS | Hour, weekday, month, changes, rolling means, spreads, maxima in `features.py` |
| Store features and observations in Hopsworks | NOT TESTED | No account. Tables pass the real client's schema code, and the full round trip passes against a stand-in |
| Run every hour | NOT TESTED | The job ran seven times on GitHub when started by hand, all green ([latest](https://github.com/sobia-sattar/agentweather/actions/runs/52789438574)). GitHub had started none from the timer by 16:48 UTC on 30 December. The timers were moved to the owner's account and re-registered at 13:34 UTC |

## Historical backfill

| Requirement | Result | Evidence |
| --- | --- | --- |
| Same pipeline for past dates | PASS | 5 Aug 2022 to 30 Dec 2026, 0 missing hours |
| Targets 1 to 24 hours ahead | PASS | Automated test `test_target_definitions` for all 9 targets |
| Newest 24 hours used for forecasting only | PASS | `Dataset.origins` stops 24 h before the end. Checked by the split test |

## Six metrics: targets and evaluation

| Requirement | Result | Evidence |
| --- | --- | --- |
| AQI | PASS | US AQI (CAMS). Test RMSE 8.12, MAE 4.75, R² 0.85. 49% better than 24 h ago |
| Temperature | PASS | °C at 2 m. RMSE 0.74, MAE 0.50, R² 0.98. 36% better |
| Precipitation, mm | PASS | RMSE 0.16, MAE 0.02, R² 0.01. 25% better than 24 h ago and 5% better than persistence, but no better than a constant. Correctly evaluated, no useful skill at storm amounts |
| Rain probability | PASS | Chance of at least 0.1 mm in the hour. Brier 0.044: 47% better than 24 h ago |
| Humidity | PASS | % at 2 m. RMSE 5.18, MAE 3.58, R² 0.93. 53% better |
| UV index | PASS | CAMS UV index. RMSE 0.44, MAE 0.17, R² 0.97. 11% better |
| Wind speed and direction | PASS | Speed: RMSE 2.19 km/h, MAE 1.64, R² 0.76, 36% better. Direction: mean error 12.0° against 22.2° for yesterday |

## Models and training

| Requirement | Result | Evidence |
| --- | --- | --- |
| Statistical: SARIMAX | PASS | Trained on real data for 8 targets. Beats the 24 h baseline on every one except temperature on validation |
| Classical: Ridge, Random Forest | PASS | Trained on real data, plus boosting, versions with forecast guidance and ensembles of both. An ensemble won 7 of 9 targets |
| Deep learning: LSTM in PyTorch | PASS | Trained on real data for all 9 targets. Valid scores, selected for none |
| Naive baseline: value 24 hours ago | PASS | Scored for every target. The selected models beat it by 11% to 53% on the test year |
| RMSE, MAE and R² for each metric | PASS | `RESULTS.md`, generated from the stored run |
| Time-based split | PASS | Train to 13 Nov 2024, validation and test one year each, 45-day gate, 24 h gaps. Tested for overlap |
| No leakage in features | PASS | Future replaced by noise: no feature moves, 9 targets. Guidance not yet public at forecast time also replaced: no forecast moves |
| No leakage in fitting or prediction | PASS | Validation and later data replaced by noise: fits and forecasts unchanged for 7 models |
| 24-hour horizon | PASS | 24 hourly values starting one hour after the latest record, in tests and the live run |
| Fetch features from the Feature Store | NOT TESTED | Training reads Hopsworks first when it is connected, otherwise the project's own store. The Hopsworks path ran against a stand-in only |
| Models in the Hopsworks Model Registry | NOT TESTED | The project's own registry works. Push, pull and late upload of existing models ran against a stand-in only |
| Replace the model only if better on validation data | PASS | Seen on real data: the new AQI model beat production by 6% on 45 unseen days and replaced it ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52781181769)), the new rain model did so next, and seven others were refused ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52790421181)) |
| Daily training | NOT TESTED | Training ran six times on GitHub, all green ([latest](https://github.com/sobia-sattar/agentweather/actions/runs/52790421181)). None was started by the daily timer yet |

## Agents

| Requirement | Result | Evidence |
| --- | --- | --- |
| Four agents as nodes in one LangGraph graph | PASS | 13 real runs on GitHub: 4 of 4 `ok` every time |
| Shared state in the Forecast Ledger, kept between runs | PASS | The ledger survives between GitHub runs through the `state` branch |
| Forecast Agent saves a 24 h forecast for each metric | PASS | 24 rows per run in the ledger. 66 forecast runs (53 of them replays of past days), 0 failed |
| Forecast saved to the Hopsworks Feature Store | NOT TESTED | Stand-in only |
| Alert Agent: fixed rules for all six metrics | PASS | Threshold tests for every metric. Real run raised a dry-air warning |
| Alerts for public, sensitive groups, outdoor workers | PASS | Test requires three different messages per hazard |
| Weather Report Agent: daily and after a new alert | PASS | Test covers first, same day, new alert, repeat alert and next day. Both cases seen in real runs |
| Drift Agent: data drift | PASS | PSI and KS on 8 inputs, real run. A shifted series triggers it in tests |
| Drift Agent: model drift | PASS | Live error against usual validation error, real run. It flagged temperature (1.67 against a limit of 1.35) |
| Drift Agent triggers extra training | PASS | [Drill on GitHub](https://github.com/sobia-sattar/agentweather/actions/runs/52721263308) started a real [training run](https://github.com/sobia-sattar/agentweather/actions/runs/52721475290). The limit of one per 20 hours held in later runs |
| Drift Agent alerts the team | PASS | The drill opened [issue 1](https://github.com/sobia-sattar/agentweather/issues/1) |
| LLM writes alerts and reports | PASS | Qwen 2.5 (3B), run on GitHub's machine, gave 5 accepted answers. The current bulletin is one of them ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52789438574)) |
| Groq API | NOT TESTED | Client covered by mocked tests. Never called: sign-up failed on Groq's side three times |
| LLM fallbacks | PASS | Tests: retry, second model, daily budget, wrong numbers rejected, template. In real runs two badly shaped answers were rejected and the template took over |

## Logging

| Requirement | Result | Evidence |
| --- | --- | --- |
| Forecast Ledger with time, metric and forecast | PASS | `forecasts` table |
| LLM log: prompt, response, latency, status | PASS | `llm_calls` table, checked in tests |
| Failure log | PASS | `failure_log` holds the two rejected answers from real runs |
| Drift log: time, metric, type, score, limit, action | PASS | `drift_events` table, checked in tests and the real run |
| All logs in the Feature Store | NOT TESTED | Copy to Hopsworks tested with a stand-in, including no duplicates |

## Dashboard

| Requirement | Result | Evidence |
| --- | --- | --- |
| 24 h forecasts for all six metrics and the report | PASS | Live site opened by a fresh anonymous browser |
| Agent Activity panel with alerts | PASS | Agents page shows runs and decisions. Alerts are on Today |
| EDA and SHAP | PASS | History and Drivers pages, real data. A label shows when SHAP explains a stand-in model |
| Drift events, metrics and failed calls | PASS | Drift page and Failed calls tab |
| No placeholder data shown as real | PASS | No sample data in shipped code. Empty pages say so. Replayed forecasts, templates and data sources are labelled |
| Runs with only its hosting packages | PASS | Clean environment and an import test. It would have crashed before this audit |
| Deployed and publicly accessible | PASS | https://agentweather-pk.streamlit.app. All six pages loaded for a new anonymous visitor, and the Today page showed the numbers of the newest stored forecast ([check](https://github.com/sobia-sattar/agentweather/actions/runs/52790486582)) |

## Analysis and report

| Requirement | Result | Evidence |
| --- | --- | --- |
| EDA on each metric before modelling | PASS | `EDA.md`, six metrics with figures, from real data. The first models were trained before it was written |
| Hazard alerts across all metrics | PASS | See Alert Agent. AQI hours above 150: likely alerts catch 45% with 68% precision, possible ones 61% with 51%. The raw limit catches 29%. None of the 16 hours above 4 mm of rain in the test year was caught |
| Report: sources, imputation, models, issues, agents, alerts, drift, LLM failures | PASS | `REPORT.md` and `RESULTS.md` |

## Automation, launcher and security

| Requirement | Result | Evidence |
| --- | --- | --- |
| Workflow files valid | PASS | YAML parse test and actionlint with no findings, after a syntax error was found and fixed |
| Workflows run on GitHub | PASS | Tests (134), training, hourly, service check and dashboard check all green on 30 December |
| Windows launcher | PASS | Three real runs on the target PC with Python 3.14 found and fixed one fault. The final version ran end to end |
| Dependencies documented | PASS | `DEPENDENCIES.md` |
| Keys kept out of code and history | PASS | History scan: 0 matches. `.env` ignored. Keys removed from logged errors, tested |
| Error handling | PASS | Tests: API retries, short outage, stale data refused, broken model family, failed agent, Hopsworks outage |
| Known vulnerabilities | PASS | pip-audit: 2 in indirect packages. fsspec is held back by the optional Hopsworks client, Pillow has no fix yet |
| Model files load safely | PASS | Files are pickles, so only load a state branch you control. Noted as a limit |

## Submission

| Requirement | Result | Evidence |
| --- | --- | --- |
| Public GitHub repository | PASS | https://github.com/sobia-sattar/agentweather |
| Dashboard URL | PASS | https://agentweather-pk.streamlit.app, in README and REPORT |

## Faults found by this audit and fixed

1. The hosted dashboard would have crashed at start: it needed LangGraph, which it does not install.
2. The source changed its wind level in November 2024, so most models lost to the baseline on wind speed.
3. Alerts did not address sensitive groups and outdoor workers, and humidity had no rule.
4. The report was rewritten hourly instead of daily and after new alerts.
5. OpenWeather and AQICN readings were stored but not merged into the hourly record.
6. Forecasts and logs were not copied to Hopsworks, and there was no failure log.
7. Drift events did not record the action taken or alert the team.
8. The launcher rejected Python 3.14.
9. A YAML error in both scheduled workflows, introduced during the audit.
10. The heat alert was scored on temperature instead of the heat index.
11. The fact check accepted a wrong temperature when an alert contained the same number.
12. Alerts waited for the forecast itself to pass the limit, so most unhealthy hours were missed.
13. The Hopsworks package lacked its writers, so the first real write would have failed.
14. A key added later would not have sent stored history or models, and new source columns would have been refused.
15. Alert limits were tuned for the newest candidate instead of the model in production.
16. The timer files were last committed under an account without access to the repository.

## To close the rest

Create each free account, then add its key under **Settings > Secrets and variables > Actions** on GitHub. Then start **Check connected services** from the Actions tab. It writes to each service, reads back and compares, and its summary is the evidence for these rows.

| Service | Secret |
| --- | --- |
| Hopsworks | `HOPSWORKS_API_KEY`, `HOPSWORKS_PROJECT` |
| OpenWeather | `OPENWEATHER_API_KEY` |
| AQICN | `AQICN_TOKEN` |
| Groq | `GROQ_API_KEY` |

The two timer rows close themselves once the Actions tab shows a run marked "scheduled" for each workflow.
