# Results for Karachi

Generated 2026-12-30T20:06:17Z from training run `train-20261230T193053` by `python -m agentweather results`.

## Data

38,612 hours, 2022-08-05 00:00:00+00:00 to 2026-12-30 19:00:00+00:00. Missing hours: 0. Missing values: {'ozone': 1}. Out of range: {'ozone': 1}.

## Evaluation windows

| Window | From | To | Forecast origins |
| --- | --- | --- | --- |
| train | 2022-08-13T00:00:00Z | 2024-11-14T19:00:00Z | 3955 |
| validation | 2024-11-15T19:00:00Z | 2025-11-14T19:00:00Z | 1245 |
| test | 2025-11-15T19:00:00Z | 2026-11-14T19:00:00Z | 1245 |
| gate | 2026-11-15T19:00:00Z | 2026-12-30T19:00:00Z | 353 |

## Selected models, test window

| Metric | Model | RMSE | MAE | R² | Brier | Best baseline | Gain over best baseline | Gain over 24 h ago | 80% interval holds |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend | 8.245 | 4.911 | 0.847 | n/a | persistence | 32.7% | 48.2% | 82% |
| Temperature | blend | 0.733 | 0.499 | 0.975 | n/a | seasonal_naive | 35.7% | 35.7% | 83% |
| Humidity | guided_ridge | 5.167 | 3.574 | 0.931 | n/a | seasonal_naive | 53.2% | 53.2% | 91% |
| Precipitation | rain_blend | 0.145 | 0.022 | -0.029 | n/a | persistence | 16.7% | 32.3% | 86% |
| UV index | gradient_boosting | 0.440 | 0.168 | 0.971 | n/a | seasonal_naive | 11.3% | 11.3% | 79% |
| Wind speed | blend | 2.192 | 1.635 | 0.759 | n/a | seasonal_naive | 35.8% | 35.8% | 80% |
| Wind (west-east) | blend | 2.693 | 1.952 | 0.863 | n/a | persistence | 44.0% | 43.5% | 87% |
| Wind (south-north) | blend | 2.307 | 1.723 | 0.841 | n/a | seasonal_naive | 37.8% | 37.8% | 86% |
| Rain probability | blend | 0.208 | 0.089 | 0.267 | 0.043 | climatology | 15.8% | 47.0% | n/a |

Wind direction mean absolute error: 12.0° (same hour yesterday: 22.1°).

## All candidates

