import json
import sqlite3
import unittest
from decimal import Decimal
from unittest import mock

from autotrade.collector.loop import Collector, CollectorConfig
from autotrade.engine import paper as eng_mod
from autotrade.engine.paper import PaperEngine, ensure_funded
from autotrade.ledger.ledger import Ledger
from autotrade.marketstate.view import build_views
from autotrade.normalize.records import SOL_MINT, MintInfo, parse_dex_pair
from autotrade.positions.view import open_positions
from autotrade.providers.http import Response
from autotrade.risk.engine import RiskError
from autotrade.risk.registry import active_params, operator_sign_interim
from autotrade.storage.market import MARKET_MIGRATIONS, MarketStore
from autotrade.storage.migrate import apply_migrations
from autotrade.storage.migrations import MIGRATIONS
from autotrade.strategy import momentum
from tests.providers.test_normalize import mint_acct

T0 = 1_800_000_000_000
MIN = 60_000


def pair(price, liq_usd=200_000, created=T0 - 10 * 3_600_000):
    return {
        "chainId": "solana",
        "dexId": "pumpswap",
        "pairAddress": "POOL",
        "baseToken": {"address": "MINT"},
        "quoteToken": {"address": SOL_MINT},
        "priceUsd": str(price),
        "liquidity": {"usd": liq_usd, "base": str(Decimal(liq_usd) / 2 / Decimal(str(price))), "quote": 1},
        "volume": {"h24": 500_000},
        "txns": {"h24": {"buys": 900, "sells": 800}},
        "pairCreatedAt": created,
    }


class Market:
    """Scripted provider: price/clock controlled by the test."""

    def __init__(self):
        self.now = T0
        self.price = Decimal("0.001")
        self.jup_liq = 100_000
        self.jup_price_mult = Decimal(1)

    def request_json(self, url, payload=None):
        if "/tokens/v1/" in url:
            data = [pair(self.price)]
        elif "price/v3" in url:
            data = {
                "MINT": {"usdPrice": str(self.price * self.jup_price_mult), "liquidity": self.jup_liq, "decimals": 6}
            }
        elif payload is not None:
            data = {"result": {"context": {"slot": 1}, "value": [mint_acct() for _ in payload["params"][0]]}}
        else:
            data = []
        body = json.dumps(data).encode()
        return Response(url, 200, body, json.loads(body, parse_float=Decimal), self.now, self.now)


def setup(sign=True):
    core = sqlite3.connect(":memory:", isolation_level=None)
    apply_migrations(core, MIGRATIONS)
    mkt = sqlite3.connect(":memory:", isolation_level=None)
    apply_migrations(mkt, MARKET_MIGRATIONS)
    m = Market()
    MarketStore(mkt).upsert_tokens(["MINT"], T0, "test")
    ensure_funded(core, T0)
    if sign:
        core.execute("BEGIN")
        operator_sign_interim(core, "operator", "paper test", T0)
        core.execute("COMMIT")
    return core, mkt, m, PaperEngine(core, mkt, Collector(mkt, m, CollectorConfig()))


def step(m, e, minutes, price):
    m.now += minutes * MIN
    m.price = Decimal(price)
    with mock.patch.object(eng_mod, "_now_ms", return_value=m.now):
        e._col.poll(m.now)  # wide sweep normally done by the run loop
        return e.cycle()


class TestEngine(unittest.TestCase):
    def test_observe_only_without_operator_signature(self):
        core, mkt, m, e = setup(sign=False)
        self.assertEqual(active_params(core).status, "PROVISIONAL")
        for i, px in enumerate(["0.001", "0.00102", "0.00104", "0.00108", "0.00112"]):
            rep = step(m, e, 5 if i else 0, px)
        self.assertEqual(rep.entries, 0)
        self.assertGreater(rep.rejected, 0)
        self.assertEqual(open_positions(core), {})
        reasons = core.execute("SELECT reasons FROM risk_decision WHERE status='REJECTED'").fetchone()[0]
        self.assertIn("PARAMS_NOT_APPROVED", reasons)

    def test_momentum_entry_then_take_profit(self):
        core, mkt, m, e = setup()
        for i, px in enumerate(["0.001", "0.00102", "0.00104", "0.00108"]):
            rep = step(m, e, 5 if i else 0, px)
        self.assertEqual(rep.entries, 1, rep)
        self.assertIn("MINT", open_positions(core))
        rep = step(m, e, 1, "0.00135")  # +25% beats fees/impact ⇒ take profit
        self.assertEqual(rep.exits, 1)
        self.assertEqual(open_positions(core), {})
        Ledger(core).verify()
        self.assertGreater(Ledger(core).balance("CASH_USD"), 100_000_000)

    def test_hard_stop_and_cooldown(self):
        core, mkt, m, e = setup()
        for i, px in enumerate(["0.001", "0.00102", "0.00104", "0.00108"]):
            step(m, e, 5 if i else 0, px)
        rep = step(m, e, 1, "0.00095")
        self.assertEqual(rep.exits, 1)
        self.assertLess(Ledger(core).balance("CASH_USD"), 100_000_000)
        # momentum resumes immediately, but RP-12 cooldown blocks re-entry
        for px in ["0.00098", "0.00102", "0.00110"]:
            rep = step(m, e, 5, px)
        self.assertEqual(rep.entries, 0)
        self.assertIn("COOLDOWN", core.execute("SELECT reasons FROM risk_decision ORDER BY rowid DESC").fetchone()[0])

    def test_price_conflict_blocks_entry(self):
        core, mkt, m, e = setup()
        m.jup_price_mult = Decimal("1.05")
        for i, px in enumerate(["0.001", "0.00102", "0.00104", "0.00108"]):
            rep = step(m, e, 5 if i else 0, px)
        self.assertEqual(rep.entries, 0)
        self.assertIn(
            "DATA_CONFLICT", core.execute("SELECT reasons FROM risk_decision ORDER BY rowid DESC").fetchone()[0]
        )


