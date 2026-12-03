"""Paper-trading engine cycle (shadow book). Order: fresh data -> marks/equity -> exits -> entries.
Strategy proposes; risk decides; broker fills. Nothing here can bypass risk (INV-02)."""

from __future__ import annotations

import logging
import sqlite3
import time
from dataclasses import dataclass
from decimal import Decimal

from autotrade.broker.paper import FillLimits, PaperBroker, RejectedAtFill
from autotrade.collector.loop import Collector
from autotrade.ledger.ledger import Entry, Ledger
from autotrade.marketstate.view import MarketView, build_views
from autotrade.normalize.records import dec
from autotrade.positions.view import (
    consecutive_losses,
    cooldowns,
    day_start_and_peak,
    equity,
    mark_positions,
    open_positions,
    position_cost,
    record_equity,
)
from autotrade.risk.engine import (
    BREAKER_CONSEC_LOSSES,
    AccountState,
    EntryIntent,
    ExitIntent,
    RiskStore,
    evaluate_entry,
    evaluate_exit,
)
from autotrade.risk.params import RiskParams
from autotrade.risk.registry import active_params
from autotrade.storage.market import price_at_or_before, screening_candidates
from autotrade.strategy import momentum

log = logging.getLogger("autotrade.engine")
START_CAPITAL_MICRO = 100_000_000  # ACCOUNTING_AND_PNL: USD 100 paper
FOCUS_CANDIDATES = 25


@dataclass
class CycleReport:
    equity_micro: int = 0
    marks_complete: bool = False
    exits: int = 0
    entries: int = 0
    signals: int = 0
    rejected: int = 0
    params_status: str = ""


def ensure_funded(core: sqlite3.Connection, now_ms: int) -> None:
    """Fund once. Restarts must not re-post (the deposit timestamp would differ)."""
    if core.execute("SELECT 1 FROM ledger_posting WHERE posting_id='initial-deposit'").fetchone():
        return
    Ledger(core).post(
        "initial-deposit",
        now_ms,
        "paper capital USD 100",
        [Entry("CASH_USD", START_CAPITAL_MICRO), Entry("EQUITY_CAPITAL", -START_CAPITAL_MICRO)],
    )


def _limits(p: RiskParams) -> FillLimits:
    return FillLimits(
        entry_max_age_ms=p.entry_max_age_ms_short,
        exit_max_age_ms=p.exit_max_age_ms,
        unknown_source_max_age_ms=p.unknown_source_max_age_ms,
        max_order_liq_bps=p.max_order_liq_bps,
        network_fee_usd_micro=p.network_fee_usd_micro,
    )


def _now_ms() -> int:
    return time.time_ns() // 1_000_000


