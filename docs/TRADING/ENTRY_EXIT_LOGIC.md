# Entry and Exit Logic
Status: DRAFT (Phase 0). Framework rules (strategy-specific rules live in strategy versions).

## Entry preconditions (all required)
1. Token STRATEGY_ELIGIBLE; no unresolved conflict; data fresh at decision **and** at fill time.
2. Risk engine APPROVED.
3. Expected slippage and price impact within limits for the intended size ([Fees/Slippage](FEES_SLIPPAGE_LIQUIDITY.md)).
4. No existing position in same token (no averaging down); cooldown after exit/stop (PROVISIONAL).
5. Trading enabled; no breaker active.

## Exit types
| Exit | Trigger | Notes |
|---|---|---|
| Hard stop | price ≤ entry×(1−stop%) | mandatory on every position; set at entry |
| Take-profit / scale-out | strategy-defined | no averaging down; partial sells allowed |
| Trailing stop | strategy-defined | |
| Time stop | max holding time | per profile |
| Liquidity-deterioration exit | liquidity below floor / extreme impact | |
| Safety exit | token becomes REJECTED/QUARANTINED (e.g., authority change) | exit attempt with best data; flagged |
| Risk-forced exit | breaker policy (if configured) | |
| Operator manual close | UI command | goes through broker, logged |

## Exit execution
Exits are never blocked by freshness alone: on stale data the broker applies the **conservative exit fill model** (worst-plausible price, haircut) and flags the fill `DEGRADED_DATA`; PnL reflects the penalty. If no price at all can be determined for > limit, position is marked **STUCK** and alerts; valuation uses last verified price with confidence haircut. See [Position Management](POSITION_MANAGEMENT.md).
