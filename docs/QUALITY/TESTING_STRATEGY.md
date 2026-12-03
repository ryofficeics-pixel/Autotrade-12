# Testing Strategy
Status: DRAFT (Phase 0)

| Layer | Scope | Notes |
|---|---|---|
| Unit | pure logic: sizing, fills, accounting, freshness, state machines | fast, deterministic, no network; property-based (Hypothesis — CANDIDATE) for money/ledger |
| Contract | provider adapters vs recorded fixtures; schema drift detection | fixtures include malformed/hostile |
| Integration | storage + engine modules with temp SQLite | migrations, constraints, triggers |
| Replay/golden | recorded market data → expected signals/orders/fills/PnL | determinism check (NFR-12) |
| Invariant | INV-xx tests ([Invariants](SYSTEM_INVARIANTS.md)) | mandatory |
| Regression | RS-xx ([Scenarios](REGRESSION_SCENARIOS.md)) | mandatory, never skipped |
| API | auth, validation, contract (OpenAPI) | |
| UI | component tests + a few Playwright smoke tests | minimal |
| Crash/recovery | kill -9 at injected points; restart; verify ledger | critical |
| Stress/perf | [Stress](STRESS_TESTING.md), [Benchmarks](PERFORMANCE_BENCHMARKS.md) | |
| Security | [Security Testing](../SECURITY/SECURITY_TESTING.md) | |
| Windows | CI/manual on Windows 10: paths, service/task start, sleep-resume | manual checklist until automated |

## Principles
Test behavior not implementation; time/providers injected; no live network in CI; coverage is a signal, not a target — branch coverage on risk/broker/ledger required high (target ≥ 90%, PROVISIONAL); mutation testing for financial modules (CANDIDATE).
Test evidence recorded truthfully ([Audit Protocol](CONTINUOUS_AUDIT_PROTOCOL.md)).
