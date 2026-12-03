# Signal Generation
Status: DRAFT (Phase 0)

- Inputs: point-in-time `market_view` (verified, fresh, flagged), indicators computed from snapshots/trades.
- Features: price/volume changes, liquidity trend, trade imbalance (when trade events available), volatility, age, holder concentration (if available). Each feature declares required data and max staleness.
- **Missing feature input ⇒ feature unavailable ⇒ no signal** (never imputed silently).
- Signals expire (`valid_until`); an expired signal cannot be converted to an order.
- De-duplication: one active entry signal per token per strategy version.
- Rate limit: max signals per interval (PROVISIONAL) to prevent runaway loops.
- Every signal stores `features_ref` and `data_refs` for replay.
- Strategies are tested via replay: golden datasets → expected signals ([Testing](../QUALITY/TESTING_STRATEGY.md)).
