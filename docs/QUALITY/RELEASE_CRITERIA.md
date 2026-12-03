# Release Criteria
Status: DRAFT (Phase 0). Numeric gates PROVISIONAL (operator sets final values).

## Gate A — any release
- All tests pass without skips added; regression RS-xx and invariants INV-xx green.
- **No unresolved P0/P1 findings.**
- Lint/type/security scans clean (or waived P2/P3 with record).
- Docs, changelog, ADRs current. No secrets. Dependency/license review done.

## Gate B — enabling main-book paper trading (Phase 4)
- Risk parameter set and strategy version **operator-approved** (no PROVISIONAL).
- Crash-recovery and backup/restore drills pass.
- Independent review of risk, broker, ledger, verification modules recorded.

## Gate C — "readiness" (validated paper history, Autotrade-11 lesson 4)
Counted only from validated history ([Performance](../TRADING/PERFORMANCE_EVALUATION.md)):
- ≥ 30 calendar days of validated operation (PROVISIONAL), data uptime ≥ 95% excluding documented gaps,
- ≥ 100 validated closed trades (PROVISIONAL) under one approved strategy version,
- zero invariant violations; ledger verifier clean throughout,
- positive after-cost expectancy with CI not including zero (or operator explicitly accepts otherwise),
- max drawdown within approved limit; no unexplained risk-limit breaches.
Meeting readiness gates ≠ permission for live trading, which is out of scope and needs a separate ADR.
