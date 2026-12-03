# Open Decisions and Operator Approvals Needed
Status: living register. Nothing below is resolved unless marked.

| ID | Decision | Needed by | Notes |
|---|---|---|---|
| OD-01 | Project license (or private) | Phase 1 | Affects dependency policy |
| OD-02 | Approve/adjust risk parameters RP-01..RP-14 | before main-book trading | all PROVISIONAL |
| OD-03 | Freshness limits FT-1..FT-8, conflict tolerances | Phase 1 calibration | |
| OD-04 | Confirm ADR-0008 tech stack (Tailwind, WS vs SSE) | Phase 1 / 3 | |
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
