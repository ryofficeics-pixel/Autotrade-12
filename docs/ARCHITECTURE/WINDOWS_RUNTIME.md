# Windows 10 Runtime Architecture
Status: DRAFT (Phase 0)

## Hosting options for the headless engine
| Option | Pros | Cons | Status |
|---|---|---|---|
| Task Scheduler (at logon, restart on failure) | built-in, no deps | not a true service; runs per user session | RECOMMENDED initial |
| Windows Service via wrapper (NSSM / pywin32 / WinSW) | runs without logon, auto-restart | third-party review, more setup | UNDER REVIEW |
| Manual `start` script | simplest | no auto-restart | dev only |

## Laptop realities
- **Sleep/hibernate**: engine pauses. On resume: detect wall-clock gap > threshold, mark data gap, invalidate all freshness, enter observe-only until fresh data re-established, re-evaluate open positions with fresh data. Gaps are recorded; backtests/readiness exclude gap intervals.
- **Power plan**: recommend preventing sleep while trading enabled (document in [Windows Deployment](../OPERATIONS/WINDOWS_DEPLOYMENT.md)); do not rely on it.
- **Clock changes / NTP drift**: use monotonic clock for intervals; compare to provider/RPC time; skew > limit ⇒ block entries.
- **Network changes (Wi-Fi drop, VPN)**: provider circuit breakers; no silent fallback.
- **Windows Update reboots**: restart behavior per [Recovery](RECOVERY_AND_RESTART.md).
- **File locking/AV**: SQLite file locked by AV/backup tools → exclusions guidance; backups via SQLite online backup API, not file copy.
- **Paths**: no hardcoded drive; use `%LOCALAPPDATA%\Autotrade-12\`; avoid long paths; UTF-8 everywhere; CRLF-safe scripts.
- **Ports**: fixed default localhost port (PROVISIONAL), fail clearly if occupied.
- **Shutdown signals**: handle Ctrl+C/Ctrl+Break/console close and service stop for graceful exit.

## Directory layout (runtime, outside repo)
`%LOCALAPPDATA%\Autotrade-12\{config,data,logs,backups,secrets-ref}`
