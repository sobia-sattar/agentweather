# Results for Karachi

Generated 2026-12-30T11:22:23Z from training run `train-20261230T093054` by `python -m agentweather results`.

## Data

38,604 hours, 2022-08-05 00:00:00+00:00 to 2026-12-30 11:00:00+00:00. Missing hours: 0. Missing values: {'ozone': 1}. Out of range: {'ozone': 1}.

## Evaluation windows

| Window | From | To | Forecast origins |
| --- | --- | --- | --- |
| train | 2022-08-13T00:00:00Z | 2024-11-14T09:00:00Z | 3953 |
| validation | 2024-11-15T09:00:00Z | 2025-11-14T09:00:00Z | 1245 |
| test | 2025-11-15T09:00:00Z | 2026-11-14T09:00:00Z | 1245 |
| gate | 2026-11-15T09:00:00Z | 2026-12-30T09:00:00Z | 353 |

## Selected models, test window

| Metric | Model | RMSE | MAE | R² | Brier | Best baseline | Gain over best baseline | Gain over 24 h ago | 80% interval holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | blend | 8.565 | 5.246 | 0.836 | n/a | persistence | 29.9% | 46.2% | 82% |
| Temperature | blend | 0.737 | 0.502 | 0.975 | n/a | seasonal_naive | 35.4% | 35.4% | 83% |
| Humidity | guided_ridge | 5.183 | 3.584 | 0.931 | n/a | seasonal_naive | 53.1% | 53.1% | 91% |
| Precipitation | guided_boosting | 0.182 | 0.037 | -0.275 | n/a | seasonal_naive | 14.9% | 14.9% | 86% |
| UV index | guided_boosting | 0.409 | 0.159 | 0.975 | n/a | seasonal_naive | 17.1% | 17.1% | 81% |
| Wind speed | blend | 2.190 | 1.635 | 0.759 | n/a | seasonal_naive | 35.9% | 35.9% | 81% |
| Wind (west-east) | blend | 2.704 | 1.970 | 0.862 | n/a | seasonal_naive | 43.4% | 43.4% | 87% |
| Wind (south-north) | blend | 2.310 | 1.723 | 0.841 | n/a | seasonal_naive | 37.7% | 37.7% | 86% |
| Rain probability | blend | 0.208 | 0.086 | 0.261 | 0.043 | climatology | 15.4% | 47.0% | n/a |

Wind direction mean absolute error: 11.9° (same hour yesterday: 22.2°).

## All candidates

