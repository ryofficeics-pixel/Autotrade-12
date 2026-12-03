# ADR-0007 Operator-controlled strategy governance
Status: Accepted
Date: 2026-12-03

## Context
AI agents will research and propose strategies; unattended changes to money-affecting behavior are unacceptable.

## Decision
Strategy authority = OPERATOR; validation = FROZEN. Lifecycle Research→Backtest→Candidate Paper→Operator Review→Approved/Rejected→Active. Versions immutable. Risk engine independent ([Governance](../TRADING/STRATEGY_GOVERNANCE.md)).

## Alternatives considered
Automated promotion by metrics (overfitting, loophole risk); agent-managed config.

## Consequences
+ Accountability, reproducibility. − Operator workload; slower iteration.
