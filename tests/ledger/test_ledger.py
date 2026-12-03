import sqlite3
import unittest

from autotrade.ledger.ledger import Entry, Ledger, LedgerError
from autotrade.storage.migrate import apply_migrations
from autotrade.storage.migrations import MIGRATIONS


def mk():
    c = sqlite3.connect(":memory:", isolation_level=None)
    c.execute("PRAGMA foreign_keys=ON")
    apply_migrations(c, MIGRATIONS)
    return c, Ledger(c)


DEPOSIT = [Entry("CASH_USD", 100_000_000), Entry("EQUITY_CAPITAL", -100_000_000)]


class TestLedger(unittest.TestCase):
    def test_post_and_balance(self):
        c, l = mk()
        self.assertTrue(l.post("dep1", 1000, "initial deposit", DEPOSIT))
        self.assertEqual(l.balance("CASH_USD"), 100_000_000)
        l.verify()

    def test_unbalanced_rejected_nothing_written(self):
        c, l = mk()
        with self.assertRaises(LedgerError):
            l.post("x", 1, "bad", [Entry("CASH_USD", 5), Entry("EQUITY_CAPITAL", -4)])
        self.assertEqual(c.execute("SELECT COUNT(*) FROM ledger_posting").fetchone()[0], 0)

    def test_invalid_inputs(self):
        c, l = mk()
        bad = [
            [],
            [Entry("CASH_USD", 0), Entry("EQUITY_CAPITAL", 0)],
            [Entry("NOPE", 1), Entry("CASH_USD", -1)],
            [Entry("POSITION:", 1), Entry("CASH_USD", -1)],
            [Entry("CASH_USD", 1.5), Entry("EQUITY_CAPITAL", -1.5)],
        ]
        for es in bad:
            with self.assertRaises(LedgerError):
                l.post("p", 1, "m", es)

    def test_idempotent_same_posting(self):
        c, l = mk()
        self.assertTrue(l.post("fill1", 1, "m", DEPOSIT))
        self.assertFalse(l.post("fill1", 1, "m", DEPOSIT))
        self.assertEqual(l.balance("CASH_USD"), 100_000_000)

    def test_idempotency_conflict_fails(self):
        c, l = mk()
        l.post("fill1", 1, "m", DEPOSIT)
        with self.assertRaises(LedgerError):
            l.post("fill1", 1, "m", [Entry("CASH_USD", 1), Entry("EQUITY_CAPITAL", -1)])

    def test_append_only(self):
        c, l = mk()
        l.post("d", 1, "m", DEPOSIT)
        for sql in (
            "UPDATE ledger_entry SET amount_micro=0",
            "DELETE FROM ledger_entry",
            "UPDATE ledger_posting SET memo='x'",
            "DELETE FROM ledger_posting",
        ):
            with self.assertRaises(sqlite3.DatabaseError):
                c.execute(sql)

    def test_verify_detects_negative_cash_and_imbalance(self):
        c, l = mk()
        l.post("w", 1, "m", [Entry("CASH_USD", -1), Entry("EQUITY_CAPITAL", 1)])
        with self.assertRaises(LedgerError):
            l.verify()
        c2, l2 = mk()
        l2.post("d", 1, "m", DEPOSIT)
        c2.execute("INSERT INTO ledger_entry(posting_id,account,amount_micro) VALUES('d','FEES_EXPENSE',7)")
        with self.assertRaises(LedgerError):
            l2.verify()

    def test_trade_roundtrip(self):
        c, l = mk()
        l.post("dep", 1, "m", DEPOSIT)
        l.post(
            "buy1",
            2,
            "buy",
            [Entry("POSITION:MintA", 40_000_000), Entry("FEES_EXPENSE", 100_000), Entry("CASH_USD", -40_100_000)],
        )
        l.post(
            "sell1",
            3,
            "sell",
            [Entry("CASH_USD", 45_000_000), Entry("POSITION:MintA", -40_000_000), Entry("REALIZED_PNL", -5_000_000)],
        )
        l.verify()
        self.assertEqual(l.balance("POSITION:MintA"), 0)
        self.assertEqual(l.balance("CASH_USD"), 104_900_000)


if __name__ == "__main__":
    unittest.main()
