# Backup and Recovery
Status: DRAFT (Phase 0)

## Backup
- Use SQLite online backup API (never raw file copy of live WAL DB).
- `core.db`: every 6 h + on clean shutdown + before migrations; keep 14 daily + 8 weekly (PROVISIONAL). `market.db`: optional/rebuildable, weekly or never. `backtest.db`: on demand.
- Destination: local folder on a **different** location than data dir; optional manual copy to external drive/cloud (operator, encrypted; secrets excluded).
- Each backup: verify (`integrity_check`), record checksum + audit chain head + row counts.
- Config (non-secret) and approved strategy/risk records included; **secrets excluded**.

## Restore
1. Stop engine. 2. Select verified backup. 3. Restore to new file; verify; swap. 4. Start in observe-only; run invariant verifier. 5. Report loss window (events since backup). 6. Operator re-enables.
Restore drill required before Gate B ([Release](../QUALITY/RELEASE_CRITERIA.md)).

## Recovery objectives (PROVISIONAL)
RPO ≤ 6 h for paper data (acceptable: paper only); RTO ≤ 30 min.
