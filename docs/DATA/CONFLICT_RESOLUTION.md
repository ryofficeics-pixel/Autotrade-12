# Conflict Resolution
Status: DRAFT (Phase 0). Tolerances PROVISIONAL.

## What is compared
Price (per pool), liquidity (per pool), pool→mint mapping, decimals, token metadata, authority status (provider claim vs on-chain).

## Tolerances (PROVISIONAL)
| Field | Material conflict if |
|---|---|
| Price | |Δ| > 2% (short profile) / 5% (extended) between fresh, time-aligned sources |
| Liquidity | |Δ| > 20% |
| Identity (mint/pool/decimals) | any mismatch |
| Authorities/extensions | provider claim ≠ on-chain |

## Resolution order
1. Align by time (FT-8); if not alignable ⇒ `UNRESOLVED` (stale), not "resolved".
2. **On-chain data wins** for identity, authorities, extensions, reserves.
3. For price/liquidity: derive from on-chain reserves when available; if provider values differ materially from on-chain-derived, the provider is flagged and its value not used.
4. If sources remain materially inconsistent and no authority can arbitrate ⇒ conflict stays **OPEN**.

## Effects
- OPEN conflict on a token/pool ⇒ **entries blocked** (INV-07); exits use conservative degraded rules; token → QUARANTINED if persistent.
- Conflict record: fields, values, sources, times, resolution, resolver (auto/operator).
- Auto-resolution only by the rules above; never by "pick the nicer number".
- Recurrent conflicts from a provider reduce its trust score and surface in monitoring.
- Operator may mark a conflict acknowledged but cannot force-allow entry in Phase 1 (would need ADR).
