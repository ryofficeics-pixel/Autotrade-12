# Data Integrity
Status: DRAFT (Phase 0)

- **Validation at ingress**: schema, ranges, internal consistency (e.g., liquidity vs reserves × price), duplicate detection (same observation key).
- **Idempotent ingestion**: unique `(provider, entity, source_ts, payload_hash)`; replay safe.
- **Cross-checks**: price consistency across providers/on-chain reserves; token decimals vs mint account; pool tokens vs token program.
- **Anomaly rules**: sudden ≥X× price/liquidity jumps flagged; liquidity drop beyond threshold marks pool `LIQUIDITY_EVENT`; wash-trade/volume-inflation heuristics flag (informational initially).
- **Immutability**: observations append-only; derived state rebuildable from observations.
- **Referential integrity**: FKs; orphan checks in verifier.
- **Verification jobs**: hourly cheap checks, daily deep check (counts, ledger, orphan, retention), results stored.
- **Backup integrity**: backups verified via `integrity_check` and restore test periodically ([Backup](../OPERATIONS/BACKUP_RECOVERY.md)).
- Protection from tampering: [Data Integrity Protection](../SECURITY/DATA_INTEGRITY_PROTECTION.md).
