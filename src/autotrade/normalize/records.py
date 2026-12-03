"""Canonical records. Money in integer micro-USD (rounded DOWN: pessimistic for liquidity/value).
Prices kept as exact decimal strings (memecoin prices underflow micro-USD)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_DOWN, Decimal, InvalidOperation
from typing import Any

SPL_TOKEN = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"  # noqa: S105 (program id, not a secret)
TOKEN_2022 = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"  # noqa: S105 (program id, not a secret)
SOL_MINT = "So11111111111111111111111111111111111111112"
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
ALLOWED_QUOTES = frozenset({SOL_MINT, USDC_MINT})  # OD-08
# OD-07 default deny; informational extensions only (PROVISIONAL allowlist)
ALLOWED_T22_EXTENSIONS = frozenset({"metadataPointer", "tokenMetadata"})


class NormalizeError(ValueError):
    pass


def dec(v: Any) -> Decimal | None:
    if v is None:
        return None
    try:
        d = Decimal(str(v))
    except InvalidOperation:
        return None
    return d if d.is_finite() and d >= 0 else None


def to_micro(v: Any) -> int | None:
    d = dec(v)
    return None if d is None else int((d * 1_000_000).to_integral_value(rounding=ROUND_DOWN))


@dataclass(frozen=True)
class PairObs:
    pair_address: str
    mint: str
    quote_mint: str
    dex_id: str
    price_usd: str | None
    liquidity_usd_micro: int | None
    liquidity_base: str | None
    liquidity_quote: str | None
    volume_h24_usd_micro: int | None
    txns_h24: int | None
    pair_created_at_ms: int | None
    labels: tuple[str, ...]


def parse_dex_pair(p: dict[str, Any]) -> PairObs:
    try:
        if p.get("chainId") != "solana":
            raise NormalizeError("not solana")
        liq = p.get("liquidity") or {}
        vol = p.get("volume") or {}
        tx = (p.get("txns") or {}).get("h24") or {}
        buys, sells = tx.get("buys"), tx.get("sells")
        created = p.get("pairCreatedAt")
        price = dec(p.get("priceUsd"))
        lb, lq = dec(liq.get("base")), dec(liq.get("quote"))
        return PairObs(
            pair_address=str(p["pairAddress"]),
            mint=str(p["baseToken"]["address"]),
            quote_mint=str(p["quoteToken"]["address"]),
            dex_id=str(p.get("dexId", "")),
            price_usd=None if price is None else str(price),
            liquidity_usd_micro=to_micro(liq.get("usd")),
            liquidity_base=None if lb is None else str(lb),
            liquidity_quote=None if lq is None else str(lq),
            volume_h24_usd_micro=to_micro(vol.get("h24")),
            txns_h24=buys + sells if isinstance(buys, int) and isinstance(sells, int) else None,
            pair_created_at_ms=created if isinstance(created, int) else None,
            labels=tuple(str(x) for x in (p.get("labels") or [])),
        )
    except (KeyError, TypeError) as e:
        raise NormalizeError(f"bad pair payload: {e}") from e


@dataclass(frozen=True)
class JupPrice:
    mint: str
    price_usd: str | None
    liquidity_usd_micro: int | None
    decimals: int | None
    block_id: int | None


def parse_jup_prices(data: Any) -> list[JupPrice]:
    if not isinstance(data, dict):
        raise NormalizeError("jupiter payload not an object")
    out = []
    for mint, v in data.items():
        if not isinstance(v, dict):
            continue
        p = dec(v.get("usdPrice"))
        d, b = v.get("decimals"), v.get("blockId")
        out.append(
            JupPrice(
                mint=str(mint),
                price_usd=None if p is None else str(p),
                liquidity_usd_micro=to_micro(v.get("liquidity")),
                decimals=d if isinstance(d, int) else None,
                block_id=b if isinstance(b, int) else None,
            )
        )
    return out


@dataclass(frozen=True)
class MintInfo:
    mint: str
    slot: int | None
    status: str  # OK | REJECTED | UNKNOWN  (INV-06: unknown never safe)
    reasons: tuple[str, ...]
    program: str | None
    decimals: int | None
    mint_authority: str | None
    freeze_authority: str | None
    extensions: tuple[str, ...]


def parse_mint_account(mint: str, acct: Any, slot: int | None) -> MintInfo:
    def unknown(reason: str, program: str | None = None) -> MintInfo:
        return MintInfo(mint, slot, "UNKNOWN", (reason,), program, None, None, None, ())

    if acct is None:
        return unknown("ACCOUNT_NOT_FOUND")
    if not isinstance(acct, dict):
        return unknown("BAD_ACCOUNT")
    program = acct.get("owner")
    if program not in (SPL_TOKEN, TOKEN_2022):
        return unknown("UNKNOWN_PROGRAM", program if isinstance(program, str) else None)
    parsed = (acct.get("data") or {}).get("parsed") if isinstance(acct.get("data"), dict) else None
    if not isinstance(parsed, dict) or parsed.get("type") != "mint" or not isinstance(parsed.get("info"), dict):
        return unknown("UNPARSED", program)
    info = parsed["info"]
    decimals = info.get("decimals")
    if not isinstance(decimals, int) or not 0 <= decimals <= 18:
        return unknown("BAD_DECIMALS", program)
    ma, fa = info.get("mintAuthority"), info.get("freezeAuthority")
    exts_raw = info.get("extensions") or []
    if not isinstance(exts_raw, list):
        return unknown("BAD_EXTENSIONS", program)
    exts = []
    for e in exts_raw:
        name = e.get("extension") if isinstance(e, dict) else None
        if not isinstance(name, str):
            return unknown("UNPARSED_EXTENSION", program)
        exts.append(name)
    reasons = []
    if ma is not None:
        reasons.append("MINT_AUTHORITY_SET")
    if fa is not None:
        reasons.append("FREEZE_AUTHORITY_SET")
    reasons += [f"EXTENSION_{x}" for x in exts if x not in ALLOWED_T22_EXTENSIONS]
    return MintInfo(
        mint=mint,
        slot=slot,
        status="REJECTED" if reasons else "OK",
        reasons=tuple(reasons),
        program=program,
        decimals=decimals,
        mint_authority=ma if isinstance(ma, str) else None,
        freeze_authority=fa if isinstance(fa, str) else None,
        extensions=tuple(exts),
    )
