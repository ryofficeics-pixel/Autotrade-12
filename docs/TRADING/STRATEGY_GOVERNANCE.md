# Strategy Governance
Status: DRAFT (Phase 0). **Strategy authority: OPERATOR. Strategy validation: FROZEN.** (see [ADR-0007](../DECISIONS/ADR-0007-operator-controlled-governance.md))

## Authority
The operator has final authority over the **active strategy** and **risk parameters**. "Frozen validation" means: the validation rules/criteria for promotion are fixed by this document set and changed only by operator-approved ADR.

## Agents MAY
Research strategies; propose improvements; run backtests; analyze performance; create experimental candidates; compare configurations.

## Agents MAY NOT
Silently modify the active strategy; change active risk parameters; promote experimental strategies; bypass risk controls; overwrite historical versions.

## Lifecycle
`Research → Backtest → Candidate Paper Test → Operator Review → Approved | Rejected → Active Strategy`

| State | Meaning | Capital impact |
|---|---|---|
| RESEARCH | hypothesis documented | none |
| BACKTESTED | results stored, reproducible | none |
| CANDIDATE_PAPER | shadow paper test on live data, separate virtual book | none on active book |
| OPERATOR_REVIEW | evidence package submitted | none |
| APPROVED | operator signed approval record | none until activated |
| REJECTED | operator rejection with reason (kept) | none |
| ACTIVE | exactly one approved version trades the main book | yes |
| RETIRED | superseded/withdrawn; kept immutable | none |

Approved ≠ Active: activation is a separate explicit operator action (can coincide in one UI step but two log events).

## Controls
- Exactly one ACTIVE strategy version per book.
- Active version + risk parameter set referenced by hash in every order intent.
- Strategy and risk parameter sets are immutable versioned records ([Versioning](STRATEGY_VERSIONING.md)).
- Approval only via authenticated human API action with explicit confirmation ([Approval](STRATEGY_APPROVAL_WORKFLOW.md)); no agent credential can call it.
- Emergency: operator may pause or revert to prior approved version at any time.
- Agents' only write path for strategies: create new version in RESEARCH/BACKTESTED/CANDIDATE states.
- Audit: all transitions logged with actor, time, evidence refs.
