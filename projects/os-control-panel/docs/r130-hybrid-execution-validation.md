# R130 hybrid execution graph validation

## Scope

R130 introduces a deterministic, bounded execution-graph contract for approved work. It does not replace the controller, widen an implementation lease, authorize a mutation, or infer product approval. Graph projections exposed to the web application are controller-authoritative and read-only.

## Implementation map

| Capability | Implementation | Verification |
| --- | --- | --- |
| Deterministic graph compilation | `src/execution_graph.py` (`compile_known_pattern`) | Stable graph identity and fingerprint; cycle, duplicate, dangling and authority validation |
| Evidence-qualified local decomposition | `accept_bounded_decomposition` | Exact identity lineage and all qualification flags required |
| Durable checkpoints | `CheckpointStore` | Atomic replacement, process-safe serialization, exact compatibility, namespace quarantine and sensitive-field rejection |
| Dependency-aware scheduling | `GraphScheduler` | Bounded read-only batches, one serialized mutation lane, approval wait and dependent failure blocking |
| Governed routing | `HybridNodeRouter` | Existing execution-manager policy and capability boundary retained; invalid output waits rather than mutates |
| Durable recovery | `GraphRuntimeStore` | Corrupt stores fail closed; mutation receipts and terminal reconciliation are exact-once and conflict-detecting |
| Economics evidence | `compare_graph_economics` | Quality gates and comparable sample threshold; unavailable cost evidence remains inconclusive |
| Web observability | `deployment-console/src/ExecutionGraphsView.tsx` | Desktop and mobile topology/detail states, exceptions view, bounded projection only |

## Preservation boundary

- Canonical requirements, tasks, approvals, leases and history remain owned by the existing controller.
- Existing deterministic, local and Codex routing tiers remain unchanged.
- Existing deployment and local-intelligence routes remain available.
- Checkpoints store only validated, privacy-safe summaries. Raw prompts, hidden reasoning, credentials and lease tokens are rejected.
- The web workspace cannot schedule, approve, retry or mutate work.

## Economics and adoption decision

The deterministic fixture demonstrates that compatible checkpoint reuse can reduce repeated nodes and Codex-routed nodes without weakening validation. That is mechanism evidence, not production savings evidence.

Adoption status: **INCONCLUSIVE / observation-only**.

Rationale: there are not yet three comparable successful production outcomes and representative cost telemetry is unavailable. Automatic routing or broad rollout must remain disabled until measured quality passes and like-for-like cost, latency and rework evidence meets the governed adoption threshold.
