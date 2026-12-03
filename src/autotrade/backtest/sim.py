"""Replay strat.momentum@1 over stored 5-minute candles. RESEARCH ONLY: results never count toward
promotion or readiness (INV-08/INV-11) and never change params (AGENTS.md rule 10).

Reuses the live code: momentum.entry_signal/exit_signal, risk.evaluate_entry (all checks) and the
broker's constant-product fill math. The only check ignored is PARAMS_NOT_APPROVED, because no
operator-signed set exists; nothing here signs, persists or trades.

Fill model (pessimistic where a choice exists):
- entry: signal on candle close, filled at the NEXT candle's open (must be contiguous, else skipped).
- stop: if the low breaches the stop, exit at the stop-level price (or the open if it gapped through);
  stop is checked before take-profit inside the same candle.
- take-profit at the TP-level price (never the high); time stop at the close.
- liquidity proxy (no history): min(current reserve, trailing-24h volume); USD side = half.
- txns_h24 filter: no data, so disabled; second price source / security history: none.
"""

from __future__ import annotations

import sqlite3
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal

from autotrade.core.amm import buy_tokens_out, executable_sell_value, lp_fee
from autotrade.marketstate.freshness import PoolSnapshot
from autotrade.marketstate.view import ASSUMED_FEE_BPS
from autotrade.risk.engine import AccountState, EntryIntent, _breaker_trips, _size, evaluate_entry
from autotrade.risk.params import PROVISIONAL_DEFAULTS, RiskParams
from autotrade.strategy import momentum

from .data import CANDLE_MS, Candle, load_candles

DAY_MS = 86_400_000
START_CAPITAL_MICRO = 100_000_000
IGNORED = frozenset({"PARAMS_NOT_APPROVED"})


@dataclass
class Trade:
    pool: str
    name: str
    entry_ms: int
    exit_ms: int
    cost_micro: int  # gross + network fee
    proceeds_micro: int  # after LP + network fee
    reason: str

    @property
    def pnl_micro(self) -> int:
        return self.proceeds_micro - self.cost_micro


@dataclass
class Result:
    start_ms: int
    end_ms: int
    pools: int
    candles: int
    trades: list[Trade] = field(default_factory=list)
    equity: list[tuple[int, int]] = field(default_factory=list)
    signals: int = 0
    rejected: dict[str, int] = field(default_factory=dict)
    breaker_trips: list[tuple[int, str]] = field(default_factory=list)
    open_at_end: int = 0


@dataclass
class _Pos:
    qty: int
    cost: int
    entry_ms: int


def _liq(reserve_now: int, vol24: int) -> int:
    return min(reserve_now, vol24)


def snapshot(pool: str, mint: str, liq_micro: int, price: Decimal, at_ms: int) -> PoolSnapshot | None:
    """Reserves consistent with price: token units = 1e-6 token (decimals irrelevant to USD results)."""
    r_usd = liq_micro // 2
    r_tok = int(Decimal(r_usd) / price)
    if r_usd <= 0 or r_tok <= 0:
        return None
    return PoolSnapshot(f"bt:{pool}:{at_ms}", pool, mint, r_usd, r_tok, ASSUMED_FEE_BPS, at_ms, at_ms, True, False)


def value(pos: _Pos, liq: int, price: Decimal, nf: int) -> int:
    r_usd = liq // 2
    r_tok = int(Decimal(r_usd) / price)
    return executable_sell_value(pos.qty, r_usd, r_tok, ASSUMED_FEE_BPS, nf) if r_usd > 0 and r_tok > 0 else 0


def _pnl_bps(v: int, cost: int) -> int:
    return (v - cost) * 10_000 // cost


def _level_price(pos: _Pos, liq: int, nf: int, lo: Decimal, hi: Decimal, target_bps: int) -> Decimal:
    """Price in [lo, hi] where pnl crosses target_bps (pnl is monotone in price); bisection."""
    for _ in range(40):
        mid = (lo + hi) / 2
        if _pnl_bps(value(pos, liq, mid, nf), pos.cost) >= target_bps:
            hi = mid
        else:
            lo = mid
    return hi


