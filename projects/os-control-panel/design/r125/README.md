# R125 interruption and recovery mockup

Status: approved by the Product Director on 16 September 2026; implemented as the Task 434 UI contract

These rendered concepts define the Task 426 visual contract for interruption classification, automatic waiting, safe inspection, fresh authorization, worker failure, and exact-once recovery inside the existing AI Builder OS Control Panel `Delivery` surface.

## Concept set

- `recovery-desktop.png` — the complete desktop Delivery view: current attempt lifecycle, automatic-wait detail, retry timing, recovery-safety gates, all required outcome categories, recent runs, and bounded safe diagnostics.
- `waiting-mobile.png` — the mobile automatic-wait state with retry-after enforcement, fresh-authority requirement, exact-once lock, and no manual replay.
- `inspection-mobile.png` — the mobile substantive-work ambiguity state with safe evidence review, disabled blind retry, governed outcomes, and supervisor/compatibility evidence.

## Information architecture

The existing `Delivery` destination remains the owning surface. R125 extends its implementation-run detail rather than creating a new top-level page.

1. workspace/project breadcrumb and Delivery identity;
2. bounded state summary for waiting, inspection, and supervisor health;
3. selected requirement/run and versioned attempt lifecycle;
4. plain-language state explanation and typed safe facts;
5. only the actions currently permitted by controller state;
6. recovery-safety or inspection rationale;
7. recent runs spanning every distinct operator state;
8. bounded privacy-safe diagnostic events;
9. supervisor, policy, schema, CLI, and source-drift evidence where relevant.

Desktop keeps lifecycle, current-state evidence, and safety gates visible together, followed by history and diagnostics. Mobile orders the same information by urgency: state, explanation, lifecycle/facts, permitted action, safety or inspection detail, diagnostics, then navigation. Required behavior is not removed on mobile.

## State language

| State | Meaning | Primary operator affordance |
| --- | --- | --- |
| Running | One verified worker owns the current attempt | Inspect progress |
| Waiting automatically | Retryable executor unavailability; no worker or terminal evidence | Refresh availability; automatic resume remains authoritative |
| Needs inspection | Worker identity/outcome is ambiguous after possible substantive work | Review bounded evidence; never replay blindly |
| Needs fresh authorization | Canonical work remains eligible but prior authority cannot be reused | Review and confirm the sealed recovery action |
| Failed implementation | The implementation itself, tests, validation, policy, or configuration failed | Inspect actionable terminal evidence; do not auto-reopen |
| Worker infrastructure failure | Worker import, startup, bind, or definite pre-work infrastructure failed | Inspect safe diagnostic and use the bounded retry path when eligible |
| Resumed | A fresh attempt won the exact-once compare-and-swap gate | Inspect new attempt identity and lineage |
| Completed | One authoritative terminal result reconciled request and run state | Inspect evidence and outcome |

`NEEDS_INSPECTION` is non-terminal and authority-free. `Waiting automatically` is non-terminal and cannot carry terminal implementation evidence. `Failed implementation` and `Worker infrastructure failure` remain distinct.

## Interaction contract

- `Refresh availability` performs a bounded controller refresh. It does not launch work by itself.
- `Resume now` stays disabled while retry-after is active, executor availability is not confirmed, canonical revalidation fails, or another attempt owns the exact-once gate.
- Automatic wakeups and manual refresh share one controller compare-and-swap path; losing callers do nothing.
- `Review safe evidence` opens only bounded category, code, stage, timing, authority, version, and gate evidence.
- A fresh-authorization action must show the exact run, attempt, reason, scope, and sealed decision before confirmation.
- Genuine implementation, test, validation, configuration, authorization, or policy failure cannot be reopened by a general retry action.
- Supervisor reload and historical known-defect recovery are separately governed actions; their presence in status evidence does not authorize them.

## Privacy and safety

The delivered UI may show project and requirement identity, run/attempt identity, typed category/code, evidence source, execution stage, retryability, expected retry, App Server availability, policy/schema/CLI versions, safe gate outcomes, and bounded diagnostic summaries.

It must never show prompts, transcripts, raw model output, raw protocol frames, unbounded stdout/stderr, account identity, cookies, credentials, lease secrets, private filesystem paths, or hidden reasoning.

## Visual system

- Preserve the existing restrained Control Panel shell and Delivery hierarchy.
- True-white content canvas, dark navy navigation, cool-gray dividers, compact typography, and small radii.
- Amber denotes automatic waiting, red-orange denotes inspection or failure attention, green denotes verified safety/health, blue denotes a permitted controller action, and gray denotes unavailable actions.
- Prefer open sections, fact rows, lifecycle rails, and bounded event viewers over decorative cards or charts.
- Mobile tap targets are at least 44 px, reading order is linear, and no horizontal table is required.

## Approval boundary

Approval covers these three renders, this state/interaction contract, and the linked functionality-preservation map. It authorizes later Task 434 UI implementation under the existing R125 claim only after backend controller capabilities exist.

Approval does not authorize runtime recovery, historical run supersession, supervisor installation/reload, host mutation, API use, quota fabrication, publication, release, commit, or push.

## Generation record

The three project-bound PNGs were generated with the built-in image-generation tool using the `ui-mockup` use case. Prompts required the existing Control Panel Delivery boundary, desktop/mobile state coverage, restrained implementable operations styling, exact prominent copy, bounded safe diagnostics, and explicit exclusion of secrets, identities, private paths, raw prompts, public-cloud language, gradients, decorative charts, and terminal-style output.
