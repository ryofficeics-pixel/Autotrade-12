# ADR-0002 Modular monolith
Status: Accepted
Date: 2026-12-03

## Context
One developer; need clear boundaries without distributed-system cost.

## Decision
Single engine process with enforced module boundaries ([Boundaries](../ARCHITECTURE/MODULE_BOUNDARIES.md)); backtests in separate short-lived worker.

## Alternatives considered
Microservices (ops overhead, failure modes); unstructured script collection (no boundaries).

## Consequences
+ Simple deployment/debugging. − Discipline needed to keep boundaries; enforce via import rules/CI.
