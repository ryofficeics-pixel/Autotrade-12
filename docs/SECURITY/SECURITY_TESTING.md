# Security Testing
Status: DRAFT (Phase 0)

| Test | When |
|---|---|
| Secret scanning (repo history + working tree) | pre-commit, CI |
| Dependency vulnerability scan | CI, weekly |
| Static analysis (ruff security rules / bandit; eslint-security — CANDIDATES) | CI |
| API tests: unauthenticated rejected, wrong Host/Origin rejected, bind address check | CI |
| Injection/XSS tests with hostile token names/URIs/long strings/unicode controls | CI |
| Fuzz/property tests for parsers (Token-2022 TLV, provider payloads) | CI (bounded), periodic long run |
| Fail-closed tests (unknown extension, missing fields) | CI (see [Regression](../QUALITY/REGRESSION_SCENARIOS.md)) |
| Governance tests: no code path lets an agent credential approve/modify active strategy/risk | CI |
| Forbidden-capability scan: no wallet/signing/send code or libs | CI (denylist grep + dependency check) |
| Backup/restore and tamper-detection tests | pre-release |
| Manual review checklist per security-sensitive change | PR |
Findings are classified per [Severity](../QUALITY/SEVERITY_CLASSIFICATION.md); P0/P1 block release.
