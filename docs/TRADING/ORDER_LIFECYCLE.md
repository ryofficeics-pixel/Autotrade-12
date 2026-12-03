# Order Lifecycle
Status: DRAFT (Phase 0)

```
Signal ─▶ ORDER_INTENT ─▶ RISK_APPROVED ─▶ SUBMITTED ─▶ PARTIALLY_FILLED ─▶ FILLED
              │               │                │               │
              └─ RISK_REJECTED └─ EXPIRED       └─ REJECTED_AT_FILL (stale/conflict/liquidity)
                                                └─ CANCELLED / EXPIRED (remainder)
```

| State | Terminal | Notes |
|---|---|---|
| ORDER_INTENT | no | strategy-derived, sizing hint only |
| RISK_REJECTED | yes | reasons stored |
| RISK_APPROVED | no | carries final size, limits, expiry (short TTL, PROVISIONAL 30 s) |
| SUBMITTED | no | broker simulation begins |
| PARTIALLY_FILLED | no | remainder may continue until expiry |
| FILLED | yes | |
| REJECTED_AT_FILL | yes | fill-time check failed; no fill, no posting |
| CANCELLED | yes | operator/system |
| EXPIRED | yes | TTL elapsed; remainder voided |

## Rules
- Transitions are explicit, logged, append-only; illegal transitions raise errors.
- Risk is re-evaluated if an approved order is not filled promptly and its inputs changed materially (size/limit headroom).
- Fills recorded once (unique `(order_id, seq)`); ledger postings reference fill id.
- Restart: non-terminal orders are re-validated or expired; never filled at stale prices.
