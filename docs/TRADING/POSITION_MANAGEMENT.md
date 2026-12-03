# Position Management
Status: DRAFT (Phase 0)

## States
`OPENING → OPEN → (PARTIALLY_CLOSED) → CLOSING → CLOSED`, plus `STUCK` (cannot exit/value reliably).

## Rules
- Long-only spot; no leverage; one position per token (mint) per book; no averaging down.
- Stop defined at entry; stored with position; immutable by strategy after entry except tightening (never loosening) if the strategy version allows.
- Positions reference the strategy version that opened them; exit rules follow that version until closed.
- Mark-to-market every valuation cycle using **executable-value estimate** (price impact of selling whole position at current liquidity), not mid price alone — prevents overstating equity for illiquid positions.
- Unrealized PnL feeds daily-loss and drawdown ([Risk Policy](RISK_POLICY.md)).
- STUCK handling: valued at conservative haircut; counted fully in exposure; flagged; operator alerted; excluded from new-entry capital.
- Dust: residual below minimum notional can be written off by explicit ledger entry (reason-coded).
- Reconciliation: position quantity = Σ fills; verified periodically against ledger.
