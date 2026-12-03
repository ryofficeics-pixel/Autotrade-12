# Error Handling
Status: DRAFT (Phase 0)

## Principles
1. Fail closed for trading; fail open only for read-only display (clearly labeled).
2. Typed errors with codes; no bare `except`; no swallowed exceptions.
3. Every error is classified and has a defined response.

| Class | Examples | Response |
|---|---|---|
| Transient provider | timeout, 5xx, 429 | retry with exponential backoff + jitter, honor `Retry-After`, circuit-breaker per provider |
| Permanent provider | 4xx schema/auth | mark provider degraded, alert, no retry loop |
| Data invalid | schema violation, impossible values | discard observation, log with raw ref, token→QUARANTINED if material |
| Data stale/conflict | see [Freshness](../DATA/PROVENANCE_AND_FRESHNESS.md) | block entries; exits use best-effort rules ([Position Mgmt](../TRADING/POSITION_MANAGEMENT.md)) |
| Storage | disk full, locked, corruption | trading halted; read-only mode; alert; recovery per [Backup](../OPERATIONS/BACKUP_RECOVERY.md) |
| Invariant violation | ledger imbalance, duplicate fill | **P0/P1 halt**: stop trading, snapshot state, require operator |
| Programming bug | unexpected exception in strategy | isolate strategy tick, disable that strategy version for the run, alert |
| Config | invalid/unapproved parameters | refuse start of trading |

## Supervision
Supervisor restarts failed tasks with backoff; crash loops (N in M min) → trading disabled, engine stays up for diagnosis (N/M PROVISIONAL).

## User-facing
UI shows degraded state, reason, since-when, and what is blocked. Errors never display secrets.
