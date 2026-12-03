# Repository Evaluation Methodology
Status: DRAFT (Phase 0)

External repositories are **references or candidates, never automatic dependencies**.

## Statuses
CANDIDATE → UNDER REVIEW → APPROVED → INTEGRATED; or REFERENCE ONLY, REJECTED, DEPRECATED.

## Review dimensions (all required before APPROVED)
1. **Need**: concrete problem it solves; alternative of writing ≤ ~100 lines ourselves.
2. **Technical**: fit with stack/boundaries, API stability, quality, tests, docs, Windows 10 support.
3. **Security**: see [Security Assessment](SECURITY_ASSESSMENT.md) (maintainers, install scripts, network/file access, vuln history, dependencies).
4. **License**: [License Compatibility](LICENSE_COMPATIBILITY.md).
5. **Compatibility**: Python/Node versions, platform, pinned deps conflicts.
6. **Complexity/maintenance**: dependency count, release cadence, bus factor, last commit; one-developer burden.
7. **Verification of identity**: canonical repo/owner confirmed (name-squatting and forks are common).
Outcome recorded in registry with date, reviewer, evidence links; re-review annually or on major version change.

Process for integration: [Integration Approval](INTEGRATION_APPROVAL.md).
