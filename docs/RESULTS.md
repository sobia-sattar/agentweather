# Results for Karachi

Generated 2026-12-29T18:10:38Z from training run `train-20261229T180111` by `python -m agentweather results`.

## Data

38,587 hours, 2022-08-05 00:00:00+00:00 to 2026-12-29 18:00:00+00:00. Missing hours: 0. Missing values: {'ozone': 1}. Out of range: {'ozone': 1}.

## Evaluation windows

| Window | From | To | Forecast origins |
| --- | --- | --- | --- |
| train | 2022-08-13T00:00:00Z | 2024-11-13T18:00:00Z | 3950 |
| validation | 2024-11-14T18:00:00Z | 2025-11-13T18:00:00Z | 1245 |
| test | 2025-11-14T18:00:00Z | 2026-11-13T18:00:00Z | 1245 |
| gate | 2026-11-14T18:00:00Z | 2026-12-29T18:00:00Z | 353 |

## Selected models, test window

| Metric | Model | RMSE | MAE | R² | Brier | Best baseline | Gain over best baseline | Gain over 24 h ago | 80% interval holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | random_forest | 9.509 | 6.027 | 0.798 | n/a | persistence | 20.5% | 40.3% | 81% |
| Temperature | ridge | 0.987 | 0.664 | 0.955 | n/a | seasonal_naive | 13.5% | 13.5% | 82% |
| Humidity | ridge | 8.491 | 5.893 | 0.814 | n/a | seasonal_naive | 23.2% | 23.2% | 83% |
| Precipitation | random_forest | 0.161 | 0.022 | -0.010 | n/a | seasonal_naive | 24.3% | 24.3% | 90% |
| UV index | gradient_boosting | 0.442 | 0.170 | 0.970 | n/a | seasonal_naive | 10.3% | 10.3% | 79% |
| Wind speed | gradient_boosting | 2.697 | 2.040 | 0.635 | n/a | seasonal_naive | 20.9% | 20.9% | 82% |
| Wind (west-east) | ridge | 3.701 | 2.712 | 0.742 | n/a | persistence | 22.6% | 22.4% | 84% |
| Wind (south-north) | ridge | 2.900 | 2.175 | 0.749 | n/a | seasonal_naive | 21.8% | 21.8% | 83% |
| Rain probability | random_forest | 0.216 | 0.089 | 0.208 | 0.047 | climatology | 9.8% | 42.8% | n/a |

Wind direction mean absolute error: 17.2° (same hour yesterday: 22.2°).

## All candidates

