# Security Policy
Status: DRAFT (Phase 0)

1. **Paper-only**: no private keys, seed phrases, wallet adapters, signing, or transaction-send code anywhere in the repo or runtime. Introducing any is a P0 violation absent a prior approved ADR.
2. **Least privilege**: provider keys minimal-scope; engine runs as normal user (not admin).
3. **Localhost only**: no inbound network exposure.
4. **No secrets in Git/logs/UI/errors**; secret scanning in pre-commit and CI.
5. **Untrusted input**: all provider data and on-chain strings (names, symbols, URIs) are untrusted; sanitized; never executed or used in paths/SQL/shell.
6. **Dependencies** minimal, pinned, scanned ([Dependency Security](DEPENDENCY_SECURITY.md)).
7. **Integrity**: financial records append-only, verified ([Protection](DATA_INTEGRITY_PROTECTION.md)).
8. **Agent safety**: agents cannot approve strategies or alter risk; agent credentials cannot call approval endpoints.
9. **Disclosure/response**: single-operator project; findings logged as severity-classified issues ([Severity](../QUALITY/SEVERITY_CLASSIFICATION.md)); P0/P1 stop releases.
10. **Review**: security review for any change touching secrets, network, auth, parsing of untrusted data, or dependencies.
