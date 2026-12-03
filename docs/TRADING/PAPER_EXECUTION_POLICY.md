# Paper Execution Policy
Status: DRAFT (Phase 0). Staleness values PROVISIONAL.

1. **No fill on stale data.** Fill requires pool snapshot age ≤ limit for the order's profile (limits FT-3/FT-4 in [Freshness](../DATA/PROVENANCE_AND_FRESHNESS.md): entry ≤ 15 s short / ≤ 60 s extended; exit ≤ 60 s else degraded-exit rule). Age measured against engine clock at fill time using provider/source timestamp *and* fetch time; whichever is older governs.
2. **No fill on conflict.** Material provider disagreement ⇒ `REJECTED_AT_FILL` for entries.
3. **Liquidity-bound.** Fill quantity ≤ allowed fraction of verified liquidity; excess unfilled (partial) or rejected.
4. **Realistic costs always.** Fees, price impact, slippage, priority fee are mandatory; no zero-cost shortcuts, including in backtests.
5. **Pessimistic bias.** When uncertain between two prices, use the less favorable one; document model uncertainty.
6. **Exit under degraded data**: conservative haircut price, flagged, never better than last verified price adjusted for impact.
7. **Determinism**: same inputs/model version ⇒ same fill. Stochastic components seeded and logged.
8. **Clock safety**: if wall-clock jump/sleep gap detected since data fetch, treat data as stale.
9. **No retroactive fills**: fills cannot be created for past timestamps in live paper mode.
10. **Model versioning**: fill/fee/slippage model has a version stored on every fill; changing it is a reviewed change; historical fills never recomputed in place.
11. **Fidelity monitoring**: periodically compare modeled fills with quote references (e.g., Jupiter quotes) to measure model error; drift beyond tolerance raises P2.
