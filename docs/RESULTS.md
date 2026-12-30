# Results for Karachi

Generated 2026-12-30T16:48:47Z from training run `train-20261230T162202` by `python -m agentweather results`.

## Data

38,609 hours, 2022-08-05 00:00:00+00:00 to 2026-12-30 16:00:00+00:00. Missing hours: 0. Missing values: {'ozone': 1}. Out of range: {'ozone': 1}.

## Evaluation windows

| Window | From | To | Forecast origins |
| --- | --- | --- | --- |
| train | 2022-08-13T00:00:00Z | 2024-11-14T16:00:00Z | 3954 |
| validation | 2024-11-15T16:00:00Z | 2025-11-14T16:00:00Z | 1245 |
| test | 2025-11-15T16:00:00Z | 2026-11-14T16:00:00Z | 1245 |
| gate | 2026-11-15T16:00:00Z | 2026-12-30T16:00:00Z | 353 |

## Selected models, test window

| Metric | Model | RMSE | MAE | R² | Brier | Best baseline | Gain over best baseline | Gain over 24 h ago | 80% interval holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend | 8.116 | 4.753 | 0.853 | n/a | persistence | 33.6% | 49.0% | 83% |
| Temperature | blend | 0.736 | 0.502 | 0.975 | n/a | seasonal_naive | 35.5% | 35.5% | 83% |
| Humidity | guided_ridge | 5.181 | 3.582 | 0.930 | n/a | seasonal_naive | 53.1% | 53.1% | 91% |
| Precipitation | rain_blend | 0.160 | 0.020 | 0.010 | n/a | seasonal_naive | 24.9% | 24.9% | 86% |
| UV index | gradient_boosting | 0.438 | 0.166 | 0.971 | n/a | seasonal_naive | 11.2% | 11.2% | 79% |
| Wind speed | blend | 2.194 | 1.638 | 0.759 | n/a | seasonal_naive | 35.9% | 35.9% | 81% |
| Wind (west-east) | blend | 2.705 | 1.966 | 0.862 | n/a | seasonal_naive | 43.4% | 43.4% | 87% |
| Wind (south-north) | blend | 2.307 | 1.720 | 0.841 | n/a | seasonal_naive | 37.8% | 37.8% | 86% |
| Rain probability | blend | 0.209 | 0.087 | 0.261 | 0.044 | climatology | 15.4% | 46.9% | n/a |

Wind direction mean absolute error: 12.0° (same hour yesterday: 22.2°).

## All candidates

