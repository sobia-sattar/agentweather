# Results for Karachi

Generated 2026-12-30T18:34:01Z from training run `train-20261230T175015` by `python -m agentweather results`.

## Data

38,611 hours, 2022-08-05 00:00:00+00:00 to 2026-12-30 18:00:00+00:00. Missing hours: 0. Missing values: {'ozone': 1}. Out of range: {'ozone': 1}.

## Evaluation windows

| Window | From | To | Forecast origins |
| --- | --- | --- | --- |
| train | 2022-08-13T00:00:00Z | 2024-11-14T17:00:00Z | 3954 |
| validation | 2024-11-15T17:00:00Z | 2025-11-14T17:00:00Z | 1245 |
| test | 2025-11-15T17:00:00Z | 2026-11-14T17:00:00Z | 1245 |
| gate | 2026-11-15T17:00:00Z | 2026-12-30T17:00:00Z | 353 |

## Selected models, test window

| Metric | Model | RMSE | MAE | R² | Brier | Best baseline | Gain over best baseline | Gain over 24 h ago | 80% interval holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend | 8.207 | 4.789 | 0.849 | n/a | persistence | 33.7% | 48.4% | 82% |
| Temperature | blend | 0.736 | 0.502 | 0.975 | n/a | seasonal_naive | 35.5% | 35.5% | 83% |
| Humidity | guided_ridge | 5.201 | 3.594 | 0.930 | n/a | seasonal_naive | 52.9% | 52.9% | 91% |
| Precipitation | rain_blend | 0.151 | 0.021 | -0.026 | n/a | persistence | 55.3% | 29.5% | 86% |
| UV index | gradient_boosting | 0.442 | 0.167 | 0.970 | n/a | seasonal_naive | 10.5% | 10.5% | 79% |
| Wind speed | blend | 2.189 | 1.636 | 0.759 | n/a | seasonal_naive | 36.0% | 36.0% | 81% |
| Wind (west-east) | blend | 2.703 | 1.963 | 0.862 | n/a | persistence | 45.2% | 43.4% | 87% |
| Wind (south-north) | blend | 2.317 | 1.727 | 0.839 | n/a | seasonal_naive | 37.5% | 37.5% | 86% |
| Rain probability | blend | 0.208 | 0.087 | 0.263 | 0.043 | climatology | 15.7% | 47.4% | n/a |

Wind direction mean absolute error: 12.0° (same hour yesterday: 22.2°).

## All candidates

