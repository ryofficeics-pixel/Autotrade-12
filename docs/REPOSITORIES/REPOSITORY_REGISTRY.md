# Repository Registry
Status: DRAFT (Phase 0). **Nothing here is APPROVED or INTEGRATED.** License/maintenance entries marked *(verify)* come from general knowledge or secondary web results in Phase 0 and **must be confirmed at the source** during formal review. Star counts are deliberately omitted (sources conflicted).

Statuses: CANDIDATE · UNDER REVIEW · APPROVED · INTEGRATED · REFERENCE ONLY · REJECTED · DEPRECATED.

## A. Engineering practice / agent resources
| Resource | Value | Risk | License | Maintenance | Status / decision |
|---|---|---|---|---|---|
| Ponytail (`DietrichGebert/ponytail`; many lookalike forks exist — confirm canonical owner) | "minimal code / necessity-first" agent prompting framework; review & audit commands | prompt/skill repo = injection surface; installs into agent configs; hype-level popularity claims unverified | MIT *(verify)* | active per web results *(verify)* | **CANDIDATE** — read fully in sandbox; adopt ideas via [Anti-slop](../AI/ANTI_SLOP_PRINCIPLES.md); installing it is optional and operator-approved |
| Matt Pocock skills (`mattpocock/skills`) | TypeScript/engineering-workflow skills (planning, TDD, git guardrails hooks) | same prompt-injection surface; forks/mirrors abound; scope mostly TS/general | *(verify)* | active per web results *(verify)* | **REFERENCE ONLY** for workflow ideas; selective manual adoption (e.g., git guardrail concept) via review |
| Anti-slop family: `scanaislop/aislop` (quality gate for agent code), `CodeDeficient/KarpeSlop` (TS/JS linter), `peakoss/anti-slop` (PR-spam Action), others | detect AI-slop patterns | immature tooling, false positives, no single canonical "anti-slop" | KarpeSlop MIT *(verify others)* | unknown | **CANDIDATE** (aislop/KarpeSlop as advisory CI check); `peakoss/anti-slop` **REFERENCE ONLY** (irrelevant for solo repo) |
| Python quality: ruff, mypy/pyright, pytest, Hypothesis, import-linter | lint/type/test/property tests/boundary enforcement | tooling churn | MIT / MIT / MIT / MPL-2.0 / BSD *(verify)* | widely maintained *(verify)* | **CANDIDATE** for Phase 1 baseline (ruff, mypy, pytest, import-linter); Hypothesis CANDIDATE |
| TS quality: eslint, prettier, TypeScript, Vitest, Playwright | UI quality | Node toolchain weight | MIT/Apache *(verify)* | widely maintained | **CANDIDATE** (keep minimal) |

## B. Security / audit tooling
| Tool | Value | License | Status |
|---|---|---|---|
| pip-audit | Python dependency vulns | Apache-2.0 *(verify)* | CANDIDATE |
| OSV-Scanner | multi-ecosystem vuln scan | Apache-2.0 *(verify)* | CANDIDATE |
| bandit / ruff-S rules | Python security lint | Apache-2.0 / MIT *(verify)* | CANDIDATE (prefer ruff-S to avoid extra dep) |
| gitleaks (or detect-secrets) | secret scanning | MIT / Apache *(verify)* | CANDIDATE |
| CycloneDX tooling | SBOM | Apache-2.0 *(verify)* | CANDIDATE (release only) |

