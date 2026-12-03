# Anti-Slop Engineering Principles
Status: DRAFT (Phase 0). Inspired by the minimal-code ideas of external resources (see [Registry](../REPOSITORIES/REPOSITORY_REGISTRY.md)); adopted as policy text, not as dependency.

1. **Necessity first**: before writing code, ask whether it's needed; prefer deleting, reusing, or configuring over adding.
2. **No speculative abstraction**: no interfaces/plugins/factories without ≥ 2 real implementations or a documented near-term need.
3. **No dependency without measurable value**.
4. **No narrative comments** ("This function does X") or filler docs; comments explain *why*.
5. **No swallowed errors, dead code, unused parameters, hedging TODOs.**
6. **No hallucinated APIs/imports**: verify against installed library or docs before use.
7. **No fake tests**: tests must be able to fail; no tautologies, no mocking the thing under test, no asserting on mock calls only.
8. **No invented facts** in docs: unverified claims are labeled (e.g., "verify"), numbers PROVISIONAL.
9. **Small, reviewable diffs**; one concern per PR.
10. **Consistent naming from the [Glossary](../PRODUCT/GLOSSARY.md)**; policy IDs (RP/FT/INV/RS) used instead of magic numbers.
11. **Measure before optimizing**; benchmark-driven.
12. **Complexity budget**: every new module/process must justify against the one-developer maintainability goal.
