# Integration Approval Process
Status: DRAFT (Phase 0)

1. **Request**: PR/issue with registry entry (need, alternatives, scope).
2. **Evaluation**: complete [methodology](EVALUATION_METHODOLOGY.md) dimensions; security + license assessments attached.
3. **Spike (optional)**: isolated branch/sandbox trial; no secrets; results recorded.
4. **Decision**: operator marks APPROVED (with pin: version/commit + hashes) or REJECTED/REFERENCE ONLY; ADR if it shapes architecture.
5. **Integration PR**: minimal footprint, wrapped behind our module boundary (replaceable), tests, lockfile updates, docs.
6. **Status → INTEGRATED** on merge; registry updated.
7. **Ongoing**: scans, update review, deprecation path.
Agents cannot approve integrations. Unapproved dependencies fail CI (allowlist check, Phase 1).
