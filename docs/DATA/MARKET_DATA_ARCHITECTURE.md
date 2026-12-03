# Market Data Architecture
Status: DRAFT (Phase 0)

**Model**: Primary Data Provider + Independent Verification + Normalized Data Layer. **Collection**: adaptive hybrid. **Scope**: broad discovery, narrow trading eligibility.

```
DEX Screener ─┐                      ┌─ Helius RPC/WS (on-chain truth)
(discovery,   │   raw responses      │  Jupiter (metadata + independent price/route signal)
 pools, price)├──▶ Adapters ──▶ Normalizer ──▶ Validator ──▶ Identity registry
              │  (rate limit,   (canonical     (schema,        (mint ≠ pool)
 Birdeye*     ┘   retry, CB)     models +       ranges,             │
 (optional)                      provenance)    freshness)          ▼
                                                    Verification & conflict resolution
                                                                    ▼
                                                   Market State Store (latest verified)
                                                   Snapshot / trade-event history
```

## Principles (binding)
1. Mint ≠ pool; one mint, many pools/quote assets ([Identity](TOKEN_AND_POOL_IDENTITY.md)).
2. Broad discovery ≠ trading eligibility.
3. Every provider response passes normalization + validation; raw payloads never reach strategy code.
4. Every important datum keeps provenance + timestamps ([Provenance](PROVENANCE_AND_FRESHNESS.md)).
5. Unknown/missing security info fails closed ([On-chain](ONCHAIN_VERIFICATION.md)).
6. Material conflicts block entry until resolved ([Conflict](CONFLICT_RESOLUTION.md)).
7. Fallback never silently substitutes stale or unrelated data; substitution is explicit, flagged, and only between like-for-like fields ([Failure](PROVIDER_FAILURE_RECOVERY.md)).
8. Rate limits/retry/backoff/checkpoints documented and enforced centrally.
9. Snapshot and trade-event storage have retention controls ([Retention](HISTORICAL_STORAGE_RETENTION.md)).

## Staged capability
| Stage | Capability |
|---|---|
| S1 | DEX Screener discovery + Helius verification + Jupiter cross-check; snapshots |
| S2 | Adaptive scheduler with budgets; conflict engine; retention jobs |
| S3 | Trade events for focus set (Helius parsed txs / WS) with caps |
| S4 | Optional Birdeye; broader trade capture if proven valuable |

## Adaptive collection
Wide sweep low-rate; focus set high-rate; positions top priority; per-provider budget manager enforces headroom (≤ 70% of documented limit, PROVISIONAL).

## Provider independence
Verification must not be the same data path as the primary for the same field when feasible (e.g., price from DEX Screener vs on-chain pool reserves via Helius vs Jupiter quote).