| Metric | Model | Validation RMSE | Test RMSE | Test MAE | Test R² | Test Brier |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | blend (selected) | 8.933 | 8.565 | 5.246 | 0.836 | n/a |
| AQI | guided_ridge | 9.349 | 8.664 | 5.447 | 0.832 | n/a |
| AQI | gradient_boosting | 9.563 | 8.855 | 5.608 | 0.824 | n/a |
| AQI | random_forest | 9.591 | 9.239 | 5.753 | 0.809 | n/a |
| AQI | ridge | 9.732 | 9.034 | 5.909 | 0.817 | n/a |
| AQI | lstm | 9.937 | 8.838 | 5.283 | 0.825 | n/a |
| AQI | guided_boosting | 10.002 | 8.849 | 5.390 | 0.825 | n/a |
| AQI | sarimax | 12.063 | 12.153 | 7.633 | 0.669 | n/a |
| AQI | persistence | 12.496 | 12.221 | 7.305 | 0.666 | n/a |
| AQI | seasonal_naive | 16.215 | 15.916 | 10.815 | 0.433 | n/a |
| Temperature | blend (selected) | 0.839 | 0.737 | 0.502 | 0.975 | n/a |
| Temperature | ridge | 0.985 | 0.974 | 0.655 | 0.956 | n/a |
| Temperature | gradient_boosting | 1.008 | 1.007 | 0.675 | 0.953 | n/a |
| Temperature | guided_ridge | 1.033 | 0.628 | 0.451 | 0.982 | n/a |
| Temperature | random_forest | 1.050 | 1.062 | 0.704 | 0.948 | n/a |
| Temperature | lstm | 1.074 | 1.010 | 0.676 | 0.953 | n/a |
| Temperature | guided_boosting | 1.082 | 0.684 | 0.500 | 0.978 | n/a |
| Temperature | seasonal_naive | 1.116 | 1.142 | 0.751 | 0.940 | n/a |
| Temperature | sarimax | 1.137 | 1.034 | 0.691 | 0.950 | n/a |
| Temperature | persistence | 3.992 | 3.725 | 2.798 | 0.357 | n/a |
| Humidity | guided_ridge (selected) | 7.494 | 5.183 | 3.584 | 0.931 | n/a |
| Humidity | blend | 7.974 | 6.219 | 4.379 | 0.900 | n/a |
| Humidity | guided_boosting | 8.220 | 5.590 | 3.929 | 0.919 | n/a |
| Humidity | ridge | 9.641 | 8.464 | 5.850 | 0.815 | n/a |
| Humidity | gradient_boosting | 9.887 | 8.550 | 6.023 | 0.811 | n/a |
| Humidity | lstm | 10.237 | 8.996 | 6.122 | 0.791 | n/a |
| Humidity | sarimax | 10.493 | 9.139 | 6.221 | 0.784 | n/a |
| Humidity | random_forest | 10.791 | 8.987 | 6.243 | 0.791 | n/a |
| Humidity | seasonal_naive | 12.550 | 11.047 | 7.229 | 0.684 | n/a |
| Humidity | persistence | 19.862 | 18.913 | 14.195 | 0.075 | n/a |
| Precipitation | guided_boosting (selected) | 0.428 | 0.182 | 0.037 | -0.275 | n/a |
| Precipitation | blend | 0.432 | 0.162 | 0.039 | -0.016 | n/a |
| Precipitation | random_forest | 0.441 | 0.163 | 0.024 | -0.021 | n/a |
| Precipitation | gradient_boosting | 0.446 | 0.169 | 0.025 | -0.096 | n/a |
| Precipitation | guided_ridge | 0.450 | 0.184 | 0.059 | -0.309 | n/a |
| Precipitation | ridge | 0.457 | 0.164 | 0.032 | -0.039 | n/a |
| Precipitation | sarimax | 0.458 | 0.160 | 0.020 | 0.015 | n/a |
| Precipitation | lstm | 0.462 | 0.163 | 0.024 | -0.026 | n/a |
| Precipitation | seasonal_naive | 0.627 | 0.214 | 0.020 | -0.759 | n/a |
| Precipitation | persistence | 0.633 | 0.169 | 0.019 | -0.099 | n/a |
| UV index | guided_boosting (selected) | 0.458 | 0.409 | 0.159 | 0.975 | n/a |
| UV index | gradient_boosting | 0.462 | 0.436 | 0.166 | 0.971 | n/a |
| UV index | random_forest | 0.480 | 0.431 | 0.163 | 0.972 | n/a |
| UV index | sarimax | 0.489 | 0.453 | 0.175 | 0.969 | n/a |
| UV index | blend | 0.491 | 0.423 | 0.180 | 0.973 | n/a |
| UV index | ridge | 0.499 | 0.439 | 0.191 | 0.971 | n/a |
| UV index | lstm | 0.512 | 0.472 | 0.184 | 0.966 | n/a |
| UV index | guided_ridge | 0.554 | 0.436 | 0.209 | 0.971 | n/a |
| UV index | seasonal_naive | 0.556 | 0.493 | 0.181 | 0.963 | n/a |
| UV index | persistence | 3.504 | 3.577 | 2.371 | -0.941 | n/a |
| Wind speed | blend (selected) | 2.673 | 2.190 | 1.635 | 0.759 | n/a |
| Wind speed | ridge | 2.824 | 2.636 | 1.974 | 0.651 | n/a |
| Wind speed | gradient_boosting | 2.843 | 2.638 | 1.992 | 0.651 | n/a |
| Wind speed | lstm | 2.894 | 2.647 | 2.009 | 0.648 | n/a |
| Wind speed | random_forest | 2.919 | 2.765 | 2.079 | 0.616 | n/a |
| Wind speed | sarimax | 3.032 | 2.812 | 2.108 | 0.603 | n/a |
| Wind speed | seasonal_naive | 3.495 | 3.419 | 2.562 | 0.413 | n/a |
| Wind speed | guided_ridge | 3.601 | 1.922 | 1.419 | 0.815 | n/a |
| Wind speed | persistence | 4.041 | 3.880 | 3.007 | 0.245 | n/a |
| Wind speed | guided_boosting | 4.723 | 2.170 | 1.664 | 0.764 | n/a |
| Wind (west-east) | blend (selected) | 3.358 | 2.704 | 1.970 | 0.862 | n/a |
| Wind (west-east) | lstm | 4.113 | 3.710 | 2.676 | 0.740 | n/a |
| Wind (west-east) | guided_ridge | 4.159 | 2.212 | 1.603 | 0.908 | n/a |
| Wind (west-east) | gradient_boosting | 4.161 | 3.515 | 2.559 | 0.767 | n/a |
| Wind (west-east) | guided_boosting | 4.191 | 2.394 | 1.738 | 0.892 | n/a |
| Wind (west-east) | ridge | 4.225 | 3.633 | 2.656 | 0.751 | n/a |
| Wind (west-east) | random_forest | 4.299 | 3.775 | 2.744 | 0.731 | n/a |
| Wind (west-east) | sarimax | 4.557 | 3.751 | 2.698 | 0.735 | n/a |
| Wind (west-east) | seasonal_naive | 5.247 | 4.776 | 3.383 | 0.570 | n/a |
| Wind (west-east) | persistence | 5.253 | 4.856 | 3.573 | 0.555 | n/a |
| Wind (south-north) | blend (selected) | 2.840 | 2.310 | 1.723 | 0.841 | n/a |
| Wind (south-north) | ridge | 3.242 | 2.862 | 2.133 | 0.755 | n/a |
| Wind (south-north) | gradient_boosting | 3.274 | 2.870 | 2.163 | 0.754 | n/a |
| Wind (south-north) | guided_boosting | 3.278 | 2.116 | 1.578 | 0.866 | n/a |
| Wind (south-north) | lstm | 3.330 | 2.976 | 2.225 | 0.735 | n/a |
| Wind (south-north) | guided_ridge | 3.344 | 2.005 | 1.501 | 0.880 | n/a |
| Wind (south-north) | random_forest | 3.463 | 3.104 | 2.314 | 0.712 | n/a |
| Wind (south-north) | sarimax | 3.595 | 3.028 | 2.256 | 0.726 | n/a |
| Wind (south-north) | seasonal_naive | 4.032 | 3.707 | 2.726 | 0.589 | n/a |
| Wind (south-north) | persistence | 5.726 | 5.442 | 4.209 | 0.115 | n/a |
| Rain probability | blend (selected) | 0.226 | 0.208 | 0.086 | 0.261 | 0.043 |
| Rain probability | random_forest | 0.228 | 0.212 | 0.088 | 0.238 | 0.045 |
| Rain probability | lstm | 0.230 | 0.215 | 0.089 | 0.212 | 0.046 |
| Rain probability | logistic | 0.231 | 0.216 | 0.087 | 0.205 | 0.047 |
| Rain probability | guided_logistic | 0.233 | 0.209 | 0.085 | 0.257 | 0.044 |
| Rain probability | gradient_boosting | 0.239 | 0.212 | 0.078 | 0.234 | 0.045 |
| Rain probability | guided_boosting | 0.245 | 0.206 | 0.072 | 0.281 | 0.042 |
| Rain probability | climatology | 0.248 | 0.227 | 0.099 | 0.127 | 0.051 |
| Rain probability | seasonal_naive | 0.298 | 0.286 | 0.082 | -0.393 | 0.082 |
| Rain probability | persistence | 0.304 | 0.300 | 0.090 | -0.536 | 0.090 |

