# Troubleshooting
Status: DRAFT (Phase 0). Skeleton of known failure modes; fleshed out with real errors in Phase 1+.

| Symptom | Likely cause | Action |
|---|---|---|
| UI won't load | engine not running / port in use | `doctor`; check task status; check log; change port |
| UI shows "stale data" | provider issue, sleep gap, budget exhausted | check provider panel; wait dwell; verify keys/quota |
| No entries happening | observe-only, breaker active, data conflicts, no eligible tokens | check risk status & quarantine reasons |
| Many tokens QUARANTINED | Helius down/quota, parser version change | check provider health, rate budget |
| "database is locked" | second engine/AV/backup tool locking | single-instance check; AV exclusions; retry |
| Engine restarts repeatedly | crash loop | check logs; trading auto-disabled; run `doctor` |
| Ledger verifier failure | **P0/P1** | stop; preserve files; restore verified backup; investigate |
| Wrong clock warnings | NTP/sync | Windows time sync |
| Disk space alert | retention not running/too large | run maintenance; verify retention; free space |
| 401/403 from provider | key invalid/rotated | update secret; check plan |
| 429 storms | budget misconfigured | lower rates; check limits docs |
