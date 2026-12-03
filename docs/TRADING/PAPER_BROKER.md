# Paper Broker
Status: DRAFT (Phase 0)

## Role
Simulates spot swaps against verified pool state. It is the **only** component that creates fills and the only writer (with ledger) of positions. It has no wallet, keys, signing, or network send capability — there is no code path to broadcast transactions.

## Preconditions to fill
1. Order carries `risk_decision_id` = APPROVED and not expired.
2. At fill time: pool snapshot fresh, no unresolved conflict, token still eligible-or-exit, engine clock sane ([Execution Policy](PAPER_EXECUTION_POLICY.md)).
3. Idempotency key unused.

## Fill model
Constant-product/market-impact style estimate from verified liquidity (exact model chosen by Phase 2 spike and validated vs real swap quotes where available, e.g., Jupiter quote as a *reference*, not a fill source). Includes: price impact, DEX/LP fee, priority/network fee estimate, quote-asset conversion, partial fills when size exceeds allowed fraction of liquidity, optional latency/price-drift penalty (random-free: deterministic, seeded if stochastic).

## Outputs
`fill(order_id, seq, qty, price, fees, slippage, data_refs, model_version, flags)` + ledger postings, in one transaction.

## Constraints
Long-only, no leverage, no margin, no short. Cash cannot go negative. See [Order Lifecycle](ORDER_LIFECYCLE.md), [Accounting](ACCOUNTING_AND_PNL.md).
