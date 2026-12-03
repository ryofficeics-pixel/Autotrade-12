# On-chain Verification and Token-2022 Handling
Status: DRAFT (Phase 0). Helius RPC is the verification source of truth.

## Checks (per mint, per refresh)
1. Account exists; owner program ∈ {Token Program, Token-2022 Program}; account layout parses.
2. `decimals`, `supply`, `mint_authority`, `freeze_authority` (present/absent/value).
3. For Token-2022: parse **all** TLV extensions.
4. Pool account(s): owner program is a known/allowed DEX program; reserves/vaults; mints match claimed base/quote; vault balances reconcile with provider liquidity.
5. Metadata: on-chain metadata pointer / Metaplex data vs provider names (display only).
6. Optional: top-holder concentration (if reliable source), LP lock/burn status (best-effort; unknown ⇒ not credited).

## Token-2022 rule set (Autotrade-11 lesson 3)
| Situation | Classification |
|---|---|
| Extension list fully parsed, all known and policy-allowed | may pass |
| Extension present and in **deny list** (e.g., PermanentDelegate, TransferHook, non-zero TransferFeeConfig unless modeled, ConfidentialTransfer-related restrictions, DefaultAccountState=frozen, NonTransferable, others per policy) | REJECTED |
| **Unknown/unrecognized extension type** (newer than parser) | QUARANTINED — **never** verified-safe |
| Parse error, RPC failure, missing/partial data, account too large/truncated | QUARANTINED (unknown) |
| Extension info *absent from provider data* | irrelevant: only on-chain parse counts; provider "safe" labels are never trusted for this |
| Classic SPL token | still requires authority checks |

Allow/deny lists are versioned policy, operator-approved; default is **deny unless explicitly allowed**. Parser version stored with each assessment; parser upgrade triggers re-assessment of cached results.

## Assessment record
`SecurityAssessment{mint, status(PASS|FAIL|UNKNOWN), checks[{name,result(PASS|FAIL|UNKNOWN),evidence_ref}], parser_version, slot, fetched_at}`. Overall PASS requires **every** required check = PASS. Any UNKNOWN ⇒ overall UNKNOWN ⇒ not eligible. Absence of a check record = UNKNOWN.

## Re-verification
At entry time (FT-6), on authority change events (if WS/webhook), periodic for held positions.

## Test coverage
Fixtures for each extension, unknown extension type, truncated data, RPC error ([Regression](../QUALITY/REGRESSION_SCENARIOS.md)).
