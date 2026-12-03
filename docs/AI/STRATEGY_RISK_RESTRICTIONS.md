# Restrictions on Strategy and Risk Changes
Status: DRAFT (Phase 0)

## Agents cannot
- Modify, patch, hot-reload, or reconfigure the **active** strategy or **active** risk parameters.
- Promote candidate/experimental strategies, or edit approval/activation records.
- Weaken, bypass, or add exceptions to risk checks, circuit breakers, freshness, or verification rules.
- Convert PROVISIONAL values to approved values.
- Overwrite/delete historical strategy versions, risk sets, approvals, decisions, ledger, or audit records.
- Use operator credentials/tokens for approval actions.

## Agents can
Create new versions in RESEARCH/BACKTESTED/CANDIDATE states, submit evidence packages, propose parameter changes as documents/PRs, and recommend (clearly labeled as recommendations).

## Technical enforcement (Phase 1+)
- Approval/activation API requires operator-only token not available to agent sessions.
- DB triggers on immutable tables; startup hash verification.
- CI check: diffs touching risk/active-strategy artifacts require CODEOWNERS operator review.
- Static check: strategies cannot import risk/broker.