| Metric | Model | Validation RMSE | Test RMSE | Test MAE | Test R² | Test Brier |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend (selected) | 8.621 | 8.207 | 4.789 | 0.849 | n/a |
| AQI | blend | 9.034 | 8.601 | 5.259 | 0.834 | n/a |
| AQI | guided_ridge | 9.427 | 8.688 | 5.479 | 0.831 | n/a |
| AQI | gradient_boosting | 9.537 | 8.827 | 5.524 | 0.825 | n/a |
| AQI | random_forest | 9.718 | 9.284 | 5.777 | 0.807 | n/a |
| AQI | ridge | 9.818 | 9.081 | 5.942 | 0.815 | n/a |
| AQI | guided_boosting | 9.874 | 8.866 | 5.389 | 0.824 | n/a |
| AQI | lstm | 9.970 | 9.028 | 5.372 | 0.817 | n/a |
| AQI | sarimax | 12.094 | 12.161 | 7.601 | 0.669 | n/a |
| AQI | persistence | 12.426 | 12.373 | 7.349 | 0.657 | n/a |
| AQI | seasonal_naive | 16.196 | 15.917 | 10.829 | 0.432 | n/a |
| Temperature | blend (selected) | 0.834 | 0.736 | 0.502 | 0.975 | n/a |
| Temperature | ridge | 0.989 | 0.974 | 0.656 | 0.956 | n/a |
| Temperature | gradient_boosting | 1.002 | 1.003 | 0.674 | 0.953 | n/a |
| Temperature | guided_ridge | 1.029 | 0.629 | 0.452 | 0.982 | n/a |
| Temperature | lstm | 1.033 | 0.988 | 0.667 | 0.955 | n/a |
| Temperature | random_forest | 1.043 | 1.058 | 0.702 | 0.948 | n/a |
| Temperature | guided_boosting | 1.089 | 0.673 | 0.491 | 0.979 | n/a |
| Temperature | seasonal_naive | 1.114 | 1.142 | 0.752 | 0.940 | n/a |
| Temperature | sarimax | 1.135 | 1.039 | 0.692 | 0.950 | n/a |
| Temperature | persistence | 3.984 | 3.723 | 2.800 | 0.358 | n/a |
| Humidity | guided_ridge (selected) | 7.469 | 5.201 | 3.594 | 0.930 | n/a |
| Humidity | blend | 7.982 | 6.251 | 4.409 | 0.899 | n/a |
| Humidity | guided_boosting | 8.173 | 5.600 | 3.937 | 0.919 | n/a |
| Humidity | ridge | 9.631 | 8.507 | 5.891 | 0.813 | n/a |
| Humidity | gradient_boosting | 9.978 | 8.528 | 6.009 | 0.812 | n/a |
| Humidity | sarimax | 10.403 | 9.139 | 6.256 | 0.784 | n/a |
| Humidity | lstm | 10.410 | 8.948 | 6.076 | 0.793 | n/a |
| Humidity | random_forest | 10.820 | 9.031 | 6.270 | 0.789 | n/a |
| Humidity | seasonal_naive | 12.549 | 11.049 | 7.228 | 0.684 | n/a |
| Humidity | persistence | 19.803 | 18.922 | 14.202 | 0.073 | n/a |
| Precipitation | rain_blend (selected) | 0.428 | 0.151 | 0.021 | -0.026 | n/a |
| Precipitation | guided_boosting | 0.430 | 0.171 | 0.036 | -0.322 | n/a |
| Precipitation | blend | 0.436 | 0.154 | 0.039 | -0.071 | n/a |
| Precipitation | random_forest | 0.444 | 0.157 | 0.025 | -0.117 | n/a |
| Precipitation | lstm | 0.445 | 0.154 | 0.023 | -0.062 | n/a |
| Precipitation | guided_ridge | 0.453 | 0.175 | 0.059 | -0.378 | n/a |
| Precipitation | gradient_boosting | 0.458 | 0.166 | 0.027 | -0.241 | n/a |
| Precipitation | sarimax | 0.459 | 0.148 | 0.019 | 0.013 | n/a |
| Precipitation | ridge | 0.465 | 0.154 | 0.033 | -0.075 | n/a |
| Precipitation | persistence | 0.613 | 0.338 | 0.030 | -4.133 | n/a |
| Precipitation | seasonal_naive | 0.632 | 0.214 | 0.021 | -1.065 | n/a |
| UV index | gradient_boosting (selected) | 0.460 | 0.442 | 0.167 | 0.970 | n/a |
| UV index | guided_boosting | 0.466 | 0.410 | 0.160 | 0.974 | n/a |
| UV index | random_forest | 0.475 | 0.434 | 0.164 | 0.971 | n/a |
| UV index | blend | 0.482 | 0.425 | 0.180 | 0.973 | n/a |
| UV index | sarimax | 0.490 | 0.453 | 0.175 | 0.969 | n/a |
| UV index | ridge | 0.494 | 0.439 | 0.191 | 0.971 | n/a |
| UV index | lstm | 0.525 | 0.468 | 0.184 | 0.967 | n/a |
| UV index | guided_ridge | 0.528 | 0.437 | 0.209 | 0.971 | n/a |
| UV index | seasonal_naive | 0.554 | 0.494 | 0.181 | 0.963 | n/a |
| UV index | persistence | 3.499 | 3.565 | 2.361 | -0.928 | n/a |
| Wind speed | blend (selected) | 2.666 | 2.189 | 1.636 | 0.759 | n/a |
| Wind speed | gradient_boosting | 2.838 | 2.643 | 1.999 | 0.649 | n/a |
| Wind speed | ridge | 2.857 | 2.633 | 1.973 | 0.652 | n/a |
| Wind speed | lstm | 2.867 | 2.696 | 2.046 | 0.635 | n/a |
| Wind speed | random_forest | 2.923 | 2.766 | 2.084 | 0.616 | n/a |
| Wind speed | sarimax | 3.040 | 2.798 | 2.098 | 0.607 | n/a |
| Wind speed | seasonal_naive | 3.502 | 3.421 | 2.566 | 0.412 | n/a |
| Wind speed | guided_ridge | 3.578 | 1.923 | 1.421 | 0.814 | n/a |
| Wind speed | persistence | 4.059 | 3.879 | 3.015 | 0.244 | n/a |
| Wind speed | guided_boosting | 5.011 | 2.147 | 1.640 | 0.768 | n/a |
| Wind (west-east) | blend (selected) | 3.320 | 2.703 | 1.963 | 0.862 | n/a |
| Wind (west-east) | ridge | 4.101 | 3.646 | 2.660 | 0.749 | n/a |
| Wind (west-east) | guided_ridge | 4.102 | 2.213 | 1.604 | 0.907 | n/a |
| Wind (west-east) | gradient_boosting | 4.126 | 3.543 | 2.570 | 0.763 | n/a |
| Wind (west-east) | lstm | 4.134 | 3.681 | 2.644 | 0.744 | n/a |
| Wind (west-east) | guided_boosting | 4.200 | 2.404 | 1.749 | 0.891 | n/a |
| Wind (west-east) | random_forest | 4.298 | 3.787 | 2.743 | 0.729 | n/a |
| Wind (west-east) | sarimax | 4.539 | 3.778 | 2.724 | 0.730 | n/a |
| Wind (west-east) | persistence | 5.200 | 4.932 | 3.622 | 0.540 | n/a |
| Wind (west-east) | seasonal_naive | 5.247 | 4.778 | 3.388 | 0.568 | n/a |
| Wind (south-north) | blend (selected) | 2.823 | 2.317 | 1.727 | 0.839 | n/a |
| Wind (south-north) | ridge | 3.224 | 2.866 | 2.135 | 0.754 | n/a |
| Wind (south-north) | gradient_boosting | 3.257 | 2.887 | 2.167 | 0.751 | n/a |
| Wind (south-north) | guided_boosting | 3.296 | 2.106 | 1.573 | 0.867 | n/a |
| Wind (south-north) | guided_ridge | 3.305 | 2.017 | 1.507 | 0.878 | n/a |
| Wind (south-north) | lstm | 3.307 | 2.952 | 2.216 | 0.739 | n/a |
| Wind (south-north) | random_forest | 3.445 | 3.108 | 2.317 | 0.711 | n/a |
| Wind (south-north) | sarimax | 3.567 | 3.047 | 2.264 | 0.722 | n/a |
| Wind (south-north) | seasonal_naive | 4.025 | 3.708 | 2.729 | 0.589 | n/a |
| Wind (south-north) | persistence | 5.657 | 5.473 | 4.207 | 0.104 | n/a |
| Rain probability | blend (selected) | 0.227 | 0.208 | 0.087 | 0.263 | 0.043 |
| Rain probability | random_forest | 0.228 | 0.212 | 0.088 | 0.236 | 0.045 |
| Rain probability | lstm | 0.230 | 0.215 | 0.088 | 0.214 | 0.046 |
| Rain probability | logistic | 0.232 | 0.216 | 0.087 | 0.208 | 0.047 |
| Rain probability | guided_logistic | 0.233 | 0.208 | 0.085 | 0.262 | 0.043 |
| Rain probability | gradient_boosting | 0.239 | 0.213 | 0.079 | 0.227 | 0.046 |
| Rain probability | guided_boosting | 0.244 | 0.206 | 0.071 | 0.279 | 0.042 |
| Rain probability | climatology | 0.249 | 0.227 | 0.099 | 0.126 | 0.051 |
| Rain probability | seasonal_naive | 0.298 | 0.287 | 0.082 | -0.400 | 0.082 |
| Rain probability | persistence | 0.299 | 0.305 | 0.093 | -0.582 | 0.093 |

