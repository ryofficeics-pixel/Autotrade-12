import unittest
from decimal import Decimal

from autotrade.normalize.records import (
    SPL_TOKEN,
    TOKEN_2022,
    NormalizeError,
    parse_dex_pair,
    parse_jup_prices,
    parse_mint_account,
    to_micro,
)

PAIR = {
    "chainId": "solana",
    "dexId": "pumpswap",
    "pairAddress": "PAIR",
    "labels": ["v2"],
    "baseToken": {"address": "MINT"},
    "quoteToken": {"address": "So11111111111111111111111111111111111111112"},
    "priceUsd": "0.000012345678",
    "liquidity": {"usd": Decimal("30000.129"), "base": Decimal("1e9"), "quote": Decimal("235.5")},
    "volume": {"h24": Decimal("15000.5")},
    "txns": {"h24": {"buys": 70, "sells": 40}},
    "pairCreatedAt": 1700000000000,
}


def mint_acct(owner=SPL_TOKEN, ma=None, fa=None, exts=None, decimals=6):
    info = {"decimals": decimals, "mintAuthority": ma, "freezeAuthority": fa, "isInitialized": True, "supply": "1"}
    if exts is not None:
        info["extensions"] = [{"extension": e, "state": {}} for e in exts]
    return {"owner": owner, "data": {"parsed": {"type": "mint", "info": info}, "program": "spl-token"}}


class TestNormalize(unittest.TestCase):
    def test_pair(self):
        p = parse_dex_pair(PAIR)
        self.assertEqual(p.liquidity_usd_micro, 30_000_129_000)
        self.assertEqual(p.price_usd, "0.000012345678")
        self.assertEqual(p.txns_h24, 110)
        self.assertEqual(p.volume_h24_usd_micro, 15_000_500_000)

    def test_pair_missing_fields_are_none_not_zero(self):
        p = parse_dex_pair({**PAIR, "liquidity": None, "txns": {}, "priceUsd": "NaN"})
        self.assertIsNone(p.liquidity_usd_micro)
        self.assertIsNone(p.txns_h24)
        self.assertIsNone(p.price_usd)
        with self.assertRaises(NormalizeError):
            parse_dex_pair({**PAIR, "chainId": "base"})
        with self.assertRaises(NormalizeError):
            parse_dex_pair({"chainId": "solana"})

    def test_micro_rounds_down_and_rejects_negative(self):
        self.assertEqual(to_micro(Decimal("1.0000009")), 1_000_000)
        self.assertIsNone(to_micro(Decimal("-1")))
        self.assertIsNone(to_micro("inf"))

    def test_jup(self):
        out = parse_jup_prices(
            {"M": {"usdPrice": Decimal("1.5"), "liquidity": Decimal("2"), "decimals": 9, "blockId": 5}}
        )
        self.assertEqual((out[0].price_usd, out[0].liquidity_usd_micro, out[0].decimals), ("1.5", 2_000_000, 9))
        with self.assertRaises(NormalizeError):
            parse_jup_prices([])

    def test_mint_security_inv06(self):
        self.assertEqual(parse_mint_account("M", mint_acct(), 1).status, "OK")
        self.assertEqual(
            parse_mint_account("M", mint_acct(TOKEN_2022, exts=["metadataPointer", "tokenMetadata"]), 1).status, "OK"
        )
        r = parse_mint_account("M", mint_acct(ma="X", fa="Y"), 1)
        self.assertEqual(r.status, "REJECTED")
        self.assertEqual(r.reasons, ("MINT_AUTHORITY_SET", "FREEZE_AUTHORITY_SET"))
        r = parse_mint_account("M", mint_acct(TOKEN_2022, exts=["transferHook"]), 1)
        self.assertEqual((r.status, r.reasons), ("REJECTED", ("EXTENSION_transferHook",)))
        for acct in (None, {"owner": "Other"}, {"owner": SPL_TOKEN, "data": "base64"}, mint_acct(decimals=99)):
            self.assertEqual(parse_mint_account("M", acct, 1).status, "UNKNOWN")
        bad_ext = mint_acct(TOKEN_2022)
        bad_ext["data"]["parsed"]["info"]["extensions"] = [{"nope": 1}]
        self.assertEqual(parse_mint_account("M", bad_ext, 1).status, "UNKNOWN")
