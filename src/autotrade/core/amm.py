"""Constant-product AMM math (pure). Shared by risk sizing and broker fill model.
All rounding is against the trader (pessimistic)."""

from __future__ import annotations


def ceil_div(a: int, b: int) -> int:
    return -((-a) // b)


def lp_fee(gross: int, fee_bps: int) -> int:
    return ceil_div(gross * fee_bps, 10_000)


def buy_tokens_out(usd_in_net: int, reserve_usd: int, reserve_token: int) -> int:
    if usd_in_net <= 0 or reserve_usd <= 0 or reserve_token <= 0:
        return 0
    return (reserve_token * usd_in_net) // (reserve_usd + usd_in_net)


def sell_usd_out(qty: int, reserve_usd: int, reserve_token: int) -> int:
    if qty <= 0 or reserve_usd <= 0 or reserve_token <= 0:
        return 0
    return (reserve_usd * qty) // (reserve_token + qty)


def buy_impact_bps(usd_in_net: int, reserve_usd: int) -> int:
    """Price impact of a CP buy, rounded up: x / (R + x)."""
    if reserve_usd <= 0:
        return 10_000
    return ceil_div(usd_in_net * 10_000, reserve_usd + usd_in_net)


def max_buy_for_impact(reserve_usd: int, max_impact_bps: int) -> int:
    """Largest x with x/(R+x) <= m/1e4  ⇔  x <= R*m/(1e4-m)."""
    if max_impact_bps >= 10_000:
        raise ValueError("max_impact_bps must be < 10000")
    return (reserve_usd * max_impact_bps) // (10_000 - max_impact_bps)


def executable_sell_value(qty: int, reserve_usd: int, reserve_token: int, fee_bps: int, network_fee: int) -> int:
    gross = sell_usd_out(qty, reserve_usd, reserve_token)
    return max(0, gross - lp_fee(gross, fee_bps) - network_fee)
