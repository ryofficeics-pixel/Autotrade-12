# Non-Functional Requirements
Status: DRAFT (Phase 0). Numeric targets PROVISIONAL until benchmarked ([Benchmarks](../QUALITY/PERFORMANCE_BENCHMARKS.md)).

| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Reliability | Engine recovers from crash/power loss with consistent ledger; target RTO < 2 min after restart |
| NFR-2 | Correctness | Financial invariants enforced in code and DB constraints ([Invariants](../QUALITY/SYSTEM_INVARIANTS.md)) |
| NFR-3 | Latency | Signal→paper decision p95 < 1 s from fresh data (PROVISIONAL) |
| NFR-4 | Resource | Idle+active engine ≤ ~1 GB RAM, ≤ 1 CPU core avg on a laptop (PROVISIONAL) |
| NFR-5 | Storage | DB growth bounded by retention; hard cap alert at configurable size (default 10 GB, PROVISIONAL) |
| NFR-6 | Security | Bind 127.0.0.1 only; no secrets in Git/logs ([Security](../SECURITY/SECURITY_POLICY.md)) |
| NFR-7 | Cost | Operate within free/low-cost provider tiers; budgeted request rates |
| NFR-8 | Maintainability | One developer can understand/run; few dependencies; module boundaries enforced |
| NFR-9 | Observability | Structured logs, health endpoint, data-freshness metrics |
| NFR-10 | Portability | Windows 10 primary; no WSL/Docker requirement |
| NFR-11 | Auditability | Every order traceable to data refs, strategy version, risk decision |
| NFR-12 | Determinism | Replay of stored data + config yields identical decisions/fills |
| NFR-13 | Laptop behavior | Handle sleep/hibernate/clock jumps; detect gaps ([Windows Runtime](../ARCHITECTURE/WINDOWS_RUNTIME.md)) |
| NFR-14 | Testability | Time and providers injectable; replay harness |
