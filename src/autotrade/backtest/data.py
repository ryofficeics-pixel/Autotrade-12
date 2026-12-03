"""Historical data for backtests: GeckoTerminal 5-minute OHLCV (public API: last 180 days only).

Known biases (reported with every result):
- Universe = pools listed *today* (survivorship/selection bias; dead tokens are missing).
- No historical liquidity or txn counts; no second price source; no historical security state.
"""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Any

from autotrade.normalize.records import dec, to_micro
from autotrade.providers import sources
from autotrade.providers.http import HttpClient, ProviderError
from autotrade.storage.migrate import Migration

log = logging.getLogger("autotrade.backtest")

SOL = "So11111111111111111111111111111111111111112"
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
USDT = "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB"
QUOTES = frozenset({SOL, USDC})
# Constant-product-style venues only: the fill model is constant-product, and the concentrated-liquidity
# listings (raydium-clmm, orca) are dominated by spam pools with fake tickers and reserves.
CP_DEXES = frozenset({"raydium", "pumpswap", "meteora"})
NOT_MEMECOINS = frozenset({SOL, USDC, USDT})
# Saves download time only: pegged/major/tokenized-stock bases never produce momentum signals anyway.
SKIP_SYMBOLS = frozenset(
    {"PYUSD", "USD1", "USDG", "USDS", "EURC", "CBBTC", "WBTC", "WETH", "JLP", "JUPSOL", "MSOL", "JITOSOL"}
)
CANDLE_MS = 5 * 60_000
HISTORY_MS = 180 * 86_400_000

BACKTEST_MIGRATIONS = [
    Migration(
        1,
        "backtest_candles",
        """
CREATE TABLE bt_pool(
  pool TEXT PRIMARY KEY, mint TEXT NOT NULL, name TEXT NOT NULL, dex TEXT NOT NULL,
  created_at_ms INTEGER NOT NULL, reserve_usd_micro_now INTEGER NOT NULL, fetched_until_ms INTEGER
) STRICT;
CREATE TABLE bt_candle(
  pool TEXT NOT NULL REFERENCES bt_pool(pool), ts_ms INTEGER NOT NULL,
  o TEXT NOT NULL, h TEXT NOT NULL, l TEXT NOT NULL, c TEXT NOT NULL, volume_usd_micro INTEGER NOT NULL,
  PRIMARY KEY (pool, ts_ms)
) STRICT, WITHOUT ROWID;
""",
    )
]


@dataclass(frozen=True)
class Candle:
    ts_ms: int
    o: Decimal
    h: Decimal
    low: Decimal
    c: Decimal
    volume_usd_micro: int


def _rel_id(item: dict[str, Any], key: str) -> str | None:
    d = ((item.get("relationships") or {}).get(key) or {}).get("data") or {}
    v = d.get("id")
    return v if isinstance(v, str) else None


def _ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() * 1000)


def _h24_activity(a: dict[str, Any]) -> tuple[int, int]:
    """(txns_h24, volume_h24_usd_micro) at listing time; 0 when missing."""
    tx = ((a.get("transactions") or {}).get("h24")) or {}
    n = sum(int(v) for k in ("buys", "sells") if isinstance(v := tx.get(k), int))
    vol = to_micro((a.get("volume_usd") or {}).get("h24"))
    return n, vol or 0


def parse_pool(
    item: Any, min_reserve_usd_micro: int, min_txns_h24: int = 0, min_volume_h24_usd_micro: int = 0
) -> tuple[str, str, str, str, int, int] | None:
    """(pool, mint, name, dex, created_at_ms, reserve_now) for an active SOL|USDC-quoted pool, else None.
    The activity floor (same as the strategy's) drops spam pools with fake reserves and no trading."""
    if not isinstance(item, dict):
        return None
    a = item.get("attributes") or {}
    base, quote, dex = _rel_id(item, "base_token"), _rel_id(item, "quote_token"), _rel_id(item, "dex")
    if not (base and quote and dex and base.startswith("solana_") and quote.startswith("solana_")):
        return None
    mint, qmint = base.removeprefix("solana_"), quote.removeprefix("solana_")
    if qmint not in QUOTES or mint in NOT_MEMECOINS or dex not in CP_DEXES:
        return None
    pool, created, reserve = a.get("address"), a.get("pool_created_at"), a.get("reserve_in_usd")
    if not (isinstance(pool, str) and pool.isalnum() and isinstance(created, str) and reserve is not None):
        return None
    r = to_micro(reserve)
    if r is None or r < min_reserve_usd_micro:
        return None
    txns, vol = _h24_activity(a)
    if txns < min_txns_h24 or vol < min_volume_h24_usd_micro:
        return None
    sym = str(a.get("name", "")).split(" / ")[0].strip()
    if sym.upper() in SKIP_SYMBOLS or (len(sym) > 1 and sym.endswith("x") and sym[:-1].isupper()):
        return None
    return pool, mint, str(a.get("name", ""))[:80], dex, _ms(created), r


