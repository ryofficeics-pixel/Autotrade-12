# Product Specification
Status: DRAFT (Phase 0)

## 1. Purpose
Autotrade-12 finds Solana tokens early, evaluates market conditions, simulates trades with virtual USD, measures strategy performance, and supports controlled strategy improvement. Output is **evidence**, not profit promises.

## 2. Fixed decisions
| Area | Decision |
|---|---|
| OS / runtime | Windows 10, local laptop |
| Interface | Browser UI on `127.0.0.1`; engine independent of browser |
| Capital | USD 100 paper; accounting currency USD |
| Style | Hybrid; broad discovery; short + extended horizons |
| Objective | Growth with explicit risk controls |
| Mode | Paper only. No live trading / signing / broadcast |
| Architecture | Modular monolith ([ADR-0002](../DECISIONS/ADR-0002-modular-monolith.md)) |
| Data | Hybrid: primary + independent verification + normalized layer |
| Strategy authority | OPERATOR; validation FROZEN |

## 3. Users
- **Operator** (single user): owns strategy, risk, approvals.
- **AI agents**: research, backtest, propose; no authority ([AI rules](../AI/AGENT_OPERATING_RULES.md)).

## 4. Core capabilities
1. Broad token discovery and identity resolution (mint ≠ pool).
2. Validation pipeline with explicit quarantine/rejection ([Token Lifecycle](../DATA/TOKEN_LIFECYCLE.md)).
3. Strategy engine producing signals; independent risk engine approving/rejecting.
4. Paper broker with liquidity-aware fills, slippage, fees, partial fills.
5. USD ledger with realized + unrealized PnL.
6. Backtesting and experiments with governed promotion.
7. Browser dashboard; engine keeps running if browser closes.
8. Auditable history: every decision traceable to data, strategy version, risk decision.

## 5. Success criteria (Phase 1+ readiness, PROVISIONAL)
- Engine survives restart/crash without ledger inconsistency.
- No fill ever uses stale/conflicting data (invariants INV-01..).
- Readiness measured on *validated paper-trading history* ([Release Criteria](../QUALITY/RELEASE_CRITERIA.md)).

## 6. Key risks
Provider limits/quality, memecoin manipulation, backtest optimism, scope creep, single-developer maintainability. See [Threat Model](../SECURITY/THREAT_MODEL.md), [Audit Report](../DOCUMENTATION_AUDIT_REPORT.md).
