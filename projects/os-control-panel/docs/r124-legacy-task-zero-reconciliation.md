# R124 legacy Task 0 reconciliation contract

## Scope and authority

The deterministic controller is the only mutation authority. Streamlit remains a passive projection and does not expose a general task-maintenance form. The MCP surface provides read-only inspection/exact-action description and one canonical product change:

- `inspect_legacy_task_zero`
- `describe_legacy_task_zero_reconciliation`
- `reconcile_legacy_task_zero`

The mutation is classified `canonical_product_change`. The MCP boundary renders the exact sealed descriptor through native Product Director elicitation, including the reason, attributable evidence IDs, `TODO -> RETIRED` transition, preservation boundary, full source hashes, and full seal. It changes nothing on rejection, cancellation, malformed input, stale state, or unavailable elicitation. The controller verifies the same seal immediately before mutation and derives the actor from the approved MCP path; a caller-supplied actor is not accepted as human authority. It does not use the OpenAI API, Agents SDK, model output, deployment, publication, or external state.

## Verified legacy predicate

A record is eligible only when all checks pass under the project lock:

1. Exactly one Task 0 exists and it remains the first task.
2. Its status is `TODO`; `IN_PROGRESS` is treated as genuine active work.
3. Its title, validation type, R0 link, exact goal/requirements/validation sections, bounded bullet-only output, and optional historical Task Rules match the allowlisted scaffold shape; marker-containing near matches are rejected.
4. R0 is absent from canonical requirements; known or mixed requirement links are rejected.
5. At least one positive-number delivery task exists and no positive-number task is `TODO` or `IN_PROGRESS`.
6. Every canonical requirement is terminal (`DONE` or `RETIRED`).
7. Canonical history contains attributable completed or superseding delivery evidence for a known terminal requirement.
8. The caller supplies the exact Task 0 identity, current requirements/tasks hashes, a bounded privacy-safe reason, recognized evidence event IDs, and payload-bound idempotency key; the accepted native Product Director decision supplies the actor boundary and seal.

The legacy parser accepts the old missing-`Type:` block and records that omission. Saving the task document does not insert a type line, so the original shape remains lossless.

## Transition and preservation

The sole permitted transition is `Task 0: TODO -> RETIRED`. `RETIRED` is the existing terminal representation and is excluded from executable-task and pending-task projections.

The controller changes only the exact `TODO` token on Task 0's single status line. It does not re-render the task document, and a byte-for-byte assertion proves that replacing `RETIRED` with `TODO` reconstructs the original file. It preserves:

- task number and order
- title
- explicit or implicit type representation
- requirement links
- complete body
- all earlier canonical history

The controller appends one `legacy_task_zero_reconciled` event containing the native approval seal, actor, stable identity hash, bounded reason, evidence IDs and projection hash, before/after status, preserved links, source hashes, payload hash, and idempotency key. It does not store evidence bodies, raw logs, lease material, credentials, private paths, or hidden reasoning.

## Idempotency and failure behavior

An exact replay returns the original event without another task or history write, including concurrent calls serialized under the project lock. Reusing the key with different input or colliding with any other history event fails closed. Stale hashes, changed identity, missing or unrecognized evidence, arbitrary zero-number content, known links, genuine active work, unsupported statuses, duplicate Task 0 records, or malformed inputs fail before mutation.

The controller writes a private `PREPARED` transaction record before the atomic status-only task replacement. The record binds the full payload, seal, recomputed before/after text hashes, exact status-only transform, recognized evidence projection and hash, history-event hash, and idempotency identity. It then atomically replaces the append-only JSONL file with its prior complete contents plus one event and marks the transaction `COMMITTED`, so a failed write cannot leave a torn final JSON line. A failure with no matching durable event restores the exact prior task bytes. If append reports an error after the exact event became durable, reconciliation converges to the retired task plus the single history event instead of rolling canonical state backward. Interrupted recovery rechecks the current requirements hash and attributable evidence projection and validates every stored artifact before any write; corrupt, torn, or drifted private or canonical state fails closed.

Ordinary PM task changes and implementation evidence retain their existing positive-number requirement. R124 does not create a general completion, deletion, relinking, or renumbering path.

## Acceptance and functionality preservation map

| Required behavior | Deterministic evidence |
| --- | --- |
| Detect the legacy record | Read-only inspection returns identity, source hashes, eligibility, blockers, and recognized evidence metadata. |
| Preserve the original record | Reloaded Task 0 differs only by `TODO -> RETIRED`; missing `Type:` remains missing. |
| Remove the false action | Existing next-action routing ignores the retired record and becomes idle/decision-ready when no real work remains. |
| Preserve normal delivery | Positive tasks, known requirement links, PM proposals, implementation claims/evidence, and one-active-requirement behavior are unchanged. |
| Audit the decision | One privacy-safe history event binds actor, reason, evidence, source state, identity, and idempotency. |
| Reject forbidden paths | Focused tests assert unchanged task/history bytes for stale source and unrecognized evidence, plus ineligible known-link, active-work, arbitrary-zero, and direct-completion cases. |

## Verified post-reset managed resume

R124 also provides a narrowly bounded way to resume one managed implementation before its recorded retry time after the user has applied an available Codex usage reset. The read-only descriptor seals the exact waiting run, claimed request, approved requirement lineage, attempt, retry time, task fingerprints, and canonical source hashes. Execution requires the exact native Product Director approval and a fresh supported App Server check showing available capacity with no blocking usage window.

Under the project lock, the controller revalidates the sealed lineage, hashes, task scope, request ownership, safe waiting classification, absence of a live worker, and absence of a competing logical run. It advances the same run by exactly one attempt, clears the obsolete retry time, records bounded availability evidence, and hands launch to the existing compare-and-swap executor path. Rejection, cancellation, unavailable capacity, stale state, or failed locked revalidation performs no mutation. A private `PREPARED`/`COMMITTED` transaction and one privacy-safe idempotent history event converge interrupted retries without duplicate launches. Reset credits, credentials, raw App Server responses, private paths, and lease material are never persisted in canonical history.

No new Streamlit route, navigation item, card, button, form, or mockup is needed. Existing project cards, current-state panels, Requirements metrics, and Delivery metrics simply stop counting the retired legacy record while canonical inspection remains available.
