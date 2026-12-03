# Autotrade-12 paper-trading engine (collector + shadow-book paper trading) (paper only; read-only network; no keys).
# First run:  powershell -ExecutionPolicy Bypass -File scripts\run_engine.ps1 -Setup
# Normal run: powershell -ExecutionPolicy Bypass -File scripts\run_engine.ps1
param([switch]$Setup, [string]$DataDir = "$env:LOCALAPPDATA\Autotrade12\data")
$ErrorActionPreference = "Stop"
$Host.UI.RawUI.WindowTitle = "Autotrade-12 Engine"  # start.bat/stop.bat find the window by this title
Set-Location (Join-Path $PSScriptRoot "..")
if ($Setup -or -not (Test-Path ".venv")) {
    py -3.12 -m venv .venv
    .\.venv\Scripts\python -m pip install --upgrade pip
    .\.venv\Scripts\python -m pip install -e .
}
New-Item -ItemType Directory -Force -Path $DataDir | Out-Null
# Restart loop: crash -> wait 30 s -> restart (crash-loop guard: stop after 10 in 1 h)
$crashes = @()
while ($true) {
    .\.venv\Scripts\python -m autotrade run --data-dir $DataDir
    if ($LASTEXITCODE -eq 0) { break }
    $now = Get-Date
    $crashes = @($crashes | Where-Object { $_ -gt $now.AddHours(-1) }) + $now
    if ($crashes.Count -ge 10) { Write-Error "crash loop: 10 crashes in 1 h, stopping"; exit 1 }
    Start-Sleep -Seconds 30
}
