@echo off
rem Stops Autotrade-12 engine and dashboard.
taskkill /F /T /FI "WINDOWTITLE eq Autotrade-12 Engine*" >nul 2>&1
taskkill /F /T /FI "WINDOWTITLE eq Autotrade-12 Dashboard*" >nul 2>&1
echo Autotrade-12 stopped.
timeout /t 3 >nul
