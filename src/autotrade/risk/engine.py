"""Risk engine. Independent of strategy code (INV-03). Pure evaluation + append-only persistence.
Can only reject or shrink; never forced to accept."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field

from autotrade.core.amm import lp_fee, max_buy_for_impact
from autotrade.core.errors import AutotradeError
from autotrade.marketstate.freshness import PoolSnapshot, is_fresh

from .params import RiskParams

BREAKER_DAILY_LOSS = "DAILY_LOSS"
BREAKER_DRAWDOWN = "DRAWDOWN"
BREAKER_CONSEC_LOSSES = "CONSECUTIVE_LOSSES"
BREAKER_INVARIANT = "INVARIANT"
BREAKER_DATA_HEALTH = "DATA_HEALTH"
ALL_BREAKERS = (BREAKER_DAILY_LOSS, BREAKER_DRAWDOWN, BREAKER_CONSEC_LOSSES, BREAKER_INVARIANT, BREAKER_DATA_HEALTH)


class RiskError(AutotradeError):
    pass


@dataclass(frozen=True)
class AccountState:
    cash_usd_micro: int
    equity_usd_micro: int
    exposure_usd_micro: int
    open_mints: frozenset[str]
    start_of_day_equity_usd_micro: int
    peak_equity_usd_micro: int
    consecutive_losses: int
    marks_complete: bool
    cooldown_until_ms: dict[str, int] = field(default_factory=dict)


@dataclass(frozen=True)
class EntryIntent:
    intent_id: str
    mint: str
    pool_id: str
    profile: str  # 'short' | 'extended'
    stop_distance_bps: int
    strategy_version: str
    strategy_status: str  # must be ACTIVE for main book
    token_eligible: bool  # STRATEGY_ELIGIBLE from screening/identity
    security_known: bool  # INV-06: unknown ⇒ not eligible
    quote_allowed: bool
    book: str = "main"  # 'main' (ACTIVE strategies only) | 'shadow' (paper evaluation; CANDIDATE allowed)


@dataclass(frozen=True)
class ExitIntent:
    intent_id: str
    mint: str
    pool_id: str
    qty: int
    strategy_version: str


@dataclass(frozen=True)
class Decision:
    decision_id: str
    intent_id: str
    side: str
    mint: str
    pool_id: str
    status: str
    size_usd_micro: int
    sell_qty: int
    reasons: tuple[str, ...]
    params_version: str
    strategy_version: str
    data_refs: tuple[str, ...]
    decided_at_ms: int
    expires_at_ms: int
    trips: tuple[str, ...] = ()


def _breaker_trips(acct: AccountState, p: RiskParams) -> list[str]:
    # Incomplete marks value positions at 0; tripping a persistent breaker on that would be a false halt.
    # Entries are still blocked by MARKS_INCOMPLETE.
    if not acct.marks_complete:
        return []
    trips = []
    sod = acct.start_of_day_equity_usd_micro
    # INV-05: equity uses executable-value marks, so unrealized losses are included.
    if sod > 0 and (sod - acct.equity_usd_micro) * 10_000 >= sod * p.daily_loss_bps:
        trips.append(BREAKER_DAILY_LOSS)
    peak = acct.peak_equity_usd_micro
    if peak > 0 and (peak - acct.equity_usd_micro) * 10_000 >= peak * p.max_drawdown_bps:
        trips.append(BREAKER_DRAWDOWN)
    if acct.consecutive_losses >= p.max_consecutive_losses:
        trips.append(BREAKER_CONSEC_LOSSES)
    return trips


def evaluate_entry(
    intent: EntryIntent,
    snap: PoolSnapshot | None,
    acct: AccountState,
    p: RiskParams,
    active_breakers: frozenset[str],
    now_ms: int,
    gap_since_ms: int | None = None,
) -> Decision:
    reasons: list[str] = []
    trips = _breaker_trips(acct, p)
    if active_breakers or trips:
        reasons += [f"BREAKER_{b}" for b in sorted(set(active_breakers) | set(trips))]
    if not p.main_book_allowed:
        reasons.append("PARAMS_NOT_APPROVED")
    if intent.book == "main":
        if intent.strategy_status != "ACTIVE":
            reasons.append("STRATEGY_NOT_ACTIVE")
    elif intent.book == "shadow":
        if intent.strategy_status not in ("ACTIVE", "CANDIDATE"):
            reasons.append("STRATEGY_NOT_ELIGIBLE")
    else:
        reasons.append("BAD_BOOK")
    if not intent.token_eligible:
        reasons.append("TOKEN_NOT_ELIGIBLE")
    if not intent.security_known:
        reasons.append("SECURITY_UNKNOWN")
    if not intent.quote_allowed:
        reasons.append("QUOTE_NOT_ALLOWED")
    if not acct.marks_complete:
        reasons.append("MARKS_INCOMPLETE")
    if intent.mint in acct.open_mints:
        reasons.append("EXISTING_POSITION")
    if len(acct.open_mints) >= p.max_positions:
        reasons.append("MAX_POSITIONS")
    if acct.cooldown_until_ms.get(intent.mint, -1) > now_ms:
        reasons.append("COOLDOWN")
    if intent.profile not in ("short", "extended"):
        reasons.append("BAD_PROFILE")
    if type(intent.stop_distance_bps) is not int or not 0 < intent.stop_distance_bps <= 10_000:
        reasons.append("BAD_STOP_DISTANCE")

    data_refs: tuple[str, ...] = ()
    size = 0
    if snap is None:
        reasons.append("NO_MARKET_DATA")
    else:
        data_refs = (snap.snapshot_id,)
        if snap.pool_id != intent.pool_id or snap.mint != intent.mint:
            reasons.append("SNAPSHOT_MISMATCH")
        if snap.conflict:
            reasons.append("DATA_CONFLICT")
        max_age = p.entry_max_age_ms_short if intent.profile == "short" else p.entry_max_age_ms_extended
        if not is_fresh(snap, now_ms, max_age, p.unknown_source_max_age_ms, gap_since_ms):
            reasons.append("STALE_DATA")
        if snap.reserve_usd_micro < p.min_liquidity_usd_micro:
            reasons.append("LOW_LIQUIDITY")
        if not reasons:
            size = _size(intent, snap, acct, p)
            if size < p.min_notional_usd_micro:
                reasons.append("BELOW_MIN_NOTIONAL")

    status = "REJECTED" if reasons else "APPROVED"
    return Decision(
        decision_id=f"rd:{intent.intent_id}",
        intent_id=intent.intent_id,
        side="BUY",
        mint=intent.mint,
        pool_id=intent.pool_id,
        status=status,
        size_usd_micro=size if status == "APPROVED" else 0,
        sell_qty=0,
        reasons=tuple(reasons),
        params_version=p.version,
        strategy_version=intent.strategy_version,
        data_refs=data_refs,
        decided_at_ms=now_ms,
        expires_at_ms=now_ms + p.decision_ttl_ms,
        trips=tuple(trips),
    )


def _size(intent: EntryIntent, snap: PoolSnapshot, acct: AccountState, p: RiskParams) -> int:
    eq = acct.equity_usd_micro
    by_risk = eq * p.risk_per_trade_bps // intent.stop_distance_bps
    by_alloc = eq * p.max_alloc_bps // 10_000
    by_liq = snap.reserve_usd_micro * p.max_order_liq_bps // 10_000
    headroom = max(0, eq * p.max_exposure_bps // 10_000 - acct.exposure_usd_micro)
    by_cash = max(0, acct.cash_usd_micro - p.network_fee_usd_micro)
    size = min(by_risk, by_alloc, by_liq, headroom, by_cash)
    # Impact limit applies to the post-fee amount entering the curve; conservative: use gross.
    by_impact = max_buy_for_impact(snap.reserve_usd_micro, p.max_impact_bps)
    size = min(size, by_impact)
    if size > 0 and size - lp_fee(size, snap.fee_bps) <= 0:
        return 0
    return max(0, size)


def evaluate_exit(intent: ExitIntent, held_qty: int, p: RiskParams, now_ms: int) -> Decision:
    """Exits are not blocked by breakers (positions stay managed); only validated."""
    reasons = []
    if type(intent.qty) is not int or intent.qty <= 0:
        reasons.append("BAD_QTY")
    elif intent.qty > held_qty:
        reasons.append("QTY_EXCEEDS_POSITION")
    status = "REJECTED" if reasons else "APPROVED"
    return Decision(
        decision_id=f"rd:{intent.intent_id}",
        intent_id=intent.intent_id,
        side="SELL",
        mint=intent.mint,
        pool_id=intent.pool_id,
        status=status,
        size_usd_micro=0,
        sell_qty=intent.qty if status == "APPROVED" else 0,
        reasons=tuple(reasons),
        params_version=p.version,
        strategy_version=intent.strategy_version,
        data_refs=(),
        decided_at_ms=now_ms,
        expires_at_ms=now_ms + p.decision_ttl_ms,
    )


class RiskStore:
    """Append-only persistence for decisions and breaker events (INV-17, INV-18)."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._c = conn

    def record(self, d: Decision) -> None:
        try:
            self._c.execute("BEGIN IMMEDIATE")
            for b in d.trips:
                if b not in self._active_in_tx():
                    self._event(b, "TRIP", ",".join(d.reasons) or b, "risk_engine", d.decided_at_ms)
            self._c.execute(
                "INSERT INTO risk_decision(decision_id,intent_id,side,mint,pool_id,status,size_usd_micro,sell_qty,"
                "reasons,params_version,strategy_version,data_refs,decided_at_ms,expires_at_ms)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    d.decision_id,
                    d.intent_id,
                    d.side,
                    d.mint,
                    d.pool_id,
                    d.status,
                    d.size_usd_micro,
                    d.sell_qty,
                    json.dumps(list(d.reasons)),
                    d.params_version,
                    d.strategy_version,
                    json.dumps(list(d.data_refs)),
                    d.decided_at_ms,
                    d.expires_at_ms,
                ),
            )
            self._c.execute("COMMIT")
        except sqlite3.Error as e:
            if self._c.in_transaction:
                self._c.execute("ROLLBACK")
            raise RiskError(f"record failed: {e}") from e

    def _event(self, breaker: str, action: str, reason: str, actor: str, at_ms: int) -> None:
        if breaker not in ALL_BREAKERS:
            raise RiskError(f"unknown breaker {breaker!r}")
        self._c.execute(
            "INSERT INTO breaker_event(breaker,action,reason,actor,at_ms) VALUES(?,?,?,?,?)",
            (breaker, action, reason, actor, at_ms),
        )

    def _active_in_tx(self) -> frozenset[str]:
        rows = self._c.execute(
            "SELECT breaker, action FROM breaker_event e WHERE id = "
            "(SELECT MAX(id) FROM breaker_event WHERE breaker = e.breaker)"
        ).fetchall()
        return frozenset(b for b, a in rows if a == "TRIP")

    def last_resume_ms(self, breaker: str) -> int | None:
        r = self._c.execute(
            "SELECT at_ms FROM breaker_event WHERE breaker=? AND action='RESUME' ORDER BY id DESC LIMIT 1", (breaker,)
        ).fetchone()
        return None if r is None else int(r[0])

    def active_breakers(self) -> frozenset[str]:
        return self._active_in_tx()

    def trip(self, breaker: str, reason: str, actor: str, at_ms: int) -> None:
        self._c.execute("BEGIN IMMEDIATE")
        try:
            self._event(breaker, "TRIP", reason, actor, at_ms)
            self._c.execute("COMMIT")
        except Exception:
            self._c.execute("ROLLBACK")
            raise

    def resume(self, breaker: str, operator: str, note: str, at_ms: int) -> None:
        """Operator-only resume; note mandatory."""
        if not operator or not note.strip():
            raise RiskError("resume requires operator and note")
        if operator == "risk_engine":
            raise RiskError("risk engine cannot resume breakers")
        self._c.execute("BEGIN IMMEDIATE")
        try:
            self._event(breaker, "RESUME", note, operator, at_ms)
            self._c.execute("COMMIT")
        except Exception:
            self._c.execute("ROLLBACK")
            raise
