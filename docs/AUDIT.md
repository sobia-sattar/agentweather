# Final engineering audit

1 January 2027. Checked against the full 10Pearls brief (due 11 January 2027).

**Verdict: published, deployed and working on real Karachi data, with Hopsworks, OpenWeather and AQICN connected and tested.** GitHub's timers start the hourly and daily jobs, but hourly runs come only every 5 to 8 hours. Also left: Groq, whose role a local model fills.

72 requirements: **70 PASS, 1 FAIL, 1 NOT TESTED**

- PASS: seen working in a real run or an automated test, named in the evidence.
- FAIL: required and not done.
- NOT TESTED: written, but never run for real.

The automated tests use synthetic weather. All accuracy figures come from real data in the GitHub training run of 30 December 2026. A PASS means the requirement is met, not that the model is strong: see the precipitation and AQI alert rows.

## Feature pipeline

| Requirement | Result | Evidence |
| --- | --- | --- |
| Fetch raw weather and pollutant data for the city | PASS | 102 real service calls from GitHub, 0 failures, 38,612 hours |
| OpenWeather API | PASS | Current conditions for Karachi and 37,508 hours of pollution history fetched for real ([hourly run](https://github.com/sobia-sattar/agentweather/actions/runs/52821614514)) |
| AQICN API | PASS | Token accepted and stations queried for real ([service check](https://github.com/sobia-sattar/agentweather/actions/runs/52821222348)). No live reading exists: Karachi's only listed station last reported on 4 March 2025, so AQI comes from CAMS |
| Fuse sources into one record per hour | PASS | Open-Meteo and OpenWeather share one hourly record in real data, 24 columns. AQICN joins when a station within 60 km reports |
| Documented imputation | PASS | REPORT section 2, automated test `test_imputation_uses_only_the_past`. Real data needed 1 fill |
| Time and derived features | PASS | Hour, weekday, month, changes, rolling means, spreads, maxima in `features.py` |
| Store features and observations in Hopsworks | PASS | 38,611 hours of observations and 38,611 of features written, read back and identical ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52812966415)) |
| Hourly job starts by itself | PASS | GitHub's timer started six runs between 20:25 UTC on 30 December and 02:38 UTC on 1 January that ingested data, ran all four agents and published ([latest](https://github.com/sobia-sattar/agentweather/actions/runs/53077062309)). A seventh stopped at once because that hour was already done |
| A new forecast every hour | FAIL | The timer is set four times an hour, but GitHub starts an hourly run only about every 5 to 8 hours. The dashboard shows the age of its forecast |

## Historical backfill

| Requirement | Result | Evidence |
| --- | --- | --- |
| Same pipeline for past dates | PASS | 5 Aug 2022 to 30 Dec 2026, 0 missing hours |
| Targets 1 to 24 hours ahead | PASS | Automated test `test_target_definitions` for all 9 targets |
| Newest 24 hours used for forecasting only | PASS | `Dataset.origins` stops 24 h before the end. Checked by the split test |

## Six metrics: targets and evaluation

| Requirement | Result | Evidence |
| --- | --- | --- |
| AQI | PASS | US AQI (CAMS). Test RMSE 8.25, MAE 4.91, R² 0.85. 48% better than 24 h ago |
| Temperature | PASS | °C at 2 m. RMSE 0.73, MAE 0.50, R² 0.97. 36% better |
| Precipitation, mm | PASS | RMSE 0.15, MAE 0.02, R² -0.03. 32% better than 24 h ago, but no better than a constant. Correctly evaluated, no useful skill at amounts |
| Rain probability | PASS | Chance of at least 0.1 mm in the hour. Brier 0.043: 47% better than 24 h ago |
| Humidity | PASS | % at 2 m. RMSE 5.17, MAE 3.57, R² 0.93. 53% better |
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
| Fetch features from the Feature Store | PASS | The training record names "Hopsworks Feature Store" as its data source ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52823232848)) |
| Models in the Hopsworks Model Registry | PASS | All 9 production models stored. One was downloaded and gave the same forecast ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52812966415)) |
| Replace the model only if better on validation data | PASS | Seen on real data: in the last training two challengers beat production and replaced it, seven were refused ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52823232848)) |
| Daily training | PASS | GitHub's timer started a [run on 1 January 2027](https://github.com/sobia-sattar/agentweather/actions/runs/53123950016) that trained all models on Hopsworks data and replaced one. It came hours late, as the other timers do |

## Agents

