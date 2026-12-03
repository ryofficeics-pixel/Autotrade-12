# System Invariants
Status: DRAFT (Phase 0). Each invariant must be enforced in code **and** covered by a regression test ([Regression Scenarios](REGRESSION_SCENARIOS.md)). Violation ⇒ P0/P1.

| ID | Invariant | Origin |
|---|---|---|
| INV-01 | No paper fill (entry) uses data older than its freshness limit at fill time; stale snapshots never produce fills | Autotrade-11 #1 |
| INV-02 | Every order has an APPROVED risk decision; broker cannot execute without it | governance |
| INV-03 | Risk engine has no dependency on strategy code; strategies cannot alter risk parameters | governance |
| INV-04 | Active strategy/risk parameters change only by operator action; versions immutable | governance |
| INV-05 | Daily loss = realized + unrealized (executable-value marked); unrealized losses always counted | Autotrade-11 #2 |
| INV-06 | Unknown/missing/unparsed security info (incl. Token-2022 extensions) ⇒ not eligible; never "verified-safe" | Autotrade-11 #3 |
| INV-07 | Material unresolved data conflict blocks entry | data principles |
| INV-08 | Readiness counts only validated paper-trading history, not ingestion duration or gap-contaminated time | Autotrade-11 #4 |
| INV-09 | Fills/backtests include fees, price impact, slippage; fill size bounded by verified liquidity; partial fills supported | Autotrade-11 #5 |
| INV-10 | Each fill posts to ledger exactly once; PnL derives only from ledger; ledger balances | accounting |
| INV-11 | Backtest universe is point-in-time and includes dead/rugged tokens; no look-ahead | Autotrade-11 #5 |
| INV-12 | Cash ≥ 0; no leverage, no shorts, no averaging down | risk |
| INV-13 | No wallet keys, signing or broadcast capability exists | scope |
| INV-14 | Mint and pool are distinct entities; execution targets a specific pool | data |
| INV-15 | Provider fallback never substitutes stale/unrelated data | data |
| INV-16 | Browser state is never authoritative; engine operates without UI | architecture |
| INV-17 | Risk halts persist across restart until operator resume | risk |
| INV-18 | Every order traces to data refs, strategy version, risk decision | audit |
| INV-19 | Financial/audit tables are append-only | integrity |
| INV-20 | Storage retention never deletes financial records; low disk halts trading | storage |
