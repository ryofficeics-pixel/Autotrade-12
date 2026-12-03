# Coding Workflow (Phase 1+)
Status: DRAFT (Phase 0)

1. Confirm phase approval and task scope; read governing docs.
2. Branch `feat/<topic>` from latest `main`.
3. Write failing tests first for behavior (risk/ledger/broker/verification: mandatory TDD).
4. Implement minimal code; respect module boundaries.
5. Run formatter, linter, type check, full relevant test suites; capture outputs.
6. Self-review diff for anti-slop issues, secrets, unnecessary deps, boundary violations.
7. Update docs/changelog/ADR.
8. Open PR using template: summary, docs refs, tests run (real output), risk assessment, invariants touched.
9. Independent review; address findings; re-run tests.
10. Operator merges. Agents do not merge.
Never: skip hooks, disable tests, bypass CI, force-push, commit generated secrets/data.
