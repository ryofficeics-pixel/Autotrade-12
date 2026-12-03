"""Builds verified market views from stored provider observations (docs/DATA/CONFLICT_RESOLUTION.md).
Anything unknown or disagreeing ⇒ not verified / conflict (fail closed)."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal

from autotrade.normalize.records import ALLOWED_QUOTES, dec
from autotrade.storage.market import latest_jup_rows, latest_mint_status, latest_pair_rows

from .freshness import PoolSnapshot

PRICE_CONFLICT_BPS = 200  # CONFLICT_RESOLUTION short profile, PROVISIONAL
LIQ_CONFLICT_BPS = 2_000  # PROVISIONAL
ALIGN_MS = 30_000  # FT-8
ASSUMED_FEE_BPS = 100  # DEX fee unknown from providers: pessimistic flat assumption, PROVISIONAL


@dataclass(frozen=True)
class MarketView:
    snapshot: PoolSnapshot
    price_usd: Decimal
    security_ok: bool
    quote_allowed: bool
    volume_h24_usd_micro: int | None
    txns_h24: int | None
    pair_created_at_ms: int | None
    flags: tuple[str, ...]


def build_views(conn: sqlite3.Connection, mints: list[str]) -> dict[str, MarketView]:
    pairs, jups, sec = latest_pair_rows(conn, mints), latest_jup_rows(conn, mints), latest_mint_status(conn, mints)
    out: dict[str, MarketView] = {}
    for m in mints:
        p, j = pairs.get(m), jups.get(m)
        if p is None:
            continue
        (_, pair_addr, quote, _dex, price_s, liq, liq_base, vol, txns, created, p_recv, p_id) = p
        flags: list[str] = []
        status, decimals = sec.get(m, ("UNKNOWN", None))
        dex_price = dec(price_s)
        jup_price = dec(j[1]) if j else None
        jup_liq = j[2] if j and isinstance(j[2], int) else None
        if decimals is None and j and isinstance(j[3], int):
            decimals = j[3]
        verified = True
        if status != "OK":
            flags.append(f"SECURITY_{status}")
        if dex_price is None or dex_price == 0 or jup_price is None or jup_price == 0:
            flags.append("PRICE_UNKNOWN")
            verified = False
        if not isinstance(liq, int) or liq <= 0 or dec(liq_base) is None or decimals is None:
            flags.append("LIQUIDITY_UNKNOWN")
            verified = False
        conflict = False
        recv = int(p_recv)  # type: ignore[call-overload]
        if j is not None:
            j_recv = int(j[4])  # type: ignore[call-overload]
            if abs(j_recv - recv) > ALIGN_MS:
                flags.append("NOT_TIME_ALIGNED")
                verified = False
            recv = min(recv, j_recv)
        if verified and dex_price is not None and jup_price is not None:
            if abs(dex_price - jup_price) * 10_000 > jup_price * PRICE_CONFLICT_BPS:
                flags.append("PRICE_CONFLICT")
                conflict = True
            # Jupiter reports one-sided liquidity (~half of DEX Screener's pool total, observed 2026-12-03).
            if (
                jup_liq is not None
                and isinstance(liq, int)
                and 2 * jup_liq * 10_000 < liq * (10_000 - LIQ_CONFLICT_BPS)
            ):
                flags.append("LIQUIDITY_CONFLICT")
                conflict = True
        reserve_usd = 0
        reserve_tok = 0
        if verified and isinstance(liq, int) and decimals is not None:
            half = liq // 2  # USD side of a 50/50 pool
            reserve_usd = half if jup_liq is None else min(half, jup_liq)  # pessimistic depth
            base = dec(liq_base)
            assert base is not None
            scale = Decimal(10) ** decimals
            # Token reserve from the market price, so the pool's implied price IS the market price;
            # shrinking only the USD side would make paper buys cheaper than the market.
            reserve_tok = 0
            if dex_price is not None and dex_price > 0:
                reserve_tok = int((Decimal(reserve_usd) / 1_000_000 / dex_price * scale).to_integral_value(ROUND_DOWN))
            if reserve_tok <= 0:
                verified = False
                flags.append("ZERO_RESERVE")
            elif dex_price is not None:
                # Provider's own base-side amount must roughly match its USD figure (gross inconsistency check).
                base_value = base * dex_price * 1_000_000
                if abs(base_value - half) * 10_000 > half * LIQ_CONFLICT_BPS:
                    flags.append("RESERVE_PRICE_MISMATCH")
                    conflict = True
        snap = PoolSnapshot(
            snapshot_id=f"pair:{p_id}" + (f"+jup:{j[5]}" if j else ""),
            pool_id=str(pair_addr),
            mint=m,
            reserve_usd_micro=reserve_usd,
            reserve_token=reserve_tok,
            fee_bps=ASSUMED_FEE_BPS,
            received_at_ms=recv,
            source_ts_ms=None,  # providers give no source timestamp ⇒ stricter limit applies
            verified=verified and status == "OK",
            conflict=conflict,
        )
        out[m] = MarketView(
            snapshot=snap,
            price_usd=dex_price if dex_price is not None else Decimal(0),
            security_ok=status == "OK",
            quote_allowed=str(quote) in ALLOWED_QUOTES,
            volume_h24_usd_micro=vol if isinstance(vol, int) else None,
            txns_h24=txns if isinstance(txns, int) else None,
            pair_created_at_ms=created if isinstance(created, int) else None,
            flags=tuple(flags),
        )
    return out
