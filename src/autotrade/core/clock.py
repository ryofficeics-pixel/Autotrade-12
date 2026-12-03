"""Injected clocks. Domain code must never call datetime.now() (CODING_STANDARDS)."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone
from typing import Protocol

from .errors import ClockError


class Clock(Protocol):
    def now(self) -> datetime: ...


class SystemClock:
    """UTC-aware wall clock; detects backward jumps (fail closed)."""

    def __init__(self) -> None:
        self._last: datetime | None = None

    def now(self) -> datetime:
        t = datetime.fromtimestamp(time.time(), tz=timezone.utc)
        if self._last is not None and t < self._last:
            raise ClockError(f"backward clock jump: {self._last.isoformat()} -> {t.isoformat()}")
        self._last = t
        return t


class FixedClock:
    """Deterministic clock for tests/backtests."""

    def __init__(self, start: datetime) -> None:
        if start.tzinfo is None or start.utcoffset() != timedelta(0):
            raise ClockError("start must be UTC-aware")
        self._t = start

    def now(self) -> datetime:
        return self._t

    def advance(self, delta: timedelta) -> None:
        if delta < timedelta(0):
            raise ClockError("cannot advance backwards")
        self._t += delta
