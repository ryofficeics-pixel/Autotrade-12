# Windows Deployment Considerations
Status: DRAFT (Phase 0)

- **Autostart**: Task Scheduler "At log on" with restart-on-failure; service wrapper evaluation pending ([Registry](../REPOSITORIES/REPOSITORY_REGISTRY.md)).
- **Power**: set "never sleep on AC" while paper trading; document battery behavior; engine tolerates sleep (gap handling).
- **Windows Update**: set active hours; engine recovers after reboot; expect gaps.
- **Antivirus/Defender**: exclude runtime data dir from real-time scanning if lock/perf problems (operator choice); do not exclude repo/code.
- **Firewall**: outbound HTTPS only; no inbound rule; verify listener bound to 127.0.0.1.
- **Paths/encoding**: user profile paths with spaces/non-ASCII supported; UTF-8; avoid MAX_PATH issues (enable long paths if needed).
- **Line endings**: `.gitattributes` normalizes (Phase 1); scripts tolerant of CRLF.
- **Shell**: PowerShell scripts for ops (signed/unrestricted-policy issues documented); no WSL dependency.
- **Time sync**: ensure Windows Time service enabled.
- **Multiple users/sessions**: single-user assumption; Fast User Switching can stop user-session tasks.
- **Browser**: any modern Chromium/Firefox; engine independent.
- **Disk**: SSD free-space guard; DB on local disk not synced folders (OneDrive/Dropbox) — **forbidden** for live DB files (corruption risk).
