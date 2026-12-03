# Provider Failure and Recovery
Status: DRAFT (Phase 0)

## Rate limiting
Central token-bucket per provider/endpoint, configured ≤ 70% of verified limits (PROVISIONAL); honor `Retry-After`/429; priority queue (positions > verification-for-entry > focus set > wide sweep).

## Retry and backoff
Idempotent GETs only; exponential backoff with full jitter (base 1 s, cap 60 s, max attempts per request class); no retry on 4xx except 408/429. Non-idempotent operations: none expected.

## Circuit breaker per provider
CLOSED → OPEN after N failures/window (PROVISIONAL 5 in 60 s) → HALF_OPEN probe after cool-off → CLOSED on success. State exposed in `/health`.

## Failure effects
| Failure | Effect |
|---|---|
| DEX Screener down | no new discovery; known-token monitoring via on-chain/Jupiter where like-for-like; **entries need ≥ 2 fresh independent price sources**, else blocked |
| Helius down | **no entries** (verification impossible); exits per degraded rule |
| Jupiter down | cross-check missing ⇒ if on-chain-derived price available and conflict-free, entries allowed only if policy says on-chain+primary suffice (PROVISIONAL: require two of three) |
| All down | observe-only, positions flagged, alerts |
| Schema change | provider degraded; contract test failure; raw kept for diagnosis |

## Fallback rules
Fallback only to a source with the same entity (same pool/mint) and field semantics; result marked `FALLBACK` with provenance; never fill backups from unrelated pools or cached stale values; never "carry forward last price" as fresh.

## Recovery
On provider return: cool-off dwell, re-fetch current state, re-validate quarantined tokens, backfill gaps where API supports (documented as best-effort, stamped `BACKFILLED`; backfilled data not used for live fills), resume from checkpoints, record gap intervals. Gaps excluded from validated-history counts.

## Quotas
Monthly credit usage tracked (e.g., Helius credits); approaching quota reduces wide sweep first; exhaustion ⇒ treated as provider down.