## C. Quant research / backtesting
| Resource | Value | Risk | License | Status / decision |
|---|---|---|---|---|
| Own backtest harness (reusing risk/broker code) | exact fidelity to paper path | build effort | n/a | **PLANNED** (preferred; see [Backtesting](../TRADING/BACKTESTING.md)) |
| vectorbt | fast vectorized research | OSS edition carries Commons Clause *(verify)*; bar-based, poor fit for pool-liquidity fills | restricted | REFERENCE ONLY |
| backtesting.py | simple | AGPL-3.0 *(verify)* | copyleft | REFERENCE ONLY (do not link) |
| Backtrader | classic event-driven | GPL-3.0, low maintenance *(verify)* | copyleft | REFERENCE ONLY |
| QuantStats / empyrical-style metrics | reporting metrics | extra deps; metrics easy to implement | Apache-2.0 *(verify)* | REFERENCE ONLY (implement needed metrics) |
| López de Prado (AFML) concepts: purged CV, deflated Sharpe | anti-overfitting | book, not repo | n/a | REFERENCE ONLY for [Experiment Protocol](../TRADING/EXPERIMENT_PROTOCOL.md) |
| Autotrade-11 (operator's earlier project) | lessons only | blind copying risk | operator-owned | REFERENCE ONLY; lessons in [Invariants](../QUALITY/SYSTEM_INVARIANTS.md) |

## D. Solana data / infrastructure
| Resource | Value | Risk | License | Status / decision |
|---|---|---|---|---|
| Solana docs: SPL Token / Token-2022 extension specs | authoritative layouts for verification | — | docs | **REFERENCE** (primary for [On-chain](../DATA/ONCHAIN_VERIFICATION.md)) |
| solders / solana-py | RPC types/parsing | dependency weight; keys capability present (must not be used) | Apache-2.0 / MIT *(verify)* | UNDER REVIEW vs. hand-rolled minimal JSON-RPC + struct parsing (preferred if small); INV-13 forbids signing paths |
| Helius SDK / docs | RPC & enhanced APIs | vendor lock-in | MIT *(verify)* | REFERENCE; use plain HTTP client first |
| Jupiter API docs / SDKs | metadata/price/quote | API changes | *(verify)* | REFERENCE; plain HTTP |
| DEX Screener API docs | discovery | rate limits/ToS | n/a | REFERENCE (verify limits) |
| Birdeye API | optional | paid | n/a | CANDIDATE (future, ADR) |
| Community "dexscreener" wrappers/MCP servers | convenience | unvetted, extra attack surface | various | REJECTED for runtime (write thin adapter) |
| Solana wallet/trading bots (snipers, copy-traders) | ideas about market behavior | malicious code risk (credential theft is common) | various | REJECTED as dependency; do not run |

## E. Windows runtime
| Tool | Value | Risk | Status |
|---|---|---|---|
| Windows Task Scheduler | built-in hosting | limited | CANDIDATE (initial choice) |
| NSSM | service wrapper | unmaintained-ish *(verify)* | UNDER REVIEW |
| WinSW | service wrapper | needs .NET *(verify)* | UNDER REVIEW |
| pywin32 | native service | heavy | UNDER REVIEW |
| Docker / Redis / Kubernetes | — | no requirement | **REJECTED** (current phase) |

## Change log
2026-12-03: initial registry from Phase 0 research (web searches for Ponytail, Matt Pocock skills, anti-slop family; remaining entries from general knowledge, unverified).

2026-12-03 (Phase 1, operator instruction "use everything"): integration decisions
| Resource | New status | Notes |
|---|---|---|
| ponytail (DietrichGebert/ponytail @ ebd8654) | **INTEGRATED** (skills only) | 4 markdown skills vendored to `.claude/skills/`; JS hooks/statusline **not** installed (run code on every prompt). See `.claude/skills/PROVENANCE.md` |
| mattpocock/skills (@ 793bb19) | **INTEGRATED** (6 engineering skills, `mp-*`) | issue-tracker skills skipped (no tracker); git-guardrails skipped (blocks `git push`, conflicts with workflow) |
| ruff 0.8.4, mypy 1.13.0, pytest 9.0.3, hypothesis 6.122.3, import-linter 2.1, pip-audit 2.7.3 | **INTEGRATED** (dev only, pinned) | CI gates; pytest bumped from 8.3.4 for PYSEC-2026-1845 |
| gitleaks 8.21.2 | **INTEGRATED** (CI binary, sha256-pinned) | |
| ruff S rules | **INTEGRATED** | replaces bandit |
| aislop / KarpeSlop | CANDIDATE (unchanged) | KarpeSlop is TS/JS only; no TS code yet. aislop not yet reviewed |
| OSV-Scanner, CycloneDX | CANDIDATE (unchanged) | pip-audit covers Python deps now; SBOM at release |
| TS toolchain | CANDIDATE (unchanged) | no UI yet (Phase 3) |
| vectorbt, backtesting.py, Backtrader | **REJECTED as dependency** | Commons Clause / AGPL / GPL incompatible until OD-01 license decided; own harness planned |
| solders / solana-py | UNDER REVIEW (unchanged) | ships keypair/signing code (INV-13); prefer hand-rolled read-only RPC |
| Helius / Jupiter / DEX Screener | REFERENCE (unchanged) | need network allowlist, API keys and OD-05 verification |
| Wallet/sniper/copy-trading bots, community DEX Screener wrappers | **REJECTED** (unchanged) | malware/credential-theft risk; INV-13. Not overridable by blanket approval |
| NSSM / WinSW / pywin32 | UNDER REVIEW (unchanged) | Windows-host only; OD-06 |
