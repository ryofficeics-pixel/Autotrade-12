# Data Provenance and Freshness
Status: DRAFT (Phase 0). Limits PROVISIONAL (operator approval, calibrate in Phase 1/2).

## Provenance (required on every material datum)
`provider, endpoint, request_id/params hash, requested_at, received_at (engine UTC), source_ts (if provided), slot (on-chain), adapter_version, raw_ref`.
Derived values (e.g., verified liquidity) store `inputs[]` observation ids.

## Freshness
`age = engine_now − min(received_at-based age, source_ts-based age)` — the **older** governs; if `source_ts` absent, only fetch-time age is known and the datum is flagged `SOURCE_TS_UNKNOWN` (stricter limit).

| ID | Use | Max age (PROVISIONAL) |
|---|---|---|
| FT-1 | Entry decision, short profile | 15 s |
| FT-2 | Entry decision, extended profile | 60 s |
| FT-3 | Paper entry fill (fill-time recheck) | same as FT-1/FT-2 |
| FT-4 | Exit evaluation/fill | 60 s; beyond ⇒ degraded-exit rule |
| FT-5 | Mark-to-market for risk | 60 s; beyond ⇒ flag + conservative haircut + breaker consideration |
| FT-6 | Security assessment (authorities/extensions) | 1 h for entry; re-verify on each entry; 24 h for monitoring |
| FT-7 | Metadata | 24 h |
| FT-8 | Cross-provider confirmation pair | observations within 30 s of each other |

## Rules
- Staleness is evaluated at **use time**, not at write time; stored "latest" rows carry timestamps, consumers must check.
- Stale data may be *displayed* with a visible stale badge; never used for entry/fill.
- Gaps (sleep, outage) invalidate all freshness; recorded as gap intervals.
- Clock skew vs. RPC time beyond tolerance blocks entries.
- Test requirement: INV-01 regression scenarios ([Regression](../QUALITY/REGRESSION_SCENARIOS.md)).