def fetch_universe(
    conn: sqlite3.Connection,
    http: HttpClient,
    pages: int,
    min_reserve_usd_micro: int,
    min_txns_h24: int = 0,
    min_volume_h24_usd_micro: int = 0,
) -> int:
    """Pools from GeckoTerminal's current listing; one pool (largest reserve) per mint."""
    best: dict[str, tuple[str, str, str, str, int, int]] = {}
    for listing in sources.GECKO_LISTINGS:
        for page in range(1, pages + 1):
            try:
                r = sources.gecko_pools_page(http, listing, page)
            except ProviderError as e:
                log.warning("universe %s page %d failed: %s", listing, page, e)
                continue
            items = r.data.get("data") if isinstance(r.data, dict) else None
            for it in items if isinstance(items, list) else []:
                p = parse_pool(it, min_reserve_usd_micro, min_txns_h24, min_volume_h24_usd_micro)
                if p and (p[1] not in best or p[5] > best[p[1]][5]):
                    best[p[1]] = p
    conn.execute("BEGIN IMMEDIATE")
    conn.executemany(
        "INSERT OR IGNORE INTO bt_pool(pool,mint,name,dex,created_at_ms,reserve_usd_micro_now) VALUES (?,?,?,?,?,?)",
        list(best.values()),
    )
    conn.execute("COMMIT")
    return len(best)


def parse_ohlcv(data: Any) -> list[tuple[int, str, str, str, str, int]]:
    lst = (
        (((data or {}).get("data") or {}).get("attributes") or {}).get("ohlcv_list") if isinstance(data, dict) else None
    )
    out = []
    for row in lst if isinstance(lst, list) else []:
        if not (isinstance(row, list) and len(row) == 6 and isinstance(row[0], int)):
            continue
        vals = [dec(x) for x in row[1:]]
        if any(x is None for x in vals):
            continue
        o, h, lo, c, v = (x for x in vals if x is not None)
        if min(o, h, lo, c) <= 0 or v < 0 or not lo <= min(o, c) <= max(o, c) <= h:
            continue  # malformed candle ⇒ dropped, never repaired
        out.append((row[0] * 1000, str(o), str(h), str(lo), str(c), int(v * 1_000_000)))
    return out


def fetch_candles(conn: sqlite3.Connection, http: HttpClient, pool: str, now_ms: int) -> int:
    """Page backwards from now to max(pool creation, now-180d). Resumable via fetched_until_ms."""
    row = conn.execute("SELECT created_at_ms, fetched_until_ms FROM bt_pool WHERE pool=?", (pool,)).fetchone()
    if row is None:
        raise ValueError(f"unknown pool {pool}")
    floor_ms = max(int(row[0]), now_ms - HISTORY_MS)
    before = int(row[1]) if row[1] is not None else now_ms
    n = 0
    while before > floor_ms:
        try:
            r = sources.gecko_ohlcv_5m(http, pool, before // 1000)
        except ProviderError as e:
            log.warning("ohlcv %s before=%d failed: %s", pool, before, e)
            break  # resumable: fetched_until_ms keeps the progress
        rows = [x for x in parse_ohlcv(r.data) if floor_ms <= x[0] < before]
        conn.execute("BEGIN IMMEDIATE")
        conn.executemany("INSERT OR IGNORE INTO bt_candle VALUES (?,?,?,?,?,?,?)", [(pool, *x) for x in rows])
        nxt = min((x[0] for x in rows), default=floor_ms)
        conn.execute("UPDATE bt_pool SET fetched_until_ms=? WHERE pool=?", (nxt, pool))
        conn.execute("COMMIT")
        n += len(rows)
        if not rows:
            break
        before = nxt
    return n


def load_candles(conn: sqlite3.Connection, pool: str) -> list[Candle]:
    return [
        Candle(int(t), Decimal(o), Decimal(h), Decimal(lo), Decimal(c), int(v))
        for t, o, h, lo, c, v in conn.execute(
            "SELECT ts_ms,o,h,l,c,volume_usd_micro FROM bt_candle WHERE pool=? ORDER BY ts_ms", (pool,)
        )
    ]
