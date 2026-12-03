# Strategy Approval Workflow
Status: DRAFT (Phase 0)

## Steps
1. **Proposal**: agent/operator files proposal (hypothesis, expected edge, risks, parameters).
2. **Backtest**: run per [Backtesting](BACKTESTING.md); results frozen.
3. **Candidate paper test**: shadow run on live data in separate virtual book for minimum duration/trade count (PROVISIONAL: ≥ 14 days and ≥ 30 validated trades, no data-gap contamination; operator may set stricter).
4. **Evidence package** auto-generated: reproducibility package, metrics ([Performance](PERFORMANCE_EVALUATION.md)), comparison vs active, risk-limit compliance, failure/anomaly list, data quality report, known limitations.
5. **Operator review**: Approve / Reject / Request changes (new version). Decision record includes operator note, timestamp, evidence hash.
6. **Activation**: separate explicit action; takes effect only when flat or per operator-chosen transition mode (default: no new entries under old version; existing positions managed by their original version's exit rules until closed).
7. **Post-activation watch**: heightened monitoring window; auto-pause (not auto-change) on breach of approved risk limits.

## Rejection
Recorded with reason; version retained; cannot be re-submitted unchanged.

## Gate checks (automated, advisory to operator)
Reproducible build ✔ · no risk-limit violations in test ✔ · data quality over threshold ✔ · sufficient sample ✔ · not tuned on candidate-test data ✔ · tests pass ✔.
Gates can fail a package; **passing gates never auto-approves**.
