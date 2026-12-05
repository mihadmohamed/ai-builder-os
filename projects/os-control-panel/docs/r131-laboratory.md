# R131 governed self-improvement laboratory

The laboratory seals configuration-only comparisons, runs paired synthetic/public fixtures in disposable OS sandboxes, and retains attributable outcomes. A passing replay makes an experiment eligible for an adoption proposal; it never approves or applies that proposal. Fixture bytes, attempt counts, configured ceilings and local computation time do not establish live model quality, token use, cost, production latency or energy savings.

## Authority and execution

Use the existing controller to approve the diagnosis and exact experiment specification. A `Spec` binds its requirement, diagnosis, namespace, source, Python runtime, trusted worker implementation, baseline/candidate configuration, fixtures, validator, executor, seed, repetition count, threshold and falsification condition. The approved requirement description must contain the exact standalone line `laboratory-spec:<Spec.approval_digest()>`. The authorization proposal identity/revision is assigned after digest preparation and is excluded from that digest to avoid circular identities. The requirement must be active and have exactly one unexpired claimed interactive implementation run before sealing or starting a new evaluation.

Only six configuration classes are accepted: prompt instructions, context policy, routing policy, retry threshold, allowlisted deterministic steps and local model configuration. Configuration validation rejects unknown fields and executable paths or commands. Changing a model profile does not download or invoke a model. Inputs are bounded to 100 fixtures, 20 items per fixture, bounded text and 2–4 repetitions; a comparison needs at least two compatible pairs. A revised equivalent hypothesis must explicitly supersede its retained predecessor.

From the repository root, with an already approved private specification:

```sh
.venv/bin/python projects/os-control-panel/tools/run_laboratory.py os-control-panel seal --spec /private/location/spec.json
.venv/bin/python projects/os-control-panel/tools/run_laboratory.py os-control-panel evaluate --id SEALED_SPEC_SHA256
.venv/bin/python projects/os-control-panel/tools/run_laboratory.py os-control-panel retain-learning --id SEALED_SPEC_SHA256
.venv/bin/python projects/os-control-panel/tools/run_laboratory.py os-control-panel prepare-adoption --id SEALED_SPEC_SHA256
.venv/bin/python projects/os-control-panel/tools/run_laboratory.py os-control-panel inspect
```

The adapter uses Codex-native deterministic execution. It does not call a model API. `prepare-adoption` creates an idempotent pending PM proposal containing exact candidate, rollback, source and result identities, then uses the existing approval workflow. Source drift, invalid or expired QA evidence, supersession and non-ready outcomes prevent eligible adoption review.

## Isolation and stopped outcomes

The trusted stdlib worker runs under macOS `sandbox-exec`, isolated Python flags, a fresh environment, denied networking, denied private-root reads and writes restricted to a disposable directory outside registered projects, registry and runtime roots. Each invocation probes private-file reads, outside writes and loopback network denial before evaluating data. Unsupported or ineffective isolation returns a blocked environment result; there is no unrestricted fallback. Symlink/hardlink checks protect retained artifacts. Immutable receipts and project locks make equivalent seals and completed evaluations idempotent.

CPU, wall time, file output, descriptors and input sizes are bounded. Address-space limits are attempted where supported; macOS does not guarantee a hard address-space ceiling. A timeout kills the experiment process group. Invalid child output is blocked, unstable or malformed repeated evidence is quarantined, hard quality/safety failures are rejected and insufficient or ineffective comparisons remain inconclusive. Revalidation after execution quarantines source or authority drift. Existing canonical QA failures remain visible and cannot be cleared by an experiment.

## Read-only console and approved mockup

The API exposes `GET /api/v1/laboratory` only when `AI_BUILDER_OS_LAB_PROJECT` explicitly identifies its governed project. Missing configuration or unverifiable evidence produces an unavailable projection. No browser endpoint seals, evaluates, approves or adopts an experiment. `/operations/laboratory` redirects to the prefix-safe `#laboratory` route, with specification, comparison, guardrail, adoption and monitoring deep links. Existing deployment, local-intelligence, execution-graph and Streamlit surfaces are preserved.

The implementation follows the approved `design/r131` mockup and functionality-preservation map on desktop and mobile. Counts, differences and outcomes come from scoped evidence. Private instruction content is represented by hashes. The prototype's seal control is concretely named **Prepare specification request** and opens an exact review/copy request for the existing Codex/PM workflow. Adoption uses the same explicit request handoff. This preserves the governed action while accurately showing the web console's read-only authority. Missing live metrics are marked unavailable. Refresh failures clear prior data and disable preparation until recovery.

The sealed mockup files remain unchanged. Their manifest was initially sealed with pending approval; the later authoritative approval is history event `fee7c0b4-9f2f-4076-b15e-d40b162c4d9c`. Approval applies to manifest `aa60d84f07b2a29a87d6841b39449164d1a599a87b76ec39dc8cd933f0842f5c`.

## Monitoring after separately approved adoption

Monitoring is disabled until the exact adoption proposal is approved and canonical completed implementation evidence contains the standalone line `laboratory-adopted:<spec_id>:<candidate_sha256>` for that adoption requirement. `Laboratory.monitoring_binding(...)` prepares a bounded window and at least two compatible canonical operational baseline run IDs. The separate approved monitoring proposal must contain `laboratory-monitoring:<digest(binding)>`; `seal_monitoring(...)` verifies both approvals and the adoption receipt. A window lasts at most seven days.

`observe(contract_id, observation_run_ids)` accepts only stored, final operational records with compatible capability/version, backend, quality-evaluation profile, provenance, candidate marker and timestamps in the approved window. Browser-supplied quality metrics cannot become evidence. Missing observations are unavailable. Quality, evaluation or guardrail regression recommends rollback against the sealed baseline hash and never executes it. Post-adoption source drift, expired QA or incompatible observations stop monitoring eligibility. This implementation was verified with isolated synthetic adoption receipts and stored observations; no production adoption or live canary was performed.

## Verification

See [r131-validation.json](r131-validation.json). Twenty laboratory tests and four deployment API tests pass. Two stable full-suite runs and one shuffled run agree on all 821 outcomes: 813 passing, seven assertion failures and one error. The eight failure identities and fingerprints match the existing R137 baseline; there are no new regressions. Their original ownership, reasons, removal conditions and 27 October 2026 expiry are retained. All eight become regressions on expiry. This is a `KNOWN_FAILURES` baseline, not a fully passing suite.

Rendered browser checks used the installed Playwright Chromium against an isolated validation project because the Browser plugin was unavailable. Desktop (1440 px) and mobile (390 px) verification covered routes, comparison/monitoring states, stopped outcomes, search/filtering, exact-hash request dialogs, HTTP failure recovery and overflow; no console errors were observed. The console production build, Python compilation and whitespace checks passed. No services were reloaded, no deployment was published, and no API-billed model calls were made.
