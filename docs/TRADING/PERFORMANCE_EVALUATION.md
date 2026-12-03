# Performance Evaluation
Status: DRAFT (Phase 0). Thresholds PROVISIONAL; operator decides.

## Metrics
Net PnL (USD, %), after-cost expectancy per trade, win rate, payoff ratio, profit factor, max drawdown (executable-value basis), time under water, Sharpe/Sortino (noted as weak for fat-tailed memecoin returns), tail loss (worst trades, CVaR), exposure/turnover, average slippage vs model, fill ratio, rejection rate by reason, stuck/rug incidents, concentration (PnL from top trades), per-regime breakdown, profile-wise (short vs extended).

## Statistical honesty
- Report n; confidence intervals via bootstrap; flag if profits depend on 1–3 outliers.
- Compare against baselines: holding SOL, random-entry with same exit/risk, zero-trade.
- Separate in-sample, out-of-sample, candidate-paper results.

## Validated paper history (Autotrade-11 lesson 4)
Readiness counts only **validated** paper-trading history: periods with healthy data (no gaps, no stale/conflict contamination, no invariant failures), complete audit trail, ledger verified, using a fixed approved strategy version and approved risk set. Wall-clock ingestion duration does not count. Required quantities in [Release Criteria](../QUALITY/RELEASE_CRITERIA.md).

## Reports
Daily summary, weekly review, per-strategy-version scorecard, comparison against active version.