class PaperEngine:
    def __init__(self, core: sqlite3.Connection, market: sqlite3.Connection, collector: Collector) -> None:
        self._core, self._mkt, self._col = core, market, collector
        self._ledger = Ledger(core)
        self._risk = RiskStore(core)

    def cycle(self) -> CycleReport:
        p = active_params(self._core)
        rep = CycleReport(params_status=p.status)
        held = open_positions(self._core)
        cands = [
            m
            for m in screening_candidates(
                self._mkt, _now_ms() - 10 * 60_000, p.min_liquidity_usd_micro, FOCUS_CANDIDATES
            )
            if m not in held
        ]
        focus = (list(held) + cands)[:30]
        self._col.fetch_focus(focus)
        views = build_views(self._mkt, focus)
        now = _now_ms()

        snaps = {m: v.snapshot for m, v in views.items()}
        marks, complete = mark_positions(
            self._core, snaps, now, p.mark_max_age_ms, p.unknown_source_max_age_ms, p.network_fee_usd_micro
        )
        eq = equity(self._ledger, marks)
        cash = self._ledger.balance("CASH_USD")
        self._core.execute("BEGIN IMMEDIATE")
        record_equity(self._core, now, eq, cash, complete)
        self._core.execute("COMMIT")
        rep.equity_micro, rep.marks_complete = eq, complete
        broker = PaperBroker(self._core, self._ledger, _limits(p))

        for mint, qty in held.items():
            self._maybe_exit(mint, qty, marks.get(mint, 0), views.get(mint), now, p, broker, rep)

        held = open_positions(self._core)
        costs = {m: c[0] for m in held if (c := position_cost(self._core, m))}
        sod, peak = day_start_and_peak(self._core, now)
        acct = AccountState(
            cash_usd_micro=self._ledger.balance("CASH_USD"),
            equity_usd_micro=eq,
            exposure_usd_micro=sum(costs.values()),
            open_mints=frozenset(held),
            start_of_day_equity_usd_micro=sod if sod is not None else eq,
            peak_equity_usd_micro=max(peak or eq, eq),
            consecutive_losses=consecutive_losses(self._core, self._risk.last_resume_ms(BREAKER_CONSEC_LOSSES)),
            marks_complete=complete,
            cooldown_until_ms=cooldowns(self._core, p.cooldown_ms),
        )
        for mint in cands:
            v = views.get(mint)
            if v is not None:
                self._maybe_enter(mint, v, acct, now, p, broker, rep)
                acct = self._refresh(acct, mint)
        return rep

    def _refresh(self, acct: AccountState, mint: str) -> AccountState:
        held = open_positions(self._core)
        if mint not in held:
            return acct
        c = position_cost(self._core, mint)
        from dataclasses import replace

        return replace(
            acct,
            cash_usd_micro=self._ledger.balance("CASH_USD"),
            open_mints=frozenset(held),
            exposure_usd_micro=acct.exposure_usd_micro + (c[0] if c else 0),
        )

    def _maybe_exit(
        self,
        mint: str,
        qty: int,
        mark: int,
        v: MarketView | None,
        now: int,
        p: RiskParams,
        broker: PaperBroker,
        rep: CycleReport,
    ) -> None:
        cost = position_cost(self._core, mint)
        if cost is None or v is None or mark <= 0:
            return  # no fresh mark: hold; degraded-exit model not implemented yet (logged as gap)
        pnl_bps = (mark - cost[0]) * 10_000 // cost[0]
        why = momentum.exit_signal(pnl_bps, now - cost[1])
        if why is None:
            return
        d = evaluate_exit(
            ExitIntent(f"{momentum.VERSION_ID}:{mint}:{now}:exit", mint, v.snapshot.pool_id, qty, momentum.VERSION_ID),
            qty,
            p,
            now,
        )
        self._risk.record(d)
        if d.status != "APPROVED":
            return
        try:
            f = broker.execute(d.decision_id, v.snapshot, _now_ms())
            rep.exits += 1
            log.info("EXIT %s reason=%s pnl_bps=%d gross=%d", mint, why, pnl_bps, f.gross_usd_micro)
        except RejectedAtFill as e:
            log.info("exit_rejected_at_fill %s %s", mint, e)

    def _maybe_enter(
        self,
        mint: str,
        v: MarketView,
        acct: AccountState,
        now: int,
        p: RiskParams,
        broker: PaperBroker,
        rep: CycleReport,
    ) -> None:
        def past(ms: int) -> Decimal | None:
            r = price_at_or_before(self._mkt, mint, now - ms)
            return dec(r[0]) if r and now - ms - r[1] <= 60_000 else None  # stale history ⇒ unavailable

        f = momentum.Features(
            now_ms=now,
            price=v.price_usd,
            price_5m_ago=past(5 * 60_000),
            price_15m_ago=past(15 * 60_000),
            liquidity_usd_micro=v.snapshot.reserve_usd_micro * 2 if v.snapshot.verified else None,
            volume_h24_usd_micro=v.volume_h24_usd_micro,
            txns_h24=v.txns_h24,
            pair_created_at_ms=v.pair_created_at_ms,
        )
        sig, _ = momentum.entry_signal(f)
        if not sig:
            return
        rep.signals += 1
        intent = EntryIntent(
            intent_id=f"{momentum.VERSION_ID}:{mint}:{now}:entry",
            mint=mint,
            pool_id=v.snapshot.pool_id,
            profile=momentum.PARAMS.profile,
            stop_distance_bps=momentum.PARAMS.stop_loss_bps,
            strategy_version=momentum.VERSION_ID,
            strategy_status=momentum.STATUS,
            token_eligible=True,
            security_known=v.security_ok,
            quote_allowed=v.quote_allowed,
            book="shadow",
        )
        d = evaluate_entry(intent, v.snapshot, acct, p, self._risk.active_breakers(), now)
        self._risk.record(d)
        if d.status != "APPROVED":
            rep.rejected += 1
            log.info("entry_rejected %s reasons=%s", mint, ",".join(d.reasons))
            return
        try:
            fill = broker.execute(d.decision_id, v.snapshot, _now_ms())
            rep.entries += 1
            log.info("ENTRY %s size=%d qty=%d", mint, fill.gross_usd_micro, fill.qty_delta)
        except RejectedAtFill as e:
            log.info("entry_rejected_at_fill %s %s", mint, e)
