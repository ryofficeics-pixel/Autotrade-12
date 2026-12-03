import sqlite3
import tempfile
import unittest
from pathlib import Path

from autotrade.storage.db import connect
from autotrade.storage.migrate import Migration, MigrationError, apply_migrations, current_version


def m(v, sql):
    return Migration(version=v, name=f"m{v}", sql=sql)


class TestConnect(unittest.TestCase):
    def test_pragmas(self):
        with tempfile.TemporaryDirectory() as d:
            c = connect(Path(d) / "t.db")
            self.assertEqual(c.execute("PRAGMA journal_mode").fetchone()[0], "wal")
            self.assertEqual(c.execute("PRAGMA foreign_keys").fetchone()[0], 1)
            self.assertEqual(c.execute("PRAGMA synchronous").fetchone()[0], 2)  # FULL
            self.assertGreater(c.execute("PRAGMA busy_timeout").fetchone()[0], 0)
            c.close()


class TestMigrate(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:", isolation_level=None)

    def test_apply_in_order_and_idempotent(self):
        ms = [m(1, "CREATE TABLE a(x INTEGER) STRICT;"), m(2, "CREATE TABLE b(y INTEGER) STRICT;")]
        self.assertEqual(apply_migrations(self.c, ms), [1, 2])
        self.assertEqual(current_version(self.c), 2)
        self.assertEqual(apply_migrations(self.c, ms), [])

    def test_failure_rolls_back_and_halts(self):
        ms = [m(1, "CREATE TABLE a(x INTEGER) STRICT;"), m(2, "CREATE TABLE b(y INTEGER); BOGUS;")]
        with self.assertRaises(MigrationError):
            apply_migrations(self.c, ms)
        self.assertEqual(current_version(self.c), 1)
        names = {r[0] for r in self.c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        self.assertNotIn("b", names)

    def test_rejects_gaps_duplicates_unordered(self):
        for ms in ([m(2, "SELECT 1;")], [m(1, "SELECT 1;"), m(1, "SELECT 1;")], [m(2, "SELECT 1;"), m(1, "SELECT 1;")]):
            with self.assertRaises(MigrationError):
                apply_migrations(sqlite3.connect(":memory:", isolation_level=None), ms)

    def test_detects_edited_applied_migration(self):
        apply_migrations(self.c, [m(1, "CREATE TABLE a(x INTEGER) STRICT;")])
        with self.assertRaises(MigrationError):
            apply_migrations(self.c, [m(1, "CREATE TABLE a(x INTEGER, z INTEGER) STRICT;")])

    def test_db_ahead_of_code_fails_closed(self):
        apply_migrations(self.c, [m(1, "SELECT 1;"), m(2, "SELECT 1;")])
        with self.assertRaises(MigrationError):
            apply_migrations(self.c, [m(1, "SELECT 1;")])


if __name__ == "__main__":
    unittest.main()
