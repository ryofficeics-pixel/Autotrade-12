# Data Normalization
Status: DRAFT (Phase 0)

## Pipeline
`raw response → (store raw ref, bounded) → parse (strict schema) → canonical model → validate → emit observation`

## Canonical models (logical)
`TokenObservation(mint, symbol?, name?, decimals, program(Token|Token-2022), …)`, `PoolObservation(pool_address, dex, pool_type, base_mint, quote_mint, …)`, `MarketSnapshot(pool_id, price_native, price_usd, liquidity_usd, liquidity_base/quote reserves?, volume windows, txn counts, fdv/mcap?, source_ts, fetched_at, provider)`, `TradeEvent(signature, slot, block_time, pool, side, amounts, trader?)`, `SecurityAssessment(...)`.

## Rules
- Strict parsing: unknown fields ignored but logged at debug; missing required ⇒ observation invalid (not defaulted).
- Numbers: parse as Decimal/int from strings; no float for money/amounts; base-unit integers with decimals.
- Units explicit (USD vs native vs lamports). Quote asset recorded; price orientation (base/quote) normalized and tested.
- Symbols/names are display-only, untrusted (can be spoofed/malicious strings; sanitized for UI).
- Range checks: non-negative, plausible bounds, price/liquidity ratios; timestamps not in the future beyond skew tolerance.
- Provider-specific quirks isolated in adapters; schema drift detected by contract tests on recorded fixtures; unexpected shape ⇒ provider degraded + alert.
- Every observation carries `observation_id`, provider, endpoint, request time, response time, source timestamp (if any), adapter version.
