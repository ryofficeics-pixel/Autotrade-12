# Severity Classification
Status: DRAFT (Phase 0)

| Level | Definition | Examples | Handling |
|---|---|---|---|
| **P0** | Catastrophic security or financial-data integrity failure | secret exposed; ledger corruption/tampering undetected; signing/broadcast capability present; agent can alter active strategy silently | stop work; contain; post-mortem; blocks release |
| **P1** | Incorrect PnL, risk failure, invalid execution, serious vulnerability | stale-data fill; daily loss ignores unrealized; unknown extension treated safe; duplicate PnL; breaker not persistent; auth bypass on API | fix before release; regression test |
| **P2** | Functional, recovery, or performance defects | restart reconciliation error without ledger impact; provider backoff bug; slow queries | schedule; may release with operator waiver |
| **P3** | Minor UX, documentation, maintainability | typo, layout, naming | backlog |

**Release rule: no unresolved P0/P1.** Severity disputes resolve upward. Findings include reproduction, impact, evidence, owner, status. Severity not downgraded to ship.
