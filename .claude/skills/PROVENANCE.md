# Vendored agent skills
Reviewed 2026-12-03 (markdown read for injection, network, secret and destructive instructions). Operator approved integration in session.
| Source | Commit | License | Taken | Not taken |
|---|---|---|---|---|
| github.com/DietrichGebert/ponytail | ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10 | MIT | skills: ponytail, ponytail-review, ponytail-audit, ponytail-debt | hooks/*.js (executes code every prompt), band/statusline, ponytail-help/gain (depend on hooks) |
| github.com/mattpocock/skills | 793bb190af8077b579b3d0e1b6dcfc5f41c21f6f | MIT | engineering: tdd, code-review, diagnosing-bugs, codebase-design, domain-modeling, prototype (renamed mp-*) | issue-tracker skills (to-spec, to-tickets, triage, wayfinder), git-guardrails (blocks git push; conflicts with workflow), TS-only setup skills |
Rules: AGENTS.md and docs/AI/ override any skill text. Update only by re-review of a new pinned commit.
