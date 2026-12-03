# Windows Deployment Considerations
Status: DRAFT (Phase 0)

- **Autostart**: Task Scheduler "At log on" with restart-on-failure; service wrapper evaluation pending ([Registry](../REPOSITORIES/REPOSITORY_REGISTRY.md)).
- **Power**: set "never sleep on AC" while paper trading; document battery behavior; engine tolerates sleep (gap handling).
- **Windows Update**: set active hours; engine recovers after reboot; expect gaps.
- **Antivirus/Defender**: exclude runtime data dir from real-time scanning if lock/perf problems (operator choice); do not exclude repo/code.
- **Firewall**: outbound HTTPS only; no inbound rule; verify listener bound to 127.0.0.1.
- **Paths/encoding**: user profile paths with spaces/non-ASCII supported; UTF-8; avoid MAX_PATH issues (enable long paths if needed).
- **Line endings**: `.gitattributes` normalizes (Phase 1); scripts tolerant of CRLF.
- **Shell**: PowerShell scripts for ops (signed/unrestricted-policy issues documented); no WSL dependency.
- **Time sync**: ensure Windows Time service enabled.
- **Multiple users/sessions**: single-user assumption; Fast User Switching can stop user-session tasks.
- **Browser**: any modern Chromium/Firefox; engine independent.
- **Disk**: SSD free-space guard; DB on local disk not synced folders (OneDrive/Dropbox) — **forbidden** for live DB files (corruption risk).

## Quick start: market data collector (Phase 1, available now)
Prereqs: Python 3.12 (`py -3.12`), Git. No API keys needed (public read-only endpoints).
1. `git clone` the repo; open PowerShell in it.
2. `powershell -ExecutionPolicy Bypass -File scripts\run_collector.ps1 -Setup`
3. Data: `%LOCALAPPDATA%\Autotrade12\data\market.db` (SQLite), log `collector.log`. Keep this folder **outside OneDrive**.
4. Auto-start: Task Scheduler → Create Task → Trigger "At log on" → Action `powershell.exe -ExecutionPolicy Bypass -File <repo>\scripts\run_collector.ps1`; Settings: "Run whether user is logged on or not", disable "Stop the task if it runs longer than". Power plan: disable sleep (sleep = data gaps).
Traffic: ~1 req/s per provider (DEX Screener, Jupiter lite API, Solana public RPC). Limits PROVISIONAL (OD-05).

## Paper-trading engine (shadow book)
`python -m autotrade run --data-dir <dir>` runs collector + engine (cycle 15 s, wide sweep 120 s). `scripts\run_engine.ps1` wraps it with restart + crash-loop guard.
- Starts **observe-only**: risk set is PROVISIONAL ⇒ every entry rejected (`PARAMS_NOT_APPROVED`), decisions still logged.
- **Operator action** to enable paper entries (agents never run this):
  `python -m autotrade sign-interim --data-dir <dir> --operator "<your name>" --note "paper interim"` then type `SIGN`.
- Resume a tripped breaker after review (operator action; dashboard shows active breakers):
  `python -m autotrade resume-breaker --data-dir <dir> --breaker CONSECUTIVE_LOSSES --operator "<your name>" --note "<why>"` then type `RESUME`. The loss streak restarts at the resume. DRAWDOWN re-trips while equity stays 20 % below peak (by design).
  Signs the register values unchanged as INTERIM_SIGNED (RISK_POLICY), paper only; stored append-only in `core.db`.
- `python -m autotrade status --data-dir <dir>`: equity, cash, fees, fills, open positions, ledger verification.
- Strategy: `strat.momentum@1` (CANDIDATE, shadow book). Thresholds PROVISIONAL.

## One click: `start.bat`
Double-click `start.bat` in the repo folder. It:
1. force-stops any running Autotrade-12 engine/dashboard windows,
2. creates/updates the Python environment (first run needs Python 3.12+ on PATH),
3. starts the engine (restart loop) and the dashboard in two windows,
4. opens http://127.0.0.1:8765 (local only; not reachable from the network).
`stop.bat` stops both. A second engine on the same data dir is refused by a lock file.
Signing the interim risk set (`sign-interim`) stays a separate, deliberate operator step.
