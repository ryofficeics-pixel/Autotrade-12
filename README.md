# Autotrade-12

Local-first **Solana memecoin research, market monitoring, strategy evaluation and paper-trading platform**.

> **Status: Phase 0 — documentation only.** No application code exists. Phase 1 (implementation) starts only on explicit operator approval.

## What it is
- Discovers Solana tokens broadly, validates them, screens them, and paper-trades eligible ones with USD 100 virtual capital.
- Runs as a local Windows 10 background engine; the browser (`localhost`) is only a monitor/control UI.
- Measures strategy performance honestly (liquidity, slippage, partial fills, universe bias) and supports controlled experiments.

## What it is not
Not a live trader. No wallet keys, no signing, no transaction broadcast. See [Scope & Non-Goals](docs/PRODUCT/SCOPE_AND_NON_GOALS.md).

## Non-negotiables
- **Operator** owns active strategy and risk parameters. AI agents propose; they never promote. → [Strategy Governance](docs/TRADING/STRATEGY_GOVERNANCE.md)
- **Risk engine independent** of strategy engine. → [Risk Policy](docs/TRADING/RISK_POLICY.md)
- **Fail closed** on unknown/stale/conflicting data. → [System Invariants](docs/QUALITY/SYSTEM_INVARIANTS.md)
- All risk numbers are **PROVISIONAL** until operator-approved.

## Start here
| Goal | Document |
|---|---|
| Doc index | [docs/README.md](docs/README.md) |
| Product | [Product Spec](docs/PRODUCT/PRODUCT_SPEC.md) |
| Architecture | [System Architecture](docs/ARCHITECTURE/SYSTEM_ARCHITECTURE.md) |
| Data design | [Market Data Architecture](docs/DATA/MARKET_DATA_ARCHITECTURE.md) |
| Agent rules | [AGENTS.md](AGENTS.md) |
| Open decisions | [Open Decisions](docs/OPEN_DECISIONS.md) |
| Audit | [Documentation Audit Report](docs/DOCUMENTATION_AUDIT_REPORT.md) |

## Repository layout
```
README.md  AGENTS.md  CHANGELOG.md
docs/
  PRODUCT/ ARCHITECTURE/ TRADING/ DATA/ SECURITY/
  QUALITY/ AI/ REPOSITORIES/ OPERATIONS/ DECISIONS/
```

## Phase plan
0. Documentation & architecture (this phase)
1. Core skeleton: storage, config, provider adapters, ledger
2. Paper broker + risk engine + replay tests
3. Strategy engine, backtesting, UI
4. Hardening, long-run paper validation, readiness review

Each phase requires operator approval.