class TestView(unittest.TestCase):
    def test_unknown_security_never_verified(self):
        mkt = sqlite3.connect(":memory:", isolation_level=None)
        apply_migrations(mkt, MARKET_MIGRATIONS)
        st = MarketStore(mkt)
        obs = st.save_raw("t", "t", "", 1, 1, 200, b"")
        st.save_pairs(obs, T0, [parse_dex_pair(pair("0.001"))])
        v = build_views(mkt, ["MINT"])["MINT"]
        self.assertFalse(v.snapshot.verified)
        self.assertIn("SECURITY_UNKNOWN", v.flags)
        st.save_mint_info(obs, T0, [MintInfo("MINT", 1, "REJECTED", ("MINT_AUTHORITY_SET",), None, 6, "X", None, ())])
        self.assertFalse(build_views(mkt, ["MINT"])["MINT"].snapshot.verified)


class TestRegistry(unittest.TestCase):
    def test_sign_requires_operator_and_note_and_is_append_only(self):
        core = sqlite3.connect(":memory:", isolation_level=None)
        apply_migrations(core, MIGRATIONS)
        with self.assertRaises(RiskError):
            operator_sign_interim(core, " ", "n", 1)
        p = operator_sign_interim(core, "op", "paper", 1)
        self.assertEqual(active_params(core), p)
        with self.assertRaises(sqlite3.DatabaseError):
            core.execute("UPDATE risk_parameter_set SET status='APPROVED'")


class TestStrategy(unittest.TestCase):
    def f(self, **kw):
        base = dict(
            now_ms=T0,
            price=Decimal("1.1"),
            price_5m_ago=Decimal("1.05"),
            price_15m_ago=Decimal("1.0"),
            liquidity_usd_micro=10**11,
            volume_h24_usd_micro=10**11,
            txns_h24=1000,
            pair_created_at_ms=T0 - 10 * 3_600_000,
        )
        base.update(kw)
        return momentum.Features(**base)

    def test_signal_and_missing_inputs(self):
        self.assertTrue(momentum.entry_signal(self.f())[0])
        self.assertEqual(momentum.entry_signal(self.f(price_5m_ago=None)), (False, ("FEATURE_UNAVAILABLE",)))
        self.assertIn("POOL_AGE", momentum.entry_signal(self.f(pair_created_at_ms=T0))[1])
        self.assertIn("RET_15M", momentum.entry_signal(self.f(price=Decimal("2")))[1])

    def test_exits(self):
        self.assertEqual(momentum.exit_signal(-800, 0), "HARD_STOP")
        self.assertEqual(momentum.exit_signal(1500, 0), "TAKE_PROFIT")
        self.assertEqual(momentum.exit_signal(0, 3_600_000), "TIME_STOP")
        self.assertIsNone(momentum.exit_signal(0, 0))

    def test_strategy_has_no_risk_or_broker_imports(self):
        import ast
        import pathlib

        for f in pathlib.Path("src/autotrade/strategy").glob("*.py"):
            for node in ast.walk(ast.parse(f.read_text())):
                if isinstance(node, ast.ImportFrom):
                    self.assertFalse(any(x in (node.module or "") for x in ("risk", "broker", "ledger", "storage")))


class TestRestart(unittest.TestCase):
    def test_engine_restart_does_not_refund_or_crash(self):
        core, mkt, m, e = setup()
        ensure_funded(core, T0 + 999_999)  # restart later: must be a no-op
        self.assertEqual(Ledger(core).balance("CASH_USD"), 100_000_000)


class TestDashboard(unittest.TestCase):
    def test_snapshot_reads_without_writing(self):
        import tempfile
        from pathlib import Path

        from autotrade.api.dashboard import snapshot
        from autotrade.storage.db import connect

        with tempfile.TemporaryDirectory() as d:
            self.assertFalse(snapshot(Path(d))["ok"])
            c = connect(Path(d) / "core.db")
            apply_migrations(c, MIGRATIONS)
            ensure_funded(c, T0)
            c.close()
            s = snapshot(Path(d))
            self.assertTrue(s["ok"])
            self.assertEqual(s["cash_usd"], 100.0)
            self.assertTrue(s["risk_set"]["observe_only"])
            self.assertTrue(s["ledger_verified"])


class TestLock(unittest.TestCase):
    def test_second_instance_refused(self):
        import tempfile
        from pathlib import Path

        from autotrade.ops.lock import AlreadyRunning, acquire

        with tempfile.TemporaryDirectory() as d:
            f = acquire(Path(d) / "x.lock")
            with self.assertRaises(AlreadyRunning):
                acquire(Path(d) / "x.lock")
            f.close()
            acquire(Path(d) / "x.lock").close()
