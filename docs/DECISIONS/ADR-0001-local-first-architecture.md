# ADR-0001 Local-first architecture
Status: Accepted (operator-fixed)
Date: 2026-12-03

## Context
Single operator on a Windows 10 laptop; cost-sensitive; research tool.

## Decision
Run everything locally: engine process + SQLite + browser UI on 127.0.0.1. Engine independent of browser. No cloud/VPS.

## Alternatives considered
VPS hosting (always-on, but cost, secrets exposure, ops burden); cloud DB.

## Consequences
+ Low cost, privacy, simple. − Laptop sleep/reboots cause gaps (handled via gap detection, [Windows Runtime](../ARCHITECTURE/WINDOWS_RUNTIME.md)); availability limited; revisit VPS only via new ADR on measured need.
