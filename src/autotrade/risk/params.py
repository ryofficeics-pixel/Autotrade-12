"""Versioned risk parameter sets (docs/TRADING/RISK_POLICY.md). Values below are PROVISIONAL:
they mirror the register and are NOT policy (AGENTS.md rule 10). Main book requires APPROVED
or INTERIM_SIGNED status, set only by an operator action outside agent code."""
from __future__ import annotations

from dataclasses import dataclass

STATUSES = ("PROVISIONAL", "INTERIM_SIGNED", "APPROVED")


@dataclass(frozen=True)
class RiskParams:
    version: str
    status: str
    risk_per_trade_bps: int        # RP-01
    max_positions: int             # RP-02
    max_alloc_bps: int             # RP-03
    max_exposure_bps: int          # RP-04
    daily_loss_bps: int            # RP-05
    max_drawdown_bps: int          # RP-06
    min_liquidity_usd_micro: int   # RP-07
    max_order_liq_bps: int         # RP-08
    max_impact_bps: int            # RP-09
    max_consecutive_losses: int    # RP-10
    entry_max_age_ms_short: int    # FT-1/FT-3
    entry_max_age_ms_extended: int # FT-2/FT-3
    unknown_source_max_age_ms: int # SOURCE_TS_UNKNOWN stricter limit (no doc value; PROVISIONAL)
    exit_max_age_ms: int           # FT-4
    mark_max_age_ms: int           # FT-5
    cooldown_ms: int               # RP-12
    min_notional_usd_micro: int    # RP-14
    decision_ttl_ms: int           # ORDER_LIFECYCLE RISK_APPROVED TTL
    network_fee_usd_micro: int     # FEES_SLIPPAGE_LIQUIDITY #4 (no doc value; PROVISIONAL)

    def __post_init__(self) -> None:
        if self.status not in STATUSES:
            raise ValueError(f"bad status {self.status!r}")
        for k, v in self.__dict__.items():
            if k in ("version", "status"):
                continue
            if type(v) is not int or v < 0:
                raise ValueError(f"{k} must be non-negative int")
        for k in ("risk_per_trade_bps", "max_alloc_bps", "max_exposure_bps", "daily_loss_bps",
                  "max_drawdown_bps", "max_order_liq_bps", "max_impact_bps"):
            if getattr(self, k) > 10_000:
                raise ValueError(f"{k} > 10000 bps")
        if self.max_impact_bps >= 10_000:
            raise ValueError("max_impact_bps must be < 10000")

    @property
    def main_book_allowed(self) -> bool:
        return self.status in ("APPROVED", "INTERIM_SIGNED")


PROVISIONAL_DEFAULTS = RiskParams(
    version="rp-register-2026-12-03-provisional",
    status="PROVISIONAL",
    risk_per_trade_bps=100,
    max_positions=5,
    max_alloc_bps=1_500,
    max_exposure_bps=6_000,
    daily_loss_bps=500,
    max_drawdown_bps=2_000,
    min_liquidity_usd_micro=25_000 * 1_000_000,
    max_order_liq_bps=50,
    max_impact_bps=300,
    max_consecutive_losses=4,
    entry_max_age_ms_short=15_000,
    entry_max_age_ms_extended=60_000,
    unknown_source_max_age_ms=5_000,
    exit_max_age_ms=60_000,
    mark_max_age_ms=60_000,
    cooldown_ms=6 * 3_600_000,
    min_notional_usd_micro=2_000_000,
    decision_ttl_ms=30_000,
    network_fee_usd_micro=10_000,
)
