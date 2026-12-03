# Historical Storage and Retention
Status: DRAFT (Phase 0). Sizes/periods PROVISIONAL; validate with measured growth in Phase 1.

## Data classes
| Class | Content | Retention (PROVISIONAL) | DB |
|---|---|---|---|
| Raw payloads | provider responses | 24–72 h (debug) or sampled | market.db |
| Snapshots, focus set | per-poll market snapshots | full-res 14 d → downsample (1 min) 90 d → (5 min) 1 y | market.db |
| Snapshots, wide-sweep | low-frequency | 30 d full, then discard unless token ever eligible | market.db |
| Trade events | parsed swaps, focus set only, staged | 14–30 d full; aggregates (OHLCV/imbalance) kept long-term | market.db |
| Discovery history | token/pool first-seen, state transitions, rejection reasons | **permanent** (backtest universe integrity) | core.db |
| Decisions/orders/fills/ledger/audit | financial record | **permanent** (archive only) | core.db |
| Backtest results | | until operator prunes | backtest.db |

## Controls
- Daily maintenance: downsample → delete → `PRAGMA incremental_vacuum`/periodic `VACUUM` on `market.db` only (off-hours, free-space check first).
- Size budget: per-DB cap (default total 10 GB, PROVISIONAL); alerts at 70/85/95%; at 95% stop wide-sweep storage first, then trade events; **never** drop financial records; trading halts if disk free < threshold (e.g., 2 GB).
- Storage estimate must be computed per stage: `rows/day = tokens × polls/day`, bytes/row measured; documented in Phase 1 spike.
- Downsampling preserves OHLC + min/max liquidity so rug events remain visible.
- Pruning never removes data referenced by a stored decision (references kept as compact snapshots in core.db).
- Backtest data lineage: universe/discovery history retained even when snapshots are pruned (documented limitation: price-level backtests need snapshots; coverage reports state this).
- Staged trade-event capture: S3 with explicit per-day event cap and token cap.
