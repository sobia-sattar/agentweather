# Results for Karachi

Generated 2026-12-29T17:53:59Z from training run `train-20261229T173717` by `python -m agentweather results`.

## Data

38,586 hours, 2022-08-05 00:00:00+00:00 to 2026-12-29 17:00:00+00:00. Missing hours: 0. Missing values: {'ozone': 1}. Out of range: {'ozone': 1}.

## Evaluation windows

| Window | From | To | Forecast origins |
| --- | --- | --- | --- |
| train | 2022-08-13T00:00:00Z | 2024-11-13T17:00:00Z | 3950 |
| validation | 2024-11-14T17:00:00Z | 2025-11-13T17:00:00Z | 1245 |
| test | 2025-11-14T17:00:00Z | 2026-11-13T17:00:00Z | 1245 |
| gate | 2026-11-14T17:00:00Z | 2026-12-29T17:00:00Z | 353 |

## Selected models, test window

| Metric | Model | RMSE | MAE | R² | Brier | Best baseline | Gain over best baseline | Gain over 24 h ago | 80% interval holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | random_forest | 9.527 | 6.061 | 0.797 | n/a | persistence | 20.3% | 40.1% | 81% |
| Temperature | ridge | 0.989 | 0.663 | 0.955 | n/a | seasonal_naive | 13.2% | 13.2% | 82% |
| Humidity | ridge | 8.450 | 5.867 | 0.816 | n/a | seasonal_naive | 23.6% | 23.6% | 83% |
| Precipitation | random_forest | 0.156 | 0.022 | -0.007 | n/a | persistence | 1.0% | 25.8% | 90% |
| UV index | gradient_boosting | 0.443 | 0.170 | 0.970 | n/a | seasonal_naive | 10.1% | 10.1% | 79% |
| Wind speed | ridge | 2.677 | 2.016 | 0.640 | n/a | seasonal_naive | 21.5% | 21.5% | 82% |
| Wind (west-east) | ridge | 3.697 | 2.704 | 0.742 | n/a | persistence | 21.1% | 22.4% | 84% |
| Wind (south-north) | ridge | 2.905 | 2.175 | 0.748 | n/a | seasonal_naive | 21.7% | 21.7% | 83% |
| Rain probability | random_forest | 0.215 | 0.089 | 0.212 | 0.046 | climatology | 10.1% | 42.8% | n/a |

Wind direction mean absolute error: 17.2° (same hour yesterday: 22.2°).

## All candidates

