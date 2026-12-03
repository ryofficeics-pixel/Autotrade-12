# Backtesting
Status: DRAFT (Phase 0)

## Principles
Same risk engine, broker and fill models as paper trading (shared code, simulation clock). Point-in-time data only.

## Biases to control (Autotrade-11 lesson 5)
| Bias | Control |
|---|---|
| Survivorship / historical universe | universe built from tokens **as discovered at the time**, including those later rugged/dead/delisted; stored discovery history is the source; no retroactive filtering by future outcome |
| Look-ahead | features computed from data with `observed_at ≤ t`; provenance timestamps enforced; tests inject future data to prove rejection |
| Liquidity optimism | fills bounded by historical liquidity at t; partial fills; size caps |
| Slippage/fees | mandatory models ([Fees](FEES_SLIPPAGE_LIQUIDITY.md)) |
| Data gaps | gaps excluded or treated as no-trade; reported |
| Overfitting | [Experiment Protocol](EXPERIMENT_PROTOCOL.md): walk-forward, holdout, trial logging |
| Stale fills | same freshness rules apply on replay data |
| Selection of good periods | report across regimes; no cherry-picking windows |

## Data limits
Available history is limited by what the system itself recorded plus provider historical APIs; early backtests have small samples. Reports must state sample size and coverage. Insufficient data ⇒ "insufficient evidence", not a pass.

## Outputs
Trade list, equity curve, metrics ([Performance](PERFORMANCE_EVALUATION.md)), cost breakdown, rejection counts by reason, coverage report, reproducibility package.

## Execution
Separate worker process, read-only access to market data; deterministic; results hash stored.
