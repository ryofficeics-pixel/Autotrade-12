# API Design
Status: DRAFT (Phase 0). Local-only, versioned `/api/v1`. Contract defined as OpenAPI generated from typed schemas; changes are reviewed.

## Security
Bind `127.0.0.1`. Per-install random API token (header `Authorization: Bearer`), Host/Origin checks, CORS limited to own origin, CSRF-safe (no cookies). See [Local App Security](../SECURITY/LOCAL_APP_SECURITY.md).

## Read endpoints (examples)
| Endpoint | Purpose |
|---|---|
| `GET /health` | engine state, provider status, DB, clock, freshness summary |
| `GET /tokens`, `/tokens/{mint}` | tokens with lifecycle state, provenance |
| `GET /pools/{pool}` | pool + latest snapshot + freshness |
| `GET /positions`, `/orders`, `/fills` | trading state |
| `GET /ledger/summary`, `/pnl` | accounting |
| `GET /risk/status` | limits, breakers, reasons |
| `GET /strategies`, `/strategies/{id}/versions` | governance |
| `GET /audit` | decision log |

## Command endpoints
| Endpoint | Rule |
|---|---|
| `POST /engine/trading/pause` | always allowed |
| `POST /engine/trading/resume` | operator confirmation; blocked if breaker active until acknowledged |
| `POST /engine/shutdown` | graceful |
| `POST /strategies/{id}/review` | operator Approve/Reject (human action only; token + explicit confirm payload) |
| `POST /experiments`, `/backtests` | create jobs; never touch active strategy |
| `POST /maintenance/backup` | backup |

No endpoint mutates active strategy/risk parameters except the approval command; no endpoint places orders directly.

## Live updates
Phase 3 decides SSE vs WebSocket by need; messages are idempotent state deltas with sequence numbers; client resyncs via REST after gap.

## Conventions
JSON; money as integer minor units + currency; timestamps ISO-8601 UTC; errors `{code, message, details, request_id}`; pagination cursor-based; idempotency keys on commands.
