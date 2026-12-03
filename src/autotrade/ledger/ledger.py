"""Double-entry ledger. Signed micro-USD, debit positive; every posting sums to zero.
Time is epoch-ms UTC integer (provider timestamps stored separately)."""

from __future__ import annotations

import hashlib
import re
import sqlite3
from dataclasses import dataclass

from autotrade.core.errors import AutotradeError
from autotrade.storage.db import scalar_int

FIXED_ACCOUNTS = frozenset(
    {"CASH_USD", "FEES_EXPENSE", "REALIZED_PNL", "UNREALIZED_PNL_ADJ", "EQUITY_CAPITAL", "WRITE_OFF", "ROUNDING"}
)
_POS = re.compile(r"POSITION:.+")


class LedgerError(AutotradeError):
    pass


@dataclass(frozen=True)
class Entry:
    account: str
    amount_micro: int


def _check(entries: list[Entry]) -> None:
    if len(entries) < 2:
        raise LedgerError("posting needs >= 2 entries")
    total = 0
    for e in entries:
        if not isinstance(e, Entry):
            raise LedgerError("invalid entry")
        if type(e.amount_micro) is not int or e.amount_micro == 0:
            raise LedgerError(f"amount must be nonzero int: {e!r}")
        if e.account not in FIXED_ACCOUNTS and not _POS.fullmatch(e.account):
            raise LedgerError(f"unknown account: {e.account!r}")
        total += e.amount_micro
    if total != 0:
        raise LedgerError(f"unbalanced posting: sum={total}")


def _fingerprint(ts_ms: int, memo: str, entries: list[Entry]) -> str:
    body = f"{ts_ms}|{memo}|" + ";".join(f"{e.account}={e.amount_micro}" for e in entries)
    return hashlib.sha256(body.encode()).hexdigest()


class Ledger:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._c = conn

    def post(self, posting_id: str, ts_ms: int, memo: str, entries: list[Entry]) -> bool:
        """Atomic, idempotent by posting_id. True if written, False if identical replay.
        Same id with different content raises (INV-10)."""
        try:
            self._c.execute("BEGIN IMMEDIATE")
            written = self.post_in_tx(posting_id, ts_ms, memo, entries)
            self._c.execute("COMMIT")
            return written
        except (sqlite3.Error, LedgerError) as e:
            if self._c.in_transaction:
                self._c.execute("ROLLBACK")
            if isinstance(e, LedgerError):
                raise
            raise LedgerError(f"post failed: {e}") from e

    def post_in_tx(self, posting_id: str, ts_ms: int, memo: str, entries: list[Entry]) -> bool:
        """Same as post() but inside a transaction owned by the caller (e.g. broker fill)."""
        if not self._c.in_transaction:
            raise LedgerError("post_in_tx requires an open transaction")
        if not isinstance(posting_id, str) or not posting_id:
            raise LedgerError("posting_id required")
        if type(ts_ms) is not int or ts_ms < 0:
            raise LedgerError("ts_ms must be non-negative int")
        _check(entries)
        fp = _fingerprint(ts_ms, memo, entries)
        row = self._c.execute("SELECT fingerprint FROM ledger_posting WHERE posting_id=?", (posting_id,)).fetchone()
        if row is not None:
            if row[0] != fp:
                raise LedgerError(f"posting_id {posting_id!r} reused with different content")
            return False
        self._c.execute(
            "INSERT INTO ledger_posting(posting_id,ts_ms,memo,fingerprint) VALUES(?,?,?,?)",
            (posting_id, ts_ms, memo, fp),
        )
        self._c.executemany(
            "INSERT INTO ledger_entry(posting_id,account,amount_micro) VALUES(?,?,?)",
            [(posting_id, e.account, e.amount_micro) for e in entries],
        )
        return True

    def balance(self, account: str) -> int:
        return scalar_int(self._c, "SELECT COALESCE(SUM(amount_micro),0) FROM ledger_entry WHERE account=?", (account,))

    def verify(self) -> None:
        """Σ entries = 0 overall and per posting; cash >= 0; no position negative."""
        if self._c.execute("SELECT COALESCE(SUM(amount_micro),0) FROM ledger_entry").fetchone()[0] != 0:
            raise LedgerError("ledger does not sum to zero")
        bad = self._c.execute(
            "SELECT posting_id FROM ledger_entry GROUP BY posting_id HAVING SUM(amount_micro)<>0 LIMIT 1"
        ).fetchone()
        if bad:
            raise LedgerError(f"unbalanced posting {bad[0]!r}")
        if self.balance("CASH_USD") < 0:
            raise LedgerError("negative cash")
        neg = self._c.execute(
            "SELECT account FROM ledger_entry WHERE account GLOB 'POSITION:*' "
            "GROUP BY account HAVING SUM(amount_micro)<0 LIMIT 1"
        ).fetchone()
        if neg:
            raise LedgerError(f"negative position cost basis {neg[0]!r}")
