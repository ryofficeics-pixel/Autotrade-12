# Provider Selection and Responsibilities
Status: DRAFT (Phase 0). **Vendor limits/prices below are NOT verified in Phase 0**: secondary sources only; each must be confirmed against official docs/dashboard before Phase 1 and re-checked quarterly. Do not assume free tiers are unlimited.

| Provider | Role | Used for | Not used for |
|---|---|---|---|
| DEX Screener | PRIMARY discovery | new tokens/pairs, pool list, price/liquidity/volume snapshots | security verdicts; sole source for fills |
| Helius | ON-CHAIN truth | RPC (mint/authority/Token-2022 extension parsing, account state, pool reserves), WS/webhooks if justified, parsed transactions | broad discovery |
| Jupiter | INDEPENDENT validation | token metadata/list tags, independent price/quote reference for slippage sanity | execution (paper only) |
| Birdeye | OPTIONAL FUTURE | additional OHLCV/trade data | until approved by ADR + cost review |

## Evaluation matrix (to complete with verified facts in Phase 1 spike)
| Criterion | DEX Screener | Helius | Jupiter | Birdeye |
|---|---|---|---|---|
| Capabilities | REST discovery/pairs; no WS public | full Solana RPC + enhanced APIs, WS | price/quote/token APIs | rich token/trade APIs |
| Rate limits | reported ~60 rpm (profile/boost) and ~300 rpm (pair endpoints) — **verify** | plan-based RPS/credits; free tier limited — **verify** | key/tier-based — **verify** | tiered, mostly paid for depth — **verify** |
| Cost | free API reported — **verify ToS** | free tier + paid tiers | free/paid tiers — **verify** | paid for meaningful use |
| Reliability | community-reported good, no SLA | SLA on paid | good, API changes frequent | varies |
| Data quality | aggregated, can lag; manipulable pairs | authoritative (chain) | aggregator-derived | aggregated |
| Integration complexity | low | medium (parsing) | low–medium | medium |

## Budget approach
Compute required requests/min for focus-set size N and poll interval; compare to limits with 30% headroom; if infeasible, reduce N or interval (never skip verification). Budget manager records usage against quota; alert at 80%.

## Terms of service
Review ToS for each provider (automated access, caching/storing data, redistribution) before Phase 1. Record in [Security Assessment](../REPOSITORIES/SECURITY_ASSESSMENT.md) style note.

## Keys
Stored locally per [Secret Management](../SECURITY/SECRET_MANAGEMENT.md). Free-tier keys scoped read-only/minimal.
