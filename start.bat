@echo off
rem Autotrade-12: one click = force-restart engine + dashboard, then open the browser.
rem Paper trading only. Data: %LOCALAPPDATA%\Autotrade12\data
setlocal
title Autotrade-12 launcher
cd /d "%~dp0"
set "DATA=%LOCALAPPDATA%\Autotrade12\data"
set "PORT=8765"

echo [1/4] Stopping any running Autotrade-12 windows...
taskkill /F /T /FI "WINDOWTITLE eq Autotrade-12 Engine*" >nul 2>&1
taskkill /F /T /FI "WINDOWTITLE eq Autotrade-12 Dashboard*" >nul 2>&1
timeout /t 2 /nobreak >nul

echo [2/4] Checking Python environment...
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv 2>nul || py -3 -m venv .venv 2>nul || python -m venv .venv
  if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python 3.12+ not found. Install from https://www.python.org/downloads/ and tick "Add to PATH".
    pause
    exit /b 1
  )
)
".venv\Scripts\python.exe" -m pip install --quiet --disable-pip-version-check -e . || (
  echo ERROR: install failed. See messages above.
  pause
  exit /b 1
)
if not exist "%DATA%" mkdir "%DATA%"

echo [3/4] Starting engine and dashboard...
start "Autotrade-12 Engine" powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\run_engine.ps1" -DataDir "%DATA%"
start "Autotrade-12 Dashboard" ".venv\Scripts\python.exe" -m autotrade dashboard --data-dir "%DATA%" --port %PORT%

echo [4/4] Opening http://127.0.0.1:%PORT% ...
timeout /t 4 /nobreak >nul
start "" "http://127.0.0.1:%PORT%"
echo Done. Close the two "Autotrade-12" windows (or run stop.bat) to stop.
timeout /t 5 >nul