def run(
    conn: sqlite3.Connection,
    p: RiskParams = PROVISIONAL_DEFAULTS,
    mp: momentum.MomentumParams = momentum.PARAMS,
    resume_breakers_daily: bool = False,
) -> Result:
    pools = conn.execute("SELECT pool, mint, name, created_at_ms, reserve_usd_micro_now FROM bt_pool").fetchall()
    data: dict[str, list[Candle]] = {}
    meta: dict[str, tuple[str, str, int, int]] = {}
    by_ts: dict[int, list[tuple[str, int]]] = defaultdict(list)
    vol24: dict[str, list[int | None]] = {}
    for pool, mint, name, created, reserve in pools:
        cs = load_candles(conn, pool)
        if not cs:
            continue
        data[pool], meta[pool] = cs, (mint, name, int(created), int(reserve))
        v: list[int | None] = []
        s, j = 0, 0
        complete_from = cs[0].ts_ms + DAY_MS if cs[0].ts_ms - CANDLE_MS > int(created) else 0
        for i, c in enumerate(cs):
            s += c.volume_usd_micro
            while cs[j].ts_ms <= c.ts_ms - DAY_MS:
                s -= cs[j].volume_usd_micro
                j += 1
            v.append(s if c.ts_ms >= complete_from else None)  # partial window ⇒ unavailable
            by_ts[c.ts_ms].append((pool, i))
        vol24[pool] = v
    times = sorted(by_ts)
    res = Result(times[0] if times else 0, times[-1] if times else 0, len(data), sum(map(len, data.values())))
    if not times:
        return res

    nf = p.network_fee_usd_micro
    cash = START_CAPITAL_MICRO
    pos: dict[str, _Pos] = {}
    last_px: dict[str, tuple[Decimal, int]] = {}
    pending: dict[str, tuple[int, int]] = {}  # pool -> (size, signal candle ts); fills only at the next candle
    cooldown: dict[str, int] = {}
    breakers: set[str] = set()
    losses = 0
    day, sod, peak = -1, START_CAPITAL_MICRO, START_CAPITAL_MICRO

    def close(pool: str, at: int, px: Decimal, liq: int, why: str) -> None:
        nonlocal cash, losses
        ps = pos.pop(pool)
        proceeds = value(ps, liq, px, nf)
        cash += proceeds
        res.trades.append(Trade(pool, meta[pool][1], ps.entry_ms, at, ps.cost, proceeds, why))
        losses = losses + 1 if proceeds < ps.cost else 0
        cooldown[meta[pool][0]] = at + p.cooldown_ms

    for t in times:
        if t // DAY_MS != day:
            day = t // DAY_MS
            if resume_breakers_daily:  # models an operator resume each UTC day; streak restarts from the resume
                breakers.clear()
                losses = 0
            sod = cash + sum(value(ps, lq, px, nf) for pl, ps in pos.items() for px, lq in [last_px[pl]])
        for pool, i in by_ts[t]:
            c, mint = data[pool][i], meta[pool][0]
            liq = _liq(meta[pool][3], vol24[pool][i] or 0)
            # 1) pending entry fills at this open if contiguous
            pend = pending.pop(pool, None)
            if pend is not None and pend[1] == t - CANDLE_MS and pool not in pos:
                size = pend[0]
                snap = snapshot(pool, mint, liq, c.o, t)
                fee = lp_fee(size, ASSUMED_FEE_BPS)
                if snap and size * 10_000 <= snap.reserve_usd_micro * p.max_order_liq_bps and cash >= size + nf:
                    qty = buy_tokens_out(size - fee, snap.reserve_usd_micro, snap.reserve_token)
                    if qty > 0:
                        cash -= size + nf
                        pos[pool] = _Pos(qty, size + nf, t)
            # 2) exits (stop before TP; levels, not extremes)
            if pool in pos and liq > 0:
                ps = pos[pool]
                held = t + CANDLE_MS - ps.entry_ms
                if _pnl_bps(value(ps, liq, c.low, nf), ps.cost) <= -mp.stop_loss_bps:
                    o_pnl = _pnl_bps(value(ps, liq, c.o, nf), ps.cost)
                    px = c.o if o_pnl <= -mp.stop_loss_bps else _level_price(ps, liq, nf, c.low, c.o, -mp.stop_loss_bps)
                    close(pool, t + CANDLE_MS, px, liq, "HARD_STOP")
                elif _pnl_bps(value(ps, liq, c.h, nf), ps.cost) >= mp.take_profit_bps:
                    o_pnl = _pnl_bps(value(ps, liq, c.o, nf), ps.cost)
                    px = c.o if o_pnl >= mp.take_profit_bps else _level_price(ps, liq, nf, c.o, c.h, mp.take_profit_bps)
                    close(pool, t + CANDLE_MS, px, liq, "TAKE_PROFIT")
                elif held >= mp.max_hold_ms:
                    close(pool, t + CANDLE_MS, c.c, liq, "TIME_STOP")
            last_px[pool] = (c.c, liq)
        # 3) mark equity at candle close
        now = t + CANDLE_MS
        eq = cash + sum(value(ps, lq, px, nf) for pl, ps in pos.items() for px, lq in [last_px[pl]])
        peak = max(peak, eq)
        res.equity.append((now, eq))
        acct = AccountState(
            cash_usd_micro=cash,
            equity_usd_micro=eq,
            exposure_usd_micro=sum(ps.cost for ps in pos.values()),
            open_mints=frozenset(meta[pl][0] for pl in pos),
            start_of_day_equity_usd_micro=sod,
            peak_equity_usd_micro=peak,
            consecutive_losses=losses,
            marks_complete=True,
            cooldown_until_ms=cooldown,
        )
        for b in _breaker_trips(acct, p):
            if b not in breakers:
                breakers.add(b)
                res.breaker_trips.append((now, b))
        # 4) entry signals at close
        for pool, i in by_ts[t]:
            mint, _, created, _ = meta[pool]
            cs = data[pool]
            if pool in pos or i < 3 or cs[i - 1].ts_ms != t - CANDLE_MS or cs[i - 3].ts_ms != t - 3 * CANDLE_MS:
                continue
            liq = _liq(meta[pool][3], vol24[pool][i] or 0)
            f = momentum.Features(
                now_ms=now,
                price=cs[i].c,
                price_5m_ago=cs[i - 1].c,
                price_15m_ago=cs[i - 3].c,
                liquidity_usd_micro=liq if vol24[pool][i] is not None else None,
                volume_h24_usd_micro=vol24[pool][i],
                txns_h24=mp.min_txns_h24,  # no historical txn data: filter disabled (documented)
                pair_created_at_ms=created,
            )
            sig, _ = momentum.entry_signal(f, mp)
            snap = snapshot(pool, mint, liq, cs[i].c, now)
            if not sig or snap is None:
                continue
            res.signals += 1
            intent = EntryIntent(
                f"bt:{pool}:{now}",
                mint,
                pool,
                mp.profile,
                mp.stop_loss_bps,
                momentum.VERSION_ID,
                momentum.STATUS,
                True,
                True,
                True,
                "shadow",
            )
            d = evaluate_entry(intent, snap, acct, p, frozenset(breakers), now)
            blocking = [r for r in d.reasons if r not in IGNORED]
            size = _size(intent, snap, acct, p) if not blocking else 0
            if not blocking and size < p.min_notional_usd_micro:
                blocking = ["BELOW_MIN_NOTIONAL"]
            for r in blocking:
                res.rejected[r] = res.rejected.get(r, 0) + 1
            if not blocking:
                pending[pool] = (size, t)
                acct = AccountState(
                    acct.cash_usd_micro - size - nf,
                    eq,
                    acct.exposure_usd_micro + size + nf,
                    acct.open_mints | {mint},
                    sod,
                    peak,
                    losses,
                    True,
                    cooldown,
                )
    res.open_at_end = len(pos)
    return res