| Requirement | Result | Evidence |
| --- | --- | --- |
| Four agents as nodes in one LangGraph graph | PASS | 18 real runs on GitHub: 4 of 4 `ok` every time |
| Shared state in the Forecast Ledger, kept between runs | PASS | The ledger survives between GitHub runs through the `state` branch |
| Forecast Agent saves a 24 h forecast for each metric | PASS | 24 rows per run in the ledger. 71 forecast runs (53 of them replays of past days), 0 failed |
| Forecast saved to the Hopsworks Feature Store | PASS | 1,656 forecast rows read back ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52816638276)) |
| Alert Agent: fixed rules for all six metrics | PASS | Threshold tests for every metric. Real run raised a dry-air warning |
| Alerts for public, sensitive groups, outdoor workers | PASS | Test requires three different messages per hazard |
| Weather Report Agent: daily and after a new alert | PASS | Test covers first, same day, new alert, repeat alert and next day. Both cases seen in real runs |
| Drift Agent: data drift | PASS | PSI and KS on 8 inputs, real run. A shifted series triggers it in tests |
| Drift Agent: model drift | PASS | Live error against usual validation error, real runs. Temperature is above its limit (1.59 against 1.35): 1.42 °C live against 0.89 °C expected |
| Drift Agent triggers extra training | PASS | Real case, nobody involved: a [timed hourly run](https://github.com/sobia-sattar/agentweather/actions/runs/52998106913) found the live temperature error above its limit and started [training](https://github.com/sobia-sattar/agentweather/actions/runs/52999458635), which succeeded. The limit of one per 20 hours held in earlier runs |
| Drift Agent alerts the team | PASS | The agent's own alert opened [issue 2](https://github.com/sobia-sattar/agentweather/issues/2) from a [timed run](https://github.com/sobia-sattar/agentweather/actions/runs/53077062309) on 1 January 2027. It named temperature, which is real, and rain, which was a false alarm (fault 20) |
| LLM writes alerts and reports | PASS | Qwen 2.5 (3B), run on GitHub's machine: 7 accepted answers. The current bulletin and alert are among them ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52821614514)) |
| Groq API | NOT TESTED | Client covered by mocked tests. Never called: sign-up failed on Groq's side three times |
| LLM fallbacks | PASS | Tests: retry, second model, daily budget, wrong numbers and times rejected, template. In real runs four faulty answers were rejected and the template took over |

## Logging

| Requirement | Result | Evidence |
| --- | --- | --- |
| Forecast Ledger with time, metric and forecast | PASS | `forecasts` table |
| LLM log: prompt, response, latency, status | PASS | `llm_calls` table, checked in tests |
| Failure log | PASS | `failure_log` holds the four rejected answers from real runs |
| Drift log: time, metric, type, score, limit, action | PASS | `drift_events` table, checked in tests and the real run |
| All logs in the Feature Store | PASS | 1,840 log rows read back from Hopsworks ([run](https://github.com/sobia-sattar/agentweather/actions/runs/52816638276)) |

## Dashboard

| Requirement | Result | Evidence |
| --- | --- | --- |
| 24 h forecasts for all six metrics and the report | PASS | Live site opened by a fresh anonymous browser |
| Agent Activity panel with alerts | PASS | Agents page shows runs and decisions. Alerts are on Today |
| EDA and SHAP | PASS | History and Drivers pages, real data. A label shows when SHAP explains a stand-in model |
| Drift events, metrics and failed calls | PASS | Drift page and Failed calls tab |
| No placeholder data shown as real | PASS | No sample data in shipped code. Empty pages say so. Replayed forecasts, templates and data sources are labelled |
| Data age and stale warnings | PASS | Every page states the age of observations, forecast and models, and warns when old. Tested with old and fresh data |
| Runs with only its hosting packages | PASS | Clean environment and an import test. It would have crashed before this audit |
| Deployed and publicly accessible | PASS | https://agentweather-pk.streamlit.app. All six pages loaded for a new anonymous visitor, and the Today page showed the numbers of the newest stored forecast ([check](https://github.com/sobia-sattar/agentweather/actions/runs/52829636634)) |

## Analysis and report

| Requirement | Result | Evidence |
| --- | --- | --- |
| EDA on each metric before modelling | PASS | `EDA.md`, six metrics with figures, from real data. The first models were trained before it was written |
| Hazard alerts across all metrics | PASS | See Alert Agent. AQI hours above 150: likely alerts catch 51% with 72% precision, possible ones 68% with 54%. The heavy-rain watch caught 6 of 9 test windows. No hourly rain alert caught an hour above 4 mm |
| Report: sources, imputation, models, issues, agents, alerts, drift, LLM failures | PASS | `REPORT.md` with screenshots, and `RESULTS.md` |

## Automation, launcher and security

| Requirement | Result | Evidence |
| --- | --- | --- |
| Workflow files valid | PASS | YAML parse test and actionlint with no findings, after a syntax error was found and fixed |
| Workflows run on GitHub | PASS | Lint and 137 tests, training, hourly, service check and dashboard check all green on 30 December |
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
17. AQICN's "nearest station" for Karachi was in Ahmedabad, India. Only live stations within 60 km count now.
18. The bulletin check could miss a wrong clock time.
19. The team was not told about real drift when it was first found during a training run. Every retraining is now announced.
20. In a dry month a trace of rain error counted as drift, because the expected error was almost zero. The expected error now has a floor.

## To close the rest

- **Every hour:** GitHub does not guarantee its timers. An outside scheduler that starts the hourly workflow would close this row.
- **Groq (optional):** create a key at https://console.groq.com and add it as `GROQ_API_KEY` under **Settings > Secrets and variables > Actions**.
