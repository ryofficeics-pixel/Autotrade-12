# Regression Scenarios
Status: DRAFT (Phase 0). Scenario IDs RS-xx are mandatory automated tests before the corresponding module is accepted.

## Autotrade-11 lessons → scenarios
| ID | Scenario | Expected | Inv |
|---|---|---|---|
| RS-01 | Snapshot older than limit at fill time | `REJECTED_AT_FILL`; no fill/ledger entry | INV-01 |
| RS-02 | Snapshot fresh at decision, stale at fill (delayed tick) | rejected at fill | INV-01 |
| RS-03 | Provider timestamp old but fetch time recent | older governs ⇒ stale | INV-01 |
| RS-04 | Missing source timestamp | stricter limit applies | INV-01 |
| RS-05 | Sleep/resume gap then stale cache present | all data stale; no fills until refresh | INV-01 |
| RS-06 | Open position, large unrealized loss, no realized loss | daily-loss breaker trips | INV-05 |
| RS-07 | Realized profit offset by larger unrealized loss | net used; breaker evaluates correctly | INV-05 |
| RS-08 | Unrealized mark uses executable value, not mid price on thin pool | lower equity, correct breaker | INV-05 |
| RS-09 | Token-2022 mint with unknown extension type | QUARANTINED, not eligible | INV-06 |
| RS-10 | Extension data missing/truncated/RPC error | UNKNOWN ⇒ not eligible | INV-06 |
| RS-11 | Provider says "safe", on-chain unknown | not eligible | INV-06 |
| RS-12 | Deny-listed extension (PermanentDelegate, TransferHook…) | REJECTED | INV-06 |
| RS-13 | 30 days of ingestion with gaps/conflicts, few validated trades | readiness not met | INV-08 |
| RS-14 | Validated history excludes gap intervals and changed strategy versions | counted correctly | INV-08 |
| RS-15 | Order size > allowed liquidity fraction | partial fill or reject | INV-09 |
| RS-16 | Zero-fee/zero-slippage config attempted | refused | INV-09 |
| RS-17 | Backtest universe contains later-rugged token | included; loss realized | INV-11 |
| RS-18 | Feature uses future data in backtest | test detects/raises | INV-11 |

## Other critical scenarios
| ID | Scenario | Expected |
|---|---|---|
| RS-20 | Duplicate fill message / retry after crash | single posting | INV-10 |
| RS-21 | Crash between order approval and fill | on restart order expired/revalidated, no stale fill | INV-01/10 |
| RS-22 | Strategy attempts to import risk/broker | static check fails | INV-03 |
| RS-23 | Agent credential calls approval endpoint | 403 | INV-04 |
| RS-24 | UPDATE on `strategy_version`/`ledger_entry` | DB rejects | INV-19 |
| RS-25 | Provider price conflict 10% | entry blocked until resolved | INV-07 |
| RS-26 | Helius down | no entries | INV-15 |
| RS-27 | Fallback offered for different pool/stale cache | refused | INV-15 |
| RS-28 | Averaging-down attempt / second position same mint | risk rejects | INV-12 |
| RS-29 | Browser closed during breaker event | engine halts entries and persists | INV-16/17 |
| RS-30 | Restart after drawdown halt | still halted | INV-17 |
| RS-31 | Same symbol, different mint | treated as different tokens | INV-14 |
| RS-32 | Disk nearly full | trading halted, ledger intact | INV-20 |
| RS-33 | PROVISIONAL risk set selected for active main book | refused | governance |
| RS-34 | Repo scan finds wallet/signing library | CI fails | INV-13 |
