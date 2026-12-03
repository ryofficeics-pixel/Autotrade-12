"""market.db: raw observations (provenance) and normalized snapshots. Prunable; never holds financial records."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import zlib

from autotrade.normalize.records import JupPrice, MintInfo, PairObs

from .migrate import Migration

_M1 = """
CREATE TABLE raw_observation(
  obs_id INTEGER PRIMARY KEY AUTOINCREMENT,
  provider TEXT NOT NULL,
  endpoint TEXT NOT NULL,
  params_hash TEXT NOT NULL,
  requested_at_ms INTEGER NOT NULL,
  received_at_ms INTEGER NOT NULL,
  http_status INTEGER NOT NULL,
  body_zlib BLOB NOT NULL
) STRICT;
CREATE INDEX ix_raw_received ON raw_observation(received_at_ms);
CREATE TABLE token(
  mint TEXT PRIMARY KEY,
  first_seen_ms INTEGER NOT NULL,
  last_seen_ms INTEGER NOT NULL,
  source TEXT NOT NULL
) STRICT;
CREATE TABLE pair_snapshot(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  obs_id INTEGER NOT NULL REFERENCES raw_observation(obs_id),
  received_at_ms INTEGER NOT NULL,
  pair_address TEXT NOT NULL,
  mint TEXT NOT NULL,
  quote_mint TEXT NOT NULL,
  dex_id TEXT NOT NULL,
  price_usd TEXT,
  liquidity_usd_micro INTEGER,
  liquidity_base TEXT,
  liquidity_quote TEXT,
  volume_h24_usd_micro INTEGER,
  txns_h24 INTEGER,
  pair_created_at_ms INTEGER,
  labels TEXT NOT NULL
) STRICT;
CREATE INDEX ix_pair_mint_time ON pair_snapshot(mint, received_at_ms);
CREATE TABLE jup_price(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  obs_id INTEGER NOT NULL REFERENCES raw_observation(obs_id),
  received_at_ms INTEGER NOT NULL,
  mint TEXT NOT NULL,
  price_usd TEXT,
  liquidity_usd_micro INTEGER,
  decimals INTEGER,
  block_id INTEGER
) STRICT;
CREATE INDEX ix_jup_mint_time ON jup_price(mint, received_at_ms);
CREATE TABLE mint_info(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  obs_id INTEGER NOT NULL REFERENCES raw_observation(obs_id),
  received_at_ms INTEGER NOT NULL,
  mint TEXT NOT NULL,
  slot INTEGER,
  status TEXT NOT NULL CHECK (status IN ('OK','REJECTED','UNKNOWN')),
  reasons TEXT NOT NULL,
  program TEXT,
  decimals INTEGER,
  mint_authority TEXT,
  freeze_authority TEXT,
  extensions TEXT NOT NULL
) STRICT;
CREATE INDEX ix_mint_info_mint_time ON mint_info(mint, received_at_ms);
"""

MARKET_MIGRATIONS = [Migration(1, "market_core", _M1)]


class MarketStore:
    def __init__(self, conn: sqlite3.Connection) -> None:
        self._c = conn

    def _tx(self) -> None:
        self._c.execute("BEGIN IMMEDIATE")

    def save_raw(
        self, provider: str, endpoint: str, params: str, requested_ms: int, received_ms: int, status: int, body: bytes
    ) -> int:
        cur = self._c.execute(
            "INSERT INTO raw_observation(provider,endpoint,params_hash,requested_at_ms,received_at_ms,"
            "http_status,body_zlib)"
            " VALUES(?,?,?,?,?,?,?)",
            (
                provider,
                endpoint,
                hashlib.sha256(params.encode()).hexdigest(),
                requested_ms,
                received_ms,
                status,
                zlib.compress(body),
            ),
        )
        if cur.lastrowid is None:
            raise sqlite3.DatabaseError("no rowid")
        return cur.lastrowid

    def upsert_tokens(self, mints: list[str], now_ms: int, source: str) -> int:
        """Returns number of newly discovered mints."""
        before = self._c.execute("SELECT COUNT(*) FROM token").fetchone()[0]
        self._c.executemany(
            "INSERT INTO token(mint,first_seen_ms,last_seen_ms,source) VALUES(?,?,?,?) "
            "ON CONFLICT(mint) DO UPDATE SET last_seen_ms=excluded.last_seen_ms",
            [(m, now_ms, now_ms, source) for m in mints],
        )
        after = self._c.execute("SELECT COUNT(*) FROM token").fetchone()[0]
        return int(after) - int(before)

    def tracked_mints(self, since_ms: int, limit: int) -> list[str]:
        rows = self._c.execute(
            "SELECT mint FROM token WHERE last_seen_ms >= ? ORDER BY last_seen_ms DESC LIMIT ?", (since_ms, limit)
        ).fetchall()
        return [str(r[0]) for r in rows]

    def mints_without_info(self, mints: list[str], now_ms: int, unknown_retry_ms: int = 10 * 60_000) -> list[str]:
        """Mints needing a security fetch: never fetched, or last result UNKNOWN and older than the retry delay
        (e.g. RPC had not indexed a brand-new mint yet). OK/REJECTED are final: authorities cannot be re-added."""
        if not mints:
            return []
        ph = ",".join("?" * len(mints))
        rows = self._c.execute(
            f"SELECT m.mint, m.status, m.received_at_ms FROM mint_info m WHERE m.mint IN ({ph})"
            " AND m.id = (SELECT MAX(id) FROM mint_info n WHERE n.mint = m.mint)",
            mints,
        ).fetchall()
        last = {str(r[0]): (str(r[1]), int(r[2])) for r in rows}
        return [
            m for m in mints if m not in last or (last[m][0] == "UNKNOWN" and now_ms - last[m][1] >= unknown_retry_ms)
        ]

    def save_pairs(self, obs_id: int, received_ms: int, pairs: list[PairObs]) -> None:
        self._c.executemany(
            "INSERT INTO pair_snapshot(obs_id,received_at_ms,pair_address,mint,quote_mint,dex_id,price_usd,"
            "liquidity_usd_micro,liquidity_base,liquidity_quote,volume_h24_usd_micro,txns_h24,pair_created_at_ms,labels)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    obs_id,
                    received_ms,
                    p.pair_address,
                    p.mint,
                    p.quote_mint,
                    p.dex_id,
                    p.price_usd,
                    p.liquidity_usd_micro,
                    p.liquidity_base,
                    p.liquidity_quote,
                    p.volume_h24_usd_micro,
                    p.txns_h24,
                    p.pair_created_at_ms,
                    json.dumps(list(p.labels)),
                )
                for p in pairs
            ],
        )

    def save_jup(self, obs_id: int, received_ms: int, prices: list[JupPrice]) -> None:
        self._c.executemany(
            "INSERT INTO jup_price(obs_id,received_at_ms,mint,price_usd,liquidity_usd_micro,decimals,block_id)"
            " VALUES(?,?,?,?,?,?,?)",
            [(obs_id, received_ms, p.mint, p.price_usd, p.liquidity_usd_micro, p.decimals, p.block_id) for p in prices],
        )

    def save_mint_info(self, obs_id: int, received_ms: int, infos: list[MintInfo]) -> None:
        self._c.executemany(
            "INSERT INTO mint_info(obs_id,received_at_ms,mint,slot,status,reasons,program,decimals,mint_authority,"
            "freeze_authority,extensions) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            [
                (
                    obs_id,
                    received_ms,
                    i.mint,
                    i.slot,
                    i.status,
                    json.dumps(list(i.reasons)),
                    i.program,
                    i.decimals,
                    i.mint_authority,
                    i.freeze_authority,
                    json.dumps(list(i.extensions)),
                )
                for i in infos
            ],
        )

    def counts(self) -> dict[str, int]:
        return {
            t: int(self._c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])  # noqa: S608 (fixed table names)
            for t in ("token", "pair_snapshot", "jup_price", "mint_info", "raw_observation")
        }


def latest_pair_rows(conn: sqlite3.Connection, mints: list[str]) -> dict[str, tuple[object, ...]]:
    """Latest snapshot per mint, choosing the deepest pair in the most recent observation batch."""
    if not mints:
        return {}
    ph = ",".join("?" * len(mints))
    rows = conn.execute(
        "SELECT p.mint, p.pair_address, p.quote_mint, p.dex_id, p.price_usd, p.liquidity_usd_micro, p.liquidity_base,"
        " p.volume_h24_usd_micro, p.txns_h24, p.pair_created_at_ms, p.received_at_ms, p.id"
        f" FROM pair_snapshot p WHERE p.mint IN ({ph}) AND p.received_at_ms ="  # noqa: S608 (placeholders only)
        " (SELECT MAX(received_at_ms) FROM pair_snapshot q WHERE q.mint = p.mint)"
        " ORDER BY p.mint, COALESCE(p.liquidity_usd_micro, -1) DESC",
        mints,
    ).fetchall()
    out: dict[str, tuple[object, ...]] = {}
    for r in rows:
        out.setdefault(str(r[0]), tuple(r))
    return out


def latest_jup_rows(conn: sqlite3.Connection, mints: list[str]) -> dict[str, tuple[object, ...]]:
    if not mints:
        return {}
    ph = ",".join("?" * len(mints))
    rows = conn.execute(
        "SELECT j.mint, j.price_usd, j.liquidity_usd_micro, j.decimals, j.received_at_ms, j.id FROM jup_price j"
        f" WHERE j.mint IN ({ph}) AND j.id = (SELECT MAX(id) FROM jup_price k WHERE k.mint = j.mint)",  # noqa: S608
        mints,
    ).fetchall()
    return {str(r[0]): tuple(r) for r in rows}


def latest_mint_status(conn: sqlite3.Connection, mints: list[str]) -> dict[str, tuple[str, int | None]]:
    if not mints:
        return {}
    ph = ",".join("?" * len(mints))
    rows = conn.execute(
        "SELECT m.mint, m.status, m.decimals FROM mint_info m"
        f" WHERE m.mint IN ({ph}) AND m.id = (SELECT MAX(id) FROM mint_info n WHERE n.mint = m.mint)",  # noqa: S608
        mints,
    ).fetchall()
    return {str(r[0]): (str(r[1]), r[2] if isinstance(r[2], int) else None) for r in rows}


def price_at_or_before(conn: sqlite3.Connection, mint: str, at_ms: int) -> tuple[str, int] | None:
    """Latest DEX Screener price observed at or before at_ms (point-in-time; no look-ahead)."""
    r = conn.execute(
        "SELECT price_usd, received_at_ms FROM pair_snapshot"
        " WHERE mint=? AND received_at_ms<=? AND price_usd IS NOT NULL"
        " ORDER BY received_at_ms DESC, COALESCE(liquidity_usd_micro,-1) DESC LIMIT 1",
        (mint, at_ms),
    ).fetchone()
    return None if r is None else (str(r[0]), int(r[1]))


def screening_candidates(conn: sqlite3.Connection, since_ms: int, min_liq_micro: int, limit: int) -> list[str]:
    rows = conn.execute(
        "SELECT mint, MAX(liquidity_usd_micro) l FROM pair_snapshot WHERE received_at_ms>=? GROUP BY mint"
        " HAVING l>=? ORDER BY l DESC LIMIT ?",
        (since_ms, min_liq_micro, limit),
    ).fetchall()
    return [str(r[0]) for r in rows]


def prune_raw_bodies(conn: sqlite3.Connection, before_ms: int) -> int:
    """Retention: drop raw payload bodies older than before_ms; provenance rows and snapshots stay."""
    cur = conn.execute(
        "UPDATE raw_observation SET body_zlib = x'' WHERE received_at_ms < ? AND length(body_zlib) > 0", (before_ms,)
    )
    return cur.rowcount
