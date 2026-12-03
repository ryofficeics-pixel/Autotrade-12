# Coding Standards
Status: DRAFT (Phase 0). Tool choices are CANDIDATES until Phase 1 approval.

## Python
- 3.12; full type hints; `mypy --strict` (or pyright) on core/risk/broker/ledger.
- Formatter/linter: ruff. Dependencies via locked requirements.
- `Decimal`/int for money; floats forbidden in ledger/risk/broker (lint rule + test).
- Time via injected clock; no `datetime.now()` in domain code. UTC aware datetimes only.
- Pure functions for calculations; I/O at edges; no global mutable state.
- Explicit exceptions; no bare `except`; no silent `pass`.
- asyncio: no blocking calls on loop; timeouts on every network call; cancellation-safe.
- SQL via parameterized queries; repositories only in `storage`.
- Pydantic (or equivalent) models at boundaries.
- Import-direction rules enforced ([Boundaries](../ARCHITECTURE/MODULE_BOUNDARIES.md)).

## TypeScript / React
- `strict: true`; eslint; prettier; no `any` without justification.
- UI is presentation; no trading logic. API types generated from OpenAPI.
- No `dangerouslySetInnerHTML`; escape untrusted strings.
- Minimal dependencies; no runtime CDN.

## General
- Small functions, clear names, comments explain *why*; no narrative/AI-style filler comments ([Anti-slop](../AI/ANTI_SLOP_PRINCIPLES.md)).
- Config via validated models; no magic numbers in risk/data code — named, documented constants referencing policy IDs (RP-xx, FT-xx).
- Logging structured; no secrets.
- Tests alongside behavior; deterministic; no network in unit tests.
