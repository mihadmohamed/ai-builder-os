# R130 functionality-preservation map

The mockups simplify presentation but do not remove or relocate controller authority. The production surface belongs in `deployment-console`; the legacy Streamlit dashboard is not extended.

| Approved intent or existing behavior | Mockup route/state | Preservation rule |
| --- | --- | --- |
| One authoritative workflow outcome | Execution graphs overview; terminal timeline | Graph status is a projection of the existing task and implementation run, never a second outcome |
| Existing Operations navigation | Both desktop routes and mobile overview | Keep the two-level desktop header, Operations selection and mobile project breadcrumb |
| R128 context-package identity and bounded context | Node detail: Inputs/Lineage | Show package identity, bytes and compatibility only; never expose private source bodies |
| R129 capability evidence and fallback reasons | Node detail: Executor decision, Attempts, Escalation | Show eligibility and concrete reason; never imply technical availability authorizes routing |
| Controller implementation claims and leases | Lineage and authority banner | Show privacy-safe identity/status only; never reveal lease tokens or add lease controls |
| Product and external-action approvals | Waiting for approval exception; mutation lane | Preserve the existing approval workflow; the graph workspace has no approve/bypass control |
| Exact project-lock mutation serialization | Approval-held node; reconciliation rail | Mutation nodes remain serialized under controller ownership |
| Content-addressed reuse | Overview checkpoint labels; Stale checkpoint exception | Reuse is visible only after compatibility validation; stale content is recomputed |
| Completed sibling preservation | Partial failure exception | Validated siblings remain available while the failed node and dependents are isolated |
| No-ping-pong executor routing | Node Attempts/Escalation | Attempt chain is monotonic and shows the typed escalation reason |
| Waiting is not failure | Running, waiting escalation, awaiting approval and blocked states | Distinguish every non-terminal state explicitly |
| Exact-once terminal reconciliation | Exception route reconciliation rail | Verify graph, checkpoints and mutation receipt before one terminal commit; duplicate replay is a no-op |
| Privacy and secret boundaries | All routes | Never expose prompts, hidden reasoning, credentials, lease tokens or unrestricted outputs |
| Existing deployment-console accessibility and responsive behavior | Desktop and mobile concepts | Reuse navigation, focus, typography and responsive conventions; no horizontal mobile overflow |
| Read-only operator projection | Authority banners and notes | Filters, selection and tabs are local inspection interactions; no execution mutation is available |

## Route and state coverage

- `/operations/execution-graphs`: overview, filtering, selected node, dependency graph/table, critical path and timeline.
- `/operations/execution-graphs/:graphId/nodes/:nodeId`: selected node lineage, inputs, executor decision, validation, attempts, checkpoint and escalation.
- `/operations/execution-graphs/exception-states`: stale checkpoint, partial failure, waiting approval and ambiguous recovery fixtures.
- Mobile overview: compact dependency timeline with selected node and read-only authority note.
- Mobile detail: selected node lineage, executor decision, checkpoint, validation, escalation and governed fallback.

## Explicitly absent controls

The mockups intentionally contain no route-enable, retry, approve, reject, mutate, publish, deploy, model-download, permission or API-mode controls. Those actions remain in their existing governed workflows.
