# R131 functionality-preservation map · prototype v1

All example identities, counts and metrics in the prototype are illustrative design
fixtures. The top review banner and comparison notes make that boundary explicit.
Production QA context uses the recorded R137 baseline; it is never described as green.

| Approved behavior | Prototype location/state | Required implementation evidence |
| --- | --- | --- |
| Existing Deploy, local-intelligence and execution-graph access | Existing Operations links; prototype dialogs explain preservation | Existing routes retain their current behavior |
| Approved diagnosis, source/fixture/executor identities | Specification and comparison sealed-identity panels | Exact authorization and full hashes revalidated by controller |
| Six configuration-only candidate classes | Experiment list and specification class selector | Separate typed allowlists and evaluator tests for every class |
| Expected effect and falsification | Specification fields | Seal immutable before execution; schema and drift rejection |
| Sample, repeat and timeout bounds | Specification replay-bounds panel | Actual bounds, seed identity and child lifecycle tests |
| Baseline/candidate configuration difference | Specification, comparison and adoption review | Exact validated configuration diff, no hidden changes |
| Quality, safety, latency, retries, context, executor use, rework and cost evidence | Comparison table, confidence and provenance | Available measurements attributed; unavailable values explicit |
| Reject unsafe candidates | Rejected guardrail view; adoption disabled | Breach always blocks eligibility, observed failures retained |
| Quarantine incompatible/nonreproducible results | Quarantined guardrail view | New seal/replay required; no overwrite of failed evidence |
| Insufficient evidence | Inconclusive guardrail view | No benefit claim; sample/compatibility thresholds enforced |
| Retain failed learning and supersession | Outcome timeline and Retained lineage detail | Immutable records and duplicate-hypothesis prevention |
| Preserve known QA failures and expiry | Global QA strip and guardrail side panel | Reuse R137 canonical status; no experiment-owned renewal |
| Exact PM proposal and rollback boundary | Adoption review, proposal-preview dialog | Real PM proposal lifecycle; laboratory cannot self-approve |
| Separately approved bounded canary | Monitoring inactive state and contract | Approval/window/source binding before live observations |
| Regression and rollback recommendation | Monitoring illustrative regression scenario | Recommendation only; no automatic production rollback |
| Controller unavailable/recovery | Unavailable state, Retry projection and retained-evidence dialog | Clear current data; hold actions; revalidate on recovery |
| Privacy | Safe illustrative summaries and abbreviated identity references | No secrets, private paths, raw prompts/logs or hidden reasoning in projections |
| Desktop/mobile and keyboard behavior | Same responsive HTML for every route and state | Overflow, focus, interaction, console and screenshot checks |
| Existing Streamlit workflows | No Streamlit changes | Legacy surface regression checks after implementation |

## Experience and interface review

Main-agent review through architecture, experience and UI lenses; no claim of an
independent specialist review. Use a stable experiment list as the entry point,
then a deliberate specification → evidence → exact adoption review sequence.
Keep stopped and inconclusive work in the same list. A successful replay is labelled
"Ready for review", never "Adopted". Preserve causal limits near metrics. Monitoring
starts inactive and visibly separates recommendations from executable actions.

On mobile, preserve the Operations destinations and use a horizontally scrollable
laboratory view rail. Stack specification/diff/provenance panels, turn the list into
readable experiment rows and keep touch targets at least 44px for primary controls.
Status is expressed in words and color. Dialogs use native keyboard focus/escape
behavior. Search empty results, guardrail stops, missing evidence and controller
recovery are part of the core journey, not deferred error screens.

Mockup approval is pending. Application fidelity will be measured against these
artifacts and the reviewed functionality map after explicit Product Director approval.
