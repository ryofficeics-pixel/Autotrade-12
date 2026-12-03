"""SQLite connection factory per docs/ARCHITECTURE/DATABASE_ARCHITECTURE.md."""
from __future__ import annotations

import sqlite3
from pathlib import Path

BUSY_TIMEOUT_MS = 5000


def connect(path: Path | str) -> sqlite3.Connection:
    # isolation_level=None: explicit transaction control (migrations use BEGIN IMMEDIATE).
    c = sqlite3.connect(str(path), isolation_level=None)
    c.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    c.execute("PRAGMA foreign_keys=ON")
    if c.execute("PRAGMA journal_mode=WAL").fetchone()[0].lower() != "wal":
        c.close()
        raise RuntimeError("WAL mode unavailable")
    c.execute("PRAGMA synchronous=FULL")
    return c
