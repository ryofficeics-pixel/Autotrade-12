# Monitoring
Status: DRAFT (Phase 0). Local only; no external monitoring stack.

`/health` + dashboard panels:
| Signal | Alert threshold (PROVISIONAL) |
|---|---|
| Provider status/circuit state, error rate, latency | any OPEN breaker |
| Request budget usage per provider/quota | ≥ 80% |
| Data freshness per focus set/open position | stale beyond limits |
| Gap intervals (sleep/outage) | any |
| Ledger verifier / invariant status | any failure ⇒ P0/P1 flow |
| Risk state (breakers, daily PnL, drawdown) | any trip |
| DB sizes, free disk | 70/85/95% budget; free < 2 GB |
| Engine RAM/CPU | > targets |
| Engine uptime/restarts, crash loops | N restarts/h |
| Clock skew | > tolerance |
Alerts: UI banner + log; optional Windows toast (Phase 3+). No paging/external services unless approved. Metrics kept in `core.db`/memory rolling window; no Prometheus.
