"""Collection loop: wide sweep (discovery) + focus polling (pairs, prices, mint security).
Errors in one provider never stop the loop; each cycle commits atomically."""

from __future__ import annotations

import logging
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from typing import Any

from autotrade.normalize.records import NormalizeError, parse_dex_pair, parse_jup_prices, parse_mint_account
from autotrade.providers import sources
from autotrade.providers.http import HttpClient, ProviderError, Response
from autotrade.storage.market import MarketStore, prune_raw_bodies

log = logging.getLogger("autotrade.collector")
RAW_BODY_RETENTION_MS = 3 * 86_400_000  # PROVISIONAL (HISTORICAL_STORAGE_RETENTION); snapshots are kept


def _now_ms() -> int:
    return time.time_ns() // 1_000_000


@dataclass(frozen=True)
class CollectorConfig:
    rpc_url: str = sources.RPC_DEFAULT
    discovery_every_s: int = 60
    poll_every_s: int = 30
    track_window_ms: int = 24 * 3_600_000
    max_tracked: int = 300


def _chunks(xs: list[str], n: int) -> list[list[str]]:
    return [xs[i : i + n] for i in range(0, len(xs), n)]


class Collector:
    def __init__(self, conn: sqlite3.Connection, http: HttpClient, cfg: CollectorConfig) -> None:
        self._c = conn
        self._store = MarketStore(conn)
        self._http = http
        self._cfg = cfg

    def _fetch(
        self, provider: str, endpoint: str, params: str, fn: Callable[[], Response]
    ) -> tuple[int, Response] | None:
        try:
            r = fn()
        except ProviderError as e:
            log.warning("provider_error provider=%s endpoint=%s err=%s", provider, endpoint, e)
            return None
        obs = self._store.save_raw(provider, endpoint, params, r.requested_at_ms, r.received_at_ms, r.status, r.body)
        return obs, r

    def prune(self, now_ms: int) -> int:
        self._c.execute("BEGIN IMMEDIATE")
        try:
            n = prune_raw_bodies(self._c, now_ms - RAW_BODY_RETENTION_MS)
            self._c.execute("COMMIT")
        except Exception:
            self._c.execute("ROLLBACK")
            raise
        return n

    def discover(self) -> int:
        new = 0
        for name, fn in (("token-profiles", sources.dex_latest_profiles), ("token-boosts", sources.dex_latest_boosts)):
            self._c.execute("BEGIN IMMEDIATE")
            try:
                got = self._fetch("dexscreener", name, "", partial(fn, self._http))
                if got:
                    _, r = got
                    items: list[Any] = r.data if isinstance(r.data, list) else []
                    mints = sorted(
                        {
                            str(i["tokenAddress"])
                            for i in items
                            if isinstance(i, dict)
                            and i.get("chainId") == "solana"
                            and isinstance(i.get("tokenAddress"), str)
                        }
                    )
                    new += self._store.upsert_tokens(mints, r.received_at_ms, f"dexscreener:{name}")
                self._c.execute("COMMIT")
            except Exception:
                self._c.execute("ROLLBACK")
                raise
        return new

    def poll(self, now_ms: int) -> dict[str, int]:
        mints = self._store.tracked_mints(now_ms - self._cfg.track_window_ms, self._cfg.max_tracked)
        stats = {"pairs": 0, "prices": 0, "mint_infos": 0, "errors": 0}
        for batch in _chunks(mints, sources.DEX_BATCH):
            self._cycle(stats, "dexscreener", "tokens", batch, partial(sources.dex_pairs_for_tokens, self._http, batch))
        for batch in _chunks(mints, sources.JUP_BATCH):
            self._cycle(stats, "jupiter", "price/v3", batch, partial(sources.jup_prices, self._http, batch))
        for batch in _chunks(self._store.mints_without_info(mints, now_ms), sources.RPC_BATCH):
            self._cycle(
                stats,
                "solana_rpc",
                "getMultipleAccounts",
                batch,
                partial(sources.rpc_mints, self._http, self._cfg.rpc_url, batch),
            )
        return stats

    def fetch_focus(self, mints: list[str]) -> dict[str, int]:
        """Fresh data for a small focus set (<= 30): security first, then both price sources
        back to back so they land close together for alignment checks."""
        stats = {"pairs": 0, "prices": 0, "mint_infos": 0, "errors": 0}
        mints = mints[: sources.DEX_BATCH]
        if not mints:
            return stats
        missing = self._store.mints_without_info(mints, _now_ms())
        if missing:
            self._cycle(
                stats,
                "solana_rpc",
                "getMultipleAccounts",
                missing,
                partial(sources.rpc_mints, self._http, self._cfg.rpc_url, missing),
            )
        self._cycle(stats, "dexscreener", "tokens", mints, partial(sources.dex_pairs_for_tokens, self._http, mints))
        self._cycle(stats, "jupiter", "price/v3", mints, partial(sources.jup_prices, self._http, mints))
        return stats

    def _cycle(
        self, stats: dict[str, int], provider: str, endpoint: str, batch: list[str], fn: Callable[[], Response]
    ) -> None:
        self._c.execute("BEGIN IMMEDIATE")
        try:
            got = self._fetch(provider, endpoint, ",".join(batch), fn)
            if got is None:
                stats["errors"] += 1
            else:
                obs, r = got
                try:
                    self._store_parsed(provider, obs, r, batch, stats)
                except NormalizeError as e:
                    stats["errors"] += 1
                    log.warning("normalize_error provider=%s err=%s obs=%d", provider, e, obs)
            self._c.execute("COMMIT")
        except Exception:
            self._c.execute("ROLLBACK")
            raise

    def _store_parsed(self, provider: str, obs: int, r: Response, batch: list[str], stats: dict[str, int]) -> None:
        if provider == "dexscreener":
            pairs = []
            for p in r.data if isinstance(r.data, list) else []:
                try:
                    pairs.append(parse_dex_pair(p))
                except NormalizeError:
                    stats["errors"] += 1
            self._store.save_pairs(obs, r.received_at_ms, pairs)
            stats["pairs"] += len(pairs)
        elif provider == "jupiter":
            prices = parse_jup_prices(r.data)
            self._store.save_jup(obs, r.received_at_ms, prices)
            stats["prices"] += len(prices)
        else:
            res = r.data.get("result") if isinstance(r.data, dict) else None
            if not isinstance(res, dict) or not isinstance(res.get("value"), list) or len(res["value"]) != len(batch):
                raise NormalizeError("bad getMultipleAccounts result")
            slot = (res.get("context") or {}).get("slot")
            infos = [
                parse_mint_account(m, a, slot if isinstance(slot, int) else None)
                for m, a in zip(batch, res["value"], strict=True)
            ]
            self._store.save_mint_info(obs, r.received_at_ms, infos)
            stats["mint_infos"] += len(infos)

    def run_forever(self, stop: Callable[[], bool] = lambda: False) -> None:
        next_disc = 0.0
        while not stop():
            t0 = time.monotonic()
            if t0 >= next_disc:
                n = self.discover()
                log.info("discovery new_tokens=%d pruned_bodies=%d", n, self.prune(_now_ms()))
                next_disc = t0 + self._cfg.discovery_every_s
            stats = self.poll(time.time_ns() // 1_000_000)
            log.info("poll %s totals=%s", stats, self._store.counts())
            time.sleep(max(0.0, self._cfg.poll_every_s - (time.monotonic() - t0)))
