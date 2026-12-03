# License Compatibility
Status: DRAFT (Phase 0). Project's own license is an **open decision** ([OD-01](../OPEN_DECISIONS.md)); until decided, treat the project as private/all-rights-reserved and avoid copyleft code in the runtime path.

| License family | Policy |
|---|---|
| MIT, BSD, Apache-2.0, ISC, public domain | OK as dependency after review |
| MPL-2.0 | OK as unmodified dependency; file-level copyleft noted |
| LGPL | dependency via dynamic use only; review |
| GPL / AGPL | **do not link or copy** into the runtime; reference/research only unless operator + ADR |
| Commons Clause / source-available / non-commercial | REFERENCE ONLY unless operator accepts terms |
| No license | all rights reserved ⇒ **REFERENCE ONLY** (no copying) |
| Docs/prompts/skills (CC or custom) | check terms before copying text; paraphrase concepts instead |

Rules: record license + SPDX id in registry at review; check transitive licenses; re-check on upgrades; do not copy code snippets from unlicensed or incompatible sources.
