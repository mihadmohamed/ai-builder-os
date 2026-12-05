# R129 local-intelligence architecture

## Decision

R129 extends the existing deployment web application with a read-only `Operations / Local intelligence` route. It does not add a Streamlit surface. The deployment web app becomes the first host for the longer-term OS dashboard web migration, while the existing Streamlit dashboard remains unchanged until separately governed migration work exists.

The deterministic controller remains the only authority for profile identity, evidence windows, capability eligibility, suspension, routing decisions and fallback history. The web application consumes a privacy-safe projection and cannot download, load, unload, promote, suspend, route or approve a profile.

## Available-local-profile boundary

Task 458 inspected only current compatible local availability on 11 October 2026:

- host: Apple M4, arm64, 16 GB unified memory, 10 logical CPUs;
- runtime: Ollama 0.34.0 reachable only at `127.0.0.1:11434`;
- installed model: `qwen3.5:9b-q4_K_M`, local model ID prefix `6488c96fa5fa`, 6.6 GB;
- loaded models at inspection: none;
- `llama-server`, `llama-cli`, llamafile, MLX LM server, LM Studio CLI and vLLM: unavailable;
- compatible local embedding and reranking profiles: unavailable.

These observations are derived machine state, not canonical product truth. They expire, may drift and must be rediscovered. The initial profile is technically available but **not route-eligible** because R129 has not yet produced comparable successful-outcome evidence. No download-dependent profile is selected as a baseline.

## Identity and versioning

A profile identity binds provider, runtime and version, model name and immutable digest, quantisation, context bounds, schema/tool declarations, privacy class and hardware requirements. A capability evidence identity additionally binds the exact R128 `ContextPackage` identity; project and repository namespace; ordered source-set hashes; selection-policy, capability, privacy and compatibility fingerprints; task type; capability-policy version; evaluator version; evidence window; and applicable risk/tool/permission ceiling.

Changing any identity-bearing field creates a new evidence boundary. Historical results remain attributable but cannot be silently pooled. A provider label or model size is never evidence of task capability.

## Authority and trust

1. Canonical requirements, tasks, approvals and controller history remain authoritative.
2. R120 `ExecutionRequest`, `ExecutionResult`, executor and manager contracts remain the routing boundary.
3. R128 context-package identity and privacy namespace remain mandatory inputs to any local execution.
4. Hardware/runtime observations are derived, rebuildable and time-bounded.
5. Model output is untrusted; only deterministic validators, tests and controller-owned evidence can establish an outcome.
6. The UI is a projection of controller evidence, not a second policy engine.

## Capability taxonomy

Initial bounded task capabilities are structured extraction, requirement transformation, summarisation, repository exploration, failure classification, review and bounded editing. Each capability declares allowed tools, schema, context ceiling, privacy class, risk ceiling and fallback path. Generation, code, embedding and reranking are profile classes, not permissions.

The controller owns a versioned mapping from that taxonomy to the existing R120 `TaskType` plus `required_capabilities` contract. Extraction, requirement transformation and schema-bounded summarisation map to `TRANSFORM`; failure classification maps to `CLASSIFICATION`; evidence-grounded review maps to `REVIEW`. Repository exploration and bounded editing remain evidence categories only: R120 continues to exclude `REPOSITORY`, `IMPLEMENTATION`, `APPROVAL`, `CANONICAL_STATE`, high-risk and tool-requesting work from local routing. R129 evidence cannot relax those policy exclusions.

## Evidence and successful-outcome economics

Eligibility requires a sufficient compatible shadow window covering schema validity, grounding, deterministic tests, quality, guardrails, correction attempts, escalation, downstream rework, latency and memory pressure. Cost is reported only where measurable and always per successful outcome. Missing measurements remain `UNAVAILABLE`; they are never converted to zero.

Shadow execution alone cannot promote a capability. Evidence sufficiency allows the controller to consider the profile; production routing still obeys R120 governance, task risk, permissions, approvals and current resource availability.

## Resource and privacy boundary

The local runtime remains loopback-only. Runtime reachability and installed-model detection are distinct from resource admission. Until a fresh capacity observation exists, admission capacity and memory pressure are `NOT_MEASURED`, never healthy or available by inference. A resource coordinator may later admit, reuse and unload approved profiles within measured safety margins, but it cannot download models, accept licences, expand storage, expose a service or weaken a lease. Machine observations never become canonical product requirements.

No prompt, hidden reasoning, credential, lease token, raw private content or unrestricted log enters profile evidence or the web projection. Evidence is namespaced to project/repository/privacy identity and exposes only bounded summaries, hashes and aggregate measurements.

## Eligibility, drift and suspension

Eligibility is capability-specific. It requires compatible sufficient evidence, passing guardrails, freshness, exact profile identity and current capacity. The controller suspends or demotes eligibility on material quality, safety or reliability regression; profile/runtime fingerprint change; incompatible evaluator or context policy; stale evidence; resource pressure; or unavailable runtime.

Suspension is fail-closed and atomic. It does not delete prior evidence or convert the requirement/task to failure. Re-eligibility requires a new compatible evidence window; the UI cannot clear the suspension.

## Typed fallback and no ping-pong

Every selection, bypass and escalation records one concrete reason. Initial codes include `LOCAL_EVIDENCE_INSUFFICIENT`, `LOCAL_PROFILE_DRIFT`, `LOCAL_RESOURCE_PRESSURE`, `LOCAL_RUNTIME_UNAVAILABLE`, `LOCAL_CAPABILITY_UNSUPPORTED`, `LOCAL_PRIVACY_INCOMPATIBLE` and `LOCAL_GUARDRAIL_REGRESSION`.

R129 adds a controller-owned execution-chain identity with persisted considered-tier, outcome and typed-reason history. The current R120 in-memory attempt store may remain an adapter-local observation, but it is not continuity or no-ping-pong authority. After local is bypassed or fails, the same controller execution chain cannot route back to local. Deterministic eligibility remains first where supported; otherwise policy advances through the authorized Codex tiers. Local failure never removes the governed recovery path.

## Web-application boundary

The proposed route is `/operations/local-intelligence` inside `projects/os-control-panel/deployment-console`. It reuses the web app's global/project navigation, typography, colors, breakpoints and accessible list/table patterns. `Deploy` remains available and unchanged. Desktop uses a matrix with an adjacent detail pane; mobile uses disclosure rows and a dedicated profile detail route. Required evidence and fallback reasons are never removed for small screens.

Unlike the current deployment console's first-project preview path, Local intelligence must receive an explicit controller-resolved project identity. It uses a separate read-only controller-projection API and authorization scope. Deployment mutation credentials, deploy/recovery actions and their API authority are never reused by this route. A missing, ambiguous or unauthorized project identity fails closed.

Task 458 adds design artifacts only. Production API contracts, React routes and controller projections belong to Tasks 459–463 after approval. Canonical R129 runtime metadata must be amended from Streamlit to web app before Task 458 itself can be approved; artifact approval is not authority to change that runtime scope.
