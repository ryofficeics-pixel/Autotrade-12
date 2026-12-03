# Token Discovery
Status: DRAFT (Phase 0). Scope: **Broad** — discover widely; discovery ≠ eligibility.

## Sources
| Source | Role |
|---|---|
| DEX Screener | new/boosted/profile feeds, pair search, pool data (primary discovery) |
| Helius | on-chain confirmation, new-mint/pool events if WS justified |
| Jupiter | token list/metadata signals |
| Birdeye | optional future |

## Adaptive hybrid collection
- **Wide sweep** (low frequency): enumerate new/updated tokens and pools.
- **Focus set** (higher frequency): tokens/pools that pass validation and screening, open positions (highest priority).
- Priority scheduler under an explicit **request budget** per provider ([Provider Selection](../DATA/PROVIDER_SELECTION.md)); budget starvation lowers wide-sweep rate first, never position monitoring.
- Escalation/decay: relevance score (liquidity, volume change, age, strategy interest) drives poll interval within min/max bounds (PROVISIONAL).

## Output
Candidates enter lifecycle at DISCOVERED with provenance; dedupe by mint + pool. See [Token Lifecycle](../DATA/TOKEN_LIFECYCLE.md).

## Controls
Discovery never triggers trades. Spam/duplicate/impersonator names are expected: identity is by mint address only, never by symbol/name.
