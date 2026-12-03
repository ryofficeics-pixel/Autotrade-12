"""Endpoint definitions. Rate limits PROVISIONAL (OD-05: verify against official docs)."""

from __future__ import annotations

from typing import Any

from .http import HttpClient, ProviderError, Response

DEX = "https://api.dexscreener.com"
JUP = "https://lite-api.jup.ag"
RPC_DEFAULT = "https://api.mainnet-beta.solana.com"

# seconds between requests per host (conservative; DEX Screener published 60/min profiles, 300/min pairs)
DEFAULT_PACING = {"api.dexscreener.com": 1.1, "lite-api.jup.ag": 1.1, "api.mainnet-beta.solana.com": 1.0}

DEX_BATCH = 30
JUP_BATCH = 50
RPC_BATCH = 100
READ_ONLY_RPC = frozenset({"getMultipleAccounts", "getAccountInfo", "getSlot"})


def dex_latest_profiles(c: HttpClient) -> Response:
    return c.request_json(f"{DEX}/token-profiles/latest/v1")


def dex_latest_boosts(c: HttpClient) -> Response:
    return c.request_json(f"{DEX}/token-boosts/latest/v1")


def dex_pairs_for_tokens(c: HttpClient, mints: list[str]) -> Response:
    if not 0 < len(mints) <= DEX_BATCH:
        raise ProviderError("1..30 mints per DEX Screener call")
    return c.request_json(f"{DEX}/tokens/v1/solana/{','.join(mints)}")


def jup_prices(c: HttpClient, mints: list[str]) -> Response:
    if not 0 < len(mints) <= JUP_BATCH:
        raise ProviderError("1..50 mints per Jupiter call")
    return c.request_json(f"{JUP}/price/v3?ids={','.join(mints)}")


def rpc_call(c: HttpClient, rpc_url: str, method: str, params: list[Any]) -> Response:
    if method not in READ_ONLY_RPC:
        raise ProviderError(f"RPC method not allowed (read-only): {method}")
    return c.request_json(rpc_url, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})


def rpc_mints(c: HttpClient, rpc_url: str, mints: list[str]) -> Response:
    if not 0 < len(mints) <= RPC_BATCH:
        raise ProviderError("1..100 accounts per RPC call")
    return rpc_call(c, rpc_url, "getMultipleAccounts", [mints, {"encoding": "jsonParsed", "commitment": "confirmed"}])


GECKO = "https://api.geckoterminal.com/api/v2"
GECKO_PACING = {"api.geckoterminal.com": 2.2}  # public API ~30 req/min; 180-day history limit


GECKO_LISTINGS = (
    "pools?sort=h24_volume_usd_desc",
    "pools?sort=h24_tx_count_desc",
    "dexes/raydium/pools?sort=h24_volume_usd_desc",
    "dexes/meteora/pools?sort=h24_volume_usd_desc",
    "dexes/pumpswap/pools?sort=h24_tx_count_desc",
    "dexes/orca/pools?sort=h24_volume_usd_desc",
    "dexes/raydium-clmm/pools?sort=h24_volume_usd_desc",
)


def gecko_pools_page(c: HttpClient, listing: str, page: int) -> Response:
    if listing not in GECKO_LISTINGS:
        raise ProviderError("unknown listing")
    return c.request_json(f"{GECKO}/networks/solana/{listing}&page={int(page)}")


def gecko_ohlcv_5m(c: HttpClient, pool: str, before_ts_s: int) -> Response:
    if not pool.isalnum():
        raise ProviderError("bad pool address")
    return c.request_json(
        f"{GECKO}/networks/solana/pools/{pool}/ohlcv/minute?aggregate=5&limit=1000&currency=usd"
        f"&token=base&before_timestamp={int(before_ts_s)}"
    )
