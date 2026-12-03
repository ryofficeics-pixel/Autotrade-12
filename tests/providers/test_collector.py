import json
import sqlite3
import unittest

from autotrade.collector.loop import Collector, CollectorConfig
from autotrade.providers import sources
from autotrade.providers.http import ProviderError, Response
from autotrade.storage.market import MARKET_MIGRATIONS, MarketStore
from autotrade.storage.migrate import apply_migrations
from tests.providers.test_normalize import PAIR, mint_acct


class FakeHttp:
    def __init__(self, fail_hosts=()):
        self.calls = []
        self.fail = fail_hosts

    def request_json(self, url, payload=None):
        self.calls.append(url)
        if any(h in url for h in self.fail):
            raise ProviderError("down")
        if "token-profiles" in url or "token-boosts" in url:
            data = [{"chainId": "solana", "tokenAddress": "MINT"}, {"chainId": "base", "tokenAddress": "EVM"}]
        elif "/tokens/v1/" in url:
            data = [PAIR, {"chainId": "solana"}]
        elif "price/v3" in url:
            data = {"MINT": {"usdPrice": "0.1", "decimals": 6}}
        else:
            data = {"result": {"context": {"slot": 9}, "value": [mint_acct() for _ in payload["params"][0]]}}
        body = json.dumps(data, default=str).encode()
        return Response(url, 200, body, json.loads(body), 1_000, 1_001)


def mk(fail=()):
    c = sqlite3.connect(":memory:", isolation_level=None)
    apply_migrations(c, MARKET_MIGRATIONS)
    return c, Collector(c, FakeHttp(fail), CollectorConfig())


class TestCollector(unittest.TestCase):
    def test_discover_poll(self):
        c, col = mk()
        self.assertEqual(col.discover(), 1)  # solana only, deduped across feeds
        stats = col.poll(1_001)
        self.assertEqual(stats, {"pairs": 1, "prices": 1, "mint_infos": 1, "errors": 1})
        counts = MarketStore(c).counts()
        self.assertEqual((counts["token"], counts["pair_snapshot"], counts["mint_info"]), (1, 1, 1))
        # mint info not re-fetched once known
        col.poll(1_002)
        self.assertEqual(MarketStore(c).counts()["mint_info"], 1)

    def test_provider_outage_does_not_stop_others(self):
        c, col = mk(fail=("lite-api.jup.ag",))
        col.discover()
        stats = col.poll(1_001)
        self.assertEqual((stats["pairs"], stats["prices"], stats["errors"]), (1, 0, 2))

    def test_rpc_is_read_only(self):
        with self.assertRaises(ProviderError):
            sources.rpc_call(FakeHttp(), "https://x", "sendTransaction", [])
        with self.assertRaises(ProviderError):
            sources.dex_pairs_for_tokens(FakeHttp(), [str(i) for i in range(31)])