## Alert quality, test window

| Metric | Threshold | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 519 | 70 | 449 | 27 | 0.72 | 0.13 |
| UV index | 8 | 1076 | 796 | 280 | 116 | 0.87 | 0.74 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | 41 | 516 | 294 | 222 | 92 | 0.76 | 0.57 |

Counting 'possible' alerts too (upper end of the 80% interval crosses the threshold):

| Metric | Threshold | Actual hours | Covered | Missed | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 519 | 262 | 257 | 220 | 0.54 | 0.50 |
| UV index | 8 | 1076 | 867 | 209 | 200 | 0.81 | 0.81 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | 41 | 516 | 505 | 11 | 1678 | 0.23 | 0.98 |

Alerts as issued, with cut-offs chosen on the validation year only:

| Metric | Certainty | Limit | Alert when forecast reaches | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | likely | 151 | 144.21 | 519 | 251 | 268 | 163 | 0.61 | 0.48 |
| AQI | possible | 151 | 140.43 | 519 | 325 | 194 | 297 | 0.52 | 0.63 |
| UV index | likely | 8 | 7.4 | 1076 | 947 | 129 | 336 | 0.74 | 0.88 |
| UV index | possible | 8 | 7.16 | 1076 | 989 | 87 | 460 | 0.68 | 0.92 |
| Wind speed | likely | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | possible | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | likely | 4 | 2.4 | 16 | 2 | 14 | 15 | 0.12 | 0.12 |
| Precipitation | possible | 4 | 2.4 | 16 | 2 | 14 | 15 | 0.12 | 0.12 |
| Heat index | likely | 41 | 40.38 | 516 | 375 | 141 | 175 | 0.68 | 0.73 |
| Heat index | possible | 41 | 39.77 | 516 | 453 | 63 | 321 | 0.59 | 0.88 |

