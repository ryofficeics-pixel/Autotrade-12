# Continuous Audit Protocol
Status: DRAFT (Phase 0)

## Triggers & required audits
| Change type | Required |
|---|---|
| Any code change | unit/integration tests, lint/type, regression suite |
| Financial logic (risk/broker/ledger/accounting) | + independent review, invariant tests, replay golden tests |
| Data/verification/parsers | + fixtures incl. hostile/unknown cases, fuzz |
| Security-sensitive (auth, secrets, deps, network) | + security review checklist, scans |
| Schema | + migration test on copy, backup, rollback plan |
| Strategy/risk parameter | operator approval workflow only |
| Dependency add/upgrade | integration approval, license/vuln scan |
| Architecture | ADR + doc update |

## Cadence
- Per PR: automated gates + review.
- Weekly: dependency scan, invariant verifier report, data-quality report, provider limit usage.
- Per phase gate: full regression, stress, security checklist, doc audit refresh.
- Quarterly: provider ToS/limits re-verification; threat model review.

## Audit artifacts
Audit record per PR/release: commit SHA, commands run + outputs (real), findings with severity, disposition. Fabricated or summarized-without-evidence results are invalid.

## Findings
Severity per [Severity](SEVERITY_CLASSIFICATION.md); P0/P1 must be fixed or release blocked; waivers only by operator, in writing, never for P0.
