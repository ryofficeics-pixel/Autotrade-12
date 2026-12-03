# Fees, Slippage and Liquidity
Status: DRAFT (Phase 0). Models are versioned; parameters PROVISIONAL.

## Cost components per swap
1. **Pool/DEX fee** (from pool metadata; AMM-type specific).
2. **Price impact** from pool reserves/liquidity and order size (AMM curve or liquidity-depth approximation; concentrated-liquidity pools need tick-aware estimate or conservative approximation).
3. **Slippage/latency drift**: adverse price movement between decision and execution (distribution estimated from stored snapshots; deterministic conservative default until calibrated).
4. **Network + priority fees**: SOL-denominated estimate converted to USD; relevant on tiny USD 100 capital (fixed costs are material).
5. **Token transfer fees** (Token-2022 transfer-fee extension) — if present, deducted in the model or token rejected.
6. **Quote conversion** SOL↔USD with reference-price provenance.

## Liquidity handling
- Usable liquidity = verified liquidity (cross-checked). Unknown/unverified ⇒ zero usable.
- Max order = RP-08 × liquidity; larger ⇒ partial or reject.
- Honeypot-like behavior (sells much worse than buys) is a rejection signal; exit simulation uses sell-side impact.
- Liquidity can be pulled: positions in pools with liquidity collapse are flagged STUCK/safety exit; backtests must model this using historical snapshots.

## Calibration
Compare modeled vs quoted execution (reference quotes) → store error stats → adjust model version (reviewed). Conservative until ≥ N samples (PROVISIONAL).

## Reporting
Every trade report separates gross PnL, fees, impact, slippage.
