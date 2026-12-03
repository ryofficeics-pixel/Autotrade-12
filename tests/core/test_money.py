import unittest

from autotrade.core.errors import MoneyError
from autotrade.core.money import UsdMicro, mul_div_half_even


class TestMoney(unittest.TestCase):
    def test_parse_and_str(self):
        self.assertEqual(UsdMicro.from_str("100").micro, 100_000_000)
        self.assertEqual(str(UsdMicro.from_str("-0.000001")), "-0.000001")

    def test_rejects_float_bool_subprecision(self):
        for bad in (1.5, True):
            with self.assertRaises(MoneyError):
                UsdMicro(bad)
        with self.assertRaises(MoneyError):
            UsdMicro.from_str("0.0000001")
        for s in ("NaN", "Infinity", "abc"):
            with self.assertRaises(MoneyError):
                UsdMicro.from_str(s)

    def test_arithmetic(self):
        a, b = UsdMicro(5), UsdMicro(3)
        self.assertEqual((a - b).micro, 2)
        self.assertEqual((a + b).micro, 8)
        self.assertEqual((-a).micro, -5)

    def test_half_even(self):
        self.assertEqual(mul_div_half_even(5, 1, 2), 2)
        self.assertEqual(mul_div_half_even(7, 1, 2), 4)
        self.assertEqual(mul_div_half_even(-5, 1, 2), -2)
        self.assertEqual(mul_div_half_even(10, 1, 3), 3)
        with self.assertRaises(MoneyError):
            mul_div_half_even(1, 1, 0)


if __name__ == "__main__":
    unittest.main()