| Metric | Model | Validation RMSE | Test RMSE | Test MAE | Test R² | Test Brier |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | random_forest (selected) | 9.743 | 9.527 | 6.061 | 0.797 | n/a |
| AQI | gradient_boosting | 9.829 | 9.327 | 5.987 | 0.805 | n/a |
| AQI | lstm | 9.884 | 9.497 | 5.827 | 0.798 | n/a |
| AQI | ridge | 9.926 | 9.431 | 6.289 | 0.801 | n/a |
| AQI | sarimax | 12.418 | 11.598 | 7.751 | 0.699 | n/a |
| AQI | persistence | 12.949 | 11.949 | 7.161 | 0.680 | n/a |
| AQI | seasonal_naive | 16.229 | 15.915 | 10.812 | 0.432 | n/a |
| Temperature | ridge (selected) | 0.994 | 0.989 | 0.663 | 0.955 | n/a |
| Temperature | gradient_boosting | 1.004 | 1.026 | 0.692 | 0.951 | n/a |
| Temperature | random_forest | 1.052 | 1.069 | 0.711 | 0.947 | n/a |
| Temperature | lstm | 1.052 | 1.016 | 0.687 | 0.952 | n/a |
| Temperature | seasonal_naive | 1.113 | 1.139 | 0.750 | 0.940 | n/a |
| Temperature | sarimax | 1.146 | 1.135 | 0.758 | 0.940 | n/a |
| Temperature | persistence | 4.001 | 3.747 | 2.816 | 0.351 | n/a |
| Humidity | ridge (selected) | 9.673 | 8.450 | 5.867 | 0.816 | n/a |
| Humidity | gradient_boosting | 10.071 | 8.624 | 6.029 | 0.808 | n/a |
| Humidity | sarimax | 10.423 | 9.480 | 6.487 | 0.768 | n/a |
| Humidity | lstm | 10.642 | 9.199 | 6.335 | 0.782 | n/a |
| Humidity | random_forest | 10.928 | 9.206 | 6.415 | 0.781 | n/a |
| Humidity | seasonal_naive | 12.525 | 11.056 | 7.242 | 0.685 | n/a |
| Humidity | persistence | 19.850 | 18.858 | 14.199 | 0.083 | n/a |
| Precipitation | random_forest (selected) | 0.457 | 0.156 | 0.022 | -0.007 | n/a |
| Precipitation | gradient_boosting | 0.465 | 0.158 | 0.022 | -0.036 | n/a |
| Precipitation | lstm | 0.466 | 0.163 | 0.023 | -0.095 | n/a |
| Precipitation | sarimax | 0.467 | 0.156 | 0.020 | -0.004 | n/a |
| Precipitation | ridge | 0.469 | 0.159 | 0.029 | -0.045 | n/a |
| Precipitation | persistence | 0.528 | 0.158 | 0.017 | -0.027 | n/a |
| Precipitation | seasonal_naive | 0.635 | 0.210 | 0.020 | -0.828 | n/a |
| UV index | gradient_boosting (selected) | 0.463 | 0.443 | 0.170 | 0.970 | n/a |
| UV index | random_forest | 0.480 | 0.443 | 0.168 | 0.970 | n/a |
| UV index | sarimax | 0.490 | 0.445 | 0.169 | 0.970 | n/a |
| UV index | ridge | 0.499 | 0.443 | 0.196 | 0.970 | n/a |
| UV index | lstm | 0.527 | 0.471 | 0.188 | 0.966 | n/a |
| UV index | seasonal_naive | 0.558 | 0.493 | 0.181 | 0.963 | n/a |
| UV index | persistence | 3.517 | 3.562 | 2.361 | -0.922 | n/a |
| Wind speed | ridge (selected) | 2.831 | 2.677 | 2.016 | 0.640 | n/a |
| Wind speed | gradient_boosting | 2.833 | 2.689 | 2.034 | 0.637 | n/a |
| Wind speed | lstm | 2.888 | 2.760 | 2.095 | 0.618 | n/a |
| Wind speed | random_forest | 2.910 | 2.811 | 2.119 | 0.604 | n/a |
| Wind speed | sarimax | 3.034 | 2.901 | 2.181 | 0.578 | n/a |
| Wind speed | seasonal_naive | 3.502 | 3.410 | 2.555 | 0.417 | n/a |
| Wind speed | persistence | 4.027 | 3.812 | 2.974 | 0.271 | n/a |
| Wind (west-east) | ridge (selected) | 4.088 | 3.697 | 2.704 | 0.742 | n/a |
| Wind (west-east) | lstm | 4.181 | 3.778 | 2.748 | 0.731 | n/a |
| Wind (west-east) | gradient_boosting | 4.207 | 3.603 | 2.640 | 0.755 | n/a |
| Wind (west-east) | random_forest | 4.356 | 3.841 | 2.794 | 0.722 | n/a |
| Wind (west-east) | sarimax | 4.509 | 3.883 | 2.803 | 0.716 | n/a |
| Wind (west-east) | persistence | 5.153 | 4.688 | 3.458 | 0.586 | n/a |
| Wind (west-east) | seasonal_naive | 5.243 | 4.762 | 3.373 | 0.573 | n/a |
| Wind (south-north) | ridge (selected) | 3.191 | 2.905 | 2.175 | 0.748 | n/a |
| Wind (south-north) | gradient_boosting | 3.302 | 2.936 | 2.227 | 0.743 | n/a |
| Wind (south-north) | lstm | 3.367 | 3.073 | 2.347 | 0.718 | n/a |
| Wind (south-north) | random_forest | 3.466 | 3.139 | 2.350 | 0.706 | n/a |
| Wind (south-north) | sarimax | 3.649 | 3.231 | 2.420 | 0.688 | n/a |
| Wind (south-north) | seasonal_naive | 4.035 | 3.710 | 2.729 | 0.589 | n/a |
| Wind (south-north) | persistence | 5.709 | 5.527 | 4.252 | 0.088 | n/a |
| Rain probability | random_forest (selected) | 0.228 | 0.215 | 0.089 | 0.212 | 0.046 |
| Rain probability | lstm | 0.230 | 0.216 | 0.088 | 0.205 | 0.047 |
| Rain probability | logistic | 0.231 | 0.218 | 0.087 | 0.194 | 0.047 |
| Rain probability | gradient_boosting | 0.239 | 0.218 | 0.078 | 0.192 | 0.047 |
| Rain probability | climatology | 0.247 | 0.227 | 0.094 | 0.123 | 0.052 |
| Rain probability | seasonal_naive | 0.298 | 0.284 | 0.081 | -0.377 | 0.081 |
| Rain probability | persistence | 0.305 | 0.302 | 0.091 | -0.557 | 0.091 |

## Alert quality, test window

| Metric | Threshold | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 521 | 157 | 364 | 46 | 0.77 | 0.30 |
| UV index | 8 | 1088 | 796 | 292 | 148 | 0.84 | 0.73 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 14 | 0 | 14 | 0 | n/a | 0.00 |
| Heat index | 41 | 510 | 411 | 99 | 294 | 0.58 | 0.81 |

## Agent performance

| agent | runs | ok | degraded | failed | avg_seconds |
| --- | --- | --- | --- | --- | --- |
| alert | 1 | 1 | 0 | 0 | 0.01 |
| drift | 1 | 1 | 0 | 0 | 0.09 |
| forecast | 54 | 54 | 0 | 0 | 0.6 |
| report | 1 | 1 | 0 | 0 | 0.01 |

## LLM calls

| model | status | calls | example_problem |
| --- | --- | --- | --- |
| none | skipped | 2 | GROQ_API_KEY is not set |

## Service calls

None recorded.

## Failure log

None recorded.

## Latest drift check

| kind | subject | value | threshold | drifted | action |
| --- | --- | --- | --- | --- | --- |
| data | aqi | 0.387 | 3.099 | 0 | none |
| data | pm2_5 | 0.073 | 1.972 | 0 | none |
| data | temperature | 0.081 | 1.293 | 0 | none |
| data | humidity | 0.213 | 1.059 | 0 | none |
| data | pressure | 0.386 | 2.268 | 0 | none |
| data | cloud_cover | 0.075 | 0.965 | 0 | none |
| data | uv_index | 0.002 | 0.25 | 0 | none |
| data | wind_speed | 0.097 | 0.735 | 0 | none |
| model | aqi | 0.826 | 1.35 | 0 | none |
| model | temperature | 1.473 | 1.35 | 1 | held: models were retrained in the last 20 hours |
| model | humidity | 0.614 | 1.35 | 0 | none |
| model | precipitation | 0.533 | 1.35 | 0 | none |
| model | uv_index | 0.917 | 1.35 | 0 | none |
| model | wind_speed | 1.059 | 1.35 | 0 | none |

## Retraining requests

None recorded.
