# Logging
Status: DRAFT (Phase 0)

- Structured JSON lines to `%LOCALAPPDATA%\Autotrade-12\logs\` with rotation (size/time) and retention (e.g., 14 days, PROVISIONAL).
- Levels; correlation ids (`request_id`, `order_id`, `token mint`) across a decision chain.
- Separate **application log** (diagnostic, expendable) vs **audit log** (decisions, in `core.db`, permanent, append-only).
- Never log secrets, full API URLs with keys, or raw untrusted strings unescaped (sanitize control characters).
- Provider raw payloads: not in logs; in bounded raw store.
- Log volume controls: sampling for high-frequency debug; rate-limited repeated errors.
- UI shows recent warnings/errors and audit events.
