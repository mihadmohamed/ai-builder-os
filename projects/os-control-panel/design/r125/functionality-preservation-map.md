# R125 functionality-preservation map

The mockup extends the existing Delivery/implementation-run experience without removing current behavior or moving controller authority into the UI.

| Required or existing behavior | Desktop location | Mobile location | Preservation rule |
| --- | --- | --- | --- |
| Existing workspace/project navigation | Left navigation and breadcrumb | Header, breadcrumb, bottom navigation | Preserve current destinations, selection state, and project scope. |
| Existing Delivery run list | `Recent runs` table | Runs navigation and detail entry | Keep run selection, status, timestamps, summaries, and outcome inspection. |
| Existing running progress | Attempt lifecycle | Compact lifecycle rail | Continue showing queued/running progress without claiming precise percent complete. |
| Existing waiting state | Lifecycle plus selected status detail | `Waiting automatically` detail | Preserve current waiting semantics while adding typed classification and retry evidence. |
| Existing retry/refresh behavior | Controller action row | Full-width action controls | Route through controller gates; no browser-side launch or force bypass. |
| Existing terminal outcome | Recent runs and run detail | Run detail/outcome | Preserve success/failure summaries and evidence links; terminal evidence always wins. |
| Automatic executor waiting | Selected amber lifecycle state | Waiting status pill and rail | Show non-terminal state, expected retry, availability, and absence of live worker/terminal evidence. |
| Retry-after enforcement | Disabled `Resume now` helper | Disabled action plus helper | Never imply that force can bypass retry-after, availability, approval, or CAS. |
| Exact-once recovery safety | Right-side safety checks | Expanded safety section | Show canonical revalidation, terminal absence, fresh authority, and lock readiness. |
| Needs inspection | Recent-run status/detail route | Full inspection screen | Keep it non-terminal and authority-free; possible substantive work disables blind replay. |
| Fresh authorization | Recent-run status and governed action | Available outcome/detail route | Require the exact sealed recovery decision; never reuse an expired or revoked credential. |
| Failed implementation | Distinct recent-run status/detail | Outcome detail | Do not relabel genuine implementation/test/validation/config/policy failures as temporary unavailability. |
| Worker infrastructure failure | Distinct recent-run status/detail | Available outcome/detail | Separate pre-work import/startup/bind failure from product implementation failure. |
| Resumed attempt lineage | Lifecycle and attempt facts | Attempt facts and lifecycle | Show the new attempt/version and its relation to the waiting attempt without duplicate execution. |
| App Server status | Facts and safety detail | Facts table | Show only supported capability/availability evidence; no listener, account detail, or protocol frames. |
| Safe classification evidence | Typed fact rows | Facts table | Preserve category, safe code, source, stage, retryability, and bounded summary only. |
| Safe diagnostic events | Bounded dark viewer | Collapsed bounded section | Retain finite, redacted events; never show raw prompts, output, secrets, identities, or paths. |
| Supervisor health/version | Summary and detail route | `Supervisor & compatibility` | Show source/config/policy/schema/CLI versions and drift without giving UI independent authority. |
| Known-defect recovery | Governed inspection/recovery detail | Governed outcome route | Require exact allowlisted historical evidence and authorization; no general reopen button. |
| R119/R116 legacy visibility | Historical run detail | Historical run detail | Keep immutable regression/non-authoritative records inspectable and never auto-launch them. |
| Existing approvals | Exact recovery confirmation route | Exact recovery confirmation route | Preserve native/controller approval boundaries; ordinary buttons are not approval. |
| Existing canonical evidence | Run outcome/evidence section | Run outcome/evidence section | UI is a projection; it never edits product history or runtime JSON directly. |
| Accessibility | Semantic sections, focusable controls, status text plus color | Linear reading order and 44 px targets | Preserve keyboard access, screen-reader labels, contrast, and reduced motion. |

## State-to-action matrix

| State | Refresh availability | Automatic resume | Manual resume | Evidence review | Fresh authorization | Terminal action |
| --- | --- | --- | --- | --- | --- | --- |
| Running | Read-only | No | No | Yes | No | No |
| Waiting automatically | Yes | When due and gates pass | Refresh only; no force bypass | Yes | Acquired by controller during resume | No |
| Needs inspection | Optional bounded refresh | No | No | Required | Only through exact governed recovery | No |
| Needs fresh authorization | Optional bounded refresh | No | No | Required | Exact confirmation required | No |
| Failed implementation | No | No | No | Yes | Not through R125 recovery | Inspect/close through existing workflow |
| Worker infrastructure failure | Yes when retryable | Only after bounded policy/gates | Controller-mediated only | Yes | Fresh authority if a retry is eligible | Typed infrastructure outcome |
| Resumed | Read-only | Already completed | No | Yes | Already validated | No |
| Completed | No | No | No | Yes | No | Existing completed outcome |

## Fidelity checks for Task 434

- Compare the selected Delivery page, run detail, lifecycle, fact rows, state language, actions, safety/inspection panels, recent runs, diagnostics, supervisor evidence, and mobile ordering against the approved renders.
- Verify every row in this map remains reachable and controller-backed.
- Verify `Waiting automatically`, `Needs inspection`, `Needs fresh authorization`, `Failed implementation`, and `Worker infrastructure failure` remain visually and semantically distinct.
- Verify unavailable actions explain why they cannot run.
- Verify no duplicate classification, gating, CAS, recovery, or approval logic exists in the Streamlit layer.
- Verify no sensitive field or unbounded executor content reaches rendered markup, logs, snapshots, or test fixtures.
