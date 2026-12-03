"""Forward-only, versioned migrations with checksum verification (no silent schema change)."""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass

from autotrade.core.errors import AutotradeError
from autotrade.storage.db import scalar_int


class MigrationError(AutotradeError):
    pass


@dataclass(frozen=True)
class Migration:
    version: int
    name: str
    sql: str

    @property
    def checksum(self) -> str:
        return hashlib.sha256(self.sql.encode()).hexdigest()


_DDL = (
    "CREATE TABLE IF NOT EXISTS schema_version("
    "version INTEGER PRIMARY KEY, name TEXT NOT NULL, checksum TEXT NOT NULL) STRICT"
)


def current_version(c: sqlite3.Connection) -> int:
    c.execute(_DDL)
    return scalar_int(c, "SELECT COALESCE(MAX(version),0) FROM schema_version")


def _validate(ms: list[Migration]) -> None:
    for i, mg in enumerate(ms, start=1):
        if mg.version != i:
            raise MigrationError(f"migration versions must be 1..N contiguous; got {mg.version} at position {i}")


def apply_migrations(c: sqlite3.Connection, ms: list[Migration]) -> list[int]:
    """Apply pending migrations in order, each in its own transaction. Returns applied versions."""
    _validate(ms)
    cur = current_version(c)
    if cur > len(ms):
        raise MigrationError(f"database version {cur} is ahead of code ({len(ms)})")
    applied = {r[0]: r[1] for r in c.execute("SELECT version, checksum FROM schema_version")}
    for mg in ms[:cur]:
        if applied.get(mg.version) != mg.checksum:
            raise MigrationError(f"checksum mismatch for applied migration {mg.version}")
    done: list[int] = []
    for mg in ms[cur:]:
        try:
            c.execute("BEGIN IMMEDIATE")
            # executescript would auto-commit; split statements via sqlite3.complete_statement
            buf = ""
            for line in mg.sql.splitlines(keepends=True):
                buf += line
                if sqlite3.complete_statement(buf):
                    c.execute(buf)
                    buf = ""
            if buf.strip():
                c.execute(buf)
            c.execute(
                "INSERT INTO schema_version(version,name,checksum) VALUES(?,?,?)",
                (mg.version, mg.name, mg.checksum),
            )
            c.execute("COMMIT")
        except sqlite3.Error as e:
            if c.in_transaction:
                c.execute("ROLLBACK")
            raise MigrationError(f"migration {mg.version} failed: {e}") from e
        done.append(mg.version)
    return done