| Metric | Model | Validation RMSE | Test RMSE | Test MAE | Test R² | Test Brier |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | random_forest (selected) | 9.684 | 9.509 | 6.027 | 0.798 | n/a |
| AQI | gradient_boosting | 9.748 | 9.315 | 5.950 | 0.806 | n/a |
| AQI | ridge | 9.809 | 9.458 | 6.291 | 0.800 | n/a |
| AQI | lstm | 9.855 | 9.515 | 5.784 | 0.797 | n/a |
| AQI | sarimax | 12.394 | 11.587 | 7.743 | 0.699 | n/a |
| AQI | persistence | 12.744 | 11.965 | 7.171 | 0.679 | n/a |
| AQI | seasonal_naive | 16.230 | 15.915 | 10.810 | 0.433 | n/a |
| Temperature | ridge (selected) | 0.998 | 0.987 | 0.664 | 0.955 | n/a |
| Temperature | gradient_boosting | 1.003 | 1.027 | 0.692 | 0.951 | n/a |
| Temperature | random_forest | 1.052 | 1.072 | 0.712 | 0.947 | n/a |
| Temperature | lstm | 1.060 | 1.028 | 0.694 | 0.951 | n/a |
| Temperature | seasonal_naive | 1.116 | 1.140 | 0.750 | 0.940 | n/a |
| Temperature | sarimax | 1.147 | 1.134 | 0.754 | 0.941 | n/a |
| Temperature | persistence | 4.002 | 3.740 | 2.810 | 0.353 | n/a |
| Humidity | ridge (selected) | 9.671 | 8.491 | 5.893 | 0.814 | n/a |
| Humidity | gradient_boosting | 10.111 | 8.638 | 6.052 | 0.807 | n/a |
| Humidity | sarimax | 10.461 | 9.537 | 6.536 | 0.765 | n/a |
| Humidity | lstm | 10.568 | 9.060 | 6.260 | 0.788 | n/a |
| Humidity | random_forest | 10.903 | 9.210 | 6.421 | 0.781 | n/a |
| Humidity | seasonal_naive | 12.539 | 11.051 | 7.238 | 0.685 | n/a |
| Humidity | persistence | 19.932 | 18.896 | 14.220 | 0.079 | n/a |
| Precipitation | random_forest (selected) | 0.444 | 0.161 | 0.022 | -0.010 | n/a |
| Precipitation | lstm | 0.455 | 0.169 | 0.024 | -0.109 | n/a |
| Precipitation | gradient_boosting | 0.455 | 0.163 | 0.022 | -0.037 | n/a |
| Precipitation | sarimax | 0.458 | 0.161 | 0.020 | -0.004 | n/a |
| Precipitation | ridge | 0.474 | 0.165 | 0.030 | -0.056 | n/a |
| Precipitation | seasonal_naive | 0.631 | 0.213 | 0.020 | -0.765 | n/a |
| Precipitation | persistence | 0.657 | 0.164 | 0.017 | -0.048 | n/a |
| UV index | gradient_boosting (selected) | 0.458 | 0.442 | 0.170 | 0.970 | n/a |
| UV index | random_forest | 0.478 | 0.441 | 0.168 | 0.970 | n/a |
| UV index | sarimax | 0.487 | 0.446 | 0.169 | 0.970 | n/a |
| UV index | ridge | 0.498 | 0.442 | 0.196 | 0.970 | n/a |
| UV index | lstm | 0.521 | 0.473 | 0.189 | 0.966 | n/a |
| UV index | seasonal_naive | 0.558 | 0.493 | 0.181 | 0.963 | n/a |
| UV index | persistence | 3.512 | 3.575 | 2.370 | -0.937 | n/a |
| Wind speed | gradient_boosting (selected) | 2.825 | 2.697 | 2.040 | 0.635 | n/a |
| Wind speed | ridge | 2.831 | 2.688 | 2.019 | 0.637 | n/a |
| Wind speed | lstm | 2.900 | 2.766 | 2.102 | 0.616 | n/a |
| Wind speed | random_forest | 2.906 | 2.820 | 2.124 | 0.601 | n/a |
| Wind speed | sarimax | 3.033 | 2.901 | 2.179 | 0.578 | n/a |
| Wind speed | seasonal_naive | 3.496 | 3.411 | 2.556 | 0.416 | n/a |
| Wind speed | persistence | 4.032 | 3.861 | 3.000 | 0.252 | n/a |
| Wind (west-east) | ridge (selected) | 4.110 | 3.701 | 2.712 | 0.742 | n/a |
| Wind (west-east) | lstm | 4.196 | 3.783 | 2.751 | 0.730 | n/a |
| Wind (west-east) | gradient_boosting | 4.203 | 3.608 | 2.643 | 0.755 | n/a |
| Wind (west-east) | random_forest | 4.351 | 3.858 | 2.811 | 0.720 | n/a |
| Wind (west-east) | sarimax | 4.518 | 3.896 | 2.816 | 0.714 | n/a |
| Wind (west-east) | persistence | 5.197 | 4.780 | 3.521 | 0.570 | n/a |
| Wind (west-east) | seasonal_naive | 5.245 | 4.770 | 3.378 | 0.571 | n/a |
| Wind (south-north) | ridge (selected) | 3.226 | 2.900 | 2.175 | 0.749 | n/a |
| Wind (south-north) | gradient_boosting | 3.296 | 2.929 | 2.223 | 0.744 | n/a |
| Wind (south-north) | lstm | 3.376 | 3.073 | 2.347 | 0.718 | n/a |
| Wind (south-north) | random_forest | 3.457 | 3.133 | 2.346 | 0.707 | n/a |
| Wind (south-north) | sarimax | 3.655 | 3.224 | 2.412 | 0.690 | n/a |
| Wind (south-north) | seasonal_naive | 4.035 | 3.710 | 2.728 | 0.589 | n/a |
| Wind (south-north) | persistence | 5.725 | 5.498 | 4.231 | 0.098 | n/a |
| Rain probability | random_forest (selected) | 0.228 | 0.216 | 0.089 | 0.208 | 0.047 |
| Rain probability | lstm | 0.231 | 0.217 | 0.088 | 0.201 | 0.047 |
| Rain probability | logistic | 0.232 | 0.218 | 0.087 | 0.192 | 0.048 |
| Rain probability | gradient_boosting | 0.239 | 0.218 | 0.078 | 0.191 | 0.048 |
| Rain probability | climatology | 0.247 | 0.227 | 0.094 | 0.122 | 0.052 |
| Rain probability | seasonal_naive | 0.298 | 0.285 | 0.081 | -0.385 | 0.081 |
| Rain probability | persistence | 0.305 | 0.299 | 0.089 | -0.520 | 0.089 |