| Metric | Model | Validation RMSE | Test RMSE | Test MAE | Test R² | Test Brier |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend (selected) | 8.577 | 8.245 | 4.911 | 0.847 | n/a |
| AQI | blend | 9.056 | 8.641 | 5.360 | 0.832 | n/a |
| AQI | guided_ridge | 9.411 | 8.656 | 5.513 | 0.832 | n/a |
| AQI | gradient_boosting | 9.571 | 8.927 | 5.694 | 0.821 | n/a |
| AQI | random_forest | 9.780 | 9.351 | 5.842 | 0.804 | n/a |
| AQI | lstm | 9.809 | 8.673 | 5.271 | 0.831 | n/a |
| AQI | ridge | 9.893 | 9.091 | 5.966 | 0.814 | n/a |
| AQI | guided_boosting | 9.928 | 8.919 | 5.532 | 0.821 | n/a |
| AQI | sarimax | 12.141 | 12.120 | 7.568 | 0.670 | n/a |
| AQI | persistence | 12.678 | 12.242 | 7.266 | 0.664 | n/a |
| AQI | seasonal_naive | 16.191 | 15.914 | 10.833 | 0.432 | n/a |
| Temperature | blend (selected) | 0.842 | 0.733 | 0.499 | 0.975 | n/a |
| Temperature | gradient_boosting | 0.994 | 1.012 | 0.679 | 0.953 | n/a |
| Temperature | ridge | 0.997 | 0.985 | 0.660 | 0.955 | n/a |
| Temperature | random_forest | 1.039 | 1.057 | 0.703 | 0.948 | n/a |
| Temperature | guided_ridge | 1.042 | 0.623 | 0.446 | 0.982 | n/a |
| Temperature | lstm | 1.044 | 0.962 | 0.646 | 0.957 | n/a |
| Temperature | guided_boosting | 1.078 | 0.635 | 0.462 | 0.981 | n/a |
| Temperature | seasonal_naive | 1.110 | 1.140 | 0.751 | 0.940 | n/a |
| Temperature | sarimax | 1.134 | 1.048 | 0.698 | 0.949 | n/a |
| Temperature | persistence | 3.992 | 3.731 | 2.802 | 0.355 | n/a |
| Humidity | guided_ridge (selected) | 7.570 | 5.167 | 3.574 | 0.931 | n/a |
| Humidity | blend | 8.057 | 6.244 | 4.415 | 0.899 | n/a |
| Humidity | guided_boosting | 8.127 | 5.585 | 3.921 | 0.919 | n/a |
| Humidity | ridge | 9.654 | 8.471 | 5.892 | 0.814 | n/a |
| Humidity | gradient_boosting | 10.052 | 8.385 | 5.933 | 0.818 | n/a |
| Humidity | lstm | 10.079 | 8.733 | 5.993 | 0.802 | n/a |
| Humidity | sarimax | 10.374 | 8.981 | 6.137 | 0.791 | n/a |
| Humidity | random_forest | 10.903 | 9.090 | 6.316 | 0.786 | n/a |
| Humidity | seasonal_naive | 12.524 | 11.047 | 7.231 | 0.684 | n/a |
| Humidity | persistence | 19.827 | 18.898 | 14.198 | 0.075 | n/a |
| Precipitation | rain_blend (selected) | 0.440 | 0.145 | 0.022 | -0.029 | n/a |
| Precipitation | guided_boosting | 0.441 | 0.169 | 0.036 | -0.411 | n/a |
| Precipitation | blend | 0.449 | 0.148 | 0.040 | -0.082 | n/a |
| Precipitation | random_forest | 0.453 | 0.148 | 0.025 | -0.081 | n/a |
| Precipitation | lstm | 0.454 | 0.143 | 0.022 | -0.014 | n/a |
| Precipitation | gradient_boosting | 0.460 | 0.163 | 0.028 | -0.315 | n/a |
| Precipitation | guided_ridge | 0.464 | 0.172 | 0.061 | -0.452 | n/a |
| Precipitation | sarimax | 0.468 | 0.143 | 0.019 | -0.005 | n/a |
| Precipitation | ridge | 0.471 | 0.149 | 0.035 | -0.090 | n/a |
| Precipitation | persistence | 0.587 | 0.173 | 0.020 | -0.482 | n/a |
| Precipitation | seasonal_naive | 0.627 | 0.214 | 0.020 | -1.247 | n/a |
| UV index | gradient_boosting (selected) | 0.462 | 0.440 | 0.168 | 0.971 | n/a |
| UV index | guided_boosting | 0.463 | 0.411 | 0.161 | 0.974 | n/a |
| UV index | random_forest | 0.476 | 0.435 | 0.164 | 0.971 | n/a |
| UV index | blend | 0.484 | 0.426 | 0.183 | 0.973 | n/a |
| UV index | sarimax | 0.489 | 0.454 | 0.176 | 0.969 | n/a |
| UV index | ridge | 0.493 | 0.441 | 0.197 | 0.971 | n/a |
| UV index | lstm | 0.521 | 0.480 | 0.187 | 0.965 | n/a |
| UV index | guided_ridge | 0.537 | 0.438 | 0.214 | 0.971 | n/a |
| UV index | seasonal_naive | 0.554 | 0.496 | 0.181 | 0.963 | n/a |
| UV index | persistence | 3.511 | 3.563 | 2.361 | -0.924 | n/a |
| Wind speed | blend (selected) | 2.640 | 2.192 | 1.635 | 0.759 | n/a |
| Wind speed | ridge | 2.812 | 2.644 | 1.981 | 0.649 | n/a |
| Wind speed | gradient_boosting | 2.871 | 2.653 | 2.000 | 0.646 | n/a |
| Wind speed | lstm | 2.893 | 2.705 | 2.041 | 0.632 | n/a |
| Wind speed | random_forest | 2.922 | 2.767 | 2.077 | 0.615 | n/a |
| Wind speed | sarimax | 3.020 | 2.801 | 2.095 | 0.606 | n/a |
| Wind speed | seasonal_naive | 3.513 | 3.415 | 2.562 | 0.414 | n/a |
| Wind speed | guided_ridge | 3.541 | 1.919 | 1.419 | 0.815 | n/a |
| Wind speed | persistence | 4.031 | 3.816 | 2.966 | 0.268 | n/a |
| Wind speed | guided_boosting | 4.624 | 2.022 | 1.541 | 0.795 | n/a |
| Wind (west-east) | blend (selected) | 3.309 | 2.693 | 1.952 | 0.863 | n/a |
| Wind (west-east) | guided_boosting | 4.026 | 2.346 | 1.720 | 0.896 | n/a |
| Wind (west-east) | guided_ridge | 4.111 | 2.187 | 1.578 | 0.909 | n/a |
| Wind (west-east) | lstm | 4.139 | 3.623 | 2.600 | 0.751 | n/a |
| Wind (west-east) | gradient_boosting | 4.199 | 3.561 | 2.577 | 0.760 | n/a |
| Wind (west-east) | ridge | 4.207 | 3.633 | 2.643 | 0.750 | n/a |
| Wind (west-east) | random_forest | 4.286 | 3.769 | 2.728 | 0.731 | n/a |
| Wind (west-east) | sarimax | 4.530 | 3.734 | 2.678 | 0.736 | n/a |
| Wind (west-east) | persistence | 5.144 | 4.811 | 3.516 | 0.562 | n/a |
| Wind (west-east) | seasonal_naive | 5.238 | 4.767 | 3.380 | 0.569 | n/a |
| Wind (south-north) | blend (selected) | 2.820 | 2.307 | 1.723 | 0.841 | n/a |
| Wind (south-north) | guided_boosting | 3.193 | 2.052 | 1.524 | 0.874 | n/a |
| Wind (south-north) | ridge | 3.258 | 2.863 | 2.135 | 0.754 | n/a |
| Wind (south-north) | guided_ridge | 3.280 | 1.998 | 1.494 | 0.880 | n/a |
| Wind (south-north) | gradient_boosting | 3.302 | 2.876 | 2.166 | 0.752 | n/a |
| Wind (south-north) | lstm | 3.316 | 2.918 | 2.190 | 0.745 | n/a |
| Wind (south-north) | random_forest | 3.448 | 3.105 | 2.313 | 0.711 | n/a |
| Wind (south-north) | sarimax | 3.576 | 3.053 | 2.274 | 0.721 | n/a |
| Wind (south-north) | seasonal_naive | 4.022 | 3.708 | 2.729 | 0.588 | n/a |
| Wind (south-north) | persistence | 5.674 | 5.463 | 4.212 | 0.106 | n/a |
| Rain probability | blend (selected) | 0.226 | 0.208 | 0.089 | 0.267 | 0.043 |
| Rain probability | random_forest | 0.229 | 0.212 | 0.093 | 0.237 | 0.045 |
| Rain probability | lstm | 0.230 | 0.217 | 0.090 | 0.202 | 0.047 |
| Rain probability | logistic | 0.231 | 0.216 | 0.088 | 0.215 | 0.046 |
| Rain probability | guided_logistic | 0.233 | 0.208 | 0.085 | 0.266 | 0.043 |
| Rain probability | gradient_boosting | 0.239 | 0.212 | 0.080 | 0.238 | 0.045 |
| Rain probability | guided_boosting | 0.241 | 0.207 | 0.071 | 0.273 | 0.043 |
| Rain probability | climatology | 0.248 | 0.227 | 0.099 | 0.129 | 0.052 |
| Rain probability | seasonal_naive | 0.298 | 0.286 | 0.082 | -0.384 | 0.082 |
| Rain probability | persistence | 0.307 | 0.299 | 0.089 | -0.511 | 0.089 |

