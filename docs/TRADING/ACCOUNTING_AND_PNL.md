# Accounting and PnL
Status: DRAFT (Phase 0)

## Units
Accounting currency USD. Stored as integer **micro-USD**. Token quantities as integer base units with recorded decimals. SOL (and other quote assets) held transiently are valued in USD at fill-time reference price with provenance. Starting equity USD 100.000000 recorded as an initial deposit entry.

## Double-entry ledger
Accounts: `CASH_USD`, `POSITION:<mint>` (cost basis), `FEES_EXPENSE`, `REALIZED_PNL`, `UNREALIZED_PNL_ADJ` (valuation), `EQUITY_CAPITAL`, `WRITE_OFF`. Every fill produces balanced entries in one transaction; entries append-only; corrections via reversing entries.

## Cost basis & PnL
- Cost basis: average cost per position (no averaging down, so effectively single-lot; partial sells reduce proportionally). Method fixed and documented; changes need ADR.
- **Realized PnL** = proceeds − cost basis of sold quantity − fees (all fees included, in USD).
- **Unrealized PnL** = executable-value mark − remaining cost basis (executable value = estimated net proceeds of liquidating at current liquidity, after impact/fees).
- **Equity** = cash + Σ executable-value of open positions.
- **Daily PnL** = realized(day) + Δunrealized(day); used by risk ([Risk Policy](RISK_POLICY.md)).

## Integrity
- Idempotent posting keyed by fill id → no duplicate PnL ([INV-10](../QUALITY/SYSTEM_INVARIANTS.md)).
- Balance verifier: Σ entries = 0; cash ≥ 0; position qty = Σ fills; equity reconciles to components. Runs on startup, hourly, and after each fill (cheap checks).
- Rounding: round half to even at defined points; residual to `ROUNDING` account; tested.
- Write-offs (rugged/stuck tokens) via explicit reason-coded entries, never deletions.
- Reports derive solely from ledger; no separate mutable PnL counters.
