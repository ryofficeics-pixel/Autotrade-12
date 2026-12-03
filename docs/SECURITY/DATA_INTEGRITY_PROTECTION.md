# Data Integrity Protection
Status: DRAFT (Phase 0)

- DB triggers forbid UPDATE/DELETE on append-only tables ([Database](../ARCHITECTURE/DATABASE_ARCHITECTURE.md)).
- Ledger double-entry balance + cash non-negative checks inside transactions and periodic verifier.
- Strategy versions & risk sets stored with SHA-256 content hash; runtime verifies hash before use.
- Audit events hash-chained (PROVISIONAL): `hash = H(prev_hash ‖ canonical_event)`; head hash exported with each backup; detects accidental/casual tampering (not a determined local admin).
- Backups: SQLite online backup API, verified (`integrity_check`, row counts, chain head), keep multiple generations, checksums stored separately.
- Config/parameter changes only via versioned records; file-config changes for risk/strategy rejected at startup if hash mismatch.
- Idempotency keys prevent duplicate application of fills/postings.
- Time integrity: engine timestamps from monotonic+UTC; backward clock jump detected and logged.
- Corruption response: stop trading, preserve files, restore from verified backup, report loss window.