| Metric | Model | Validation RMSE | Test RMSE | Test MAE | Test R² | Test Brier |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend (selected) | 8.540 | 8.116 | 4.753 | 0.853 | n/a |
| AQI | blend | 8.935 | 8.563 | 5.245 | 0.836 | n/a |
| AQI | guided_ridge | 9.349 | 8.663 | 5.447 | 0.832 | n/a |
| AQI | gradient_boosting | 9.463 | 8.815 | 5.526 | 0.826 | n/a |
| AQI | random_forest | 9.588 | 9.250 | 5.764 | 0.808 | n/a |
| AQI | ridge | 9.731 | 9.034 | 5.910 | 0.817 | n/a |
| AQI | guided_boosting | 9.751 | 8.860 | 5.383 | 0.824 | n/a |
| AQI | lstm | 9.907 | 9.004 | 5.350 | 0.819 | n/a |
| AQI | sarimax | 12.039 | 12.147 | 7.633 | 0.670 | n/a |
| AQI | persistence | 12.496 | 12.222 | 7.307 | 0.666 | n/a |
| AQI | seasonal_naive | 16.211 | 15.918 | 10.819 | 0.433 | n/a |
| Temperature | blend (selected) | 0.836 | 0.736 | 0.502 | 0.975 | n/a |
| Temperature | ridge | 0.985 | 0.974 | 0.655 | 0.956 | n/a |
| Temperature | gradient_boosting | 1.002 | 1.010 | 0.676 | 0.953 | n/a |
| Temperature | guided_ridge | 1.032 | 0.628 | 0.451 | 0.982 | n/a |
| Temperature | lstm | 1.035 | 0.992 | 0.668 | 0.954 | n/a |
| Temperature | random_forest | 1.047 | 1.060 | 0.703 | 0.948 | n/a |
| Temperature | guided_boosting | 1.090 | 0.671 | 0.489 | 0.979 | n/a |
| Temperature | seasonal_naive | 1.116 | 1.142 | 0.752 | 0.940 | n/a |
| Temperature | sarimax | 1.138 | 1.035 | 0.692 | 0.950 | n/a |
| Temperature | persistence | 3.991 | 3.721 | 2.795 | 0.358 | n/a |
| Humidity | guided_ridge (selected) | 7.493 | 5.181 | 3.582 | 0.930 | n/a |
| Humidity | blend | 7.970 | 6.224 | 4.385 | 0.900 | n/a |
| Humidity | guided_boosting | 8.202 | 5.590 | 3.921 | 0.919 | n/a |
| Humidity | ridge | 9.641 | 8.453 | 5.843 | 0.815 | n/a |
| Humidity | gradient_boosting | 9.982 | 8.498 | 5.991 | 0.813 | n/a |
| Humidity | lstm | 10.422 | 8.839 | 6.017 | 0.798 | n/a |
| Humidity | sarimax | 10.464 | 9.124 | 6.208 | 0.784 | n/a |
| Humidity | random_forest | 10.784 | 8.998 | 6.255 | 0.790 | n/a |
| Humidity | seasonal_naive | 12.549 | 11.038 | 7.221 | 0.684 | n/a |
| Humidity | persistence | 19.852 | 18.910 | 14.191 | 0.074 | n/a |
| Precipitation | rain_blend (selected) | 0.425 | 0.160 | 0.020 | 0.010 | n/a |
| Precipitation | guided_boosting | 0.429 | 0.179 | 0.036 | -0.236 | n/a |
| Precipitation | blend | 0.432 | 0.163 | 0.039 | -0.017 | n/a |
| Precipitation | random_forest | 0.442 | 0.163 | 0.024 | -0.025 | n/a |
| Precipitation | lstm | 0.443 | 0.166 | 0.024 | -0.058 | n/a |
| Precipitation | guided_ridge | 0.450 | 0.184 | 0.059 | -0.308 | n/a |
| Precipitation | gradient_boosting | 0.453 | 0.172 | 0.026 | -0.133 | n/a |
| Precipitation | ridge | 0.457 | 0.164 | 0.032 | -0.039 | n/a |
| Precipitation | sarimax | 0.457 | 0.160 | 0.020 | 0.016 | n/a |
| Precipitation | seasonal_naive | 0.627 | 0.214 | 0.020 | -0.757 | n/a |
| Precipitation | persistence | 0.633 | 0.169 | 0.019 | -0.098 | n/a |
| UV index | gradient_boosting (selected) | 0.464 | 0.438 | 0.166 | 0.971 | n/a |
| UV index | guided_boosting | 0.470 | 0.406 | 0.158 | 0.975 | n/a |
| UV index | random_forest | 0.478 | 0.432 | 0.164 | 0.972 | n/a |
| UV index | sarimax | 0.489 | 0.453 | 0.175 | 0.969 | n/a |
| UV index | blend | 0.490 | 0.423 | 0.180 | 0.973 | n/a |
| UV index | ridge | 0.499 | 0.439 | 0.191 | 0.971 | n/a |
| UV index | lstm | 0.525 | 0.467 | 0.184 | 0.967 | n/a |
| UV index | guided_ridge | 0.554 | 0.436 | 0.209 | 0.971 | n/a |
| UV index | seasonal_naive | 0.556 | 0.493 | 0.181 | 0.963 | n/a |
| UV index | persistence | 3.503 | 3.576 | 2.369 | -0.940 | n/a |
| Wind speed | blend (selected) | 2.669 | 2.194 | 1.638 | 0.759 | n/a |
| Wind speed | gradient_boosting | 2.822 | 2.641 | 1.998 | 0.650 | n/a |
| Wind speed | ridge | 2.824 | 2.637 | 1.975 | 0.651 | n/a |
| Wind speed | lstm | 2.872 | 2.692 | 2.047 | 0.637 | n/a |
| Wind speed | random_forest | 2.915 | 2.771 | 2.086 | 0.615 | n/a |
| Wind speed | sarimax | 3.026 | 2.812 | 2.108 | 0.603 | n/a |
| Wind speed | seasonal_naive | 3.495 | 3.421 | 2.564 | 0.413 | n/a |
| Wind speed | guided_ridge | 3.598 | 1.923 | 1.420 | 0.815 | n/a |
| Wind speed | persistence | 4.041 | 3.883 | 3.010 | 0.244 | n/a |
| Wind speed | guided_boosting | 5.012 | 2.145 | 1.638 | 0.769 | n/a |
| Wind (west-east) | blend (selected) | 3.363 | 2.705 | 1.966 | 0.862 | n/a |
| Wind (west-east) | lstm | 4.124 | 3.672 | 2.645 | 0.746 | n/a |
| Wind (west-east) | gradient_boosting | 4.133 | 3.528 | 2.566 | 0.765 | n/a |
| Wind (west-east) | guided_ridge | 4.158 | 2.213 | 1.605 | 0.908 | n/a |
| Wind (west-east) | guided_boosting | 4.208 | 2.406 | 1.749 | 0.891 | n/a |
| Wind (west-east) | ridge | 4.225 | 3.634 | 2.657 | 0.751 | n/a |
| Wind (west-east) | random_forest | 4.305 | 3.777 | 2.737 | 0.731 | n/a |
| Wind (west-east) | sarimax | 4.540 | 3.752 | 2.697 | 0.734 | n/a |
| Wind (west-east) | seasonal_naive | 5.247 | 4.778 | 3.386 | 0.569 | n/a |
| Wind (west-east) | persistence | 5.255 | 4.857 | 3.574 | 0.555 | n/a |
| Wind (south-north) | blend (selected) | 2.834 | 2.307 | 1.720 | 0.841 | n/a |
| Wind (south-north) | ridge | 3.242 | 2.861 | 2.133 | 0.755 | n/a |
| Wind (south-north) | gradient_boosting | 3.275 | 2.866 | 2.155 | 0.754 | n/a |
| Wind (south-north) | guided_boosting | 3.297 | 2.097 | 1.568 | 0.868 | n/a |
| Wind (south-north) | lstm | 3.329 | 2.931 | 2.205 | 0.743 | n/a |
| Wind (south-north) | guided_ridge | 3.343 | 2.006 | 1.501 | 0.880 | n/a |
| Wind (south-north) | random_forest | 3.451 | 3.096 | 2.309 | 0.713 | n/a |
| Wind (south-north) | sarimax | 3.585 | 3.028 | 2.255 | 0.726 | n/a |
| Wind (south-north) | seasonal_naive | 4.031 | 3.707 | 2.726 | 0.589 | n/a |
| Wind (south-north) | persistence | 5.725 | 5.430 | 4.201 | 0.118 | n/a |
| Rain probability | blend (selected) | 0.227 | 0.209 | 0.087 | 0.261 | 0.044 |
| Rain probability | random_forest | 0.228 | 0.212 | 0.088 | 0.238 | 0.045 |
| Rain probability | lstm | 0.230 | 0.215 | 0.088 | 0.215 | 0.046 |
| Rain probability | logistic | 0.231 | 0.217 | 0.087 | 0.204 | 0.047 |
| Rain probability | guided_logistic | 0.233 | 0.209 | 0.086 | 0.257 | 0.044 |
| Rain probability | gradient_boosting | 0.239 | 0.213 | 0.079 | 0.228 | 0.046 |
| Rain probability | guided_boosting | 0.244 | 0.206 | 0.071 | 0.278 | 0.043 |
| Rain probability | climatology | 0.248 | 0.227 | 0.099 | 0.126 | 0.052 |
| Rain probability | seasonal_naive | 0.298 | 0.286 | 0.082 | -0.391 | 0.082 |
| Rain probability | persistence | 0.304 | 0.301 | 0.090 | -0.535 | 0.090 |

