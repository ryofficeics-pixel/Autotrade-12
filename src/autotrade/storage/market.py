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

    def mints_without_info(self, mints: list[str]) -> list[str]:
        have = (
            {
                r[0]
                for r in self._c.execute(
                    f"SELECT DISTINCT mint FROM mint_info WHERE mint IN ({','.join('?' * len(mints))})",  # noqa: S608 (placeholders only)
                    mints,
                )
            }
            if mints
            else set()
        )
        return [m for m in mints if m not in have]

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
