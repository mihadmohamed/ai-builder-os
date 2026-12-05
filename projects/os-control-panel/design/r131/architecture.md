# R131 Task 490 architecture review

Review disposition: **APPROVE WITH BOUNDARIES for the design contract**. Main-agent
read-only review, not an independent specialist sign-off or application verification.
Requirement authorization: proposal `166f2182-631f-43ad-b769-fcabc427a062`, revision 1.
Implementation and application work remain subject to rendered mockup approval.

## Existing authority and the smallest extension

`src/system_learning.py` already defines OSLearningDiagnosis, ProposedExperiment,
OptimisationExperiment and immutable experiment designs with project-locked status
transitions. Extend that authority through references; do not invent a second
truth for diagnosis approval or redefine `adopted` to mean a successful replay.
`src/control_plane/storage.py` supplies resolved project identity, private runtime,
project locks and atomic writes. `src/control_plane/qa.py` supplies canonical QA
status, source identity and expiring known failures. R128 context packages, R129
capability identities and R130 graphs are compatibility inputs, not new authority.

The proposed Laboratory route is `/operations/laboratory`, alongside existing
Operations routes in `deployment-console`. Deployment API projections remain
controller-authoritative and fail closed, as the existing execution-graph API does.
Preparation and PM submission use a claimed controller flow, not arbitrary commands
from the browser or a new approval widget. Existing web-console and Streamlit
surfaces are preserved. No service promotion or reload is authorized.

## Proposed bounded flow

1. Resolve the project and verify the exact diagnosis authorization; unapproved,
   rejected, insufficient-evidence or superseded diagnoses cannot start candidates.
2. Seal a versioned specification with diagnosis, requirement/claim, source,
   baseline/candidate configuration, privacy-reviewed fixture and validator/executor
   identities. Include sample bounds, seeds, timeout, expected effect, falsification,
   quality/safety thresholds and explicit missing-measurement states.
3. Reject all undeclared keys, paths, dynamic imports, commands, code fragments,
   permission changes and arbitrary executable step selections. Candidate classes
   are data only: prompt text, context selection parameters, route preference among
   existing eligible executors, retry bounds, existing deterministic-step enums and
   local-model configuration references. A prompt is untrusted data, never authority.
4. Materialise immutable baseline/candidate JSON into a dedicated private per-project
   configuration sandbox. Revalidate approved hashes and symlink-free containment
   before every read/write. Never accept output paths from candidate input.
5. Run only a source-sealed trusted stdlib evaluator in an OS-constrained subprocess,
   with fixed arguments, no inherited credentials, fresh home/runtime, CPU/memory and
   timeout bounds, denied network and denied writes outside its output directory.
   Copy trusted code and selected fixtures into the sandbox; never import the live
   workspace/controller in the evaluator. No production policies or models load.
6. Match paired input identities, version compatibility and repeated evidence. The
   parent validates untrusted child output before atomic publication. Missing live
   token/cost/quality evidence stays unavailable; static or fixture measurements may
   not claim live model quality, economic savings or production benefit.
7. Publish immutable observations, decisions, lineage and causal limits under the
   existing project lock. Rejected/quarantined/inconclusive experiments remain
   inspectable. No candidate can renew QA quarantine or relabel failures as passes.
8. Only sufficient compatible evidence may prepare an exact PM adoption proposal.
   Its configuration difference, source/evidence hashes and rollback target must
   survive review, approval and the normal claimed implementation flow. The
   laboratory never approves or applies its own result.
9. Monitoring requires exact separate adoption/window authority. Inactive and missing
   observations remain explicit. A regression yields a rollback recommendation;
   executing rollback requires its own approval and exact configuration identity.

## Isolation feasibility and prerequisite checks

`isolation-feasibility.json` records an actual synthetic macOS capability probe.
The final base-interpreter process wrote inside its disposable sandbox while
outside writes, a private fixture read and loopback network access were denied.
No candidate or production configuration was executed. Two earlier profiles
failed to start: broad deny-default aborted, and a home-denying profile prevented
virtual-environment startup. Those failures are retained in the feasibility note.

Therefore use a trusted base interpreter with isolated/no-site/no-bytecode flags,
copy only the sealed stdlib evaluator and selected data, and explicitly deny private
project/runtime and registry reads in addition to network and outside writes.
The feasibility probe is not a complete production sandbox policy. Task 491 must
verify actual platform/profile capability, private-runtime and cross-project read
exclusion, child process inheritance, symlink/hardlink/path traversal, output bounds,
termination and cleanup before any candidate is eligible. An unavailable or failing
platform policy returns BLOCKED_ENVIRONMENT; a temporary directory alone is not an
acceptable fallback. Do not install a container runtime or widen privileges silently.

## Failure and recovery

- Source/configuration/fixture drift invalidates compatibility and requires a new
  sealed revision; preserve old observations and do not auto-replay changed inputs.
- Timeout, crash, malformed output, missing capability or a safety breach blocks or
  quarantines evaluation; none can become a successful experiment.
- Insufficient sample or unavailable comparable metrics is inconclusive, not adopted.
- Every phase has an idempotency identity and immutable receipt; restart revalidates
  authority before continuing, without duplicate PM proposals or candidate runs.
- A lost controller projection removes current data/action affordances. Historical
  evidence remains inspectable with timestamp/stale labels, never as live authority.

## Verification required after mockup approval

All six classes need positive and forbidden-input scenarios. Test authorization,
immutable seals, path/read/write/network escape, bounded child lifecycle, comparison
compatibility, sample size, missing measurement, guardrail breaches, restart,
concurrent publication, supersession, duplicate hypotheses, exact PM adoption and
inactive monitoring/rollback boundaries. Run refreshed canonical QA with existing
failures preserved and desktop/mobile fidelity against the approved prototype.