## Alert quality, test window

| Metric | Threshold | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 519 | 152 | 367 | 46 | 0.77 | 0.29 |
| UV index | 8 | 1076 | 807 | 269 | 147 | 0.85 | 0.75 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | 41 | 516 | 296 | 220 | 95 | 0.76 | 0.57 |

Counting 'possible' alerts too (upper end of the 80% interval crosses the threshold):

| Metric | Threshold | Actual hours | Covered | Missed | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 519 | 310 | 209 | 221 | 0.58 | 0.60 |
| UV index | 8 | 1076 | 880 | 196 | 221 | 0.80 | 0.82 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | 41 | 516 | 505 | 11 | 1651 | 0.23 | 0.98 |

Alerts as issued, with cut-offs chosen on the validation year only:

| Metric | Certainty | Limit | Alert when forecast reaches | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | likely | 151 | 147.98 | 519 | 234 | 285 | 108 | 0.68 | 0.45 |
| AQI | possible | 151 | 142.69 | 519 | 318 | 201 | 305 | 0.51 | 0.61 |
| UV index | likely | 8 | 7.56 | 1076 | 935 | 141 | 353 | 0.73 | 0.87 |
| UV index | possible | 8 | 7.2 | 1076 | 985 | 91 | 596 | 0.62 | 0.92 |
| Wind speed | likely | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | possible | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | likely | 4 | 2.52 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Precipitation | possible | 4 | 2.52 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | likely | 41 | 40.18 | 516 | 408 | 108 | 215 | 0.65 | 0.79 |
| Heat index | possible | 41 | 39.56 | 516 | 467 | 49 | 384 | 0.55 | 0.91 |

