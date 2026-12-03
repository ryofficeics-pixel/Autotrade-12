# System Architecture
Status: DRAFT (Phase 0)

## Style
Modular monolith: **one Python engine process** (asyncio) containing modules with enforced boundaries ([Module Boundaries](MODULE_BOUNDARIES.md)); serves REST/WS API and static UI on `127.0.0.1`. SQLite file is the single source of state.

```
 Browser UI (React)  ──REST/WS──┐
                                ▼
┌───────────────────── Engine process (Windows, background) ─────────────────────┐
│ API layer ─ read models / control commands                                      │
│ Scheduler/Supervisor                                                            │
│ Providers ─▶ Normalizer ─▶ Validation/Identity ─▶ Market State Store            │
│                                       │                                         │
│                              Screening/Eligibility                              │
│                                       ▼                                         │
│ Strategy Engine ─signals─▶ Order Intent ─▶ RISK ENGINE ─approved─▶ Paper Broker │
│                                                            │                    │
│                                                      Ledger/Accounting         │
│ Audit log · Backtest runner (separate short-lived process) · Maintenance jobs   │
└──────────────────────────────────┬──────────────────────────────────────────────┘
                                   ▼
                          SQLite (WAL) + backups
```

## Key properties
1. **Browser independence**: UI is a client. Engine has no dependency on an open tab; no engine logic in the browser.
2. **Single writer**: one DB writer task serializes writes; readers use WAL snapshots.
3. **Risk independence**: risk engine consumes order intents + market/ledger state; strategy modules cannot import risk internals or the broker ([Module Boundaries](MODULE_BOUNDARIES.md)).
4. **Fail closed**: missing/stale/conflicting data ⇒ no entry.
5. **Deterministic core**: clock and providers injected; replay-able.
6. **Observe-only default**: engine starts with trading disabled until operator enables.

## Processes
| Process | Lifetime | Purpose |
|---|---|---|
| engine | long-running | everything above |
| backtest worker | per job | CPU-heavy simulation; read-only DB access, writes results via engine API/own file |
| CLI (admin) | per command | backup, verify, migrate (Phase 1+) |

## Concurrency model
asyncio tasks per concern (provider pollers, verification, strategy tick, broker tick, maintenance). CPU work off-loop. Bounded queues with backpressure; drop-oldest only for non-critical telemetry.

## Time
Engine monotonic + UTC wall clock; provider timestamps stored separately; clock-skew and sleep/resume detection ([Windows Runtime](WINDOWS_RUNTIME.md)).

## Configuration
Versioned config files (non-secret) in repo-external local directory; secrets separate ([Secrets](../SECURITY/SECRET_MANAGEMENT.md)). Risk and strategy parameters are **not** ordinary config: they are versioned approved artifacts ([Governance](../TRADING/STRATEGY_GOVERNANCE.md)).
