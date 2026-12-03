# Threat Model
Status: DRAFT (Phase 0). Method: STRIDE-lite over assets/boundaries.

## Assets
Provider API keys · ledger/audit integrity · strategy/risk definitions · local machine · operator decisions.

## Trust boundaries
Internet providers ⇄ engine · browser ⇄ API (localhost) · engine ⇄ filesystem/DB · repo/dependencies ⇄ build · agents ⇄ repo.

| # | Threat | Vector | Mitigation | Residual |
|---|---|---|---|---|
| T1 | API key leak | Git commit, logs, screenshots | secret store outside repo, scanners, redaction | operator error |
| T2 | Malicious token metadata (XSS/injection/prompt injection to agents) | on-chain names/URIs | strict sanitization, no HTML rendering, no URL fetch of metadata URIs, agents treat as data | low |
| T3 | Malicious token (honeypot, rug, hidden extension) | on-chain | fail-closed verification, Token-2022 deny/unknown rules, liquidity & exit modeling | high inherent market risk (paper) |
| T4 | Provider data poisoning/manipulation (fake pools, wash volume, spoofed liquidity) | DEX Screener data | on-chain cross-check, conflict blocking, min-age/liquidity | medium |
| T5 | Provider outage/schema drift | network | circuit breakers, contract tests | low |
| T6 | Local web attack (CSRF/DNS rebinding/other local app) | localhost API | bind 127.0.0.1, token auth, Host/Origin validation | low |
| T7 | Supply-chain compromise | pip/npm/GitHub repos | pinning, hashes, audit, curated integration, no postinstall trust | medium |
| T8 | Ledger/strategy tampering | local file edits, bugs | append-only triggers, hash chain, verifier, backups | local admin can still tamper (accepted, paper) |
| T9 | Agent overreach (silent strategy/risk change) | AI workflow | governance rules, immutability, separate approval auth, review | low |
| T10 | Stale-data fill / clock manipulation | sleep, skew | freshness at use-time, skew checks | low |
| T11 | DB growth DoS | unbounded storage | retention, caps, halt on low disk | low |
| T12 | Secrets in crash dumps/backups | files | exclude secrets from backups/logs | low |
| T13 | Future live-trading creep | scope | ADR gate, no key code | low |

Review cadence: each phase gate and on architecture change.
