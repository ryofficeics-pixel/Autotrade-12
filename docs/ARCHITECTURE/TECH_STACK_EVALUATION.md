# Tech Stack Evaluation
Status: DRAFT (Phase 0). "ADOPT" below means *recommended*; final confirmation pending operator acceptance of [ADR-0008](../DECISIONS/ADR-0008-tech-stack.md) (status: Proposed).

| Component | Verdict | Rationale | Risks / mitigation |
|---|---|---|---|
| Python 3.12 | ADOPT | Best fit for quant/backtest ecosystem, asyncio for I/O, one-dev maintainability | GIL: workload is I/O-bound; CPU-heavy backtests run in separate short-lived process |
| FastAPI | ADOPT | Typed schemas (Pydantic), async, auto OpenAPI, WebSocket support | Keep thin; no business logic in routers |
| SQLite (WAL) | ADOPT | Zero-ops, local, transactional, reliable on Windows | Single writer; growth → retention/pruning; use one writer task + short transactions |
| React + TypeScript | ADOPT (UI only) | Mature, typed; dashboard needs live tables/charts | Build toolchain adds Node dependency → build once, serve static; keep UI small |
| Tailwind CSS | OPTIONAL | Speeds styling; low risk | Drop if build complexity outweighs value (decide Phase 3) |
| REST | ADOPT | Simple control/query | — |
| WebSocket | CONDITIONAL | Use for live dashboard push only; SSE is simpler one-way alternative. Decide in Phase 3 by measured need | Reconnect handling |
| Helius WS (provider) | CONDITIONAL | Only if polling cannot meet freshness | Rate/credit limits |
| Docker/Redis/K8s/VPS/microservices | REJECTED | No concrete requirement; Windows 10 + laptop; adds failure modes | Revisit via ADR only on measured need |
| Windows service wrapper (NSSM / pywin32 / Task Scheduler) | UNDER REVIEW | Needed for background engine; see [Windows Runtime](WINDOWS_RUNTIME.md) | Third-party wrapper review |
| Decimal/int money | ADOPT | Integers in minor units; `decimal` for conversions | No float in ledger |

## Alternatives considered
- Node/TS full-stack: weaker quant tooling.
- Postgres/DuckDB: heavier or analytical-only; DuckDB may be revisited for backtest analytics (REFERENCE).
- Rust core: speed unnecessary; maintainability cost.

## Dependency budget
Runtime deps minimized; each requires [integration approval](../REPOSITORIES/INTEGRATION_APPROVAL.md). Pin versions + hashes.
