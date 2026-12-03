# User Workflows
Status: DRAFT (Phase 0)

| ID | Workflow | Steps (summary) |
|---|---|---|
| W1 | First run | Install ([plan](../OPERATIONS/INSTALLATION_PLAN.md)) → enter provider keys (local secret store) → engine starts in **observe-only** → operator enables paper trading |
| W2 | Daily monitoring | Open `localhost` → view health, data freshness, open positions, PnL, risk status → close tab freely; engine continues |
| W3 | Review a trade | Select position → see signal, data snapshot refs, risk decision, fills, fees, slippage |
| W4 | Risk halt | Circuit breaker trips → UI banner + reason → operator reviews → explicit resume ([Risk Policy](../TRADING/RISK_POLICY.md)) |
| W5 | Review agent proposal | Proposal + backtest + candidate paper results → operator Approve/Reject ([Approval](../TRADING/STRATEGY_APPROVAL_WORKFLOW.md)) |
| W6 | Run experiment | Define hypothesis/params ([Protocol](../TRADING/EXPERIMENT_PROTOCOL.md)) → backtest → candidate paper test (shadow, no capital impact) |
| W7 | Investigate token | Token page: identity, pools, provenance, validation state, quarantine reason |
| W8 | Backup/restore | One command/UI action → verified backup ([Backup](../OPERATIONS/BACKUP_RECOVERY.md)) |
| W9 | Stop engine | Graceful shutdown: no new entries, persist state, exit ([Startup/Shutdown](../OPERATIONS/STARTUP_SHUTDOWN.md)) |
| W10 | Provider outage | UI shows degraded provider; entries blocked if verification unavailable ([Failure](../DATA/PROVIDER_FAILURE_RECOVERY.md)) |

## UI principles
Read-mostly; control actions (pause, resume, approve) are explicit, confirmed, and logged. Strategy/risk edits only through the approval flow.
