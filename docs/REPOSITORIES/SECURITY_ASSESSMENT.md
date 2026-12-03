# Repository Security Assessment
Status: DRAFT (Phase 0)

Checklist (record Pass/Fail/Unknown; Unknown ≠ Pass):
- [ ] Canonical source verified (owner, URL, not a typosquat/fork)
- [ ] Maintainer reputation/activity; commit & release history
- [ ] Open security advisories / CVEs (OSV, GitHub advisories)
- [ ] Install/build scripts reviewed (postinstall, setup.py, binaries)
- [ ] Network, filesystem, subprocess behavior reviewed
- [ ] Transitive dependency tree size and risk
- [ ] Release artifacts verifiable (signatures/hashes/provenance)
- [ ] Code reviewed at depth proportional to privilege (agent skills/prompts: read fully — they influence agent behavior and can contain malicious instructions)
- [ ] Sandbox trial in isolated environment (no secrets) before any install
- [ ] Pin to commit SHA / hashed release

**Agent skills/prompt repos** are a prompt-injection surface: install only after full read; never auto-update; pin commit.