## Alert quality, test window

| Metric | Threshold | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 519 | 158 | 361 | 24 | 0.87 | 0.30 |
| UV index | 8 | 1069 | 794 | 275 | 146 | 0.84 | 0.74 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 14 | 0 | 14 | 0 | n/a | 0.00 |
| Heat index | 41 | 518 | 304 | 214 | 92 | 0.77 | 0.59 |

Counting 'possible' alerts too (upper end of the 80% interval crosses the threshold):

| Metric | Threshold | Actual hours | Covered | Missed | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 519 | 295 | 224 | 173 | 0.63 | 0.57 |
| UV index | 8 | 1069 | 884 | 185 | 224 | 0.80 | 0.83 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 14 | 0 | 14 | 0 | n/a | 0.00 |
| Heat index | 41 | 518 | 505 | 13 | 1667 | 0.23 | 0.97 |

Alerts as issued, with cut-offs chosen on the validation year only:

| Metric | Certainty | Limit | Alert when forecast reaches | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | likely | 151 | 149.49 | 519 | 218 | 301 | 45 | 0.83 | 0.42 |
| AQI | possible | 151 | 143.45 | 519 | 303 | 216 | 242 | 0.56 | 0.58 |
| UV index | likely | 8 | 7.64 | 1069 | 911 | 158 | 320 | 0.74 | 0.85 |
| UV index | possible | 8 | 7.2 | 1069 | 979 | 90 | 599 | 0.62 | 0.92 |
| Wind speed | likely | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | possible | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | likely | 4 | 2.8 | 14 | 0 | 14 | 0 | n/a | 0.00 |
| Precipitation | possible | 4 | 2.8 | 14 | 0 | 14 | 0 | n/a | 0.00 |
| Heat index | likely | 41 | 40.59 | 518 | 360 | 158 | 142 | 0.72 | 0.69 |
| Heat index | possible | 41 | 39.36 | 518 | 480 | 38 | 464 | 0.51 | 0.93 |

