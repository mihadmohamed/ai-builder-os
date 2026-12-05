# R130 hybrid execution graph architecture review

Status: reviewed for Task 467 mockup gate. This document is an implementation contract, not production routing authority.

## Decision

R130 extends the existing controller, task, implementation-claim and executor boundaries with one controller-owned, versioned execution graph. A graph is a derived runtime plan for one already-approved task; it is not a second task system and cannot create requirements, tasks, approvals, tools, permissions or repository scope.

The graph identity is bound to the project, requirement, task, approved proposal, implementation run, source hashes, context policy and capability fingerprint. The controller remains the only authority for claims, approvals, mutation commits and terminal reconciliation.

## Component boundaries

| Component | Responsibility | Explicit non-responsibility |
| --- | --- | --- |
| Graph compiler | Deterministically compile known approved work patterns; validate a bounded local decomposition envelope | Cannot approve scope or invent work |
| Graph contract | Version nodes, dependencies, inputs, outputs, risks, tools, schemas, validators, budgets, retries and escalation | Not canonical product truth |
| Node scheduler | Release dependency-ready nodes; bound read-only concurrency; calculate critical path | Cannot supersede task or implementation state |
| Context adapter | Assemble one R128 ContextPackage per node | Cannot widen privacy or context policy |
| Executor adapter | Present an eligible node to R120/R129 selection and collect typed output evidence | Executors cannot mutate graph scope or authority |
| Node validator | Treat every model output as untrusted; check schema, grounding, tools, tests and safety | A successful call is not accepted without validation |
| Checkpoint store | Persist privacy-safe, content-addressed validated outputs and compatibility fingerprints | Not canonical truth; never stores prompts, secrets or hidden reasoning |
| Mutation lane | Serialize repository, canonical-state, approval-bound and external-action nodes | Cannot run without current controller authority and idempotency identity |
| Reconciler | Revalidate authority and commit one terminal graph outcome to the existing implementation run | Cannot rewrite history or create a second terminal outcome |
| Projection API | Expose privacy-safe graph, node, checkpoint, escalation, cost and failure-boundary views | Read-only; no routing, retry or approval bypass controls |

## Data flow

1. The controller verifies the approved requirement, task plan and implementation claim.
2. The compiler emits a sealed graph whose nodes cannot exceed that scope.
3. Each ready node receives a bounded R128 context package and R129 capability evidence.
4. Read-only independent nodes may run concurrently within resource and context budgets.
5. Every output passes node-specific validation before becoming a checkpoint.
6. A failed or insufficient node alone may escalate; completed compatible siblings remain reusable.
7. Mutation and approval-bound nodes enter a serialized controller lane and wait when authority is absent.
8. On restart, compatible checkpoints are revalidated against sources, policy, dependencies, privacy and validator versions.
9. The reconciler records one terminal outcome through the existing implementation-evidence path.

## Invariants

- One graph belongs to one approved task and one controller execution identity.
- The compiler cannot authorize new nodes beyond approved scope.
- Cycles, dangling dependencies, incomplete outputs and unsupported mutation ordering fail closed.
- Only independent read-only nodes run concurrently.
- Every mutation has an idempotency identity and at most one controller receipt.
- Approval waits and executor waits are not failures.
- A validated checkpoint is reusable only after compatibility revalidation.
- Escalation is monotonic; self-escalation, same-tier loops and tier ping-pong are rejected.
- Terminal reconciliation is exact-once and cannot bypass `record_implementation_evidence`.
- Runtime graph state is rebuildable and never outranks requirements, tasks or append-only history.

## Failure and recovery boundaries

| Condition | Required behavior |
| --- | --- |
| Stale source, policy, dependency or validator fingerprint | Invalidate the affected checkpoint and necessary dependents; preserve unrelated valid nodes |
| Invalid model output | Reject it before checkpointing; escalate only that node with minimum necessary context |
| Process interruption or allowance wait | Resume from revalidated checkpoints; do not repeat compatible completed nodes |
| Ambiguous lineage or conflicting terminal evidence | Block reconciliation and require governed inspection |
| Approval absent | Hold the mutation lane; no executor is eligible to proceed |
| Partial mutation write | Recover from the controller receipt/idempotency identity; never blindly replay |
| Resource exhaustion | Wait or select another eligible tier without relaxing validation or authority |

## Adoption boundary

Initial delivery is observation-gated. Task 474 must compare representative compatible workflows and record adopt, reject or inconclusive evidence before production graph routing changes. Deployment, publication, API-backed execution and external actions remain separately governed.
