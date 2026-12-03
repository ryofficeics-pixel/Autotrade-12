# Performance Benchmarks
Status: DRAFT (Phase 0). Targets are PROVISIONAL; baselines measured on the operator's laptop in Phase 1.

| Metric | Target |
|---|---|
| Snapshot normalize+store throughput | ≥ 500/s sustained |
| Signal→risk decision latency (p95) | < 100 ms |
| Risk+broker fill simulation (p95) | < 50 ms |
| Verification of one mint (cached RPC miss) | < 2 s |
| API read p95 | < 100 ms |
| Engine RAM steady state | ≤ 1 GB |
| CPU average | ≤ 1 core |
| DB write latency (ledger txn, synchronous=FULL) p95 | < 20 ms |
| Startup to observe-only ready | < 30 s |
| Backup of 1 GB DB | < 2 min |
Benchmarks are reproducible scripts (Phase 1+), results stored per release; regressions > 20% need review.
