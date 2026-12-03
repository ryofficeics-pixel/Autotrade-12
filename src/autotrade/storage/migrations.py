"""Ordered migration list. Append only; never edit an applied migration."""

from .migrate import Migration

_M1 = """
CREATE TABLE ledger_posting(
  posting_id TEXT PRIMARY KEY,
  ts_ms INTEGER NOT NULL,
  memo TEXT NOT NULL,
  fingerprint TEXT NOT NULL
) STRICT;
CREATE TABLE ledger_entry(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  posting_id TEXT NOT NULL REFERENCES ledger_posting(posting_id),
  account TEXT NOT NULL CHECK (account IN ('CASH_USD','FEES_EXPENSE','REALIZED_PNL','UNREALIZED_PNL_ADJ','EQUITY_CAPITAL','WRITE_OFF','ROUNDING') OR (account GLOB 'POSITION:?*')),
  amount_micro INTEGER NOT NULL CHECK (amount_micro <> 0)
) STRICT;
CREATE INDEX ix_ledger_entry_account ON ledger_entry(account);
CREATE INDEX ix_ledger_entry_posting ON ledger_entry(posting_id);
CREATE TRIGGER ledger_entry_no_update BEFORE UPDATE ON ledger_entry BEGIN SELECT RAISE(ABORT,'ledger is append-only'); END;
CREATE TRIGGER ledger_entry_no_delete BEFORE DELETE ON ledger_entry BEGIN SELECT RAISE(ABORT,'ledger is append-only'); END;
CREATE TRIGGER ledger_posting_no_update BEFORE UPDATE ON ledger_posting BEGIN SELECT RAISE(ABORT,'ledger is append-only'); END;
CREATE TRIGGER ledger_posting_no_delete BEFORE DELETE ON ledger_posting BEGIN SELECT RAISE(ABORT,'ledger is append-only'); END;
"""

_M2 = """
CREATE TABLE risk_decision(
  decision_id TEXT PRIMARY KEY,
  intent_id TEXT NOT NULL UNIQUE,
  side TEXT NOT NULL CHECK (side IN ('BUY','SELL')),
  mint TEXT NOT NULL,
  pool_id TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('APPROVED','REJECTED')),
  size_usd_micro INTEGER NOT NULL CHECK (size_usd_micro >= 0),
  sell_qty INTEGER NOT NULL CHECK (sell_qty >= 0),
  reasons TEXT NOT NULL,
  params_version TEXT NOT NULL,
  strategy_version TEXT NOT NULL,
  data_refs TEXT NOT NULL,
  decided_at_ms INTEGER NOT NULL,
  expires_at_ms INTEGER NOT NULL
) STRICT;
CREATE TABLE paper_fill(
  fill_id TEXT PRIMARY KEY,
  decision_id TEXT NOT NULL UNIQUE REFERENCES risk_decision(decision_id),
  side TEXT NOT NULL CHECK (side IN ('BUY','SELL')),
  mint TEXT NOT NULL,
  pool_id TEXT NOT NULL,
  qty_delta INTEGER NOT NULL CHECK (qty_delta <> 0),
  gross_usd_micro INTEGER NOT NULL,
  lp_fee_usd_micro INTEGER NOT NULL,
  network_fee_usd_micro INTEGER NOT NULL,
  model_version TEXT NOT NULL,
  data_refs TEXT NOT NULL,
  filled_at_ms INTEGER NOT NULL
) STRICT;
CREATE INDEX ix_paper_fill_mint ON paper_fill(mint);
CREATE TABLE breaker_event(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  breaker TEXT NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('TRIP','RESUME')),
  reason TEXT NOT NULL,
  actor TEXT NOT NULL,
  at_ms INTEGER NOT NULL
) STRICT;
CREATE TRIGGER risk_decision_no_update BEFORE UPDATE ON risk_decision BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER risk_decision_no_delete BEFORE DELETE ON risk_decision BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER paper_fill_no_update BEFORE UPDATE ON paper_fill BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER paper_fill_no_delete BEFORE DELETE ON paper_fill BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER breaker_event_no_update BEFORE UPDATE ON breaker_event BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER breaker_event_no_delete BEFORE DELETE ON breaker_event BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER paper_fill_requires_approved BEFORE INSERT ON paper_fill
WHEN (SELECT status FROM risk_decision WHERE decision_id = NEW.decision_id) IS NOT 'APPROVED'
BEGIN SELECT RAISE(ABORT,'fill requires APPROVED risk decision'); END;
"""

_M3 = """
CREATE TABLE equity_mark(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at_ms INTEGER NOT NULL,
  equity_usd_micro INTEGER NOT NULL,
  cash_usd_micro INTEGER NOT NULL,
  marks_complete INTEGER NOT NULL CHECK (marks_complete IN (0,1))
) STRICT;
CREATE INDEX ix_equity_mark_at ON equity_mark(at_ms);
CREATE TABLE risk_parameter_set(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  version TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL CHECK (status IN ('INTERIM_SIGNED','APPROVED')),
  params_json TEXT NOT NULL,
  signed_by TEXT NOT NULL CHECK (length(trim(signed_by)) > 0),
  note TEXT NOT NULL CHECK (length(trim(note)) > 0),
  signed_at_ms INTEGER NOT NULL
) STRICT;
CREATE TRIGGER equity_mark_no_update BEFORE UPDATE ON equity_mark BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER equity_mark_no_delete BEFORE DELETE ON equity_mark BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER risk_set_no_update BEFORE UPDATE ON risk_parameter_set BEGIN SELECT RAISE(ABORT,'append-only'); END;
CREATE TRIGGER risk_set_no_delete BEFORE DELETE ON risk_parameter_set BEGIN SELECT RAISE(ABORT,'append-only'); END;
"""

MIGRATIONS = [
    Migration(1, "ledger_core", _M1),
    Migration(2, "risk_broker_core", _M2),
    Migration(3, "equity_marks_and_signed_risk_sets", _M3),
]
