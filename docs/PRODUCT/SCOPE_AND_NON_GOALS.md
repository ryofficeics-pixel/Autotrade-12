# Scope and Non-Goals
Status: DRAFT (Phase 0)

## In scope
- Solana token discovery, validation, screening.
- Paper trading, USD ledger, risk engine, backtesting, experiments.
- Local browser dashboard, local SQLite storage, Windows 10 operation.
- Curated external-repo review ([Repositories](../REPOSITORIES/REPOSITORY_REGISTRY.md)).

## Non-goals (hard)
| Non-goal | Reason |
|---|---|
| Live trading, wallet keys, signing, tx broadcast | Paper-only; changing needs new ADR + operator approval |
| Leverage, shorting, averaging down | Not approved ([Risk Policy](../TRADING/RISK_POLICY.md)) |
| Automatic strategy promotion / self-modifying strategy | Operator authority |
| Multi-user, cloud/VPS hosting, auth providers | Local single-operator |
| Docker, Redis, Kubernetes, microservices | No concrete requirement |
| Other chains | Solana only |
| MEV / sniping infra, copy-trading of wallets | Out of scope; unrealistic for paper fidelity |
| Financial advice | Research tool only |

## Deferred (possible later, requires ADR)
Birdeye provider, trade-event full capture at scale, notifications (email/Telegram), live-trading design.

## Scope control
Any addition outside "In scope" requires an [Open Decision](../OPEN_DECISIONS.md) entry and operator approval.
