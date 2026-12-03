# Recovery, Restart and Browser/Backend Independence
Status: DRAFT (Phase 0)

## Browser independence
- Engine owns all state/decisions. UI holds none beyond view state. Closing/crashing the browser has zero effect on trading.
- UI reconnect: fetch REST snapshot + resume stream from sequence number.
- Acceptance test: kill browser mid-position → engine continues exits/risk; verified in [Testing](../QUALITY/TESTING_STRATEGY.md).

## Startup sequence
1. Acquire single-instance lock (prevent two engines on one DB).
2. Open DB; `quick_check`; verify schema version; refuse unknown/newer schema.
3. Verify ledger balance and no duplicate fills (invariant verifier).
4. Load approved active strategy + risk parameter set (hash-verified); if missing/unverified → no trading.
5. Record `engine_run` and downtime gap.
6. **Observe-only warm-up**: providers resume from checkpoints; freshness must be re-established before any entry. Open positions: exits evaluated once data fresh; if data unavailable beyond limit → alert (no blind actions).
7. Operator-configured: auto-enable paper trading after warm-up, or remain paused (default: paused if previous shutdown was unclean).

## Crash recovery
- Order/fill/ledger writes in single transactions: an order is either fully recorded with postings or not.
- In-flight simulated orders at crash: state `SUBMITTED` without terminal fill → on restart re-evaluated against **current** data per [Order Lifecycle](../TRADING/ORDER_LIFECYCLE.md) (expire if past validity; never replay with old prices).
- Idempotency keys ensure retried operations do not double-post.

## Circuit breaker persistence
Active risk halts survive restart; only explicit operator resume clears them.

## Checkpoints
Per provider: last cursor/time, rate-limit state; stored in `checkpoint`. Gaps recorded and excluded from validation history.

## Degraded operation
DB read-only/disk-full → trading halted, UI read-only, alert. Corruption → restore from verified backup ([Backup](../OPERATIONS/BACKUP_RECOVERY.md)); events since backup lost are reported, paper-only impact.
