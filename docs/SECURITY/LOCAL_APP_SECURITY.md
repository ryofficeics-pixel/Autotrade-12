# Local Application Security
Status: DRAFT (Phase 0)

- Bind only to `127.0.0.1` (never `0.0.0.0`); test asserts.
- Bearer token required for all API calls; UI receives it via launch URL fragment/local bootstrap, kept in memory.
- Validate `Host` header (allow `127.0.0.1:port`, `localhost:port`) against DNS rebinding; validate `Origin` on state-changing requests; CORS closed by default.
- State-changing/approval endpoints require explicit confirm payload + rate limit + audit log.
- UI: no `dangerouslySetInnerHTML`; escape all token-supplied strings; CSP (`default-src 'self'`); no third-party scripts/CDNs at runtime.
- API input validation by typed schemas; size limits; no shell/file path from user input.
- Files: runtime dir under user profile with user-only ACL; SQLite files not world-readable.
- Logs: no secrets, bounded size, rotation.
- Process: runs unprivileged; single-instance lock; no auto-update mechanism.
- Debug endpoints disabled by default.
- Windows Firewall: no inbound rule needed; document verifying no listener on external interfaces.
