# R136 terminal routing contract

Authorization: proposal `91f5cddf-ff11-4a36-9b5d-df9838413258`, revision 1; Tasks 479–481.

The authoritative minimal proof is an exact, namespace-scoped completed diagnosis
request, immutable diagnosis-to-signal identity, capability/project match, and the
signal's controller-owned irreversible terminal state. A resolved signal consumes
its recommendation. A dismissed signal supersedes it. Exact terminal experiments
refine resolved outcomes to satisfied, including inconclusive outcomes: satisfaction
of the workflow path asserts neither successful adoption nor product delivery.
Conflicting unfinished experiments require inspection. Missing or multiply matching
identities require inspection, never another specialist request.

## Historical reproduction

Origin request `cbbd8a13-0ed6-4189-a135-492679a67d89` binds
`diagnosis-r116-taskplan-latency-v1` to `signal-780f8b616aa2dd7e4beb` in
`operational`, capability `pm.task_plan`. The signal is resolved and its exact
experiment `experiment-r116-taskplan-target-aware-v1` is inconclusive. The committed
fixture retains those actual typed fields. Expected projection: satisfied.

Historical Architect request `6382e7d8-baef-40fc-ac99-1105f7afd03d`, R116 proposal
`bc89d113-70f3-4f78-832f-fab821e61a40` revision 2, and completed Tasks 403–409
explain the delivery history. R126 proposal `c76d6def-0174-4de2-933b-ea686594e279`
revision 1 and Tasks 444–447 subsequently delivered evidence-retention corrections.
Their titles, summaries and chronological proximity are not identity links.
Neither R126 completion nor a prose assertion is used to synthesize a missing
relationship. Terminal signal authority already proves this review is consumed.
Existing proposal, requirement, task and implementation evidence remains unchanged.

## New reviews

`create_codex_work_request` accepts optional `diagnosis_request_id`. The controller
derives the diagnosis, signal, namespace and capability identities from exactly one
completed origin and checks the governed role. Callers cannot supply arbitrary
review payloads. Logical identity is the origin request, independent of caller
idempotency keys. Concurrent creation returns the same review. A completed review
routes to PM disposition rather than repeating the specialist. Resolution of its
signal suppresses queued and completed review recommendations; direct claims also
reject stale reviews. Legacy prose-only reviews cannot be backfilled by guessing.
Use this typed argument for future diagnosis reviews.

## Precedence and failure boundaries

Pending sealed proposals remain first. Eligible queued work and managed inspection
retain their precedence. A terminal typed review is removed from the actionable
queue projection without modifying the stored request. Active requirement/blocker
handling precedes diagnosis advice. Only with no active requirement are completed
diagnoses considered. Terminal paths are skipped, unresolved paths retain the
governed role, and ambiguous paths request Product Director inspection. Existing
orchestrator guidance then reports eligible product work, backlog-only state or
idle. Retirement remains terminal non-delivery history, never new authorization.

Canonical approval status, requirement completion, task completion and implementation
evidence retain their existing controller rules. This feature does not promote a
proposal, complete a requirement, mark a task done, or grant implementation authority.
Stale source hashes remain subject to the existing claim and proposal checks.

The full next-action read and review creation run under the existing reentrant
cross-process project lock. The projection writes no runtime state or history.
Replay, a crash during a read, and concurrent reads therefore require no journal
repair and create no diagnoses, requests, proposals or evidence noise. Source
changes after a read are rechecked when claiming a typed review. Ambiguity never
becomes completion, adoption or automatic replay.

## Validation evidence

- 181 focused tests passed: controller, terminal lineage, MCP bridge, PM contract,
  PM evidence/guardrails/behavioral evals, system learning, project lock and retirement.
- Exact live historical diagnosis projection returned `satisfied` from a fresh
  source-loaded controller. R136 retained active-requirement precedence.
- Compileall, project structure, diff whitespace and bounded public-artifact privacy
  checks passed. No API-backed workflow, deployment or publication was invoked.
- Full unit discovery ran 765 tests: 749 passed, with 8 failures and 8 errors outside
  the focused checks. These concern hosted learning expectations, learning navigation,
  registry-less `tmp-project` fixtures, implementation fixtures lacking task numbers,
  and a workspace test assuming the real backlog is empty. They remain unresolved;
  this change does not claim a clean full-repository test result.
- One existing terminal-history unit test lacked a valid canonical requirements
  header. It now initializes the same valid canonical fixture used by neighboring
  tests; its immutable completion/drift/idempotency assertions are unchanged.

No source history was rewritten. The initial failed managed R136 queue attempt was
closed through the controller, allowing its normal reconciliation to release stale
ownership; a fresh interactive claim then bounded these edits.
