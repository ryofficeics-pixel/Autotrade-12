# Token Lifecycle
Status: DRAFT (Phase 0)

```
DISCOVERED → IDENTIFIED → VALIDATED → SCREENING_ELIGIBLE → STRATEGY_ELIGIBLE
     │            │            │              │                   │
     └────────────┴────────────┴──────────────┴───────────────────┴──▶ QUARANTINED (recoverable) / REJECTED (policy fail)
```

| State | Entry condition | Exit |
|---|---|---|
| DISCOVERED | seen from any provider | identity resolved → IDENTIFIED; unresolved N times → QUARANTINED |
| IDENTIFIED | mint+pool(s) resolved, normalized, internally consistent | validation passes → VALIDATED |
| VALIDATED | on-chain verification complete; no unresolved conflicts; Token-2022 fully understood; metadata cross-checked | screening pass → SCREENING_ELIGIBLE |
| SCREENING_ELIGIBLE | passes [screening](../TRADING/SCREENING_AND_ELIGIBILITY.md) | strategy filters → STRATEGY_ELIGIBLE |
| STRATEGY_ELIGIBLE | passes strategy-specific filters (per active/candidate version) | on loss → back/QUARANTINED/REJECTED |
| QUARANTINED | failed or *unknown* validation, conflict, provider outage affecting the token | re-validation with backoff; ≥ max attempts → REJECTED |
| REJECTED | definitive policy failure (e.g., dangerous extension, freeze authority policy) | re-evaluated only after cooldown or on-chain change event |

## Rules
- Transitions are logged (reason codes, data refs). Demotion is immediate when a check fails; promotion requires all checks fresh.
- **Unknown ⇒ QUARANTINED**, never VALIDATED.
- Open positions in tokens that demote trigger safety review ([Entry/Exit](../TRADING/ENTRY_EXIT_LOGIC.md)).
- Strategy eligibility is per strategy version; a token can be eligible for one and not another.
- Quarantine/rejection reasons are queryable for universe-bias analysis.
