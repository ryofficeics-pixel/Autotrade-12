import unittest

from autotrade.marketstate.freshness import age_ms, is_fresh
from tests.helpers import NOW, snap


class TestFreshness(unittest.TestCase):
    def test_older_timestamp_governs(self):
        self.assertEqual(age_ms(NOW, NOW - 1_000, NOW - 9_000), 9_000)
        self.assertEqual(age_ms(NOW, NOW - 1_000, None), 1_000)

    def test_inv01_stale_rejected(self):
        self.assertTrue(is_fresh(snap(source_ts_ms=NOW - 15_000), NOW, 15_000, 5_000))
        self.assertFalse(is_fresh(snap(source_ts_ms=NOW - 15_001), NOW, 15_000, 5_000))

    def test_unknown_source_stricter(self):
        self.assertFalse(is_fresh(snap(source_ts_ms=None, received_at_ms=NOW - 6_000), NOW, 15_000, 5_000))
        self.assertTrue(is_fresh(snap(source_ts_ms=None, received_at_ms=NOW - 4_000), NOW, 15_000, 5_000))

    def test_fail_closed_cases(self):
        self.assertFalse(is_fresh(snap(verified=False), NOW, 15_000, 5_000))
        self.assertFalse(is_fresh(snap(received_at_ms=NOW + 1), NOW, 15_000, 5_000))
        self.assertFalse(is_fresh(snap(source_ts_ms=NOW + 1), NOW, 15_000, 5_000))
        self.assertFalse(is_fresh(snap(), NOW, 15_000, 5_000, gap_since_ms=NOW - 500))

    def test_validation(self):
        for kw in ({"reserve_usd_micro": 1.0}, {"fee_bps": 10_000}, {"received_at_ms": -1}, {"source_ts_ms": 1.5}):
            with self.assertRaises(ValueError):
                snap(**kw)
