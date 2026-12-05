# R129 functionality-preservation map

| Existing requirement or behavior | Proposed web-app location or treatment | Preservation rule |
| --- | --- | --- |
| Existing deployment web application | Add `Operations / Local intelligence` beside the existing Deploy route | Do not replace or regress Deploy, recovery, preflight, logs or deployment history |
| Current Streamlit OS dashboard | No R129 UI changes | Streamlit remains untouched; migration needs a separate governed requirement |
| Workspace, project, inbox and new-project navigation | Reuse the deployment web app global header | Do not rename or remove existing destinations |
| Agents, Requirements, Delivery, Quality and Deploy navigation | Preserve all existing project destinations and add Operations | Local intelligence is not a replacement project workflow |
| R120 executor contracts | Display controller-projected tier eligibility and typed fallback reasons | UI cannot select a model, alter policy or manufacture an `ExecutionResult` |
| R120 deterministic-first and governed Codex escalation | Profile detail and no-ping-pong attempt rail | Local unavailability never removes deterministic/Codex recovery paths |
| R120 observation/shadow mode | Evidence sufficiency and shadow-evaluation sections | Technical availability or provider claims cannot authorize routing |
| R128 context package identity | Profile capability evidence binds the exact package ID, source set and policy/capability/privacy/compatibility fingerprints | Local evidence cannot cross project, repository, package, source, privacy or compatibility boundaries |
| Canonical requirement, task and approval truth | Controller-authoritative banner and read-only labels | Web app is a projection; it cannot approve, claim or mutate product state |
| Implementation claims and leases | Excluded from visible detail except bounded status | Never expose lease credentials or let profile controls affect a claim |
| Existing Operations evidence | New bounded Operations route using the same status language | Preserve existing agent/workflow/eval/quality evidence; do not fork truth |
| Installed Ollama and Qwen configuration from R120 | Detected profile row with exact runtime/model identity | Show availability separately from capability evidence and eligibility |
| Unavailable embedding/reranking profiles | Explicit unavailable rows | Do not download, install or silently omit missing profile classes |
| Hardware discovery | Derived observation in profile detail; admission remains not measured until observed | Machine-specific state is expiring, rebuildable and non-canonical; installed is not capacity-approved |
| Privacy and local-only service boundary | Local-loopback label and bounded metadata only | No prompts, hidden reasoning, credentials, tokens or raw private content |
| Resource pressure | Typed temporary-unavailable state | No workload starts when capacity is insufficient; no UI override |
| Model/runtime drift | Suspended state with old/new fingerprints | Preserve historical attribution; require a new comparable evidence window |
| Insufficient evidence | Default detected-Qwen state | Report `Not eligible`; never imply savings, readiness or quality |
| Fallback behavior | Concrete reason code and next governed tier | Record one reason; never oscillate back to a rejected local tier |
| Desktop accessibility | Semantic table/list structure, text-plus-color states and adjacent detail | Keyboard order follows matrix then detail; color is never the only signal |
| Mobile accessibility | Operable disclosure links and dedicated detail order | Preserve identity, eligibility, evidence and fallback before secondary metrics; keyboard focus and 44 px targets |

## Route and state coverage

The Task 458 concept set covers:

- `/operations/local-intelligence` desktop capability matrix and selected profile detail;
- `/operations/local-intelligence/states` validation fixtures for drift/suspension, resource pressure, runtime unavailable and insufficient evidence;
- mobile inventory and profile detail order;
- detected but evidence-insufficient Qwen profile;
- unavailable generation/code alternative, embedding and reranking boundaries;
- controller authority, local privacy, hardware observation, shadow evidence, routing eligibility and typed fallback;
- one-way no-ping-pong attempt history.

Empty evidence, stale observation, incompatible policy and telemetry-unavailable states reuse the same explicit-unavailable language. They must be deterministic fixtures in implementation and cannot render as an unexplained empty panel.
