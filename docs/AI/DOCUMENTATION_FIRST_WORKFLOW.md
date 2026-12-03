# Documentation-First Workflow
Status: DRAFT (Phase 0)

1. Need identified → find governing doc(s).
2. If behavior changes or is undefined: update/add doc (and ADR if architectural; Open Decision if policy needs operator input) **before** code.
3. Docs reviewed (operator for policy; reviewer for technical).
4. Implementation follows docs; tests encode doc requirements (FR/NFR/INV/RS IDs referenced in test names).
5. Same PR updates docs if implementation reveals necessary doc changes (never silently diverge).
6. Link checks and doc consistency checks run in CI (Phase 1).
7. PROVISIONAL values stay marked until operator approves; approvals recorded in a dated decision record.
