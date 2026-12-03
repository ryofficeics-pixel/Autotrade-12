# Review Requirements
Status: DRAFT (Phase 0)

| Change area | Review |
|---|---|
| Risk engine, paper broker, ledger/accounting, verification/Token-2022, freshness, governance | **Independent review mandatory** + invariant/regression evidence + operator sign-off |
| Providers/normalization | reviewer + contract tests |
| Security-sensitive | security checklist + reviewer |
| Schema/migrations | reviewer + migration test evidence |
| UI/docs | reviewer (lightweight) |

Reviewer checklist: matches docs; invariants preserved (INV list); fail-closed behavior; money types; time injection; idempotency; error handling; tests meaningful (not tautological); no unnecessary dependency; no secrets; boundaries respected; severity assessment of any finding. Review outcome recorded in PR. The author cannot be the sole independent reviewer.
