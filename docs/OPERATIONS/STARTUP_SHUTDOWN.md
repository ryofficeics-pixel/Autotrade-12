# Startup and Shutdown
Status: DRAFT (Phase 0)

## Startup
Single-instance lock → DB checks → invariant verifier → load verified active strategy/risk → providers warm-up → **observe-only** until freshness established → trading enabled per operator setting (default paused after unclean shutdown). Details: [Recovery](../ARCHITECTURE/RECOVERY_AND_RESTART.md).

## Shutdown (graceful)
Triggered by UI/CLI, Ctrl+C, service stop, Windows shutdown: stop new entries → finish/expire in-flight orders safely → flush writes → checkpoint providers → close DB (WAL checkpoint) → write `clean_shutdown` marker → exit. Time-boxed (e.g., 20 s, PROVISIONAL); force-exit safe due to crash-safe design.

## Emergency
`pause trading` (no entries; exits continue); `halt` (block all new orders incl. non-risk-reducing exits) rarely; both logged.

## Windows
Handle console-close & logoff events; document that laptop sleep pauses engine ([Windows Runtime](../ARCHITECTURE/WINDOWS_RUNTIME.md)).
