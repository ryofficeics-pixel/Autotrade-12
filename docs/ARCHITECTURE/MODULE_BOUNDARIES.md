# Module Boundaries and Component Responsibilities
Status: DRAFT (Phase 0)

| Module | Responsibility | May depend on | Must NOT |
|---|---|---|---|
| `core` | clock, ids, money types, config, errors | — | import other modules |
| `storage` | SQLite access, migrations, repositories, retention | core | contain business rules |
| `providers` | adapters (DEX Screener, Helius, Jupiter, Birdeye*), rate limit, retry | core | write DB directly; leak raw schemas |
| `normalize` | raw→canonical models, validation, provenance | core, providers(types) | do trading logic |
| `identity` | mint/pool registry, lifecycle state machine, quarantine | core, storage, normalize | — |
| `verify` | on-chain verification, Token-2022 analysis, cross-provider checks, conflict resolution | core, providers, identity | classify unknown as safe |
| `marketstate` | latest verified snapshots + freshness evaluation | core, storage | return stale data without flag |
| `screening` | eligibility filters (strategy-independent) | marketstate, identity | use strategy params |
| `strategy` | strategy versions, signals | marketstate (read), screening (read) | import `risk`, `broker`, `ledger` write APIs |
| `risk` | order-intent approval, limits, circuit breakers | core, marketstate, ledger(read), positions(read) | import `strategy` |
| `broker` | paper execution, order lifecycle | risk (approved intents only), marketstate, ledger | execute without risk approval id |
| `ledger` | double-entry accounting, PnL | core, storage | be mutated except via broker/ledger API |
| `positions` | position state, exit-rule evaluation inputs | ledger, marketstate | — |
| `backtest` | simulation harness reusing risk+broker logic | strategy, risk, broker (sim mode) | fork risk/broker logic |
| `governance` | strategy versions registry, approvals, audit | storage | auto-approve |
| `api` | REST/WS, auth token, read models, commands | all via service interfaces | contain logic |
| `ops` | health, logging, backups, maintenance | core, storage | — |

## Enforced rules
- Import-direction rules checked in CI (Phase 1: import-linter or equivalent, [REPO-ref](../REPOSITORIES/REPOSITORY_REGISTRY.md)).
- `broker.place()` requires a `risk_decision_id` with status APPROVED; DB FK + code check.
- Backtest reuses the **same** risk and broker code paths as paper trading (no divergent reimplementation).
- Strategy gets a read-only market view; no network, no DB, no clock beyond injected.
