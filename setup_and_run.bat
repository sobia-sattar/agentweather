@echo off
rem First run: installs packages, downloads real Karachi data, trains, opens the dashboard.
rem Later runs: refresh the forecast and open the dashboard. Progress: state\launcher.log
setlocal
cd /d "%~dp0"
if not exist state mkdir state
set "LOG=state\launcher.log"
set "PYTHONUTF8=1"
echo [%date% %time%] started > "%LOG%"

if exist .venv\Scripts\python.exe goto have_venv
set "PY="
for %%V in (3.12 3.13 3.14 3.11) do if not defined PY (py -%%V -c "import sys" >nul 2>nul && set "PY=py -%%V")
if not defined PY python -c "import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,14))" >nul 2>nul && set "PY=python"
for %%V in (312 313 314 311) do if not defined PY if exist "%ProgramFiles%\Python%%V\python.exe" set PY="%ProgramFiles%\Python%%V\python.exe"
if not defined PY goto no_python
echo Creating the environment with %PY%
echo [%time%] python: %PY% >> "%LOG%"
%PY% -m venv .venv || goto failed

:have_venv
set "VPY=.venv\Scripts\python.exe"
fc /b requirements.txt .venv\ready >nul 2>nul && goto installed
echo Installing packages. This downloads about 1 GB on first use.
%VPY% -m pip install --upgrade pip --log state\pip.log || goto failed
%VPY% -m pip install -r requirements.txt --log state\pip.log || goto failed
copy /y requirements.txt .venv\ready >nul
echo [%time%] packages installed >> "%LOG%"

:installed
if not exist .env copy .env.example .env >nul
%VPY% -m agentweather ready >nul 2>nul && goto trained
echo Downloading history and training. This can take 15 to 40 minutes.
%VPY% -m agentweather train || goto failed
echo [%time%] trained >> "%LOG%"
%VPY% -m agentweather replay --days 14 || goto failed
echo [%time%] replayed >> "%LOG%"

:trained
%VPY% -m agentweather hourly
echo [%time%] agents finished with code %errorlevel% >> "%LOG%"
%VPY% -m agentweather eda || goto failed
%VPY% -m agentweather results || goto failed
echo [%time%] results written, opening dashboard >> "%LOG%"
echo.
echo Dashboard: http://localhost:8501   Close this window to stop it.
start "" /b cmd /c "timeout /t 6 /nobreak >nul & start http://localhost:8501"
%VPY% -m streamlit run dashboard\app.py --server.headless true --server.port 8501 --server.address localhost
goto end

:no_python
echo Python 3.11 to 3.14 was not found. Python 3.15 is too new for pandas. Install 3.14 from https://www.python.org/downloads/ and run this again.
echo [%time%] FAILED: no suitable Python >> "%LOG%"
pause
exit /b 1

:failed
echo.
echo Something failed. The reason is in the messages above and in state\agentweather.log or state\pip.log.
echo [%time%] FAILED >> "%LOG%"
pause
exit /b 1

:end
endlocal
