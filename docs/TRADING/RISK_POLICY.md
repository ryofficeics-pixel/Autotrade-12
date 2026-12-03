# Risk Policy
Status: DRAFT (Phase 0). **Every number below is PROVISIONAL until approved by the operator.** Proposed values are starting points, not policy. Capital: USD 100 paper.

## Independence
The risk engine is a separate module; strategies cannot import, configure, or override it. Risk may **reject or shrink** any order intent; nothing may force acceptance. Risk parameter sets are versioned and operator-approved ([Versioning](STRATEGY_VERSIONING.md)). A set with any PROVISIONAL flag cannot be marked ACTIVE for the main book; until approved the system runs observe-only or with an operator-signed interim set recorded as such.

## Provisional parameter register
| ID | Parameter | Proposed (PROVISIONAL) |
|---|---|---|
| RP-01 | Risk per trade (to stop) | 1.0% of equity (~USD 1) |
| RP-02 | Max concurrent positions | 5 |
| RP-03 | Max allocation per position | 15% of equity |
| RP-04 | Max total exposure | 60% of equity |
| RP-05 | Daily loss limit (realized + unrealized) | 5% of start-of-day equity |
| RP-06 | Max drawdown (from peak equity) | 20% → halt |
| RP-07 | Min pool liquidity | USD 25,000 |
| RP-08 | Max order size vs pool liquidity | 0.5% |
| RP-09 | Max modeled slippage/impact per entry | 3% |
| RP-10 | Max consecutive losses before pause | 4 |
| RP-11 | Data staleness limits | see [Freshness](../DATA/PROVENANCE_AND_FRESHNESS.md) |
| RP-12 | Cooldown after stop-out per token | 6 h |
| RP-13 | Capital split short/extended profiles | 50/50 |
| RP-14 | Min notional | USD 2 |
| RP-15 | Min pool age for screening | 60 min |
| RP-16 | Min activity (24h volume / trades) | USD 10,000 volume; 100 trades |

## Position sizing
`size_usd = min( RP-01 × equity ÷ stop_distance%, RP-03 × equity, RP-08 × liquidity, remaining RP-04 headroom, cash )`, then reduced for modeled impact. Result below RP-14 ⇒ reject. Equity uses executable-value marks.

## Exposure limits
RP-02, RP-03, RP-04; per-profile and per-quote-asset sub-limits TBD. STUCK positions count at full exposure.

## Daily loss controls
Daily PnL = realized + Δunrealized (executable-value marks) since start of day (UTC day, PROVISIONAL boundary). Breach ⇒ breaker: no new entries until next day **and** operator resume. Unrealized losses always count ([INV-05](../QUALITY/SYSTEM_INVARIANTS.md)).

## Drawdown controls
Peak equity tracked on executable-value basis. At RP-06 ⇒ trading halt (HARD); resume only by explicit operator action with review note. Soft warning at 50% of limit (PROVISIONAL).

## Circuit breakers
| Breaker | Trip | Effect | Clear |
|---|---|---|---|
| Daily loss | RP-05 | block entries | next day + operator ack |
| Drawdown | RP-06 | halt entries | operator resume |
| Consecutive losses | RP-10 | pause entries | operator ack |
| Data health | critical provider/verification down, clock skew | block entries | auto when healthy for dwell time, logged |
| Invariant violation | ledger imbalance etc. | halt all trading | operator + fix |
| Crash loop | repeated restarts | disable trading | operator |

## Stale data protection
No entry decision or fill on data older than limits; conflicts block entry ([INV-01, INV-07](../QUALITY/SYSTEM_INVARIANTS.md)).

## Liquidity requirements
RP-07, RP-08, plus executable-value marking; pool liquidity must be fresh and cross-verified.

## Trade rejection conditions (non-exhaustive)
Breaker active · token not STRATEGY_ELIGIBLE · stale/conflicting data · size < RP-14 · exceeds exposure/position limits · slippage > RP-09 · existing position in token (no averaging down) · cooldown active · unknown security info · quote asset not allowed · strategy version not ACTIVE/CANDIDATE-in-shadow · parameter set PROVISIONAL (main book) · trading disabled.

## Recovery after risk shutdown
1. System remains up, UI shows breaker, reason, metrics. 2. Existing positions still managed by exit rules. 3. Operator reviews incident (post-mortem note required for drawdown/invariant breakers). 4. Explicit resume action logged. 5. Optional cool-off size reduction (e.g., 50% for N trades, PROVISIONAL).

## Prohibited unless future ADR approves
Leverage · short selling · averaging down · martingale sizing · risk-limit overrides by strategy/agent.
