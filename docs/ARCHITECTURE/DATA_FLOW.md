# Data Flow
Status: DRAFT (Phase 0)

## Discovery → eligibility
1. **Collect**: pollers fetch from DEX Screener (discovery/pools) on adaptive schedule.
2. **Persist raw** (bounded, short retention) + **normalize** with provenance (provider, endpoint, fetched_at, source_ts).
3. **Identify**: resolve mint(s) and pool(s); create/merge entities; state DISCOVERED→IDENTIFIED.
4. **Validate**: Helius on-chain checks (mint account, authorities, Token-2022 extensions, supply), Jupiter metadata/price cross-check. Pass→VALIDATED; unknown→QUARANTINED; policy fail→REJECTED.
5. **Screen** (strategy-independent): liquidity, age, holders concentration, etc. → SCREENING_ELIGIBLE.
6. **Strategy eligibility**: strategy-specific filters → STRATEGY_ELIGIBLE.

## Trading path
7. Strategy evaluates STRATEGY_ELIGIBLE tokens on fresh `marketstate` → **signal**.
8. Signal → **order intent** (sizing proposal) → **risk engine** → decision (APPROVED/REJECTED + reasons).
9. APPROVED → **paper broker** re-checks freshness/conflict at fill time → fill (full/partial/none) → **ledger** postings → positions updated.
10. Exit rules evaluated continuously; exit orders follow the same broker path.
11. **Audit log** records each step with data refs.

## Read path
API reads read-models from SQLite (WAL); live updates via push from an in-process event bus.

## Feedback & storage
Snapshots stored per retention tiers ([Retention](../DATA/HISTORICAL_STORAGE_RETENTION.md)); trade events staged. Backtest reads stored history only.

## Control path
UI/CLI → API command → validated → engine. Strategy/risk changes only via [governance](../TRADING/STRATEGY_APPROVAL_WORKFLOW.md).
