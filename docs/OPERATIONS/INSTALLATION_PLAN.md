# Installation Plan
Status: DRAFT (Phase 0). Planned, not implemented.

## Prerequisites (Windows 10)
Python 3.12 (python.org installer), Git, (dev only) Node LTS to build UI. No Docker/WSL.

## Steps (target for Phase 1)
1. Clone repo; create venv in `%LOCALAPPDATA%\Autotrade-12\venv` (or repo-local `.venv`, ignored).
2. Install locked deps with hashes.
3. Run `setup` command: creates runtime dirs, generates local API token, prompts for provider keys → stored per [Secret Management](../SECURITY/SECRET_MANAGEMENT.md).
4. Run `doctor` command: checks Python version, paths, disk space, DB init, provider connectivity, clock sync, port availability.
5. Register autostart (Task Scheduler task) — optional, explicit.
6. Start engine in **observe-only**; open `http://127.0.0.1:<port>`.

## Principles
Idempotent setup; no admin rights required (except optional service install); uninstall documented (remove task, keep/export data); upgrade = pull, install, migrate (with backup), restart.
