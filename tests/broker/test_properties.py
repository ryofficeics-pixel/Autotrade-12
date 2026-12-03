"""Property tests: any sequence of approved buys/sells keeps INV-10/INV-12 and never creates
free money at an unchanged pool state (INV-09)."""

import contextlib
import unittest

from hypothesis import given, settings
from hypothesis import strategies as st

from autotrade.broker.paper import RejectedAtFill
from autotrade.positions.view import position_qty
from autotrade.risk.engine import ExitIntent, RiskStore, evaluate_entry, evaluate_exit
from tests.helpers import NOW, TEST_PARAMS, USD, acct, broker, funded, intent, snap

ops = st.lists(
    st.one_of(
        st.tuples(st.just("buy"), st.integers(500, 10_000)),  # stop distance bps
        st.tuples(st.just("sell"), st.integers(1, 100)),  # percent of holding
    ),
    max_size=12,
)


class TestProperties(unittest.TestCase):
    @settings(max_examples=150, deadline=None)
    @given(
        ops,
        st.integers(30_000 * USD, 10_000_000 * USD),
        st.integers(10**6, 10**15),
        st.integers(0, 100),
    )
    def test_ledger_invariants(self, seq, r_usd, r_tok, fee_bps):
        c, led = funded()
        b = broker(c, led)
        s = snap(reserve_usd_micro=r_usd, reserve_token=r_tok, fee_bps=fee_bps)
        for n, (op, arg) in enumerate(seq):
            iid = f"i{n}"
            held = position_qty(c, "M1")
            if op == "buy":
                a = acct(
                    cash_usd_micro=led.balance("CASH_USD"),
                    equity_usd_micro=100 * USD,
                    open_mints=frozenset({"M1"}) if held else frozenset(),
                )
                d = evaluate_entry(intent(intent_id=iid, stop_distance_bps=arg), s, a, TEST_PARAMS, frozenset(), NOW)
            else:
                qty = held * arg // 100
                d = evaluate_exit(ExitIntent(iid, "M1", "P1", qty, "s"), held, TEST_PARAMS, NOW)
            RiskStore(c).record(d)
            if d.status != "APPROVED":
                continue
            with contextlib.suppress(RejectedAtFill):  # rejection is a valid outcome; invariants checked below
                b.execute(d.decision_id, s, NOW)
            led.verify()  # sums to zero, cash >= 0, no negative basis
            self.assertGreaterEqual(position_qty(c, "M1"), 0)
            if position_qty(c, "M1") == 0:
                self.assertEqual(led.balance("POSITION:M1"), 0)
        # Same pool state throughout: trading can only lose money.
        if position_qty(c, "M1") == 0:
            self.assertLessEqual(led.balance("CASH_USD"), 100 * USD)