## Alert quality, test window

| Metric | Threshold | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 523 | 173 | 350 | 39 | 0.82 | 0.33 |
| UV index | 8 | 1074 | 783 | 291 | 139 | 0.85 | 0.73 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 12 | 0 | 12 | 0 | n/a | 0.00 |
| Heat index | 41 | 514 | 292 | 222 | 88 | 0.77 | 0.57 |

Counting 'possible' alerts too (upper end of the 80% interval crosses the threshold):

| Metric | Threshold | Actual hours | Covered | Missed | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 151 | 523 | 319 | 204 | 199 | 0.62 | 0.61 |
| UV index | 8 | 1074 | 859 | 215 | 227 | 0.79 | 0.80 |
| Wind speed | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 4 | 12 | 0 | 12 | 0 | n/a | 0.00 |
| Heat index | 41 | 514 | 505 | 9 | 1713 | 0.23 | 0.98 |

Alerts as issued, with cut-offs chosen on the validation year only:

| Metric | Certainty | Limit | Alert when forecast reaches | Actual hours | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | likely | 151 | 147.98 | 523 | 267 | 256 | 105 | 0.72 | 0.51 |
| AQI | possible | 151 | 142.69 | 523 | 355 | 168 | 299 | 0.54 | 0.68 |
| UV index | likely | 8 | 7.56 | 1074 | 917 | 157 | 321 | 0.74 | 0.85 |
| UV index | possible | 8 | 7.4 | 1074 | 944 | 130 | 424 | 0.69 | 0.88 |
| Wind speed | likely | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | possible | 50 | 50 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | likely | 4 | 2.4 | 12 | 1 | 11 | 0 | 1.00 | 0.08 |
| Precipitation | possible | 4 | 2.4 | 12 | 1 | 11 | 0 | 1.00 | 0.08 |
| Heat index | likely | 41 | 40.18 | 514 | 401 | 113 | 205 | 0.66 | 0.78 |
| Heat index | possible | 41 | 39.36 | 514 | 479 | 35 | 461 | 0.51 | 0.93 |

'Likely' alerts by how far ahead they look, same cut-offs:

