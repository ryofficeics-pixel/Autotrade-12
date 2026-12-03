"""Position and account views derived only from fills + ledger (INV-10: no separate PnL counters)."""

from __future__ import annotations

import sqlite3

from autotrade.core.amm import executable_sell_value
from autotrade.ledger.ledger import Ledger
from autotrade.marketstate.freshness import PoolSnapshot, is_fresh
from autotrade.storage.db import scalar_int


def position_qty(conn: sqlite3.Connection, mint: str) -> int:
    return scalar_int(conn, "SELECT COALESCE(SUM(qty_delta),0) FROM paper_fill WHERE mint=?", (mint,))


def open_positions(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute("SELECT mint, SUM(qty_delta) q FROM paper_fill GROUP BY mint HAVING q > 0").fetchall()
    return {m: q for m, q in rows}


def mark_positions(
    conn: sqlite3.Connection,
    snaps: dict[str, PoolSnapshot],
    now_ms: int,
    mark_max_age_ms: int,
    unknown_source_max_age_ms: int,
    network_fee_usd_micro: int,
    gap_since_ms: int | None = None,
) -> tuple[dict[str, int], bool]:
    """Executable-value marks. Missing/stale/conflicting data ⇒ mark 0 (pessimistic), complete=False."""
    marks: dict[str, int] = {}
    complete = True
    for mint, qty in open_positions(conn).items():
        s = snaps.get(mint)
        if (
            s is None
            or s.mint != mint
            or s.conflict
            or not is_fresh(s, now_ms, mark_max_age_ms, unknown_source_max_age_ms, gap_since_ms)
        ):
            marks[mint] = 0
            complete = False
            continue
        marks[mint] = executable_sell_value(qty, s.reserve_usd_micro, s.reserve_token, s.fee_bps, network_fee_usd_micro)
    return marks, complete


def equity(ledger: Ledger, marks: dict[str, int]) -> int:
    return ledger.balance("CASH_USD") + sum(marks.values())


def consecutive_losses(conn: sqlite3.Connection) -> int:
    """Count trailing losing round-trips: a SELL whose posting credits less to cash than the
    basis it removed (net realized < 0), across all mints, newest first."""
    rows = conn.execute(
        "SELECT f.fill_id FROM paper_fill f WHERE f.side='SELL' ORDER BY f.filled_at_ms DESC, f.rowid DESC"
    ).fetchall()
    n = 0
    for (fid,) in rows:
        cash = conn.execute(
            "SELECT COALESCE(SUM(amount_micro),0) FROM ledger_entry WHERE posting_id=? AND account='CASH_USD'", (fid,)
        ).fetchone()[0]
        basis = -conn.execute(
            "SELECT COALESCE(SUM(amount_micro),0) FROM ledger_entry WHERE posting_id=? AND account GLOB 'POSITION:*'",
            (fid,),
        ).fetchone()[0]
        if cash - basis < 0:
            n += 1
        else:
            break
    return n
