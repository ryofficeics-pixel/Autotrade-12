"""Paper broker. The only creator of fills. No wallet, keys, signing or network (INV-13).
Fill + ledger posting in one transaction; one fill per approved decision (INV-02, INV-10)."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from autotrade.core.amm import buy_tokens_out, lp_fee, sell_usd_out
from autotrade.core.errors import AutotradeError
from autotrade.core.money import mul_div_half_even
from autotrade.ledger.ledger import Entry, Ledger, LedgerError
from autotrade.marketstate.freshness import PoolSnapshot, is_fresh
from autotrade.storage.db import scalar_int

MODEL_VERSION = "cp-v0-provisional"  # OD-09: calibrate in Phase 2


class RejectedAtFill(AutotradeError):
    pass


@dataclass(frozen=True)
class FillLimits:
    entry_max_age_ms: int
    exit_max_age_ms: int
    unknown_source_max_age_ms: int
    max_order_liq_bps: int
    network_fee_usd_micro: int


@dataclass(frozen=True)
class Fill:
    fill_id: str
    side: str
    qty_delta: int
    gross_usd_micro: int
    lp_fee_usd_micro: int
    network_fee_usd_micro: int


class PaperBroker:
    def __init__(self, conn: sqlite3.Connection, ledger: Ledger, limits: FillLimits) -> None:
        self._c = conn
        self._l = ledger
        self._lim = limits

    def execute(self, decision_id: str, snap: PoolSnapshot, now_ms: int, gap_since_ms: int | None = None) -> Fill:
        row = self._c.execute(
            "SELECT side,mint,pool_id,status,size_usd_micro,sell_qty,decided_at_ms,expires_at_ms "
            "FROM risk_decision WHERE decision_id=?",
            (decision_id,),
        ).fetchone()
        if row is None:
            raise RejectedAtFill("NO_RISK_DECISION")
        side, mint, pool_id, status, size, sell_qty, decided_at, expires_at = row
        if status != "APPROVED":
            raise RejectedAtFill("RISK_NOT_APPROVED")
        existing = self._existing(decision_id)
        if existing is not None:
            return existing
        if now_ms < decided_at:
            raise RejectedAtFill("CLOCK_BEFORE_DECISION")
        if now_ms > expires_at:
            raise RejectedAtFill("DECISION_EXPIRED")
        if snap.pool_id != pool_id or snap.mint != mint:
            raise RejectedAtFill("SNAPSHOT_MISMATCH")
        if snap.conflict and side == "BUY":
            raise RejectedAtFill("DATA_CONFLICT")
        max_age = self._lim.entry_max_age_ms if side == "BUY" else self._lim.exit_max_age_ms
        if not is_fresh(snap, now_ms, max_age, self._lim.unknown_source_max_age_ms, gap_since_ms):
            raise RejectedAtFill("STALE_DATA")
        fid = f"fill:{decision_id}"
        nf = self._lim.network_fee_usd_micro
        if side == "BUY":
            fill, entries = self._buy(fid, mint, size, snap, nf)
        else:
            fill, entries = self._sell(fid, mint, sell_qty, snap, nf)
        try:
            self._c.execute("BEGIN IMMEDIATE")
            if side == "BUY" and self._l.balance("CASH_USD") < size + nf:
                raise RejectedAtFill("INSUFFICIENT_CASH")
            if side == "SELL" and self._qty(mint) < sell_qty:
                raise RejectedAtFill("QTY_EXCEEDS_POSITION")
            self._c.execute(
                "INSERT INTO paper_fill(fill_id,decision_id,side,mint,pool_id,qty_delta,gross_usd_micro,"
                "lp_fee_usd_micro,network_fee_usd_micro,model_version,data_refs,filled_at_ms)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    fid,
                    decision_id,
                    side,
                    mint,
                    pool_id,
                    fill.qty_delta,
                    fill.gross_usd_micro,
                    fill.lp_fee_usd_micro,
                    nf,
                    MODEL_VERSION,
                    json.dumps([snap.snapshot_id]),
                    now_ms,
                ),
            )
            self._l.post_in_tx(fid, now_ms, f"{side} {mint} via {pool_id}", entries)
            self._c.execute("COMMIT")
        except (sqlite3.Error, LedgerError, RejectedAtFill) as e:
            if self._c.in_transaction:
                self._c.execute("ROLLBACK")
            if isinstance(e, RejectedAtFill):
                raise
            raise RejectedAtFill(f"FILL_FAILED: {e}") from e
        return fill

    def _qty(self, mint: str) -> int:
        return scalar_int(self._c, "SELECT COALESCE(SUM(qty_delta),0) FROM paper_fill WHERE mint=?", (mint,))

    def _existing(self, decision_id: str) -> Fill | None:
        r = self._c.execute(
            "SELECT fill_id,side,qty_delta,gross_usd_micro,lp_fee_usd_micro,network_fee_usd_micro "
            "FROM paper_fill WHERE decision_id=?",
            (decision_id,),
        ).fetchone()
        return Fill(*r) if r else None

    def _buy(self, fid: str, mint: str, gross: int, s: PoolSnapshot, nf: int) -> tuple[Fill, list[Entry]]:
        if gross <= 0:
            raise RejectedAtFill("ZERO_SIZE")
        if gross * 10_000 > s.reserve_usd_micro * self._lim.max_order_liq_bps:
            raise RejectedAtFill("EXCEEDS_LIQUIDITY_FRACTION")  # partial fills: not yet supported
        fee = lp_fee(gross, s.fee_bps)
        net = gross - fee
        qty = buy_tokens_out(net, s.reserve_usd_micro, s.reserve_token)
        if qty <= 0 or net <= 0:
            raise RejectedAtFill("ZERO_OUTPUT")
        entries = [
            Entry(f"POSITION:{mint}", net),
            Entry("FEES_EXPENSE", fee + nf),
            Entry("CASH_USD", -(gross + nf)),
        ]
        entries = [e for e in entries if e.amount_micro != 0]
        return Fill(fid, "BUY", qty, gross, fee, nf), entries

    def _sell(self, fid: str, mint: str, qty: int, s: PoolSnapshot, nf: int) -> tuple[Fill, list[Entry]]:
        held = self._qty(mint)
        if qty <= 0 or qty > held:
            raise RejectedAtFill("QTY_EXCEEDS_POSITION")
        basis_total = self._l.balance(f"POSITION:{mint}")
        basis = basis_total if qty == held else mul_div_half_even(basis_total, qty, held)
        gross = sell_usd_out(qty, s.reserve_usd_micro, s.reserve_token)
        fee = lp_fee(gross, s.fee_bps)
        proceeds = gross - fee - nf
        if proceeds <= 0:
            raise RejectedAtFill("NON_POSITIVE_PROCEEDS")  # stuck position: write-off path is separate
        raw = [
            Entry("CASH_USD", proceeds),
            Entry("FEES_EXPENSE", fee + nf),
            Entry(f"POSITION:{mint}", -basis),
            Entry("REALIZED_PNL", -(gross - basis)),
        ]
        entries = [e for e in raw if e.amount_micro != 0]
        return Fill(fid, "SELL", -qty, gross, fee, nf), entries