## Agent performance

| agent | runs | ok | degraded | failed | avg_seconds |
| --- | --- | --- | --- | --- | --- |
| alert | 13 | 13 | 0 | 0 | 5.32 |
| drift | 13 | 13 | 0 | 0 | 0.1 |
| forecast | 66 | 66 | 0 | 0 | 0.45 |
| report | 13 | 13 | 0 | 0 | 7.93 |

## LLM calls

| model | status | calls | example_problem |
| --- | --- | --- | --- |
| none | skipped | 8 | GROQ_API_KEY is not set |
| qwen2.5:3b | ok | 5 |  |
| qwen2.5:3b | rejected | 2 | wrong shape: needs a headline and a full bulletin |

## Service calls

| service | calls | failed |
| --- | --- | --- |
| open-meteo-air | 22 | 0 |
| open-meteo-guidance | 17 | 0 |
| open-meteo-history | 9 | 0 |
| open-meteo-recent | 13 | 0 |

## Failure log

| source | name | status | failures | example |
| --- | --- | --- | --- | --- |
| llm | report | rejected | 2 | wrong shape: needs a headline and a full bulletin |

## Latest drift check

| kind | subject | value | threshold | drifted | action |
| --- | --- | --- | --- | --- | --- |
| data | aqi | 0.383 | 3.099 | 0 | none |
| data | pm2_5 | 0.084 | 1.972 | 0 | none |
| data | temperature | 0.105 | 1.293 | 0 | none |
| data | humidity | 0.36 | 1.059 | 0 | none |
| data | pressure | 0.907 | 2.268 | 0 | none |
| data | cloud_cover | 0.09 | 0.965 | 0 | none |
| data | uv_index | 0.003 | 0.25 | 0 | none |
| data | wind_speed | 0.132 | 0.735 | 0 | none |
| model | aqi | 0.804 | 1.35 | 0 | none |
| model | temperature | 1.642 | 1.35 | 1 | held: models were retrained in the last 20 hours |
| model | humidity | 0.794 | 1.35 | 0 | none |
| model | precipitation | 0.031 | 1.35 | 0 | none |
| model | uv_index | 0.934 | 1.35 | 0 | none |
| model | wind_speed | 1.265 | 1.35 | 0 | none |

## Retraining requests

None recorded.
