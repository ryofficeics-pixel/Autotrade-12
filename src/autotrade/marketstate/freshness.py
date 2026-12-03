"""Use-time freshness (docs/DATA/PROVENANCE_AND_FRESHNESS.md). Older of fetch/source age governs."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PoolSnapshot:
    """Verified pool state. Reserves: USD side in micro-USD, token side in base units."""

    snapshot_id: str
    pool_id: str
    mint: str
    reserve_usd_micro: int
    reserve_token: int
    fee_bps: int
    received_at_ms: int
    source_ts_ms: int | None
    verified: bool
    conflict: bool

    def __post_init__(self) -> None:
        for f in ("reserve_usd_micro", "reserve_token", "fee_bps", "received_at_ms"):
            v = getattr(self, f)
            if type(v) is not int or v < 0:
                raise ValueError(f"{f} must be non-negative int")
        if self.source_ts_ms is not None and (type(self.source_ts_ms) is not int or self.source_ts_ms < 0):
            raise ValueError("source_ts_ms must be non-negative int or None")
        if self.fee_bps >= 10_000:
            raise ValueError("fee_bps must be < 10000")


def age_ms(now_ms: int, received_at_ms: int, source_ts_ms: int | None) -> int:
    oldest = received_at_ms if source_ts_ms is None else min(received_at_ms, source_ts_ms)
    return now_ms - oldest


def is_fresh(
    snap: PoolSnapshot,
    now_ms: int,
    max_age_ms: int,
    max_age_unknown_source_ms: int,
    gap_since_ms: int | None = None,
) -> bool:
    """False (fail closed) on: future timestamps, clock gap after fetch, age over limit,
    unverified data. SOURCE_TS_UNKNOWN uses the stricter limit."""
    if not snap.verified:
        return False
    if snap.received_at_ms > now_ms or (snap.source_ts_ms is not None and snap.source_ts_ms > now_ms):
        return False
    if gap_since_ms is not None and gap_since_ms >= snap.received_at_ms:
        return False
    limit = max_age_ms if snap.source_ts_ms is not None else min(max_age_ms, max_age_unknown_source_ms)
    return age_ms(now_ms, snap.received_at_ms, snap.source_ts_ms) <= limit
