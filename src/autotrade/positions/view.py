"""Position and account views derived only from fills + ledger (INV-10: no separate PnL counters)."""

from __future__ import annotations

import sqlite3

from autotrade.core.amm import executable_sell_value
from autotrade.core.money import mul_div_half_even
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


def consecutive_losses(conn: sqlite3.Connection, since_ms: int | None = None) -> int:
    """Trailing count of losing exits, newest first, across mints. An exit loses when its cash
    proceeds are below its share of the full buy cost (gross + all buy fees). Positions are
    single-lot (no averaging down), so the cost comes from the latest BUY of that mint before it.
    since_ms: count only exits after an operator resume of the breaker (otherwise a resume re-trips at
    once, because a tripped breaker blocks the winning trade that would end the streak)."""
    sells = conn.execute(
        "SELECT fill_id, mint, -qty_delta, filled_at_ms, rowid FROM paper_fill WHERE side='SELL' AND filled_at_ms > ? "
        "ORDER BY filled_at_ms DESC, rowid DESC",
        (-1 if since_ms is None else since_ms,),
    ).fetchall()
    n = 0
    for fid, mint, qty, at_ms, rid in sells:
        buy = conn.execute(
            "SELECT qty_delta, gross_usd_micro + network_fee_usd_micro FROM paper_fill "
            "WHERE side='BUY' AND mint=? AND (filled_at_ms < ? OR (filled_at_ms = ? AND rowid < ?)) "
            "ORDER BY filled_at_ms DESC, rowid DESC LIMIT 1",
            (mint, at_ms, at_ms, rid),
        ).fetchone()
        if buy is None:
            raise ValueError(f"sell {fid!r} has no preceding buy")  # integrity error, fail closed
        buy_qty, buy_cost = buy
        cost = mul_div_half_even(buy_cost, qty, buy_qty)
        cash = scalar_int(
            conn,
            "SELECT COALESCE(SUM(amount_micro),0) FROM ledger_entry WHERE posting_id=? AND account='CASH_USD'",
            (fid,),
        )
        if cash < cost:
            n += 1
        else:
            break
    return n


def position_cost(conn: sqlite3.Connection, mint: str) -> tuple[int, int] | None:
    """(cost incl. buy fees for the held qty, buy filled_at_ms) from the latest BUY; None if flat."""
    held = position_qty(conn, mint)
    if held <= 0:
        return None
    r = conn.execute(
        "SELECT qty_delta, gross_usd_micro + network_fee_usd_micro, filled_at_ms FROM paper_fill"
        " WHERE side='BUY' AND mint=? ORDER BY filled_at_ms DESC, rowid DESC LIMIT 1",
        (mint,),
    ).fetchone()
    if r is None:
        raise ValueError(f"position {mint!r} without buy fill")
    return mul_div_half_even(int(r[1]), held, int(r[0])), int(r[2])


def cooldowns(conn: sqlite3.Connection, cooldown_ms: int) -> dict[str, int]:
    """RP-12: cooldown after any exit, per mint."""
    rows = conn.execute("SELECT mint, MAX(filled_at_ms) FROM paper_fill WHERE side='SELL' GROUP BY mint").fetchall()
    return {str(m): int(t) + cooldown_ms for m, t in rows}


def record_equity(conn: sqlite3.Connection, at_ms: int, equity_micro: int, cash_micro: int, complete: bool) -> None:
    conn.execute(
        "INSERT INTO equity_mark(at_ms,equity_usd_micro,cash_usd_micro,marks_complete) VALUES(?,?,?,?)",
        (at_ms, equity_micro, cash_micro, int(complete)),
    )


def day_start_and_peak(conn: sqlite3.Connection, now_ms: int) -> tuple[int | None, int | None]:
    """Start-of-UTC-day equity (first complete mark of the day) and peak equity (complete marks only)."""
    day0 = now_ms - now_ms % 86_400_000
    sod = conn.execute(
        "SELECT equity_usd_micro FROM equity_mark WHERE at_ms>=? AND marks_complete=1 ORDER BY at_ms, id LIMIT 1",
        (day0,),
    ).fetchone()
    peak = conn.execute("SELECT MAX(equity_usd_micro) FROM equity_mark WHERE marks_complete=1").fetchone()
    return (None if sod is None else int(sod[0]), None if peak is None or peak[0] is None else int(peak[0]))
