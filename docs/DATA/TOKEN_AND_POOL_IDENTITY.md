# Token and Pool Identity
Status: DRAFT (Phase 0)

- **Token identity** = mint address (base58 pubkey) + token program (Token vs Token-2022). Symbol/name never identify.
- **Pool identity** = pool/pair address + DEX/program id. A pool references `base_mint`, `quote_mint`.
- 1 mint : N pools; pools differ by DEX, quote asset, fee tier, liquidity. Same symbol with different mints = different tokens (impersonation risk).
- **Primary pool selection** for a mint: deterministic rule (highest verified liquidity among allowed quote assets & DEXs, with stability dwell time to avoid flapping); stored with reason. Trades execute (simulated) against a **specific pool**; liquidity must be that pool's, or an explicit routed path verified end-to-end (routing out of scope initially: single-pool only).
- Multi-pool aggregate liquidity is informational, never added to a pool's usable liquidity.
- Merging: observations map to entities by address only; conflicts (e.g., provider reports different mint for same pool) ⇒ QUARANTINED + conflict record.
- Quote assets allow-list: SOL (wrapped), USDC (initial; PROVISIONAL), others require approval.
- Entities never deleted; state history kept.
- Display: UI shows full mint abbreviated with copy; warns on duplicate symbols.
