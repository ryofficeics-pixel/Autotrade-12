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

MIGRATIONS = [Migration(1, "ledger_core", _M1)]
