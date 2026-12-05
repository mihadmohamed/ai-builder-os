# R140 task parsing and supervisor repair

Validated 2026-10-24. Source fingerprint:
`7198722492864c5b13a1aac276726a2e613942a755639ed5b5b79d64f5a17c0d`.

Task parsing now bounds each record by its heading, parses only leading metadata,
retains unknown terminal metadata explicitly, and rejects malformed active work.
Unchanged source slices round-trip verbatim; private raw snapshots are excluded
from dataclass serialization. Historical terminal duplicate IDs remain visible
with diagnostics; duplicate actionable IDs fail closed.

Supervisor reconciliation attributes failures to projects and suppresses launches
for failed projects while continuing healthy projects. No deployment is replayed.

Verification:

- Compatibility regressions: 12 passed.
- Legacy reconciliation regressions: 12 passed.
- Supervisor packaging regressions: 8 passed.
- Controller tests: 60 passed.
- Workspace tests: 272 of 274 passed. Two learning-navigation assertions fail
  outside this repair (Trace grading hierarchy and Evals recommendation).
- Independent read-only QA passed, including the whitespace-only title regression.
- Clean-process supervisor imports and managed-worker source contract validated.
- Read-only checks preserved exact bytes for ten registered task documents,
  including all 17 ParentMate records. ParentMate source SHA256:
  `719c07f06423440d0c2f16f7c5164290d1f66db21a38eff5ca59ed555ff24b02`.
- Wright Sparks has noninteger historical headings such as Task R1.1. These now
  fail closed with project/task identity instead of being silently omitted.
  Its source was not changed; any reconciliation needs separate authorization.

Operational verification completed after separate Product Director approval
(intent event `daaa4d78-786a-4fec-959d-e1f4b4ae552e`). Revalidation matched the
fingerprint above. The reload command's initial bootstrap returned EIO; retrying
the same LaunchAgent bootstrap succeeded. LaunchAgent
`com.openai.ai-builder-os.execution-supervisor` runs as PID 77193, process start
2026-10-24T10:11:35.919509Z.

Live cycles at 10:11:37.141577Z and 10:12:38.253199Z each processed 11 projects
using the approved fingerprint. Neither reported the ParentMate warning or a
source mismatch. Both reported the expected project-attributed Wright Sparks
Task R1.1 diagnostic and continued healthy processing. Both recorded zero
launches, resumed runs and launch failures. Hearth R8 deployment was not replayed.
This completes Task 507's live verification.
