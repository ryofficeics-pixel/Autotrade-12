# Strategy Architecture
Status: DRAFT (Phase 0)

## Contract
A strategy is a pure-ish component: `(market_view, positions_view, params, clock) → signals`. No I/O, no network, no DB, no order placement, no access to risk/broker internals ([Module Boundaries](../ARCHITECTURE/MODULE_BOUNDARIES.md)).

## Pipeline
`STRATEGY_ELIGIBLE tokens → feature computation → entry/exit rules → Signal → OrderIntent → Risk Engine → Paper Broker`

## Hybrid styles
Two **profiles** within one framework, each a separate strategy version:
- **Short-duration** (minutes–hours): momentum/early-liquidity profiles; tighter freshness needs.
- **Extended-duration** (hours–days): trend/accumulation profiles; wider stops, lower turnover.
Profiles share risk engine and broker; capital split between profiles is a risk-policy parameter (PROVISIONAL).

## Signal schema
`signal_id, strategy_version_id, token_mint, pool_id, side(BUY|SELL_CLOSE), reason_codes[], features_ref, data_refs[], created_at, valid_until, desired_size_hint?`
Sizing is a *hint*; the risk engine determines final size.

## Rules
- Determinism: same inputs ⇒ same signals.
- Strategy cannot place `SELL` without an open position (long-only).
- Strategies may be disabled by risk/supervisor; they cannot re-enable themselves.
- Features documented and versioned; look-ahead forbidden (point-in-time views only).
