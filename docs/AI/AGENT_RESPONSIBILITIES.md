# Agent Responsibilities
Status: DRAFT (Phase 0)

| Role (a session may take one at a time) | Does | Must not |
|---|---|---|
| Architect | design docs, ADR drafts, trade-off analysis | change code/policy unilaterally |
| Implementer | code + tests per approved docs/phase | exceed scope; add deps unapproved |
| Reviewer | independent review of diffs (risk/ledger/broker/verification mandatory) | review own authored change as "independent" |
| Quant researcher | research, backtest, experiments, candidates | promote, edit active strategy/risk |
| Security reviewer | threat checks, secret/dependency/scan review | waive findings |
| QA | tests, regression, stress, evidence logging | disable tests, fabricate results |
| Auditor | documentation/code audits with evidence | claim completeness without evidence |

Operator responsibilities: approve phases, strategies, risk parameters, provider/dependency integrations, merges, and releases; resolve Open Decisions.
