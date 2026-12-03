# ADR-0003 USD paper ledger
Status: Accepted
Date: 2026-12-03

## Context
Operator wants USD 100 accounting; assets priced in SOL/USDC.

## Decision
Ledger in USD (integer micro-USD), double-entry; SOL/quote assets valued in USD with provenance; equity uses executable-value marks ([Accounting](../TRADING/ACCOUNTING_AND_PNL.md)).

## Alternatives considered
SOL-denominated ledger (confounds performance with SOL price); float accounting (rounding errors).

## Consequences
+ Clear performance in operator's currency. − Needs reliable SOL/USD reference; conversion provenance required.
