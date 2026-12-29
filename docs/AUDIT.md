# Final engineering audit

29 December 2026. Checked against the full 10Pearls brief (due 11 January 2027).

**Verdict: not ready to submit.** The system works end to end on real Karachi data on the target PC. It is not published, not deployed, and four external services have never been called.

69 requirements: **54 PASS, 3 FAIL, 12 NOT TESTED**

- PASS: seen working in a real run or an automated test, named in the evidence.
- FAIL: required and not done.
- NOT TESTED: written, but never run against the real service.

The automated tests use synthetic weather. All accuracy figures come from real data in the Windows run of 29 December 2026. A PASS means the requirement is met, not that the model is strong: see the precipitation and AQI alert rows.

## Feature pipeline

| Requirement | Result | Evidence |
| --- | --- | --- |
| Fetch raw weather and pollutant data for the city | PASS | Windows run: 26 real Open-Meteo calls, 0 failures, 38,587 hours. Source is Open-Meteo, not the two named APIs |
| OpenWeather API | NOT TESTED | Client and parsing covered by mocked tests. Never called: no key |
| AQICN API | NOT TESTED | Client and parsing covered by mocked tests. Never called: no key |
| Fuse sources into one record per hour | PASS | Automated test `test_sources_are_fused_into_one_hourly_record`. Real data so far holds one source |
| Documented imputation | PASS | REPORT section 2, automated test `test_imputation_uses_only_the_past`. Real data needed 1 fill |
| Time and derived features | PASS | Hour, weekday, month, changes, rolling means, spreads, maxima in `features.py` |
| Store features and observations in Hopsworks | NOT TESTED | Round trip passes against a stand-in client. Never run on the real service: no account |
| Run every hour | NOT TESTED | Workflow steps executed locally on 4 paths. Never run on GitHub |

## Historical backfill

| Requirement | Result | Evidence |
| --- | --- | --- |
| Same pipeline for past dates | PASS | Windows run: 5 Aug 2022 to today, 0 missing hours |
| Targets 1 to 24 hours ahead | PASS | Automated test `test_target_definitions` for all 9 targets |
| Newest 24 hours used for forecasting only | PASS | `Dataset.origins` stops 24 h before the end. Checked by the split test |

## Six metrics: targets and evaluation

| Requirement | Result | Evidence |
| --- | --- | --- |
| AQI | PASS | US AQI (CAMS). Test RMSE 9.51, MAE 6.03, R² 0.80 |
| Temperature | PASS | °C at 2 m. RMSE 0.99, MAE 0.66, R² 0.96 |
| Precipitation, mm | PASS | mm per hour. RMSE 0.16, MAE 0.02, R² -0.01. Correctly evaluated, but no real skill at amounts |
| Rain probability | PASS | Chance of at least 0.1 mm in the hour. Brier 0.047, 10% better than climatology |
| Humidity | PASS | % at 2 m. RMSE 8.49, MAE 5.89, R² 0.81 |
| UV index | PASS | CAMS UV index. RMSE 0.44, MAE 0.17, R² 0.97 |
| Wind speed and direction | PASS | Speed: RMSE 2.70 km/h, MAE 2.04, R² 0.64. Direction from u and v: mean error 17.2° against 22.2° for yesterday |

## Models and training

| Requirement | Result | Evidence |
| --- | --- | --- |
| Statistical: SARIMAX | PASS | Trained on real data for 8 targets. Beats the 24 h baseline on every one except temperature on validation |
| Classical: Ridge, Random Forest | PASS | Trained on real data. Ridge selected for 4 targets, Random Forest for 3 |
| Deep learning: LSTM in PyTorch | PASS | Trained on real data for all 9 targets. Valid scores, selected for none |
| Naive baseline: value 24 hours ago | PASS | Scored for every target. Selected models beat it by 10% to 43% on the test year |
| RMSE, MAE and R² for each metric | PASS | `RESULTS.md`, generated from the stored run |
| Time-based split | PASS | Train to 13 Nov 2024, validation and test one year each, 45-day gate, 24 h gaps. Tested for overlap |
| No leakage in features | PASS | Future replaced by noise: no feature moves, 9 targets |
| No leakage in fitting or prediction | PASS | Validation and later data replaced by noise: fits and forecasts unchanged for 7 models |
| 24-hour horizon | PASS | 24 hourly values starting one hour after the latest record, in tests and the live run |
| Fetch features from the Feature Store | NOT TESTED | Reads the local store. The Hopsworks path is tested with a stand-in only |
| Models in the Hopsworks Model Registry | NOT TESTED | Local registry works (18 versions stored). Hopsworks push and pull tested with a stand-in only |
| Replace the model only if better on validation data | PASS | Tests: equal challenger refused, better one promoted. Not yet exercised on real data, because no trained rival exists yet |
| Daily training | NOT TESTED | Workflow written and linted. Never run on GitHub |

## Agents

