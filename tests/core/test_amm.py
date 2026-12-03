import unittest

from autotrade.core.amm import (buy_impact_bps, buy_tokens_out, executable_sell_value, lp_fee,
                                max_buy_for_impact, sell_usd_out)


class TestAmm(unittest.TestCase):
    def test_fee_rounds_up(self):
        self.assertEqual(lp_fee(1, 30), 1)
        self.assertEqual(lp_fee(10_000, 30), 30)

    def test_cp_rounds_down(self):
        self.assertEqual(buy_tokens_out(100, 1_000, 1_000), 90)
        self.assertEqual(sell_usd_out(100, 1_000, 1_000), 90)
        self.assertEqual(buy_tokens_out(0, 1, 1), 0)
        self.assertEqual(sell_usd_out(5, 0, 1), 0)

    def test_roundtrip_never_profits(self):
        R_u, R_t = 1_000_000_000, 7_000_000_000
        for x in (1, 999, 12_345_678):
            q = buy_tokens_out(x, R_u, R_t)
            self.assertLessEqual(sell_usd_out(q, R_u + x, R_t - q), x)

    def test_impact_bound(self):
        R = 100_000_000
        x = max_buy_for_impact(R, 300)
        self.assertLessEqual(buy_impact_bps(x, R), 300)
        self.assertGreater(buy_impact_bps(x + 2, R), 299)
        with self.assertRaises(ValueError):
            max_buy_for_impact(R, 10_000)

    def test_exec_value_floor_zero(self):
        self.assertEqual(executable_sell_value(1, 1_000, 1_000_000, 30, 10_000), 0)
