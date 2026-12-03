import sqlite3
import unittest

from autotrade.broker.paper import RejectedAtFill
from autotrade.positions.view import consecutive_losses, equity, mark_positions, position_qty
from autotrade.risk.engine import ExitIntent, RiskStore, evaluate_entry, evaluate_exit
from tests.helpers import NOW, TEST_PARAMS, USD, acct, broker, funded, intent, snap

P = TEST_PARAMS


def approve_buy(c, iid="i1", now=NOW, **akw):
    d = evaluate_entry(intent(intent_id=iid), snap(), acct(**akw), P, frozenset(), now)
    RiskStore(c).record(d)
    return d


class TestBroker(unittest.TestCase):
    def test_buy_posts_balanced_once(self):
        c, l = funded()
        d = approve_buy(c)
        b = broker(c, l)
        f = b.execute(d.decision_id, snap(), NOW)
        self.assertGreater(f.qty_delta, 0)
        self.assertEqual(l.balance("CASH_USD"), 100 * USD - 10 * USD - P.network_fee_usd_micro)
        l.verify()
        # INV-10: replay returns same fill, no second posting
        self.assertEqual(b.execute(d.decision_id, snap(), NOW), f)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM paper_fill").fetchone()[0], 1)
        self.assertEqual(position_qty(c, "M1"), f.qty_delta)

    def test_inv02_requires_approved_decision(self):
        c, l = funded()
        b = broker(c, l)
        with self.assertRaises(RejectedAtFill):
            b.execute("rd:none", snap(), NOW)
        d = evaluate_entry(intent(security_known=False), snap(), acct(), P, frozenset(), NOW)
        RiskStore(c).record(d)
        with self.assertRaises(RejectedAtFill) as e:
            b.execute(d.decision_id, snap(), NOW)
        self.assertIn("RISK_NOT_APPROVED", str(e.exception))
        # DB-level guard too
        with self.assertRaises(sqlite3.DatabaseError):
            c.execute("INSERT INTO paper_fill VALUES('f','rd:i1','BUY','M1','P1',1,1,0,0,'m','[]',1)")

    def test_inv01_stale_at_fill_time(self):
        c, l = funded()
        d = approve_buy(c)
        b = broker(c, l)
        later = NOW + 14_000
        with self.assertRaises(RejectedAtFill) as e:
            b.execute(d.decision_id, snap(), later)  # snapshot now 16s old
        self.assertIn("STALE_DATA", str(e.exception))
        with self.assertRaises(RejectedAtFill):
            b.execute(d.decision_id, snap(), NOW, gap_since_ms=NOW - 100)
        self.assertEqual(c.execute("SELECT COUNT(*) FROM ledger_posting").fetchone()[0], 1)

    def test_expiry_conflict_mismatch(self):
        c, l = funded()
        d = approve_buy(c)
        b = broker(c, l)
        for s, now, reason in (
            (snap(received_at_ms=NOW + 30_000, source_ts_ms=NOW + 30_000), NOW + 30_001, "DECISION_EXPIRED"),
            (snap(conflict=True), NOW, "DATA_CONFLICT"),
            (snap(pool_id="P9"), NOW, "SNAPSHOT_MISMATCH"),
            (snap(), NOW - 1, "CLOCK_BEFORE_DECISION"),
        ):
            with self.assertRaises(RejectedAtFill) as e:
                b.execute(d.decision_id, s, now)
            self.assertIn(reason, str(e.exception))

    def test_inv12_insufficient_cash(self):
        c, l = funded(cash=10 * USD)
        d = approve_buy(c, cash_usd_micro=100 * USD)  # stale account view approved too much
        with self.assertRaises(RejectedAtFill) as e:
            broker(c, l).execute(d.decision_id, snap(), NOW)
        self.assertIn("INSUFFICIENT_CASH", str(e.exception))
        self.assertEqual(l.balance("CASH_USD"), 10 * USD)

    def test_roundtrip_with_costs_and_pnl(self):
        c, l = funded()
        b = broker(c, l)
        d = approve_buy(c)
        b.execute(d.decision_id, snap(), NOW)
        held = position_qty(c, "M1")
        # partial exit then full exit
        x1 = evaluate_exit(ExitIntent("x1", "M1", "P1", held // 3, "s"), held, P, NOW + 1)
        RiskStore(c).record(x1)
        b.execute(x1.decision_id, snap(), NOW + 1)
        rest = position_qty(c, "M1")
        x2 = evaluate_exit(ExitIntent("x2", "M1", "P1", rest, "s"), rest, P, NOW + 2)
        RiskStore(c).record(x2)
        b.execute(x2.decision_id, snap(), NOW + 2)
        self.assertEqual(position_qty(c, "M1"), 0)
        self.assertEqual(l.balance("POSITION:M1"), 0)  # no basis residual
        l.verify()
        # INV-09: same-price round trip loses at least fees
        self.assertLess(l.balance("CASH_USD"), 100 * USD - 3 * P.network_fee_usd_micro + 1)
        self.assertGreater(l.balance("FEES_EXPENSE"), 3 * P.network_fee_usd_micro)
        self.assertEqual(consecutive_losses(c), 2)

    def test_marks_pessimistic_when_stale(self):
        c, l = funded()
        b = broker(c, l)
        b.execute(approve_buy(c).decision_id, snap(), NOW)
        marks, ok = mark_positions(c, {"M1": snap()}, NOW, 60_000, 5_000, P.network_fee_usd_micro)
        self.assertTrue(ok)
        self.assertGreater(marks["M1"], 0)
        self.assertLess(equity(l, marks), 100 * USD)
        marks, ok = mark_positions(c, {}, NOW, 60_000, 5_000, P.network_fee_usd_micro)
        self.assertFalse(ok)
        self.assertEqual(marks["M1"], 0)

    def test_liquidity_fraction_enforced(self):
        c, l = funded()
        d = approve_buy(c)
        with self.assertRaises(RejectedAtFill) as e:
            broker(c, l).execute(d.decision_id, snap(reserve_usd_micro=1_000 * USD), NOW)
        self.assertIn("EXCEEDS_LIQUIDITY_FRACTION", str(e.exception))


class TestNoSigning(unittest.TestCase):
    def test_inv13_no_wallet_or_network_code(self):
        import pathlib
        import re

        bad = re.compile(
            r"\b(solana|solders|keypair|private_key|sign_transaction|send_transaction|requests|httpx|urllib|socket)\b",
            re.I,
        )
        for f in pathlib.Path("src/autotrade").rglob("*.py"):
            self.assertIsNone(bad.search(f.read_text()), str(f))


class TestConsecutiveLosses(unittest.TestCase):
    def test_buy_fees_count_toward_loss(self):
        # Price rises just enough to cover sell-side costs and basis, but not buy-side fees.
        c, led = funded()
        b = broker(c, led)
        d = approve_buy(c)
        f = b.execute(d.decision_id, snap(), NOW)
        held = position_qty(c, "M1")
        basis = led.balance("POSITION:M1")
        x = evaluate_exit(ExitIntent("x1", "M1", "P1", held, "s"), held, P, NOW + 1)
        RiskStore(c).record(x)
        # find reserves where proceeds lands in (basis, basis + buy fees)
        buy_cost = f.gross_usd_micro + f.network_fee_usd_micro
        r_usd = 100_000 * USD
        while True:
            s = snap(reserve_usd_micro=r_usd)
            from autotrade.core.amm import executable_sell_value

            proceeds = executable_sell_value(held, r_usd, s.reserve_token, s.fee_bps, P.network_fee_usd_micro)
            if proceeds > basis:
                break
            r_usd += 10 * USD
        self.assertLess(proceeds, buy_cost)
        b.execute(x.decision_id, s, NOW + 1)
        self.assertEqual(consecutive_losses(c), 1)
