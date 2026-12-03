# Dependency Security
Status: DRAFT (Phase 0)

- Minimal dependency policy: each dependency justified by measurable value ([Integration Approval](../REPOSITORIES/INTEGRATION_APPROVAL.md)).
- Pin exact versions with lockfiles + hashes (pip `--require-hashes` / npm `package-lock`); reproducible installs.
- Vulnerability scanning in CI: Python (pip-audit — CANDIDATE), JS (npm audit / OSV-Scanner — CANDIDATE); scheduled weekly + on dependency change.
- License check before adding ([License Compatibility](../REPOSITORIES/LICENSE_COMPATIBILITY.md)).
- No install scripts from untrusted sources; review postinstall hooks; prefer wheels from PyPI with known maintainers; check typosquatting.
- Update policy: monthly review; security patches promptly; updates via PR with tests.
- SBOM generated at release (tool CANDIDATE).
- Dev tools and runtime deps tracked separately; frontend built once, runtime serves static assets (no Node at runtime).
- Abandoned/unmaintained dependency ⇒ replace or vendor with review.
