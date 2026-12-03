# Engineering Governance
Status: DRAFT (Phase 0)

## Rules
1. No direct unreviewed changes to `main`; protected branch (PR + required checks).
2. Feature branches + pull requests; small, focused PRs.
3. No force pushes (branch protection).
4. No secrets in Git.
5. No silent schema changes: migrations versioned, reviewed, tested on copy.
6. No disabling/skipping tests to pass CI; flaky tests fixed or quarantined with an issue and severity.
7. No fabricated test results; reports include commands and outputs.
8. No unnecessary dependencies ([Approval](../REPOSITORIES/INTEGRATION_APPROVAL.md)).
9. No breaking approved behavior without explicit review + changelog.
10. No unapproved strategy or risk changes ([Governance](../TRADING/STRATEGY_GOVERNANCE.md)).
11. Critical financial logic (risk, broker, ledger, accounting, verification) requires **independent review** (a reviewer other than the author; AI author ⇒ operator or separate independent reviewer pass).
12. Every significant change includes relevant tests; bug fixes include regression tests.
13. Docs updated in the same PR as behavior ([Docs-first](../AI/DOCUMENTATION_FIRST_WORKFLOW.md)); ADR for architectural changes.

## Branching
`main` (stable) · `feat/*`, `fix/*`, `docs/*`. Phase 0 uses `docs/phase-0-foundation`.

## Commits
Conventional-style messages; no secrets; reference docs/ADR/issue.

## Definition of done (PR)
Tests pass · lint/type clean · docs updated · security checklist (if applicable) · changelog · reviewer sign-off · severity review for findings.

## Solo-maintainer note
Independent review for a single human is limited; compensate with automated gates, checklists, delayed self-review, and separate AI reviewer pass (documented as weaker than human independence in [Audit Report](../DOCUMENTATION_AUDIT_REPORT.md)).
