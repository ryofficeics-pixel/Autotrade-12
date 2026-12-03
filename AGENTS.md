# AGENTS.md — Rules for AI agents working on Autotrade-12

Authoritative detail: [docs/AI/](docs/AI/AGENT_OPERATING_RULES.md). This file is the short binding summary.

## Phase gate
Current phase: **0 (documentation only)**. Do not write application code, install runtime dependencies, add migrations, or touch wallets/signing/broadcast until the operator approves Phase 1 in writing.

## Hard prohibitions (any phase)
1. Never modify the **active strategy** or **risk parameters**, silently or otherwise. Propose via [approval workflow](docs/TRADING/STRATEGY_APPROVAL_WORKFLOW.md).
2. Never promote an experimental strategy. Never overwrite a strategy version.
3. Never bypass, weaken, or make the risk engine depend on strategy code.
4. Never implement live trading, key handling, signing, or transaction broadcasting.
5. Never treat unknown/missing/stale data as safe. Fail closed ([invariants](docs/QUALITY/SYSTEM_INVARIANTS.md)).
6. Never commit secrets. Never force-push. Never push to `main` directly.
7. Never disable/skip tests to pass CI. Never fabricate test or audit results.
8. Never add a dependency or external repository without [integration approval](docs/REPOSITORIES/INTEGRATION_APPROVAL.md).
9. Never change DB schema silently; every change is a reviewed, versioned migration.
10. Never convert a PROVISIONAL number into policy.

## Workflow
Docs first → feature branch → tests with change → PR → independent review (financial logic mandatory) → operator merge. See [coding workflow](docs/AI/CODING_WORKFLOW.md), [review requirements](docs/AI/REVIEW_REQUIREMENTS.md).

## Reporting
State facts: what ran, what passed, what did not. "Insufficient data" beats a guess.

## Conventions
- Money: integer minor units, never floats ([Accounting](docs/TRADING/ACCOUNTING_AND_PNL.md)).
- Time: UTC, from engine clock; provider timestamps stored separately.
- Severity: P0–P3 ([Severity](docs/QUALITY/SEVERITY_CLASSIFICATION.md)).

## Dev commands
`python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"` then `ruff check . && ruff format --check . && mypy && lint-imports && pytest -q`.
Vendored skills: `.claude/skills/` (provenance in `PROVENANCE.md`); AGENTS.md overrides them.
