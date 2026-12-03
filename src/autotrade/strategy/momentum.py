"""strat.momentum@1 — CANDIDATE (shadow/paper evaluation only; never ACTIVE without operator approval).
All thresholds PROVISIONAL. Changing any value requires a new version (STRATEGY_VERSIONING)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from decimal import Decimal


@dataclass(frozen=True)
class MomentumParams:
    min_liquidity_usd_micro: int = 25_000 * 1_000_000  # RP-07
    min_pool_age_ms: int = 60 * 60_000  # RP-15
    min_volume_h24_usd_micro: int = 10_000 * 1_000_000  # RP-16
    min_txns_h24: int = 100  # RP-16
    min_ret_5m_bps: int = 300
    min_ret_15m_bps: int = 500
    max_ret_15m_bps: int = 4_000  # avoid chasing vertical spikes
    stop_loss_bps: int = 800
    take_profit_bps: int = 1_500
    max_hold_ms: int = 60 * 60_000
    profile: str = "short"


STRATEGY_ID = "strat.momentum"
VERSION = 1
STATUS = "CANDIDATE"
PARAMS = MomentumParams()
CONTENT_HASH = hashlib.sha256(
    json.dumps({"id": STRATEGY_ID, "v": VERSION, "p": asdict(PARAMS)}, sort_keys=True).encode()
).hexdigest()
VERSION_ID = f"{STRATEGY_ID}@{VERSION}#{CONTENT_HASH[:12]}"


@dataclass(frozen=True)
class Features:
    now_ms: int
    price: Decimal
    price_5m_ago: Decimal | None
    price_15m_ago: Decimal | None
    liquidity_usd_micro: int | None
    volume_h24_usd_micro: int | None
    txns_h24: int | None
    pair_created_at_ms: int | None


def _ret_bps(now: Decimal, then: Decimal | None) -> int | None:
    if then is None or then <= 0:
        return None
    return int((now - then) * 10_000 / then)


def entry_signal(f: Features, p: MomentumParams = PARAMS) -> tuple[bool, tuple[str, ...]]:
    """Missing input ⇒ no signal (never imputed). Returns (signal, reasons-not-taken)."""
    why: list[str] = []
    r5, r15 = _ret_bps(f.price, f.price_5m_ago), _ret_bps(f.price, f.price_15m_ago)
    if None in (r5, r15, f.liquidity_usd_micro, f.volume_h24_usd_micro, f.txns_h24, f.pair_created_at_ms):
        return False, ("FEATURE_UNAVAILABLE",)
    assert r5 is not None and r15 is not None and f.liquidity_usd_micro is not None
    assert f.volume_h24_usd_micro is not None and f.txns_h24 is not None and f.pair_created_at_ms is not None
    if f.liquidity_usd_micro < p.min_liquidity_usd_micro:
        why.append("LIQUIDITY")
    if f.now_ms - f.pair_created_at_ms < p.min_pool_age_ms:
        why.append("POOL_AGE")
    if f.volume_h24_usd_micro < p.min_volume_h24_usd_micro:
        why.append("VOLUME")
    if f.txns_h24 < p.min_txns_h24:
        why.append("TXNS")
    if r5 < p.min_ret_5m_bps:
        why.append("RET_5M")
    if not p.min_ret_15m_bps <= r15 <= p.max_ret_15m_bps:
        why.append("RET_15M")
    return not why, tuple(why)


def exit_signal(pnl_bps: int, held_ms: int, p: MomentumParams = PARAMS) -> str | None:
    """pnl_bps on executable value vs total cost (fees included)."""
    if pnl_bps <= -p.stop_loss_bps:
        return "HARD_STOP"
    if pnl_bps >= p.take_profit_bps:
        return "TAKE_PROFIT"
    if held_ms >= p.max_hold_ms:
        return "TIME_STOP"
    return None
