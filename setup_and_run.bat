@echo off
rem First run: installs everything, downloads real Karachi data, trains, then opens the dashboard.
rem Later runs refresh the forecast and open the dashboard.
cd /d "%~dp0"
where py >nul 2>nul && (set "PY=py -3") || (set "PY=python")
if not exist .venv (
  %PY% -m venv .venv || (echo Python 3.11 to 3.13 is needed: https://www.python.org/downloads/ & pause & exit /b 1)
)
call .venv\Scripts\activate.bat
if not exist .venv\ready (
  python -m pip install --upgrade pip
  pip install -r requirements.txt || (echo Installation failed. & pause & exit /b 1)
  echo ok> .venv\ready
)
if not exist .env copy .env.example .env >nul
if not exist state\models\champions.json (
  echo Downloading history and training. This takes roughly 15 to 30 minutes.
  python -m agentweather train || (echo Training failed. See the message above. & pause & exit /b 1)
  python -m agentweather replay --days 14
)
python -m agentweather hourly
python -m agentweather results
streamlit run dashboard\app.py
