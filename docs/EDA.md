# Exploratory analysis: Karachi

38,611 hourly records, 05 Aug 2022 to 30 Dec 2026, local time. Every number and figure is generated from the stored observations by `python -m agentweather eda`.

## Summary

| Metric | Missing | Mean | SD | 5% | Median | 95% | Max | Skew |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AQI | 0.00% | 92.30 | 30.11 | 62.00 | 83.00 | 156.00 | 300.00 | 1.72 |
| Temperature | 0.00% | 26.48 | 4.73 | 17.10 | 27.30 | 33.00 | 41.60 | -0.66 |
| Precipitation | 0.00% | 0.03 | 0.37 | 0.00 | 0.00 | 0.10 | 19.50 | 26.83 |
| Humidity | 0.00% | 66.25 | 21.25 | 24.00 | 71.00 | 93.00 | 100.00 | -0.71 |
| UV index | 0.00% | 1.61 | 2.55 | 0.00 | 0.00 | 7.40 | 11.80 | 1.58 |
| Wind speed | 0.00% | 13.95 | 6.80 | 4.70 | 12.90 | 26.90 | 46.60 | 0.76 |

## AQI

![AQI](eda/aqi.png)

- Season: highest in Winter (Dec-Feb) (mean 111.28), lowest in Monsoon (Jun-Sep) (79.71).
- Time of day: peaks at 19:00 (99.11), lowest at 10:00 (90.62).
- Memory: correlation is 0.99 with the previous hour and 0.76 with the same hour yesterday. The same hour yesterday is a usable but weak baseline.
- Hazard: 26.9% of hours are above 100 and 7.2% above 150.

## Temperature

![Temperature](eda/temperature.png)

- Season: highest in Monsoon (Jun-Sep) (mean 29.23 °C), lowest in Winter (Dec-Feb) (20.97 °C).
- Time of day: peaks at 14:00 (30.36 °C), lowest at 06:00 (23.39 °C).
- Memory: correlation is 0.98 with the previous hour and 0.97 with the same hour yesterday. The same hour yesterday is a strong baseline.

## Precipitation

![Precipitation](eda/precipitation.png)

- Season: highest in Monsoon (Jun-Sep) (mean 0.08 mm), lowest in Winter (Dec-Feb) (0.00 mm).
- Time of day: peaks at 15:00 (0.05 mm), lowest at 06:00 (0.01 mm).
- Memory: correlation is 0.49 with the previous hour and 0.10 with the same hour yesterday. The same hour yesterday says little, so this metric is hard to predict from its own past.
- Rarity: rain falls in 6.43% of hours. RMSE and R² are dominated by a few storms, so rain probability is modelled as a separate yes/no target.

## Humidity

![Humidity](eda/humidity.png)

- Season: highest in Monsoon (Jun-Sep) (mean 77.66 %), lowest in Winter (Dec-Feb) (51.97 %).
- Time of day: peaks at 06:00 (79.30 %), lowest at 13:00 (48.39 %).
- Memory: correlation is 0.97 with the previous hour and 0.83 with the same hour yesterday. The same hour yesterday is a strong baseline.

## UV index

![UV index](eda/uv_index.png)

- Season: highest in Pre-monsoon (Mar-May) (mean 2.21), lowest in Winter (Dec-Feb) (1.14).
- Time of day: peaks at 12:00 (6.89), lowest at 05:00 (0.00).
- Memory: correlation is 0.93 with the previous hour and 0.98 with the same hour yesterday. The same hour yesterday is a strong baseline.

## Wind speed

![Wind speed](eda/wind_speed.png)

- Season: highest in Monsoon (Jun-Sep) (mean 17.40 km/h), lowest in Winter (Dec-Feb) (10.63 km/h).
- Time of day: peaks at 16:00 (17.87 km/h), lowest at 06:00 (11.95 km/h).
- Memory: correlation is 0.96 with the previous hour and 0.76 with the same hour yesterday. The same hour yesterday is a usable but weak baseline.

## Correlation between metrics

| | AQI | Temperature | Precipitation | Humidity | UV index | Wind speed |
| --- | --- | --- | --- | --- | --- | --- |
| AQI | 1.00 | -0.31 | -0.01 | -0.26 | -0.11 | -0.27 |
| Temperature | -0.31 | 1.00 | 0.02 | -0.00 | 0.48 | 0.40 |
| Precipitation | -0.01 | 0.02 | 1.00 | 0.07 | -0.01 | 0.03 |
| Humidity | -0.26 | -0.00 | 0.07 | 1.00 | -0.38 | 0.05 |
| UV index | -0.11 | 0.48 | -0.01 | -0.38 | 1.00 | 0.26 |
| Wind speed | -0.27 | 0.40 | 0.03 | 0.05 | 0.26 | 1.00 |
