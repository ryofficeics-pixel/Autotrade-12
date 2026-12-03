# ADR-0006 Hybrid market data architecture
Status: Accepted
Date: 2026-12-03

## Context
No single provider is authoritative or reliable; free-tier limits; manipulation risk.

## Decision
DEX Screener primary discovery; Helius on-chain verification; Jupiter independent signals; Birdeye optional; normalized layer with provenance, freshness and conflict blocking ([Architecture](../DATA/MARKET_DATA_ARCHITECTURE.md)).

## Alternatives considered
Single provider (simple, unverifiable); own indexer (heavy).

## Consequences
+ Cross-validation, resilience. − More integration work; request budgets; vendor limits unverified (see [Provider Selection](../DATA/PROVIDER_SELECTION.md)).
