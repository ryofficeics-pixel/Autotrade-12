# Database Architecture
Status: DRAFT. Migration 1 (`ledger_core`) exists in `src/autotrade/storage/migrations.py`; pending operator review.

## Engine
SQLite, WAL, `synchronous=FULL` for ledger DB (durability > speed), `foreign_keys=ON`, `busy_timeout` set, `STRICT` tables. Single writer task. Integrity: `PRAGMA integrity_check` at startup (quick_check) and in backup verification.

## Files (separate DBs to isolate growth)
| File | Content | Growth |
|---|---|---|
| `core.db` | tokens, pools, strategies, risk decisions, orders, fills, ledger, positions, audit | slow; never pruned (archive only) |
| `market.db` | snapshots, trade events, raw payload cache | fast; retention-pruned |
| `backtest.db` | experiment results | moderate; operator-pruned |

Separation lets `market.db` be pruned/rebuilt/VACUUMed without risking financial records.

## Core tables (logical)
`token_mint`, `pool`, `token_state_history`, `provider_observation` (provenance), `security_assessment`, `strategy_version`, `strategy_approval`, `risk_parameter_set` (versioned), `order_intent`, `risk_decision`, `order`, `fill`, `ledger_account`, `ledger_entry` (append-only), `position`, `audit_event`, `schema_version`, `engine_run`, `checkpoint`.

## Rules
- **Money**: INTEGER micro-USD; token amounts INTEGER base units + decimals. No REAL for money.
- **Append-only**: `ledger_entry`, `audit_event`, `strategy_version`, `risk_decision`, `fill` — enforced by triggers forbidding UPDATE/DELETE.
- **Double-entry**: each posting set sums to zero (checked in transaction + periodic verifier).
- **Idempotency**: unique keys (`order_id`, `fill_id`, `(order_id, fill_seq)`) prevent duplicate fills/PnL.
- **Hash chain** (optional, PROVISIONAL): audit events carry prev-hash for tamper evidence ([Integrity Protection](../SECURITY/DATA_INTEGRITY_PROTECTION.md)).
- **Migrations**: forward-only, versioned, reviewed, tested on copy, backup before apply. No silent schema change.
- **Retention**: [Historical Storage](../DATA/HISTORICAL_STORAGE_RETENTION.md); size monitoring alerts.
- **Time**: epoch-ms UTC INTEGER (`ts_ms`), chosen in Phase 1 by implementer for ledger; PROPOSED, operator to confirm; consistent everywhere.
