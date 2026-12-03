# ADR-0008 Technology stack
Status: Proposed — needs operator confirmation
Date: 2026-12-03

## Context
Stack proposed by operator for evaluation.

## Decision
Python 3.12 + FastAPI + SQLite(WAL) + REST; React + TypeScript for UI; Tailwind optional; WebSocket/SSE decided in Phase 3 by need; no Docker/Redis/K8s/VPS/microservices. Evaluation: [Tech Stack](../ARCHITECTURE/TECH_STACK_EVALUATION.md).

## Alternatives considered
Node full-stack; Postgres; Rust core.

## Consequences
+ Fits quant ecosystem and one-dev maintainability. − Two toolchains (Python+Node); mitigated by building UI statically.
