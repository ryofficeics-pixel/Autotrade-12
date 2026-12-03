import sqlite3
import unittest
from decimal import Decimal

from autotrade.backtest.data import BACKTEST_MIGRATIONS, CANDLE_MS, parse_ohlcv, parse_pool
from autotrade.backtest.sim import run
from autotrade.storage.migrate import apply_migrations

T0 = 1_760_000_000_000 - (1_760_000_000_000 % CANDLE_MS)
USD = 1_000_000


def _db(
    path: list[tuple[str, str, str, str]], vol_usd: int = 200, gap_after_signal: bool = False
) -> sqlite3.Connection:
    c = sqlite3.connect(":memory:", isolation_level=None)
    apply_migrations(c, BACKTEST_MIGRATIONS)
    c.execute(
        "INSERT INTO bt_pool VALUES ('P1','M1','MEME / SOL','pumpswap',?,?,NULL)", (T0 - 86_400_000, 100_000 * USD)
    )
    rows = [("1", "1", "1", "1")] * 300 + path
    for i, (o, h, lo, cl) in enumerate(rows):
        ts = T0 + i * CANDLE_MS + (CANDLE_MS if gap_after_signal and i >= 300 + 3 else 0)
        c.execute("INSERT INTO bt_candle VALUES ('P1',?,?,?,?,?,?)", (ts, o, h, lo, cl, vol_usd * USD))
    return c


# closes: 1.00 (i-3), 1.00, 1.02 (i-1), 1.08 (signal close: r5 = +5.9 %, r15 = +8 %)
BREAKOUT = [("1", "1", "1", "1"), ("1", "1.02", "1", "1.02"), ("1.02", "1.08", "1.02", "1.08")]


class SimTest(unittest.TestCase):
    def test_breakout_then_rally_takes_profit_at_level_not_high(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.60", "1.07", "1.50")]))
        self.assertEqual(len(r.trades), 1)
        t = r.trades[0]
        self.assertEqual(t.reason, "TAKE_PROFIT")
        pnl_bps = t.pnl_micro * 10_000 // t.cost_micro
        self.assertTrue(1_500 <= pnl_bps < 1_600, pnl_bps)  # TP level, never the 1.60 high

    def test_breakout_then_dump_stops_at_level(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.09", "0.80", "0.85")]))
        t = r.trades[0]
        self.assertEqual(t.reason, "HARD_STOP")
        self.assertTrue(-810 <= t.pnl_micro * 10_000 // t.cost_micro <= -800)

    def test_gap_through_stop_exits_at_open(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.08", "1.08", "1.08"), ("0.50", "0.55", "0.45", "0.50")]))
        t = r.trades[0]
        self.assertEqual(t.reason, "HARD_STOP")
        self.assertLess(t.pnl_micro * 10_000 // t.cost_micro, -4_000)

    def test_both_levels_in_one_candle_assumes_stop(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.60", "0.80", "1.50")]))
        self.assertEqual(r.trades[0].reason, "HARD_STOP")

    def test_time_stop(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.09", "1.07", "1.08")] * 13))
        self.assertEqual([t.reason for t in r.trades], ["TIME_STOP"])

    def test_no_contiguous_next_candle_no_trade(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.60", "1.07", "1.50")], gap_after_signal=True))
        self.assertEqual(r.trades, [])
        self.assertEqual(r.open_at_end, 0)

    def test_low_volume_means_low_liquidity_no_trade(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.60", "1.07", "1.50")], vol_usd=20))
        self.assertEqual(r.trades, [])

    def test_sizes_by_live_risk_rules(self) -> None:
        r = run(_db(BREAKOUT + [("1.08", "1.60", "1.07", "1.50")]))
        # RP-01: 1 % of 100 USD risk / 8 % stop = 12.50 USD gross (+0.01 network fee)
        self.assertEqual(r.trades[0].cost_micro, 12_510_000)


class ParseTest(unittest.TestCase):
    def test_bad_candles_dropped(self) -> None:
        good = [1_760_000_000, 1, 2, 0.5, 1.5, 10]
        bad_hilo = [1_760_000_300, 1, 0.9, 0.5, 1.5, 10]
        neg = [1_760_000_600, -1, 2, 0.5, 1.5, 10]
        out = parse_ohlcv({"data": {"attributes": {"ohlcv_list": [good, bad_hilo, neg, "x"]}}})
        self.assertEqual([x[0] for x in out], [1_760_000_000_000])
        self.assertEqual(Decimal(out[0][4]), Decimal("1.5"))

    def test_pool_filters(self) -> None:
        def item(base: str, quote: str, name: str = "MEME / SOL", reserve: str = "50000") -> dict[str, object]:
            return {
                "attributes": {
                    "address": "P1",
                    "name": name,
                    "pool_created_at": "2026-01-01T00:00:00Z",
                    "reserve_in_usd": reserve,
                    "transactions": {"h24": {"buys": 80, "sells": 40}},
                    "volume_usd": {"h24": "15000"},
                },
                "relationships": {
                    "base_token": {"data": {"id": f"solana_{base}"}},
                    "quote_token": {"data": {"id": f"solana_{quote}"}},
                    "dex": {"data": {"id": "pumpswap"}},
                },
            }

        sol = "So11111111111111111111111111111111111111112"
        self.assertIsNotNone(parse_pool(item("M1", sol), 25_000 * USD))
        self.assertIsNone(parse_pool(item("M1", "OTHER"), 25_000 * USD))  # quote not SOL/USDC
        self.assertIsNone(parse_pool(item(sol, "M1"), 25_000 * USD))
        self.assertIsNone(parse_pool(item("M1", sol, reserve="100"), 25_000 * USD))
        self.assertIsNone(parse_pool(item("M1", sol, name="NVDAx / SOL"), 25_000 * USD))
        self.assertIsNone(parse_pool(item("M1", sol, name="PYUSD / SOL"), 25_000 * USD))
        self.assertIsNotNone(parse_pool(item("M1", sol), 25_000 * USD, 100, 10_000 * USD))
        self.assertIsNone(parse_pool(item("M1", sol), 25_000 * USD, 121, 10_000 * USD))  # fake/idle pool
        self.assertIsNone(parse_pool(item("M1", sol), 25_000 * USD, 100, 20_000 * USD))

    def test_concentrated_liquidity_venues_excluded(self) -> None:
        sol = "So11111111111111111111111111111111111111112"
        it = {
            "attributes": {
                "address": "P1",
                "name": "M / SOL",
                "pool_created_at": "2026-01-01T00:00:00Z",
                "reserve_in_usd": "50000",
            },
            "relationships": {
                "base_token": {"data": {"id": "solana_M1"}},
                "quote_token": {"data": {"id": f"solana_{sol}"}},
                "dex": {"data": {"id": "raydium-clmm"}},
            },
        }
        self.assertIsNone(parse_pool(it, 0))
