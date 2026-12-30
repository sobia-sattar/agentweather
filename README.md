# AgentWeather

**Live dashboard: https://agentweather-pk.streamlit.app**

24-hour forecasts of AQI, temperature, precipitation and rain probability, humidity, UV index, and wind speed and direction for Karachi, produced by trained models and run by four LangGraph agents.

![Dashboard](docs/screenshots/today.png)

## Results on a full unseen year

<!-- results: written by `python -m agentweather results` -->
| Metric | Model | RMSE | MAE | R² | Error below the same hour yesterday |
| --- | --- | --- | --- | --- | --- |
| AQI | aqi_blend | 8.24 | 4.91 | 0.85 | 48% |
| Temperature | blend | 0.73 | 0.50 | 0.98 | 36% |
| Humidity | guided_ridge | 5.17 | 3.57 | 0.93 | 53% |
| Precipitation | rain_blend | 0.14 | 0.02 | -0.03 | 32% |
| UV index | gradient_boosting | 0.44 | 0.17 | 0.97 | 11% |
| Wind speed | blend | 2.19 | 1.64 | 0.76 | 36% |
| Rain probability | blend | Brier 0.043 | 0.09 | 0.27 | 47% |
| Wind direction | blend of components | n/a | 12° | n/a | 46% |

Test period 2025-11-15 to 2026-11-14, not used to choose models or cut-offs. Training run `train-20261230T193053`.
<!-- /results -->

Two honest limits: rain **amounts** have no useful skill (use the probability and the 24-hour heavy-rain watch), and AQI alerts are reliable up to about 12 hours ahead, not a full day. Details are in the [report](docs/REPORT.md).

## How it works

```mermaid
flowchart LR
  OM[Open-Meteo<br>history, recent, forecasts] --> Q[Quality checks<br>and imputation]
  OW[OpenWeather] --> Q
  AQ[AQICN] --> Q
  Q --> FS[(Feature Store<br>Hopsworks + Parquet)]
  FS --> T[Daily training<br>validation and gate]
  T --> MR[(Model Registry<br>Hopsworks + local)]
  MR --> F[Forecast Agent]
  FS --> F
  subgraph agents ["LangGraph, every hour"]
    F --> A[Alert Agent] --> R[Weather Report Agent] --> D[Drift Agent]
  end
  F & A & R & D <--> L[(Forecast Ledger)]
  D -- drift --> T
  D -- drift --> G[GitHub issue to the team]
  L --> UI[Streamlit dashboard]
```

**Built with** Python, scikit-learn, PyTorch, statsmodels, SHAP, LangGraph, Hopsworks, Groq or a local Qwen model through Ollama, GitHub Actions, Streamlit and Plotly.

| Part | Where |
| --- | --- |
| API clients, retries, call log | `agentweather/sources.py`, `http.py` |
| Validation and causal imputation | `agentweather/quality.py` |
| Features and feature store | `agentweather/features.py`, `store.py` |
| Ridge, logistic, random forest, gradient boosting, SARIMAX, LSTM, baselines | `agentweather/models/` |
| Selection, champion gate, registry | `agentweather/training.py`, `registry.py` |
| Four agents and the graph | `agentweather/agents/` |
| Forecast Ledger | `agentweather/ledger.py` |
| Dashboard | `dashboard/` |
| Automation | `.github/workflows/` |

- [docs/REPORT.md](docs/REPORT.md): design choices, issues, fixes and limits
- [docs/RESULTS.md](docs/RESULTS.md): measured results, written by a command
- [docs/EDA.md](docs/EDA.md): analysis of each metric
- [docs/AUDIT.md](docs/AUDIT.md): requirement checklist with evidence
- [docs/DEPENDENCIES.md](docs/DEPENDENCIES.md): everything it needs

## Run it on Windows

Double-click `setup_and_run.bat`. It needs Python 3.11 to 3.14 (pandas has no build for 3.15 yet). The first run installs packages, downloads about four years of data and trains.

## Run it anywhere

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # keys are optional, see below
python -m agentweather train                           # downloads history on first use
python -m agentweather replay --days 14                # out-of-sample track record for the Drift Agent
python -m agentweather hourly                          # ingest, then all four agents
python -m agentweather eda                             # writes docs/EDA.md
python -m agentweather results                         # writes docs/RESULTS.md
python -m agentweather verify                          # tests every connected service for real
streamlit run dashboard/app.py
```

## Keys

No key is needed for training or forecasting. Put keys in `.env` locally and in **Settings > Secrets and variables > Actions** on GitHub.

| Name | Free account | Without it |
| --- | --- | --- |
| `GROQ_API_KEY` | https://console.groq.com | Alerts and reports are written by a small open model on GitHub's machine, or by templates |
| `OPENWEATHER_API_KEY` | https://openweathermap.org/api | Current conditions come from Open-Meteo |
| `AQICN_TOKEN` | https://aqicn.org/data-platform/token/ | Current AQI comes from Open-Meteo. This is also the case now, because no AQICN station in Karachi is reporting |
| `HOPSWORKS_API_KEY`, `HOPSWORKS_PROJECT` | https://www.hopsworks.ai | Feature store and registry stay local. Also run `pip install -r requirements-hopsworks.txt`. The project name is optional when the account has one project |

To use a local model on your own computer, install [Ollama](https://ollama.com), run `ollama pull qwen2.5:3b` and set `LOCAL_LLM_URL=http://localhost:11434/v1` in `.env`.

## Automation

| Workflow | When | What |
| --- | --- | --- |
| `hourly.yml` | Every hour (four timers, because GitHub often starts them late. Surplus ones stop at once) | Ingest, features, four agents, publish state |
| `train.yml` | Daily (with two spare timers), and when the Drift Agent asks | Retrain, compare, promote only if better |
| `services.yml` | Weekly, or by hand | Writes to and reads from every connected service and compares the result |
| `ci.yml` | Every push | Tests |
| `dashboard.yml` | Daily | Opens every public page in a fresh browser |

State (data, models, ledger) lives on a `state` branch that always holds one commit. A failed run opens a GitHub issue. After the first push, start **Train models** once from the Actions tab. GitHub pauses schedules on public repositories after 60 days without repository activity.

## Deploy the dashboard

On https://share.streamlit.io choose this repository, main file `dashboard/app.py`, Python 3.12 or later, and add this secret:

```toml
AGENTWEATHER_REPO = "sobia-sattar/agentweather"
```

## Tests

```bash
pytest            # unit and integration tests, on synthetic data, no network
pytest -m live    # real API calls
```

Weather data by [Open-Meteo](https://open-meteo.com) (CC BY 4.0), with air quality from CAMS.
