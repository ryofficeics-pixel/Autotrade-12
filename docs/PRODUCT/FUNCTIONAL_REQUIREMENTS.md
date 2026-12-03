# Functional Requirements
Status: DRAFT (Phase 0). IDs are stable; test mapping in [Testing Strategy](../QUALITY/TESTING_STRATEGY.md).

## Data (FR-D)
- FR-D1 Discover tokens/pools from DEX Screener; store raw + normalized with provenance.
- FR-D2 Represent token mint and pool as separate entities; many pools per mint.
- FR-D3 Verify mint/authorities/Token-2022 extensions on-chain (Helius RPC). Unknown ⇒ not safe.
- FR-D4 Independent cross-check of price/liquidity/metadata (Jupiter and/or on-chain).
- FR-D5 Track lifecycle DISCOVERED→…→STRATEGY_ELIGIBLE with QUARANTINED/REJECTED.
- FR-D6 Freshness evaluation per data point; stale ⇒ unusable for execution.
- FR-D7 Conflict detection; material conflict blocks entry.
- FR-D8 Adaptive collection (polling rate scales with token relevance) within rate-limit budget.
- FR-D9 Snapshot history always; trade events staged with retention controls.

## Trading (FR-T)
- FR-T1 Strategies emit signals only; no direct order placement.
- FR-T2 Risk engine approves/rejects every order intent independently.
- FR-T3 Paper broker simulates fills from verified liquidity, slippage, fees; supports partial fills.
- FR-T4 Positions have defined exit rules; exits also risk-checked where applicable (exits never blocked by risk except data-invalid handling, see [Position Mgmt](../TRADING/POSITION_MANAGEMENT.md)).
- FR-T5 Ledger in USD, double-entry, idempotent; realized + unrealized PnL.
- FR-T6 Long-only spot simulation; no leverage/short/averaging down.

## Strategy governance (FR-G)
- FR-G1 Strategy versions immutable, hashed, reproducible.
- FR-G2 Lifecycle Research→Backtest→Candidate Paper→Operator Review→Approved/Rejected→Active.
- FR-G3 Only operator action changes active strategy/risk params; logged.
- FR-G4 Experiments never touch active capital.

## Backtest (FR-B)
- FR-B1 Backtests use point-in-time data, liquidity/slippage models, partial fills, include dead/delisted tokens (no survivorship bias).
- FR-B2 Results reproducible from stored config + data window hash.

## Platform (FR-P)
- FR-P1 Engine runs headless; UI optional.
- FR-P2 Crash-safe restart reconstructs state; no duplicate fills/PnL.
- FR-P3 REST API for control/query; WebSocket/SSE for live updates (if justified).
- FR-P4 Dashboard: health, freshness, positions, PnL, risk state, token explorer, strategy versions, audit log.
- FR-P5 Backup/restore; retention/pruning jobs.
- FR-P6 Structured audit log of decisions.
