# Secret Management
Status: DRAFT (Phase 0)

- Secrets: provider API keys (Helius, Jupiter if keyed, Birdeye optional), local API token.
- **Never** in Git, config templates with values, logs, backups, UI, error messages, or agent prompts.
- Storage (Windows): preferred Windows Credential Manager (DPAPI-backed, per-user) via a vetted library (UNDER REVIEW); fallback: `.env`-style file in `%LOCALAPPDATA%\Autotrade-12\secrets\` with user-only ACL. Repo ships `.env.example` with names only (Phase 1).
- Redaction: logger filters key patterns; keys shown masked (last 4).
- Rotation: documented procedure; keys rotated if exposure suspected; compromised key ⇒ revoke at provider immediately.
- Pre-commit + CI secret scanning (tool UNDER REVIEW, [registry](../REPOSITORIES/REPOSITORY_REGISTRY.md)); `.gitignore` covers secret/data paths.
- Agents never receive secrets; test fixtures use fake keys.
- Local API token generated at install (random 256-bit), stored like other secrets.
- Wallet keys: **forbidden** (paper-only).
