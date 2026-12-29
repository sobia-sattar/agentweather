# AgentWeather project report

Measured results are in `RESULTS.md`, which `python -m agentweather results` generates from stored runs.

## 1. Data sources

| Source | Used for | Why |
| --- | --- | --- |
| Open-Meteo weather archive and forecast API | Hourly weather, history and recent days | Multi-year hourly history without a key |
| Open-Meteo air quality (CAMS) | US AQI, PM2.5, PM10, ozone, NO2, UV index | Hourly history from August 2022 |
| OpenWeather | Current conditions, stored hourly | Independent reading. Its free plan has no multi-year hourly history |
| AQICN | Current station AQI, stored hourly | Ground station reading. Its API gives current values, not hourly history |

The training truth is therefore model analysis on a grid of roughly 10 km for weather and coarser for air quality, not a station. It can differ from a street-level sensor, especially for AQI. The station readings are kept in the ledger so this gap can be measured later.

## 2. Cleaning and imputation

- Hours are put on a regular UTC index. Duplicates are dropped, and physically impossible values become missing.
- Model inputs are filled from earlier hours only: carried forward up to 3 hours, then the same hour on up to 7 earlier days. Precipitation is never carried forward, because that would invent rain.
- Targets are never filled. Hours without a true value are left out of training and scoring.

## 3. Features and leakage control

Each training row is a forecast origin and a lead time of 1 to 24 hours. Inputs are current values, changes, rolling statistics, the same clock hour on earlier days, sun height, and calendar terms of the target hour. A test replaces everything after the origin with random numbers and checks that no feature moves, for all nine targets.

Tabular models learn a correction to a simple reference (the current AQI, or the same hour yesterday for most other metrics), which is easier than learning the level.

## 4. Models and selection

| Family | Model |
| --- | --- |
| Baseline | Persistence, same hour yesterday, monthly climatology for rain |
| Linear | Ridge, logistic regression |
| Bagged trees | Random forest |
| Boosted trees | Histogram gradient boosting |
| Statistical | SARIMAX (2,0,1)(0,1,1,24) |
| Deep learning | LSTM in PyTorch, 72 hours of history |

Windows run in time order with a 24-hour gap: training, a one-year validation window, a one-year test window, and a 45-day gate. A full year is used so that both the monsoon and the smog season are scored.

1. Candidates are fitted on training data and ranked on validation. Baselines can win, in which case the system uses the baseline.
2. The test window is reported and never used to choose.
3. The winner is refitted on everything before the gate. It replaces the production model only if it beats it on the gate by at least 0.5%. Neither model has seen those days.
4. For rain, no replacement happens when the gate holds fewer than 10 wet hours, since dry weather cannot tell two rain models apart.

Forecast ranges come from validation errors at each lead time. The share of test hours inside them is reported.

## 5. Agents

All agents exchange results through the Forecast Ledger, and every run records latency, attempts, status, decision and errors.

- **Forecast** uses the production model for each metric. If one is missing or fails, that metric falls back to a baseline and the run is marked degraded.
- **Alert** applies fixed thresholds: US EPA categories for AQI, WHO bands for UV, the US NWS heat index, Beaufort levels for wind and intensity classes for rain. The LLM may reword an alert but cannot create, remove or regrade one.
- **Weather Report** asks the LLM for a bulletin from a JSON fact sheet. Every number is then checked against the facts for its unit.
- **Drift** compares the last 14 days with the same season in earlier years (PSI and KS) and live error with the test error for the same time of year. It requests retraining when any metric's live error is 35% above expected, or when three or more inputs drift. One request is allowed per 20 hours.

If the Forecast Agent fails twice, Alert and Report are skipped and Drift still runs.

## 6. LLM failures

Groq retired the Llama 3.3 70B model that many guides use in August 2026, so the system calls `openai/gpt-oss-120b`, then `openai/gpt-oss-20b`. Groq's published limit was 100 requests a day per model in December 2026. Unchanged alerts reuse their wording, and the client stops at 90. When both models fail, or an answer contains a wrong number, a fixed template is published. Every prompt, answer and rejection is stored.

## 7. Issues found while building

| Issue | Fix |
| --- | --- |
| SARIMAX took over 3 minutes per year of forecasts because it refiltered two weeks per origin | One Kalman pass, then project each state. Same values to 14 decimals, about 1 second |
| The fact check accepted "87 degrees" because humidity was 87% | Numbers are checked against facts of the same unit |
| Seasonal change would look like data drift | Same-season reference, with limits calibrated on past fortnights |
| Smog season errors would look like model drift | Expected error is specific to the time of year |
| Hourly data commits would bloat the repository | A `state` branch that always holds one commit |
| A weather API outage stopped the hourly run | Stored data up to 6 hours old is used, older data fails loudly |
| Newest Hopsworks client does not support pandas 3 | pandas is pinned below 3 |

## 8. Limits

- Only past observations feed the models. Adding a numerical weather forecast as an input is the most promising improvement.
- Hourly rain in Karachi is rare. Expect a low R² for rain amount and treat the probability as the useful output.
- SHAP explains the gradient boosting model. Where another model is in production, the dashboard says so.
- GitHub schedules can start late, so an hourly run is not guaranteed on the minute.
- Alerts are automated guidance and not official warnings.