## Agent performance

| agent | runs | ok | degraded | failed | avg_seconds |
| --- | --- | --- | --- | --- | --- |
| alert | 9 | 9 | 0 | 0 | 2.07 |
| drift | 9 | 9 | 0 | 0 | 0.06 |
| forecast | 62 | 62 | 0 | 0 | 0.39 |
| report | 9 | 9 | 0 | 0 | 9.24 |

## LLM calls

| model | status | calls | example_problem |
| --- | --- | --- | --- |
| none | skipped | 8 | GROQ_API_KEY is not set |
| qwen2.5:3b | ok | 2 |  |
| qwen2.5:3b | rejected | 2 | wrong shape: needs a headline and a full bulletin |

## Service calls

| service | calls | failed |
| --- | --- | --- |
| open-meteo-air | 18 | 0 |
| open-meteo-guidance | 13 | 0 |
| open-meteo-history | 9 | 0 |
| open-meteo-recent | 9 | 0 |

## Failure log

| source | name | status | failures | example |
| --- | --- | --- | --- | --- |
| llm | report | rejected | 2 | wrong shape: needs a headline and a full bulletin |

## Latest drift check

| kind | subject | value | threshold | drifted | action |
| --- | --- | --- | --- | --- | --- |
| data | aqi | 0.366 | 3.099 | 0 | none |
| data | pm2_5 | 0.083 | 1.972 | 0 | none |
| data | temperature | 0.102 | 1.293 | 0 | none |
| data | humidity | 0.312 | 1.059 | 0 | none |
| data | pressure | 0.601 | 2.268 | 0 | none |
| data | cloud_cover | 0.091 | 0.965 | 0 | none |
| data | uv_index | 0.002 | 0.25 | 0 | none |
| data | wind_speed | 0.112 | 0.735 | 0 | none |
| model | aqi | 0.803 | 1.35 | 0 | none |
| model | temperature | 1.674 | 1.35 | 1 | held: models were retrained in the last 20 hours |
| model | humidity | 0.802 | 1.35 | 0 | none |
| model | precipitation | 0.355 | 1.35 | 0 | none |
| model | uv_index | 0.955 | 1.35 | 0 | none |
| model | wind_speed | 1.293 | 1.35 | 0 | none |

## Retraining requests

None recorded.
