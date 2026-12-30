# Dependencies

## System

| Need | Notes |
| --- | --- |
| Windows 10 or 11, Linux or macOS | The launcher is for Windows. macOS is untested |
| Python 3.11 to 3.14 | Tested on 3.12 (Linux) and 3.14 (Windows, Linux). 3.15 fails: pandas 2 has no build for it |
| About 3 GB free disk | Mostly PyTorch |
| Internet | PyPI, `*.open-meteo.com`, and each service you add a key for |
| Git | Only to publish the repository |
| Port 8501 | The local dashboard |

## Python packages

`requirements.txt` sets allowed ranges. This is the Linux test environment:

| Package | Tested version | Used for |
| --- | --- | --- |
| numpy | 2.4.6 | Arrays |
| pandas | 2.3.3 | Tables and time series |
| scipy | 1.18.1 | KS test |
| scikit-learn | 1.10.0 | Ridge, logistic, random forest, gradient boosting |
| statsmodels | 0.15.0 | SARIMAX |
| torch | 2.16.0 | LSTM |
| shap | 0.54.1 | Explanations |
| langgraph | 1.3.6 | Agent graph |
| pyarrow | 26.0.1 | Parquet feature store |
| joblib | 1.6.0 | Model files |
| requests | 2.34.2 | API and LLM calls |
| python-dotenv | 1.2.5 | Reads .env |
| PyYAML | 6.0.5 | Reads config.yaml |
| streamlit | 1.69.0 | Dashboard |
| plotly | 7.3.0 | Dashboard charts |
| matplotlib | 3.11.2 | EDA figures |
| pytest | 9.2.0 | Tests |
| hopsworks[python] | 5.3.2 | Feature store and registry, needed only with a Hopsworks key |

The hosted dashboard installs only `dashboard/requirements.txt` (no ML frameworks).

## Services

| Service | Key | Needed for |
| --- | --- | --- |
| Open-Meteo | None | Hourly history, recent hours and archived weather-model forecasts |
| OpenWeather | `OPENWEATHER_API_KEY` | Current conditions, pollutant history |
| AQICN | `AQICN_TOKEN` | Station AQI |
| Groq | `GROQ_API_KEY` | Alert and report wording |
| Ollama with `qwen2.5:3b` | None | Alert and report wording without Groq. The GitHub jobs install it (about 2 GB) |
| Hopsworks | `HOPSWORKS_API_KEY`, `HOPSWORKS_PROJECT` | Feature Store and Model Registry |
| GitHub Actions | Built-in token | Automation. The dashboard check also installs Playwright |
| Streamlit Community Cloud | GitHub sign-in | Public dashboard |
