# Experiment Protocol
Status: DRAFT (Phase 0)

1. **Pre-registration**: hypothesis, metric(s), parameter space, data window, acceptance criteria, stored *before* running. Changing criteria after seeing results ⇒ new experiment.
2. **Data split**: train / validation / holdout by time (walk-forward). Holdout touched once. Candidate paper test is the final out-of-sample stage.
3. **Parameter search discipline**: limit trial count; record all trials (not only the best); report multiple-testing adjustment (e.g., deflated metrics) — method TBD in Phase 3.
4. **Cost realism**: use the standard fee/slippage/liquidity models ([Fees](FEES_SLIPPAGE_LIQUIDITY.md)); optimistic overrides forbidden.
5. **Universe integrity**: point-in-time universe including dead tokens ([Backtesting](BACKTESTING.md)).
6. **Isolation**: experiments run in backtest worker or shadow book; zero influence on active book/risk.
7. **Reproducibility**: seed, code SHA, data hash stored; rerun must match.
8. **Reporting**: effect sizes with uncertainty (bootstrap CI), sample size, regime breakdown, drawdown, failure cases. Report negative results.
9. **Retention**: results kept in `backtest.db`; summaries linked from approval packages.
10. **Agent limits**: agents may run experiments; they may not change acceptance criteria post hoc or auto-promote.
