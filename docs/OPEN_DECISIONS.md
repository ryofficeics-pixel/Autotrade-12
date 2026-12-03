# Open Decisions and Operator Approvals Needed
Status: living register. Nothing below is resolved unless marked.

| ID | Decision | Needed by | Notes |
|---|---|---|---|
| OD-01 | Project license (or private) | Phase 1 | Affects dependency policy |
| OD-02 | Approve/adjust risk parameters RP-01..RP-14 | before main-book trading | all PROVISIONAL |
| OD-03 | Freshness limits FT-1..FT-8, conflict tolerances | Phase 1 calibration | |
| OD-04 | Confirm ADR-0008 tech stack (Tailwind, WS vs SSE) | Phase 1 / 3 | Operator blanket approval 2026-12-03 (chat). Python 3.12 stdlib used so far; no deps added. WS vs SSE still Phase 3. |
| OD-05 | Verify provider limits, ToS, pricing (DEX Screener, Helius, Jupiter) and plan tiers | Phase 1 spike | unverified in Phase 0 |
| OD-06 | Windows hosting: Task Scheduler vs service wrapper | Phase 1 | |
| OD-07 | Token-2022 extension allow/deny list | Phase 1 | default deny |
| OD-08 | Allowed quote assets beyond SOL/USDC | Phase 1 | |
| OD-09 | Fill/slippage model choice and calibration method | Phase 2 | |
| OD-10 | Readiness gate numbers (Gate C) | before readiness review | |
| OD-11 | Main branch bootstrap: repository remote is empty; `main` must be created by operator/bootstrap | immediate | see [Audit Report](DOCUMENTATION_AUDIT_REPORT.md) |
| OD-12 | Phase 1 scope & approval | operator | **Phase 1 start approved by operator 2026-12-03 (session instruction "start coding now"); scope undefined — initial work limited to `core` module (money, clock, errors), stdlib only, no new deps.** Further scope needs operator definition. |
| OD-13 | Repository registry: approve/reject candidates | Phase 1 | |
| OD-14 | UTC-day boundary for daily loss; capital split between profiles | with OD-02 | |

## Operator blanket approval — 2026-12-03
Operator stated in session: "I approve everything … say yes to everything." Applied to: Phase 1 start, epoch-ms time format, migrations 1–2, CI workflow, opening PRs.
**Not applied** (AGENTS.md hard prohibitions; need explicit, specific operator action):
- Risk parameters RP-01..RP-16 / FT-1..FT-8 remain PROVISIONAL (rule 10). Code ships `PROVISIONAL_DEFAULTS` with status PROVISIONAL; risk engine rejects main-book entries until a set is APPROVED/INTERIM_SIGNED.
- No live trading, keys, signing, broadcast (rule 4, INV-13).
- No merge to `main` by agent (rule 6).

## Known implementation debt (Phase 1)
- SQL lives in `ledger`, `risk`, `broker`, `positions` instead of `storage` repositories (CODING_STANDARDS).
- Partial fills unsupported (broker rejects orders above liquidity fraction).
- Backtest finding (2026-12-03, fixed): CONSECUTIVE_LOSSES could never clear (streak reset only on a win, which a halt prevents). Streak now counts from the last operator resume; `resume-breaker` CLI added.
- Backtest tool: research only; survivorship-biased universe (pools listed today), liquidity proxied, txns filter off. Never readiness evidence.
- Backtest result (2026-12-03, 2026-06-06..12-03, 123 of 150 pools, 2.44M 5-min candles): strict −4.0 % (7 trades, 0 wins, halted 06-07); daily breaker resume −20.7 % (62 trades, 21 % win, 0 take-profits, drawdown halt in June). strat.momentum@1 shows no edge on this data; do not promote. Survivorship and liquidity-proxy caveats apply.
- Degraded-exit rule and write-offs not implemented (engine holds a position when no fresh mark; no STUCK handling yet).
- DEX fee unknown from providers: flat 100 bps assumed (PROVISIONAL, pessimistic). Jupiter liquidity treated as one-sided (~½ DEX Screener pool total, observed 2026-12-03).
- Providers give no source timestamps ⇒ SOURCE_TS_UNKNOWN 5 s limit governs every entry (engine fetches then decides immediately).
- No pre-migration backup / integrity_check; single DB (no core/market split yet).
