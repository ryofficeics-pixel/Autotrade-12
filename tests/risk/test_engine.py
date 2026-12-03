import sqlite3
import unittest
from dataclasses import replace

from autotrade.risk.engine import (
    BREAKER_DAILY_LOSS,
    BREAKER_DRAWDOWN,
    ExitIntent,
    RiskError,
    RiskStore,
    evaluate_entry,
    evaluate_exit,
)
from autotrade.risk.params import PROVISIONAL_DEFAULTS
from tests.helpers import NOW, TEST_PARAMS, USD, acct, db, intent, snap


def ev(i=None, s="default", a=None, p=TEST_PARAMS, br=frozenset(), now=NOW):
    return evaluate_entry(i or intent(), snap() if s == "default" else s, a or acct(), p, br, now)


class TestEntry(unittest.TestCase):
    def test_approved_and_sized(self):
        d = ev()
        self.assertEqual(d.status, "APPROVED", d.reasons)
        # min(risk 1%/10% = 10 USD, alloc 15 USD, liq 0.5%*100k=500, exposure 60, cash) = 10 USD
        self.assertEqual(d.size_usd_micro, 10 * USD)
        self.assertEqual(d.expires_at_ms, NOW + TEST_PARAMS.decision_ttl_ms)

    def test_provisional_params_rejected_main_book(self):
        self.assertIn("PARAMS_NOT_APPROVED", ev(p=PROVISIONAL_DEFAULTS).reasons)

    def test_rejections(self):
        cases = {
            "STALE_DATA": dict(s=snap(source_ts_ms=NOW - 20_000)),
            "DATA_CONFLICT": dict(s=snap(conflict=True)),
            "NO_MARKET_DATA": dict(s=None),
            "SNAPSHOT_MISMATCH": dict(s=snap(pool_id="P2")),
            "LOW_LIQUIDITY": dict(s=snap(reserve_usd_micro=1_000 * USD)),
            "SECURITY_UNKNOWN": dict(i=intent(security_known=False)),
            "TOKEN_NOT_ELIGIBLE": dict(i=intent(token_eligible=False)),
            "STRATEGY_NOT_ACTIVE": dict(i=intent(strategy_status="CANDIDATE")),
            "QUOTE_NOT_ALLOWED": dict(i=intent(quote_allowed=False)),
            "EXISTING_POSITION": dict(a=acct(open_mints=frozenset({"M1"}))),
            "MAX_POSITIONS": dict(a=acct(open_mints=frozenset({"a", "b", "c", "d", "e"}))),
            "COOLDOWN": dict(a=acct(cooldown_until_ms={"M1": NOW + 1})),
            "MARKS_INCOMPLETE": dict(a=acct(marks_complete=False)),
            "BAD_STOP_DISTANCE": dict(i=intent(stop_distance_bps=0)),
            "BELOW_MIN_NOTIONAL": dict(a=acct(cash_usd_micro=1 * USD)),
            "BREAKER_INVARIANT": dict(br=frozenset({"INVARIANT"})),
        }
        for reason, kw in cases.items():
            d = ev(**kw)
            self.assertEqual(d.status, "REJECTED", reason)
            self.assertIn(reason, d.reasons)
            self.assertEqual(d.size_usd_micro, 0)

    def test_inv05_unrealized_counts_for_daily_loss(self):
        d = ev(a=acct(equity_usd_micro=95 * USD))
        self.assertIn(BREAKER_DAILY_LOSS, d.trips)
        self.assertEqual(d.status, "REJECTED")
        self.assertEqual(ev(a=acct(equity_usd_micro=95 * USD + 1)).status, "APPROVED")

    def test_drawdown(self):
        d = ev(a=acct(equity_usd_micro=80 * USD, start_of_day_equity_usd_micro=80 * USD))
        self.assertIn(BREAKER_DRAWDOWN, d.trips)

    def test_exposure_headroom_shrinks(self):
        d = ev(a=acct(exposure_usd_micro=55 * USD))
        self.assertEqual(d.size_usd_micro, 5 * USD)

    def test_impact_limit_shrinks(self):
        p = replace(
            TEST_PARAMS,
            max_order_liq_bps=10_000,
            min_liquidity_usd_micro=0,
            max_alloc_bps=10_000,
            risk_per_trade_bps=10_000,
            max_exposure_bps=10_000,
        )
        d = ev(s=snap(reserve_usd_micro=100 * USD), p=p, i=intent(stop_distance_bps=10_000))
        self.assertLessEqual(d.size_usd_micro, 100 * USD * 300 // 9_700)

    def test_params_validation(self):
        with self.assertRaises(ValueError):
            replace(TEST_PARAMS, status="ACTIVE")
        with self.assertRaises(ValueError):
            replace(TEST_PARAMS, max_impact_bps=10_000)
        with self.assertRaises(ValueError):
            replace(TEST_PARAMS, max_positions=1.5)


class TestExit(unittest.TestCase):
    def test_exit_validation(self):
        ok = evaluate_exit(ExitIntent("x1", "M1", "P1", 10, "s"), 10, TEST_PARAMS, NOW)
        self.assertEqual((ok.status, ok.sell_qty, ok.side), ("APPROVED", 10, "SELL"))
        self.assertEqual(evaluate_exit(ExitIntent("x2", "M1", "P1", 11, "s"), 10, TEST_PARAMS, NOW).status, "REJECTED")
        self.assertEqual(evaluate_exit(ExitIntent("x3", "M1", "P1", 0, "s"), 10, TEST_PARAMS, NOW).status, "REJECTED")


class TestStore(unittest.TestCase):
    def test_trip_persists_and_resume_needs_operator(self):
        c = db()
        st = RiskStore(c)
        st.record(ev(a=acct(equity_usd_micro=90 * USD)))
        self.assertIn(BREAKER_DAILY_LOSS, st.active_breakers())
        # INV-17: new store instance (restart) still sees it
        self.assertIn(BREAKER_DAILY_LOSS, RiskStore(c).active_breakers())
        with self.assertRaises(RiskError):
            st.resume(BREAKER_DAILY_LOSS, "risk_engine", "auto", NOW)
        with self.assertRaises(RiskError):
            st.resume(BREAKER_DAILY_LOSS, "op", "  ", NOW)
        st.resume(BREAKER_DAILY_LOSS, "op", "reviewed", NOW)
        self.assertEqual(st.active_breakers(), frozenset())

    def test_decisions_append_only_and_unique(self):
        c = db()
        st = RiskStore(c)
        st.record(ev())
        with self.assertRaises(RiskError):
            st.record(ev())
        with self.assertRaises(sqlite3.DatabaseError):
            c.execute("UPDATE risk_decision SET status='APPROVED'")
        st.trip("INVARIANT", "test", "op", NOW)
        with self.assertRaises(sqlite3.DatabaseError):
            c.execute("DELETE FROM breaker_event")

    def test_risk_does_not_import_strategy_or_broker(self):
        import ast
        import pathlib

        for f in pathlib.Path("src/autotrade/risk").glob("*.py"):
            for node in ast.walk(ast.parse(f.read_text())):
                if isinstance(node, (ast.Import, ast.ImportFrom)):
                    mod = getattr(node, "module", None) or ",".join(a.name for a in node.names)
                    self.assertFalse(any(x in mod for x in ("strategy", "broker")), f"{f}: {mod}")
