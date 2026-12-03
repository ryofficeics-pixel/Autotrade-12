# ADR-0004 Paper-only execution
Status: Accepted
Date: 2026-12-03

## Context
Project begins with simulation; wallet/signing risk is catastrophic.

## Decision
No live trading, wallet keys, signing or broadcast code. Enforced by INV-13 and CI scan.

## Alternatives considered
Optional live toggle (rejected: scope + risk).

## Consequences
+ Eliminates fund-loss class. − Fill realism depends on models ([Execution Policy](../TRADING/PAPER_EXECUTION_POLICY.md)). Live trading needs a new ADR + operator approval.
