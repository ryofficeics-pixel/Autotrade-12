# Strategy Versioning
Status: DRAFT (Phase 0)

## Version identity
`strategy_id` + monotonically increasing `version` + `content_hash` (SHA-256 over canonical serialization of: strategy code identifier + commit SHA, parameters, universe filters, model/data dependencies, risk parameter set reference).

## Immutability
- Rows append-only (DB triggers forbid UPDATE/DELETE).
- Parameter change ⇒ new version. Bug fix ⇒ new version. No edits in place, ever.
- Code is pinned by Git commit SHA; approved versions must be reproducible from that SHA + stored parameters + data window.

## Reproducibility package (per version)
Code SHA, parameters, dependency lockfile hash, data window id/hash, backtest config (fee/slippage model versions), random seeds, results hash.

## Traceability
Each order intent records `strategy_version_id`, `risk_parameter_set_id`, `data_refs`. A trade can be replayed from these.

## Risk parameter sets
Versioned identically (`risk_parameter_set`), approved separately by operator; PROVISIONAL sets cannot be ACTIVE ([Risk Policy](RISK_POLICY.md)).

## Naming
`strat.<name>@<version>`; semantic meaning is not encoded; compare via stored diffs.
