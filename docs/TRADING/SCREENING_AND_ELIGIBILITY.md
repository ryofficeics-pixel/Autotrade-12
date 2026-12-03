# Screening and Eligibility
Status: DRAFT (Phase 0). All thresholds PROVISIONAL (operator approval required).

## Two layers
1. **Screening eligibility** (system-wide, strategy-independent, safety/liquidity floor) → `SCREENING_ELIGIBLE`.
2. **Strategy eligibility** (strategy-specific) → `STRATEGY_ELIGIBLE`.

## Screening checks (all must pass; unknown = fail)
| Check | Provisional rule |
|---|---|
| Identity resolved, mint ≠ pool, primary pool chosen | required |
| On-chain verification complete | required; unknown ⇒ QUARANTINED |
| Mint authority / freeze authority | policy-defined; unknown ⇒ fail |
| Token-2022 extensions fully parsed | any unknown/unparsed extension ⇒ fail ([Token-2022](../DATA/ONCHAIN_VERIFICATION.md)) |
| Dangerous extensions (permanent delegate, transfer hook, non-zero transfer fee, etc.) | reject unless explicitly allowed by policy |
| Liquidity (USD) | ≥ RP-07 (USD 25,000, PROVISIONAL) |
| Pool age | ≥ RP-15 (PROVISIONAL) |
| 24h volume / trade count | ≥ RP-16 (PROVISIONAL) |
| Provider agreement | price/liquidity within conflict tolerance ([Conflict](../DATA/CONFLICT_RESOLUTION.md)) |
| Data freshness | all inputs fresh |
| Quote asset | allowed set (SOL, USDC; others need approval) |

## Strategy eligibility
Declared inside strategy version (e.g., momentum thresholds). Cannot relax screening checks.

## Re-evaluation
Eligibility is continuously re-checked; loss of eligibility blocks new entries and triggers exit-review for open positions (not automatic panic sell unless exit rules say so).

## Output
Every transition stores reason codes (machine-readable) for audit and universe-bias analysis.