'Likely' alerts by how far ahead they look, same cut-offs:

| Metric | Lead time | Events | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 1 to 6 h | 130 | 96 | 34 | 6 | 0.94 | 0.74 |
| AQI | 7 to 12 h | 130 | 65 | 65 | 12 | 0.84 | 0.50 |
| AQI | 13 to 24 h | 259 | 57 | 202 | 27 | 0.68 | 0.22 |
| AQI | any hour of the next 24 | 72 | 29 | 43 | 1 | 0.97 | 0.40 |
| UV index | 1 to 6 h | 264 | 230 | 34 | 82 | 0.74 | 0.87 |
| UV index | 7 to 12 h | 266 | 226 | 40 | 79 | 0.74 | 0.85 |
| UV index | 13 to 24 h | 539 | 455 | 84 | 159 | 0.74 | 0.84 |
| UV index | any hour of the next 24 | 395 | 332 | 63 | 103 | 0.76 | 0.84 |
| Wind speed | 1 to 6 h | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | 7 to 12 h | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | 13 to 24 h | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | any hour of the next 24 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 1 to 6 h | 2 | 0 | 2 | 0 | n/a | 0.00 |
| Precipitation | 7 to 12 h | 4 | 0 | 4 | 0 | n/a | 0.00 |
| Precipitation | 13 to 24 h | 8 | 0 | 8 | 0 | n/a | 0.00 |
| Precipitation | any hour of the next 24 | 11 | 0 | 11 | 0 | n/a | 0.00 |
| Heat index | 1 to 6 h | 131 | 92 | 39 | 40 | 0.70 | 0.70 |
| Heat index | 7 to 12 h | 130 | 94 | 36 | 36 | 0.72 | 0.72 |
| Heat index | 13 to 24 h | 257 | 174 | 83 | 66 | 0.72 | 0.68 |
| Heat index | any hour of the next 24 | 101 | 69 | 32 | 26 | 0.73 | 0.68 |

Heavy-rain watch: issued for the whole next 24 hours when the published weather forecast adds up to 5.9 mm or more. An event is a 24-hour window with an hour of 4 mm or more. The cut-off comes from validation.

| Window | Events | On separate days | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| validation | 26 | 11 | 25 | 1 | 7 | 0.78 | 0.96 |
| test | 11 | 5 | 8 | 3 | 4 | 0.67 | 0.73 |

## Agent performance

| agent | runs | ok | degraded | failed | avg_seconds |
| --- | --- | --- | --- | --- | --- |
| alert | 15 | 15 | 0 | 0 | 4.62 |
| drift | 15 | 15 | 0 | 0 | 0.1 |
| forecast | 68 | 68 | 0 | 0 | 0.48 |
| report | 15 | 15 | 0 | 0 | 9.31 |

## LLM calls

| model | status | calls | example_problem |
| --- | --- | --- | --- |
| none | skipped | 8 | GROQ_API_KEY is not set |
| qwen2.5:3b | ok | 5 |  |
| qwen2.5:3b | rejected | 4 | wrong shape: needs a headline and a full bulletin |

## Service calls

| service | calls | failed |
| --- | --- | --- |
| open-meteo-air | 24 | 0 |
| open-meteo-guidance | 19 | 0 |
| open-meteo-history | 9 | 0 |
| open-meteo-recent | 15 | 0 |

## Failure log

| source | name | status | failures | example |
| --- | --- | --- | --- | --- |
| llm | report | rejected | 4 | wrong shape: needs a headline and a full bulletin |

## Latest drift check

| kind | subject | value | threshold | drifted | action |
| --- | --- | --- | --- | --- | --- |
| data | aqi | 0.383 | 3.099 | 0 | none |
| data | pm2_5 | 0.084 | 1.972 | 0 | none |
| data | temperature | 0.104 | 1.293 | 0 | none |
| data | humidity | 0.372 | 1.059 | 0 | none |
| data | pressure | 0.914 | 2.268 | 0 | none |
| data | cloud_cover | 0.093 | 0.965 | 0 | none |
| data | uv_index | 0.003 | 0.25 | 0 | none |
| data | wind_speed | 0.144 | 0.735 | 0 | none |
| model | aqi | 0.795 | 1.35 | 0 | none |
| model | temperature | 1.628 | 1.35 | 1 | held: models were retrained in the last 20 hours |
| model | humidity | 0.785 | 1.35 | 0 | none |
| model | precipitation | 0.031 | 1.35 | 0 | none |
| model | uv_index | 0.921 | 1.35 | 0 | none |
| model | wind_speed | 1.249 | 1.35 | 0 | none |

## Retraining requests

None recorded.
