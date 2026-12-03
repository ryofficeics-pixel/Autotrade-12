import unittest
from datetime import datetime, timedelta, timezone

from autotrade.core.clock import FixedClock, SystemClock
from autotrade.core.errors import ClockError


class TestClock(unittest.TestCase):
    def test_fixed_requires_utc(self):
        with self.assertRaises(ClockError):
            FixedClock(datetime(2026, 1, 1))
        with self.assertRaises(ClockError):
            FixedClock(datetime(2026, 1, 1, tzinfo=timezone(timedelta(hours=1))))

    def test_advance(self):
        c = FixedClock(datetime(2026, 1, 1, tzinfo=timezone.utc))
        c.advance(timedelta(seconds=5))
        self.assertEqual(c.now().second, 5)
        with self.assertRaises(ClockError):
            c.advance(timedelta(seconds=-1))

    def test_system_utc_aware(self):
        self.assertEqual(SystemClock().now().utcoffset(), timedelta(0))


if __name__ == "__main__":
    unittest.main()
