# ADR-0005 Curated repository integration
Status: Accepted
Date: 2026-12-03

## Context
Open-source ecosystem offers ideas but also supply-chain, license and prompt-injection risk (esp. Solana trading bots).

## Decision
External repos are references/candidates; each integration passes technical, security, license, compatibility and complexity review and operator approval ([Process](../REPOSITORIES/INTEGRATION_APPROVAL.md)).

## Alternatives considered
Free adoption of popular repos; vendoring everything.

## Consequences
+ Safer, smaller footprint. − Slower adoption; review effort.
