# R127 project-lock ownership contract

## Decision

`control_plane.storage.project_lock` remains the single project transaction
boundary. The operating-system `flock` remains authoritative between processes.
A process-local registry adds one reentrant mutex and ownership depth per
resolved lock path:

- the outermost caller opens `controller.lock` and acquires `LOCK_EX`;
- a nested call from the owning thread increments depth without opening a
  second file description;
- another thread in the same process waits on the per-project mutex;
- another process waits on `flock`;
- only the outermost exit unlocks and closes the file description;
- after `fork`, the child discards inherited process-local ownership and must
  acquire its own `flock`.

This is deliberately not a thread-local bypass. The per-project `RLock`
serializes all threads in one process, and the file lock serializes processes.

## Confirmed failure

The observed deadlock was:

1. `WorkflowController.approve_pm_proposal` acquired `project_lock`.
2. `_apply_pm_proposal` called `workspace.retire_requirement`.
3. Retirement called `active_implementation_run`.
4. That called `reconcile_implementation_runs`.
5. Reconciliation opened the same `controller.lock` again and blocked in a
   second `flock(LOCK_EX)` issued by the same process.

The bounded regression runs the exact approval in a child process and fails
after five seconds instead of hanging the suite.

## Nested-acquisition audit

The audit covered every direct `project_lock` entry point under `src/` and the
callers that compose controller and workspace mutations.

| Area | Lock-owning entry points | Nested composition risk | Resolution |
| --- | --- | --- | --- |
| PM approval and application | proposal submission, approval, rejection, task-plan auto-application | approval applies retirement, requirement/task writes, reconciliation, and history helpers while the controller transaction is active | centralized same-thread nesting shares the outer transaction |
| Requirement retirement | controller retirement and `workspace.retire_requirement` | active-run validation reaches `reconcile_implementation_runs` | confirmed path uses the outer lock without a second `flock` |
| Implementation claims and evidence | claim, recovery, evidence recording, partial reconciliation | controller methods call workspace run readers/writers and requirement/task persistence helpers | all same-project nested calls share one outer acquisition |
| Managed execution continuity | inspection, waiting/resume, launch, worker binding, terminal reconciliation | service-level continuity transactions call workspace helpers that also protect implementation-run state | process-local mutex plus depth preserves atomic composition |
| History and telemetry | locked history append plus public lock-owning append; telemetry and learning stores | higher-level transactions may emit or inspect state through helpers with their own lock boundary | nested calls cannot self-block; independent callers still serialize |
| Cross-project operations | all direct lock sites resolve a project-specific runtime lock path | a global reentrancy layer could unnecessarily serialize unrelated projects | registry keys use resolved per-project lock paths |

The audit also checked the explicit locked-helper conventions already present,
including `append_history_locked` and the `_lock_held` path for controller-run
registration. Those remain valid optimizations; correctness no longer depends
on every future caller manually choosing the locked variant.

## Invariants and failure matrix

| Condition | Required result | Evidence |
| --- | --- | --- |
| Same thread nests the same project three levels | one `LOCK_EX`, one `LOCK_UN`, no block | `test_same_thread_nesting_acquires_file_lock_once` |
| Another thread requests the same project | waits until outermost release | `test_same_project_threads_serialize_until_outermost_release` |
| Another thread requests another project | proceeds independently | `test_different_projects_remain_independent` |
| Nested body raises | depth and ownership clear; later thread acquires | `test_exception_releases_all_ownership_for_later_acquisition` |
| Child is forked while parent holds the lock | child resets inherited state and waits on its own `flock` | `test_forked_process_reacquires_real_file_lock` |
| Retirement proposal is approved | completes inside five seconds and persists one atomic retirement | `test_pm_retirement_is_read_only_until_exact_proposal_is_approved` |

## Compatibility and residual risk

Public controller APIs, file formats, lock-file locations, atomic writes,
idempotency keys, history semantics, and per-project exclusion do not change.
The registry retains a small lock-state object for each project path visited by
the process; it retains no open file descriptor after the outermost exit.

The contract assumes project mutations continue to use `project_lock`. Code
that writes governed state without that boundary remains outside this fix and
would be a separate defect.