## Alert quality, test window

| Metric | Threshold | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 521 | 115 | 406 | 65 | 0.64 | 0.22 |
| UV index | 8 | 1084 | 790 | 294 | 159 | 0.83 | 0.73 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | 41 | 515 | 433 | 82 | 288 | 0.60 | 0.84 |

Counting 'possible' alerts too (upper end of the 80% interval crosses the threshold):

| Metric | Threshold | Actual hours | Covered | Missed | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 521 | 293 | 228 | 296 | 0.50 | 0.56 |
| UV index | 8 | 1084 | 857 | 227 | 254 | 0.77 | 0.79 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 16 | 0 | 16 | 0 | n/a | 0.00 |
| Heat index | 41 | 515 | 514 | 1 | 2893 | 0.15 | 1.00 |

## Agent performance

| agent | runs | ok | degraded | failed | avg_seconds |
| --- | --- | --- | --- | --- | --- |
| alert | 2 | 2 | 0 | 0 | 0.01 |
| drift | 2 | 2 | 0 | 0 | 0.1 |
| forecast | 108 | 108 | 0 | 0 | 0.76 |
| report | 2 | 2 | 0 | 0 | 0.02 |

## LLM calls

| model | status | calls | example_problem |
| --- | --- | --- | --- |
| none | skipped | 3 | GROQ_API_KEY is not set |

## Service calls

| service | calls | failed |
| --- | --- | --- |
| open-meteo-air | 13 | 0 |
| open-meteo-history | 9 | 0 |
| open-meteo-recent | 4 | 0 |

## Failure log

None recorded.

## Latest drift check

| kind | subject | value | threshold | drifted | action |
| --- | --- | --- | --- | --- | --- |
| data | aqi | 0.384 | 3.099 | 0 | none |
| data | pm2_5 | 0.074 | 1.972 | 0 | none |
| data | temperature | 0.087 | 1.293 | 0 | none |
| data | humidity | 0.22 | 1.059 | 0 | none |
| data | pressure | 0.387 | 2.268 | 0 | none |
| data | cloud_cover | 0.08 | 0.965 | 0 | none |
| data | uv_index | 0.002 | 0.25 | 0 | none |
| data | wind_speed | 0.097 | 0.735 | 0 | none |
| model | aqi | 0.856 | 1.35 | 0 | none |
| model | temperature | 1.478 | 1.35 | 1 | held: models were retrained in the last 20 hours |
| model | humidity | 0.63 | 1.35 | 0 | none |
| model | precipitation | 0.374 | 1.35 | 0 | none |
| model | uv_index | 0.885 | 1.35 | 0 | none |
| model | wind_speed | 1.108 | 1.35 | 0 | none |

## Retraining requests

None recorded.