| Metric | Lead time | Events | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 1 to 6 h | 132 | 109 | 23 | 30 | 0.78 | 0.83 |
| AQI | 7 to 12 h | 131 | 74 | 57 | 20 | 0.79 | 0.56 |
| AQI | 13 to 24 h | 260 | 84 | 176 | 55 | 0.60 | 0.32 |
| AQI | any hour of the next 24 | 71 | 30 | 41 | 2 | 0.94 | 0.42 |
| UV index | 1 to 6 h | 274 | 232 | 42 | 74 | 0.76 | 0.85 |
| UV index | 7 to 12 h | 270 | 230 | 40 | 85 | 0.73 | 0.85 |
| UV index | 13 to 24 h | 530 | 455 | 75 | 162 | 0.74 | 0.86 |
| UV index | any hour of the next 24 | 401 | 339 | 62 | 101 | 0.77 | 0.85 |
| Wind speed | 1 to 6 h | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | 7 to 12 h | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | 13 to 24 h | 0 | 0 | 0 | 0 | n/a | n/a |
| Wind speed | any hour of the next 24 | 0 | 0 | 0 | 0 | n/a | n/a |
| Precipitation | 1 to 6 h | 4 | 1 | 3 | 0 | 1.00 | 0.25 |
| Precipitation | 7 to 12 h | 2 | 0 | 2 | 0 | n/a | 0.00 |
| Precipitation | 13 to 24 h | 6 | 0 | 6 | 0 | n/a | 0.00 |
| Precipitation | any hour of the next 24 | 9 | 1 | 8 | 0 | 1.00 | 0.11 |
| Heat index | 1 to 6 h | 129 | 100 | 29 | 51 | 0.66 | 0.78 |
| Heat index | 7 to 12 h | 124 | 100 | 24 | 53 | 0.65 | 0.81 |
| Heat index | 13 to 24 h | 261 | 201 | 60 | 101 | 0.67 | 0.77 |
| Heat index | any hour of the next 24 | 97 | 73 | 24 | 38 | 0.66 | 0.75 |

Heavy-rain watch: issued for the whole next 24 hours when the published weather forecast adds up to 8.0 mm or more. An event is a 24-hour window with an hour of 4 mm or more. The cut-off comes from validation.

| Window | Events | On separate days | Hits | Misses | False alarms | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| validation | 25 | 9 | 22 | 3 | 6 | 0.79 | 0.88 |
| test | 9 | 5 | 6 | 3 | 2 | 0.75 | 0.67 |

## Agent performance

| agent | runs | ok | degraded | failed | avg_seconds |
| --- | --- | --- | --- | --- | --- |
| alert | 18 | 18 | 0 | 0 | 4.9 |
| drift | 18 | 18 | 0 | 0 | 0.09 |
| forecast | 71 | 71 | 0 | 0 | 0.52 |
| report | 18 | 18 | 0 | 0 | 8.94 |

## LLM calls

| model | status | calls | example_problem |
| --- | --- | --- | --- |
| none | skipped | 8 | GROQ_API_KEY is not set |
| qwen2.5:3b | ok | 7 |  |
| qwen2.5:3b | rejected | 4 | wrong shape: needs a headline and a full bulletin |

## Service calls

| service | calls | failed |
| --- | --- | --- |
| aqicn | 8 | 0 |
| open-meteo-air | 27 | 0 |
| open-meteo-guidance | 22 | 0 |
| open-meteo-history | 9 | 0 |
| open-meteo-recent | 18 | 0 |
| openweather | 5 | 0 |
| openweather-air | 13 | 0 |

## Failure log

| source | name | status | failures | example |
| --- | --- | --- | --- | --- |
| llm | report | rejected | 4 | wrong shape: needs a headline and a full bulletin |

## Latest drift check

| kind | subject | value | threshold | drifted | action |
| --- | --- | --- | --- | --- | --- |
| data | aqi | 0.383 | 3.099 | 0 | none |
| data | pm2_5 | 0.086 | 1.972 | 0 | none |
| data | temperature | 0.104 | 1.293 | 0 | none |
| data | humidity | 0.379 | 1.059 | 0 | none |
| data | pressure | 0.925 | 2.268 | 0 | none |
| data | cloud_cover | 0.095 | 0.965 | 0 | none |
| data | uv_index | 0.003 | 0.25 | 0 | none |
| data | wind_speed | 0.151 | 0.735 | 0 | none |
| model | aqi | 0.788 | 1.35 | 0 | none |
| model | temperature | 1.65 | 1.35 | 1 | held: models were retrained in the last 20 hours |
| model | humidity | 0.783 | 1.35 | 0 | none |
| model | precipitation | 0.031 | 1.35 | 0 | none |
| model | uv_index | 0.913 | 1.35 | 0 | none |
| model | wind_speed | 1.239 | 1.35 | 0 | none |

## Retraining requests

None recorded.