| Requirement | Result | Evidence |
| --- | --- | --- |
| Four agents as nodes in one LangGraph graph | PASS | Windows run: 4 of 4 `ok` |
| Shared state in the Forecast Ledger, kept between runs | PASS | Test passes state between agents through the file alone. The state branch round trip is identical |
| Forecast Agent saves a 24 h forecast for each metric | PASS | 24 rows per run in the ledger. 108 forecast runs, 0 failed |
| Forecast saved to the Hopsworks Feature Store | NOT TESTED | Stand-in only |
| Alert Agent: fixed rules for all six metrics | PASS | Threshold tests for every metric. Real run raised a dry-air warning |
| Alerts for public, sensitive groups, outdoor workers | PASS | Test requires three different messages per hazard |
| Weather Report Agent: daily and after a new alert | PASS | Test covers first, same day, new alert, repeat alert and next day. The real run published for a new dry-air alert |
| Drift Agent: data drift | PASS | PSI and KS on 8 inputs, real run. A shifted series triggers it in tests |
| Drift Agent: model drift | PASS | Live error against usual validation error, real run. It flagged temperature (1.48 against a limit of 1.35) |
| Drift Agent triggers extra training | PASS | Test: one retrain, then held. Workflow step calls the training workflow in the local run |
| Drift Agent alerts the team | NOT TESTED | Opens a GitHub issue. Verified with a stand-in `gh` only |
| LLM writes alerts and reports | NOT TESTED | No Groq key. Every bulletin so far came from the template |
| LLM fallbacks | PASS | Tests: retry, second model, daily budget, wrong numbers rejected, template. The no-key path ran for real |

## Logging

| Requirement | Result | Evidence |
| --- | --- | --- |
| Forecast Ledger with time, metric and forecast | PASS | `forecasts` table |
| LLM log: prompt, response, latency, status | PASS | `llm_calls` table, checked in tests |
| Failure log | PASS | `failure_log` table, filled in tests. No real failures so far |
| Drift log: time, metric, type, score, limit, action | PASS | `drift_events` table, checked in tests and the real run |
| All logs in the Feature Store | NOT TESTED | Copy to Hopsworks tested with a stand-in, including no duplicates |

## Dashboard

| Requirement | Result | Evidence |
| --- | --- | --- |
| 24 h forecasts for all six metrics and the report | PASS | Opened on Windows with real data |
| Agent Activity panel with alerts | PASS | Agents page shows runs and decisions. Alerts are on Today |
| EDA and SHAP | PASS | History and Drivers pages, real data. A label shows when SHAP explains a stand-in model |
| Drift events, metrics and failed calls | PASS | Drift page and Failed calls tab |
| No placeholder data shown as real | PASS | No sample data in shipped code. Empty pages say so. Replayed forecasts, templates and data sources are labelled |
| Runs with only its hosting packages | PASS | Clean environment and an import test. It would have crashed before this audit |
| Deployed and publicly accessible | FAIL | Not deployed: needs the GitHub repository first |

## Analysis and report

| Requirement | Result | Evidence |
| --- | --- | --- |
| EDA on each metric before modelling | PASS | `EDA.md`, six metrics with figures, from real data. The first models were trained before it was written |
| Hazard alerts across all metrics | PASS | See Alert Agent. Quality is weak for AQI: 22% of unhealthy hours caught, 56% with possible alerts |
| Report: sources, imputation, models, issues, agents, alerts, drift, LLM failures | PASS | `REPORT.md` and `RESULTS.md`. LLM failure data waits for a Groq key |

## Automation, launcher and security

| Requirement | Result | Evidence |
| --- | --- | --- |
| Workflow files valid | PASS | YAML parse test and actionlint with no findings, after a syntax error was found and fixed |
| Workflows run on GitHub | NOT TESTED | No repository yet |
| Windows launcher | PASS | Started four times on the target PC. The first two stopped safely because Python 3.14 was not accepted (fixed). The last two ran end to end |
| Dependencies documented | PASS | `DEPENDENCIES.md` |
| Keys kept out of code and history | PASS | History scan: 0 matches. `.env` ignored. Keys removed from logged errors, tested |
| Error handling | PASS | Tests: API retries, short outage, stale data refused, broken model family, failed agent, Hopsworks outage |
| Known vulnerabilities | PASS | pip-audit: 2 in indirect packages. fsspec is held back by the optional Hopsworks client, Pillow has no fix yet |
| Model files load safely | PASS | Files are pickles, so only load a state branch you control. Noted as a limit |

## Submission

| Requirement | Result | Evidence |
| --- | --- | --- |
| Public GitHub repository | FAIL | Not published: GitHub is not connected |
| Dashboard URL | FAIL | Follows deployment |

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

## To reach PASS

1. Connect GitHub and publish the repository. This opens the way to the workflows and deployment.
2. Create free accounts for OpenWeather, AQICN, Groq and Hopsworks, and add the keys as GitHub Secrets.
3. Run both workflows, check the logs, then leave them running for several days to build a live record.
4. Deploy `dashboard/app.py` on Streamlit Community Cloud and add its address to the README.
