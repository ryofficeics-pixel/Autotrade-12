# ADR-0009 Provisional parameter policy
Status: Accepted
Date: 2026-12-03

## Context
Risk/data thresholds (RP-xx, FT-xx, conflict tolerances, retention) are proposals without evidence.

## Decision
All such numbers are labeled PROVISIONAL; they cannot be treated as approved policy; main-book trading requires an operator-approved parameter set; approval recorded as immutable versioned record ([Risk Policy](../TRADING/RISK_POLICY.md)).

## Alternatives considered
Hardcode defaults silently.

## Consequences
+ Prevents accidental policy. − Operator must review parameters before trading.