def report(r: Result) -> str:
    usd = 1_000_000
    tr = r.trades
    wins = [x for x in tr if x.pnl_micro > 0]
    pnl = sum(x.pnl_micro for x in tr)
    final = r.equity[-1][1] if r.equity else START_CAPITAL_MICRO
    peak, mdd = START_CAPITAL_MICRO, 0
    for _, e in r.equity:
        peak = max(peak, e)
        mdd = max(mdd, (peak - e) * 10_000 // peak)
    reasons: dict[str, list[int]] = defaultdict(list)
    months: dict[str, list[int]] = defaultdict(list)
    for x in tr:
        reasons[x.reason].append(x.pnl_micro)
        months[datetime.fromtimestamp(x.exit_ms / 1000, UTC).strftime("%Y-%m")].append(x.pnl_micro)

    ret = (final - START_CAPITAL_MICRO) * 100 / START_CAPITAL_MICRO

    def d(ms: int) -> str:
        return datetime.fromtimestamp(ms / 1000, UTC).strftime("%Y-%m-%d")

    lines = [
        "BACKTEST strat.momentum@1 — RESEARCH ONLY (not readiness evidence; params PROVISIONAL)",
        f"window {d(r.start_ms)} .. {d(r.end_ms)}  pools={r.pools}  candles={r.candles}",
        f"start {START_CAPITAL_MICRO / usd:.2f} USD -> end {final / usd:.2f} USD  ({ret:+.1f}%)",
        f"trades={len(tr)}  win rate={(len(wins) * 100 / len(tr)) if tr else 0:.1f} %  net pnl={pnl / usd:+.2f} USD"
        f"  avg/trade={(pnl / len(tr) / usd) if tr else 0:+.3f} USD  max drawdown={mdd / 100:.1f} %",
        f"signals={r.signals}  open at end={r.open_at_end}  breaker trips={len(r.breaker_trips)}"
        + (f" (first {d(r.breaker_trips[0][0])} {r.breaker_trips[0][1]})" if r.breaker_trips else ""),
        "rejections: " + ", ".join(f"{k}={v}" for k, v in sorted(r.rejected.items(), key=lambda kv: -kv[1])),
        "by exit: " + ", ".join(f"{k} n={len(v)} pnl={sum(v) / usd:+.2f}" for k, v in sorted(reasons.items())),
        "by month: " + ", ".join(f"{k} n={len(v)} {sum(v) / usd:+.2f}" for k, v in sorted(months.items())),
    ]
    return "\n".join(lines)
