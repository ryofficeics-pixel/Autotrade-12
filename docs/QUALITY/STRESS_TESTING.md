# Stress Testing
Status: DRAFT (Phase 0). Targets PROVISIONAL.

| ID | Scenario | Pass criteria |
|---|---|---|
| ST-1 | 10k discovered tokens/hour ingest | no backlog growth, memory bounded |
| ST-2 | Provider 429/5xx storms | backoff honored, no hammering, breakers work |
| ST-3 | Provider returns garbage/huge payloads | rejected, no crash/OOM |
| ST-4 | Sustained week of snapshots at max focus set | DB growth within budget, retention works |
| ST-5 | Disk nearly full | trading halted safely, no corruption |
| ST-6 | Kill -9 loop during order flow (1000 iterations) | ledger consistent every time |
| ST-7 | Sleep/resume cycles & clock jumps | no stale fills, gaps recorded |
| ST-8 | Flash crash/liquidity pull replay | breakers, STUCK handling, correct PnL |
| ST-9 | Many simultaneous signals | risk limits hold, no race on exposure |
| ST-10 | Backtest on large window | bounded memory, deterministic |
| ST-11 | UI with many tabs/reconnects | engine unaffected |
