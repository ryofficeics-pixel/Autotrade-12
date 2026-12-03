"""Regression tests for audit findings (2026-12-03)."""

import sqlite3
import unittest
from decimal import Decimal

from autotrade.marketstate.view import build_views
from autotrade.normalize.records import SOL_MINT, JupPrice, MintInfo, parse_dex_pair
from autotrade.risk.engine import evaluate_entry
from autotrade.storage.market import MARKET_MIGRATIONS, MarketStore, prune_raw_bodies
from autotrade.storage.migrate import apply_migrations
from tests.helpers import NOW, TEST_PARAMS, USD, acct, intent, snap


def mkt():
    c = sqlite3.connect(":memory:", isolation_level=None)
    apply_migrations(c, MARKET_MIGRATIONS)
    return c, MarketStore(c)


def store_view(st, liq_usd, jup_liq_usd, price="0.001", jup_price=None, decimals=6):
    obs = st.save_raw("t", "t", "", NOW, NOW, 200, b"x")
    base = Decimal(liq_usd) / 2 / Decimal(price)
    st.save_pairs(
        obs,
        NOW,
        [
            parse_dex_pair(
                {
                    "chainId": "solana",
                    "dexId": "d",
                    "pairAddress": "P",
                    "baseToken": {"address": "M"},
                    "quoteToken": {"address": SOL_MINT},
                    "priceUsd": price,
                    "liquidity": {"usd": liq_usd, "base": str(base), "quote": 1},
                }
            )
        ],
    )
    st.save_jup(obs, NOW, [JupPrice("M", jup_price or price, jup_liq_usd * USD, decimals, 1)])
    st.save_mint_info(obs, NOW, [MintInfo("M", 1, "OK", (), None, decimals, None, None, ())])


class TestAudit(unittest.TestCase):
    def test_1_no_breaker_trip_on_incomplete_marks(self):
        # stale data marks a $10 position at 0 ⇒ equity looks -10 %; must not trip a persistent breaker
        d = evaluate_entry(
            intent(), snap(), acct(equity_usd_micro=90 * USD, marks_complete=False), TEST_PARAMS, frozenset(), NOW
        )
        self.assertEqual(d.trips, ())
        self.assertIn("MARKS_INCOMPLETE", d.reasons)

    def test_2_reserves_keep_market_price(self):
        c, st = mkt()
        store_view(st, liq_usd=200_000, jup_liq_usd=85_000)  # Jupiter thinner than DEX half (100k)
        s = build_views(c, ["M"])["M"].snapshot
        implied = Decimal(s.reserve_usd_micro) / USD / (Decimal(s.reserve_token) / Decimal(10**6))
        self.assertAlmostEqual(float(implied), 0.001, delta=0.001 * 0.001)
        self.assertEqual(s.reserve_usd_micro, 85_000 * USD)

    def test_2b_inconsistent_reserves_flagged(self):
        c, st = mkt()
        obs = st.save_raw("t", "t", "", NOW, NOW, 200, b"x")
        st.save_pairs(
            obs,
            NOW,
            [
                parse_dex_pair(
                    {
                        "chainId": "solana",
                        "dexId": "d",
                        "pairAddress": "P",
                        "baseToken": {"address": "M"},
                        "quoteToken": {"address": SOL_MINT},
                        "priceUsd": "0.001",
                        "liquidity": {"usd": 200_000, "base": "1000", "quote": 1},  # base side worth $1, not $100k
                    }
                )
            ],
        )
        st.save_jup(obs, NOW, [JupPrice("M", "0.001", 100_000 * USD, 6, 1)])
        st.save_mint_info(obs, NOW, [MintInfo("M", 1, "OK", (), None, 6, None, None, ())])
        v = build_views(c, ["M"])["M"]
        self.assertTrue(v.snapshot.conflict)
        self.assertIn("RESERVE_PRICE_MISMATCH", v.flags)

    def test_3_prune_raw_bodies_keeps_provenance_rows(self):
        c, st = mkt()
        old = st.save_raw("t", "t", "", 1, 1, 200, b"old" * 100)
        new = st.save_raw("t", "t", "", NOW, NOW, 200, b"new")
        self.assertEqual(prune_raw_bodies(c, NOW - 1), 1)
        rows = dict(c.execute("SELECT obs_id, length(body_zlib) FROM raw_observation").fetchall())
        self.assertEqual(rows[old], 0)
        self.assertGreater(rows[new], 0)

    def test_4_unknown_mint_info_retried_after_delay(self):
        c, st = mkt()
        obs = st.save_raw("t", "t", "", 1, 1, 200, b"")
        st.save_mint_info(
            obs,
            NOW,
            [
                MintInfo("U", 1, "UNKNOWN", ("ACCOUNT_NOT_FOUND",), None, None, None, None, ()),
                MintInfo("K", 1, "OK", (), None, 6, None, None, ()),
            ],
        )
        self.assertEqual(st.mints_without_info(["U", "K", "N"], NOW + 60_000), ["N"])
        self.assertEqual(st.mints_without_info(["U", "K", "N"], NOW + 11 * 60_000), ["U", "N"])

    def test_5_dashboard_rejects_foreign_host(self):
        from autotrade.api.dashboard import host_allowed

        self.assertTrue(host_allowed("127.0.0.1:8765", 8765))
        self.assertTrue(host_allowed("localhost:8765", 8765))
        self.assertFalse(host_allowed("evil.example:8765", 8765))
        self.assertFalse(host_allowed(None, 8765))


class ConsecutiveLossDeadlockTest(unittest.TestCase):
    """Audit (backtest): the loss streak only reset on a win, but a tripped breaker blocks all entries,
    so an operator resume re-tripped immediately (permanent halt). Streak now restarts at the resume."""

    def test_resume_restarts_streak(self) -> None:
        from autotrade.positions.view import consecutive_losses, position_qty
        from autotrade.risk.engine import BREAKER_CONSEC_LOSSES, ExitIntent, RiskStore, evaluate_exit
        from tests.broker.test_paper import approve_buy
        from tests.helpers import broker, funded

        c, led = funded()
        b = broker(c, led)
        rs = RiskStore(c)
        b.execute(approve_buy(c).decision_id, snap(), NOW)
        held = position_qty(c, "M1")
        x = evaluate_exit(ExitIntent("x", "M1", "P1", held, "s"), held, TEST_PARAMS, NOW + 1)
        rs.record(x)
        b.execute(x.decision_id, snap(), NOW + 1)
        self.assertEqual(consecutive_losses(c), 1)
        rs.trip(BREAKER_CONSEC_LOSSES, "streak", "risk_engine", NOW + 2)
        rs.resume(BREAKER_CONSEC_LOSSES, "op", "reviewed", NOW + 3)
        self.assertEqual(rs.last_resume_ms(BREAKER_CONSEC_LOSSES), NOW + 3)
        self.assertEqual(consecutive_losses(c, since_ms=NOW + 3), 0)
        self.assertEqual(consecutive_losses(c, since_ms=NOW), 1)
