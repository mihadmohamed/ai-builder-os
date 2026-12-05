# Tasks — OS Control Panel

## Task 0: Establish a local validation baseline for the control panel

Type: Feature Task
Status: DONE
Requirement: R1

Goal:
Create the minimum project-local validation path needed so future UI work can be checked reliably as the project grows.

Requirements:
- Add a project-local deterministic validation runner or equivalent baseline validation path
- Add at least a narrow smoke check for the control panel application surface
- Make it clear how the engineer should validate the project after meaningful changes

Constraints:
- Keep the validation setup lightweight and local-first
- Do NOT overbuild test infrastructure before the first product slice exists
- Reuse established OS patterns where they fit the project

Validation:
- Run the project-local validation path
- Report any gaps that still remain after the baseline is added

Output:
- What validation path was added
- Why this baseline was chosen
- What is and is not covered yet

## Task 1: Build the workspace shell and summary view

Type: Feature Task
Status: DONE
Requirement: R1

Goal:
Create the first usable workspace-level UI so the operator can see the OS as a control panel rather than a collection of files.

Requirements:
- Add a workspace summary page as the primary entry point
- Show the available projects in a clear, lightweight way
- Show the most important workspace-level signals without requiring the operator to read raw markdown files
- Include role summaries for the AI Builder OS agents

Constraints:
- Keep the UI simple and internal-facing
- Do NOT build deep workflow control surfaces yet
- Keep raw traces and noisy internal debugging data out of the default workspace UI

Validation:
- Use the project-local validation path
- Confirm the workspace shell renders and the summary data loads

Output:
- What workspace summary view was added
- What agent role information is visible
- Any intentional omissions kept out of V1

## Task 2: Add the new-project creation flow

Type: Feature Task
Status: DONE
Requirement: R1

Goal:
Let the operator create a new AI Builder OS project from the UI end-to-end using the existing scaffold/template system.

Requirements:
- Add a UI flow to create a new project with:
  - project name
  - display name
  - initial idea / requirement
- Use the existing project scaffold/template mechanism rather than inventing a separate project format
- Make the created project visible in the workspace summary after creation

Constraints:
- Keep the flow local-first
- Do NOT add remote/shared project creation concerns in V1
- Do NOT ask for extra project metadata beyond the agreed V1 fields

Validation:
- Use the project-local validation path
- Verify a new project can be scaffolded from the UI with the required fields

Output:
- What project-creation flow was added
- How it connects to the existing scaffold system
- Any current limitations in the create-project experience

## Task 3: Add the project page with structured requirement editing and prioritisation

Type: Feature Task
Status: DONE
Requirement: R1

Goal:
Let the operator manage requirements in a structured UI without editing raw `requirements.md` directly.

Requirements:
- Add a project drill-down page
- Show requirements in structured cards or forms rather than raw markdown
- Support editing requirement fields needed in V1, including:
  - title
  - description
  - priority
  - status
  - effort
- Support manual prioritisation or ordering of requirements
- Support asking PM for a prioritisation recommendation

Constraints:
- Limit editing to requirements in V1
- Do NOT add memory/rules editing in this phase
- Keep the interaction clear and operator-friendly rather than building a dense admin console

Validation:
- Use the project-local validation path
- Verify requirement changes persist correctly into project files

Output:
- What requirement editing model was added
- How prioritisation works in the UI
- Any remaining rough edges in the structured editing flow

## Task 4: Add the PM discovery flow for new ideas

Type: Feature Task
Status: DONE
Requirement: R1

Goal:
Bring PM Discovery Mode into the UI so new ideas can move from rough concept to draft requirements inside the control panel.

Requirements:
- Add a hybrid PM discovery experience with:
  - initial idea input
  - PM clarifying questions
  - draft requirements for review
- Keep a lightweight discovery history model that shows:
  - the latest active draft
  - an archive link for older sessions
- Make it possible to save approved draft requirements into the project

Constraints:
- Keep the UI uncluttered even when discovery history exists
- Do NOT turn V1 into a full chat product
- Do NOT write draft requirements into `requirements.md` before human confirmation

Validation:
- Use the project-local validation path
- Verify a discovery session can produce a draft and save an approved result into project requirements

Output:
- What discovery flow was added
- How draft review and confirmation work
- How discovery history is kept lightweight

## Task 5: Add a project-level Experience Designer entry point

Type: Feature Task
Status: DONE
Requirement: R5

Goal:
Expose the Experience Designer role at the project level so the Product Director can give structured UX feedback without leaving the UI.

Requirements:
- Add an Experience Designer entry point inside the project-level UI only
- Make the entry point clearly distinct from PM discovery
- Let the Product Director describe UX pain, workflow friction, or feedback in a structured way from the selected project page

Constraints:
- Keep Experience Designer scoped to the project level in this first slice
- Do NOT trigger PM automatically from the Experience Designer flow
- Keep the interaction lightweight and consistent with the current project-detail experience

Validation:
- Use the project-local validation path
- Verify the Experience Designer flow is only available at the project level
- Manually confirm the entry point is understandable without command-line context

Output:
- What Experience Designer entry point was added
- How it is scoped to the project page
- Any remaining limitations in the first project-level entry

## Task 6: Add structured experience synthesis output and routing classification

Type: Feature Task
Status: DONE
Requirement: R5

Goal:
Help the Experience Designer produce structured findings that can feed the OS workflow cleanly.

Requirements:
- Capture and display structured Experience Designer output including:
  - user problem
  - affected user / workflow
  - evidence
  - confidence
  - severity / frequency
  - recommendation type
  - rationale
  - recommended next role
- Support recommendation types aligned with the OS:
  - UX improvement in scope
  - feature candidate
  - scope escalation

Constraints:
- Do NOT collapse Experience Designer output into PM task generation
- Keep the role boundary clear: synthesis and routing only
- Prefer structured output over free-form, noisy transcripts

Validation:
- Use the project-local validation path
- Verify the structured output renders consistently for each recommendation type

Output:
- What synthesis structure was added
- How recommendation types are represented
- Any edge cases still handled manually

## Task 7: Add a lightweight handoff path from Experience Designer findings into the OS workflow

Type: Feature Task
Status: DONE
Requirement: R5

Goal:
Let project-level Experience Designer findings move into the OS workflow without breaking role boundaries.

Requirements:
- Make it possible to keep an Experience Designer finding in the UI as a reusable project-level artifact
- Support a manual handoff path appropriate to the recommendation type:
  - in-scope improvement -> ready for PM review
  - feature candidate -> ready for PM scope check
  - scope escalation -> clearly surfaced back to Product Director
- Keep the handoff explicit rather than automatically triggering downstream roles

Constraints:
- Do NOT auto-run PM from the UI in this slice
- Do NOT silently turn every UX finding into a new requirement
- Keep the flow understandable for a single local operator

Validation:
- Use the project-local validation path
- Verify that each recommendation type leads to a clear next manual OS step

Output:
- What handoff path was added
- How the flow preserves Experience Designer vs PM role boundaries
- Any manual steps that remain intentional in V1

## Task 8: Clarify the workspace heading and top-level page framing

Type: Feature Task
Status: DONE
Requirement: R6

Goal:
Reduce confusion between the control-panel page title and the `os-control-panel` project name.

Requirements:
- Update the main workspace heading so it clearly describes the OS/workspace surface rather than repeating the project name
- Keep the new heading aligned with the local-first AI Builder OS framing
- Preserve existing functionality and layout structure while improving clarity

Constraints:
- Do NOT turn this into a broader brand redesign
- Keep the change small and readable

Validation:
- Use the project-local validation path
- Manually confirm the page heading is easier to distinguish from project names

Output:
- What heading changed
- Why the new framing is clearer

## Task 9: Reduce clutter in workspace project cards

Type: Feature Task
Status: DONE
Requirement: R6

Goal:
Make the workspace summary easier to scan by showing only the most useful high-level project signals there.

Requirements:
- Remove full task-detail clutter from workspace project cards
- Show concise project-level summary signals instead, including:
  - pending task count
  - new requirement count
- Keep deeper task detail inside the project view rather than the workspace overview

Constraints:
- Preserve the usefulness of the workspace summary
- Do NOT remove signals that help the operator understand project health at a glance

Validation:
- Use the project-local validation path
- Manually confirm project cards are easier to scan without losing key information

Output:
- What card content was simplified
- What summary signals remain visible

## Task 10: Make the agent role cards visually consistent

Type: Feature Task
Status: DONE
Requirement: R6

Goal:
Improve the visual consistency of the role-card section so it feels more polished and easier to read.

Requirements:
- Make the agent cards uniform in overall presentation and apparent size
- Preserve the current role information while improving visual consistency
- Keep the section lightweight and internal-facing

Constraints:
- Do NOT add new role content unless needed to support visual consistency
- Do NOT turn the role section into a complex marketing surface

Validation:
- Use the project-local validation path
- Manually confirm the agent cards feel visually consistent

Output:
- What was changed in the role-card presentation
- Any remaining limitations in the current layout

## Task 11: Resolve the remaining role-card visual imbalance

Type: Feature Task
Status: DONE
Requirement: R7

Goal:
Make the role-card section read as visually even so the workspace feels calmer and more polished.

Requirements:
- Adjust the role-card rendering so the cards appear visually consistent in height and alignment
- Preserve the current role information and lightweight internal-facing style
- Prefer a small layout fix over broader redesign

Constraints:
- Do NOT expand the role section into a richer feature surface
- Keep the change scoped to the remaining visual-coherence issue

Validation:
- Use the project-local validation path
- Manually confirm the role cards read as visually even in the workspace

Output:
- What caused the visual imbalance
- What was changed to resolve it

## Task 12: Change workspace project summaries to a compact card grid

Type: Feature Task
Status: DONE
Requirement: R8

Goal:
Make the workspace project summaries easier to scan by using a more compact multi-card layout instead of one full-width stacked list.

Requirements:
- Render workspace project summaries as smaller cards with sensible width
- Allow project cards to sit side by side where space allows
- Preserve the current high-level project signals while improving layout balance

Constraints:
- Keep the workspace internal-facing and lightweight
- Do NOT turn the workspace into a dense dashboard

Validation:
- Use the project-local validation path
- Manually confirm the project-summary layout feels more balanced and easier to scan

Output:
- What changed in the project-summary layout
- Why the new layout is easier to scan

## Task 13: Add clearer vertical spacing between role-card rows

Type: Feature Task
Status: DONE
Requirement: R8

Goal:
Improve the visual separation between the top and bottom rows of the role-card section.

Requirements:
- Add clear vertical spacing between role-card rows
- Preserve the balanced-row layout introduced for role-card polish
- Keep the section visually calm and consistent

Constraints:
- Keep the change small and layout-focused
- Do NOT expand the role section with new functionality

Validation:
- Use the project-local validation path
- Manually confirm the role-card rows have enough separation to read as distinct rows

Output:
- What spacing was added
- Why the updated section feels more visually balanced

## Task 14: Separate done requirements from active requirement work

Type: Feature Task
Status: DONE
Requirement: R9

Goal:
Make the Requirements view easier to scan by keeping completed items out of the main active-work path.

Requirements:
- Display unfinished requirements ahead of completed ones
- Give `DONE` requirements their own clearly secondary section or placement at the bottom
- Preserve visibility of completed work without letting it dominate the page

Constraints:
- Keep the Requirements view simple and operator-friendly
- Do NOT remove access to completed requirements entirely

Validation:
- Use the project-local validation path
- Manually confirm the Requirements page focuses attention on unfinished work first

Output:
- What changed in the Requirements-page organization
- Why the new organization is easier to use

## Task 15: Prevent direct editing of completed requirements

Type: Feature Task
Status: DONE
Requirement: R9

Goal:
Reduce accidental interaction with completed work by making `DONE` requirements non-editable in the main Requirements flow.

Requirements:
- Prevent direct editing controls for requirements with `Status: DONE`
- Keep completed requirements readable while making their closed state clear
- Preserve editing for unfinished requirements

Constraints:
- Do NOT create a complex permission model
- Keep the behaviour obvious and consistent with the rest of the page

Validation:
- Use the project-local validation path
- Manually confirm `DONE` requirements can be reviewed but not edited directly

Output:
- What edit controls changed for completed requirements
- How the closed state is communicated in the UI

## Task 16: Review and improve the active requirement-card layout

Type: Feature Task
Status: DONE
Requirement: R10

Goal:
Improve the visual balance of the active requirement cards so the Requirements page uses space more effectively without becoming harder to scan.

Requirements:
- Review the current full-width card layout for active requirements
- Implement a more balanced layout if it improves scanability and use of space
- Preserve the clarity of requirement editing and prioritisation controls

Constraints:
- Keep the change scoped to layout and presentation
- Do NOT turn the Requirements page into a dense dashboard
- Do NOT reduce readability in exchange for compactness

Validation:
- Use the project-local validation path
- Manually confirm the updated Requirements page feels more balanced and still easy to use

Output:
- What layout changed
- Why the new layout is a better use of space

## Task 17: Improve symmetry for uneven active-requirement rows

Type: Feature Task
Status: DONE
Requirement: R11

Goal:
Make the active Requirements-page layout feel more visually balanced when the number of active cards leaves a partial final row.

Requirements:
- review how partial rows of active requirement cards are rendered
- improve the layout so lone or uneven final-row cards feel less stretched and more intentional
- preserve usability and readability of the requirement-editing flow

Constraints:
- keep the change layout-focused
- do NOT sacrifice clarity for decorative symmetry
- keep the Requirements page simple and internal-facing

Validation:
- use the project-local validation path
- manually confirm partial active-card rows feel more balanced after the change

Output:
- what caused the asymmetry
- what layout adjustment improved it

## Task 18: Add staged PM Discovery intake

Type: Feature Task
Status: DONE
Requirement: R12

Goal:
Replace the flat PM Discovery intake with a staged flow that starts from the initial idea and reveals only the next relevant questions.

Requirements:
- ask for the initial idea first
- generate a smaller next-step question set based on the current project context and the PM discovery goal
- keep the interaction lightweight and easy to answer

Constraints:
- do NOT turn PM Discovery into a full chat product
- keep the flow local-first and file-backed
- preserve the existing approval boundary before writing confirmed requirements

Validation:
- use the project-local validation path
- manually confirm the PM Discovery flow no longer starts with a large flat form

Output:
- what staged PM Discovery flow was added
- how the next questions are selected

## Task 19: Add staged Experience Designer intake

Type: Feature Task
Status: DONE
Requirement: R12

Goal:
Make the Experience Designer flow progressive so the Product Director starts with the user problem and is then asked only the most relevant follow-up questions.

Requirements:
- ask for the user problem first
- generate the next relevant experience-synthesis prompts from that starting point
- keep the flow structured enough to preserve finding quality without feeling heavy

Constraints:
- do NOT collapse Experience Designer into a generic free-form chat
- preserve the existing structured finding output and routing model
- keep the interaction simple and project-aware

Validation:
- use the project-local validation path
- manually confirm the Experience Designer flow feels more progressive and less form-heavy

Output:
- what staged Experience Designer flow was added
- how structured finding quality is preserved

## Task 20: Preserve lightweight history while supporting progressive discovery

Type: Feature Task
Status: DONE
Requirement: R12

Goal:
Keep the discovery surfaces simple even after making them progressive, so history and current interaction state do not clutter the UI.

Requirements:
- preserve the latest active draft plus archive pattern for PM Discovery
- keep Experience Designer findings and in-progress intake state understandable without turning the page into a dense transcript
- make the current step obvious in both flows

Constraints:
- do NOT add a heavy conversation console
- prefer compact state and summaries over long visible transcripts

Validation:
- use the project-local validation path
- manually confirm both flows stay visually calm while supporting multi-step interaction

Output:
- what UI/state model keeps the flows lightweight
- any remaining simplifications or tradeoffs

## Task 21: Make requirement-card default expansion consistent

Type: Feature Task
Status: DONE
Requirement: R13

Goal:
Make the default expansion state of requirement cards consistent so the Requirements tab feels predictable and visually calm.

Requirements:
- review the current default-expanded behavior in the Requirements tab
- make the initial expansion state consistent across active requirement cards
- preserve the readability of requirement details without forcing one card open by default

Constraints:
- keep the change small and behavior-focused
- do NOT redesign the whole Requirements page
- preserve the existing active/completed separation

Validation:
- use the project-local validation path
- manually confirm requirement cards no longer open inconsistently by default

Output:
- what default expansion behavior changed
- why the new behavior is more consistent

## Task 22: Make PM follow-up questions depend on the submitted idea

Type: Feature Task
Status: DONE
Requirement: R14

Goal:
Improve PM Discovery so the follow-up questions are meaningfully shaped by the submitted idea instead of relying on one mostly fixed question set.

Requirements:
- inspect the initial idea before choosing the next PM questions
- tailor the follow-up prompts so they reflect the kind of idea being explored
- keep the interaction simple and relevant rather than verbose

Constraints:
- do NOT turn the flow into a full free-form chat agent
- keep the logic local-first and easy to validate
- preserve the existing draft approval boundary

Validation:
- use the project-local validation path
- manually confirm different idea types produce more relevant PM follow-up questions

Output:
- what changed in PM question selection
- why the new questions feel more idea-specific

## Task 23: Improve PM Discovery framing so it feels more like PM guidance

Type: Feature Task
Status: DONE
Requirement: R14

Goal:
Make the PM Discovery experience feel more genuinely guided by PM thinking rather than like a lightly reshuffled form.

Requirements:
- improve the PM Discovery wording and interaction framing where needed
- make the intent of each follow-up question clearer
- preserve the lightweight archive and draft flow

Constraints:
- keep the change scoped to PM Discovery only
- do NOT expand this requirement into Experience Designer work
- do NOT redesign the whole project-detail page

Validation:
- use the project-local validation path
- manually confirm the PM Discovery flow feels more guided and idea-aware

Output:
- what interaction/framing changes were made
- how the discovery flow now better reflects PM guidance

## Task 24: Add a requirement-level implementation entry point in the UI

Type: Feature Task
Status: DONE
Requirement: R15

Goal:
Let the Product Director initiate implementation from a requirement inside the control panel instead of leaving the UI to start the workflow.

Requirements:
- add an implementation entry point on eligible requirements
- make the action clearly tied to a specific requirement
- keep the control understandable and hard to trigger accidentally

Constraints:
- do NOT support launching multiple requirement implementations at once
- keep the first slice scoped to requirement-level initiation rather than full workflow editing
- preserve the file-backed source-of-truth model

Validation:
- use the project-local validation path
- manually confirm implementation can be initiated from the requirement surface

Output:
- what requirement-level entry point was added
- how the implementation action is presented in the UI

## Task 25: Enforce one active implementation flow at a time

Type: Feature Task
Status: DONE
Requirement: R15

Goal:
Preserve the project-level rule of one active implementation flow at a time when orchestration is initiated from the UI.

Requirements:
- block or disable starting a second requirement implementation while one is already active in the same project
- make the reason visible to the user
- keep the rule aligned with the PM/orchestration model of one active requirement at a time within a project

Constraints:
- do NOT add a complex queueing system in this slice
- do NOT weaken the clarified one-active-requirement-per-project discipline

Validation:
- use the project-local validation path
- manually confirm the UI prevents concurrent requirement implementations

Output:
- how the one-at-a-time rule is enforced
- how the UI explains the restriction

## Task 26: Add an orchestrated implementation execution path

Type: Feature Task
Status: DONE
Requirement: R15

Goal:
Connect the UI initiation path to a real orchestration execution flow so requirement implementation can proceed without returning to the CLI.

Requirements:
- trigger the OS workflow from the UI for the selected requirement
- preserve role boundaries within the execution path
- keep the orchestration flow grounded in the existing source-of-truth files

Constraints:
- do NOT skip PM, Engineer, or QA semantics just because the flow starts in the UI
- keep the first execution path observable and deterministic enough to debug
- prefer the smallest viable orchestration integration over a fully general runtime system

Validation:
- use the project-local validation path
- manually confirm a requirement implementation can run end-to-end from the UI path

Output:
- what orchestration execution path was added
- what boundaries or limitations still remain in the first slice

## Task 27: Display implementation outcome and errors in the UI

Type: Feature Task
Status: DONE
Requirement: R15

Goal:
Return a clear implementation summary to the Product Director after the orchestrated flow completes or fails.

Requirements:
- show a concise implementation summary in the UI after the workflow completes
- surface errors clearly when the workflow fails
- make it clear which requirement the summary or failure belongs to

Constraints:
- do NOT turn this into a full trace console
- keep the reporting high-signal and operator-friendly

Validation:
- use the project-local validation path
- manually confirm completion and error reporting are visible from the UI

Output:
- what implementation summary is shown
- how errors are surfaced back to the Product Director

## Task 28: Add file-backed requirement deletion

Type: Feature Task
Status: DONE
Requirement: R17

Goal:
Let the control panel remove eligible requirements from the project source-of-truth file without corrupting the remaining requirement document.

Requirements:
- Add a requirement deletion operation that removes a selected requirement from `product/requirements.md`
- Allow deletion only for unfinished requirements: NEW, IN_PROGRESS, and BACKLOG
- Reject deletion of DONE requirements
- Preserve the remaining requirement content, ordering, active/backlog sections, and rules text

Constraints:
- Do NOT add recycle bin, undo, or archival behavior in this first version
- Do NOT delete completed requirements
- Keep deletion scoped to requirements only

Validation:
- Add deterministic coverage for deleting eligible requirements
- Add deterministic coverage that DONE requirements cannot be deleted
- Run the project-local validation path

Output:
- What deletion operation was added
- How completed requirements are protected

## Task 29: Add a confirmed delete action to requirement cards

Type: Feature Task
Status: DONE
Requirement: R17

Goal:
Expose deletion in the Requirements UI in a way that is hard to trigger accidentally and hidden from completed requirements.

Requirements:
- Show a delete control only for unfinished requirement cards
- Require explicit confirmation before deletion is performed
- Make the successful deletion outcome visible to the operator
- Keep completed requirement cards free of delete controls

Constraints:
- Do NOT redesign the requirement editor
- Do NOT add bulk delete in this first version
- Do NOT make deletion available from completed requirement cards

Validation:
- Add deterministic coverage for delete eligibility rules where possible
- Run the project-local validation path
- Manually inspect the UI code path for confirmation and completed-requirement exclusion

Output:
- What UI control was added
- How accidental deletion is guarded against

## Task 30: Add a project-level agent workspace for PM discovery

Type: Feature Task
Status: DONE
Requirement: R18

Goal:
Replace the old PM Discovery staging surface with a project-level agent workspace that is PM-first but can expand to other agents later.

Requirements:
- Add an agent-selection surface inside the project view
- Support PM as the first concrete agent option
- Support `Requirement Discovery` as the first PM mode
- Keep the architecture open to future agent additions without requiring a UI rewrite

Constraints:
- Do NOT pretend this is already full multi-agent orchestration
- Keep the first slice scoped to PM only
- Preserve the existing file-backed project model

Validation:
- Add deterministic coverage for the new PM thread model
- Run the project-local validation path

Output:
- What agent workspace surface was added
- How the PM-first architecture stays extensible

## Task 31: Add a real PM chat thread for requirement discovery

Type: Feature Task
Status: DONE
Requirement: R18

Goal:
Turn PM discovery from a staged form into a real chat-like interaction where PM asks clarifying questions and the Product Director answers iteratively.

Requirements:
- Start the conversation from an initial idea
- Show PM follow-up messages as a thread rather than a flat question form
- Let PM ask the next relevant clarifying question
- Let the Product Director answer iteratively until PM has enough context

Constraints:
- Keep the interaction clean and operator-friendly
- Keep PM chat focused on the conversation rather than raw tracing or internal debugging detail
- Do NOT make Experience Designer part of this first slice

Validation:
- Add deterministic coverage for starting and continuing the PM chat thread
- Run the project-local validation path

Output:
- What PM chat behavior was introduced
- How the clarifying-question loop now works

## Task 32: Add PM draft generation with manual draft override

Type: Feature Task
Status: DONE
Requirement: R18

Goal:
Allow PM to decide when it has enough context to draft requirements, while still giving the Product Director a manual `Draft requirements now` control.

Requirements:
- PM should auto-draft once enough discovery context is present
- The UI should also provide a manual draft trigger
- Generated drafts should use the existing structured PM discovery output format
- The draft should stay reviewable before it is saved into `requirements.md`

Constraints:
- Do NOT require the full question set to be answered before a draft can exist
- Keep the draft path deterministic and file-backed

Validation:
- Add deterministic coverage for auto-draft and manual-draft behavior
- Run the project-local validation path

Output:
- When PM drafts automatically
- How the manual draft action works

## Task 33: Save PM chat drafts into project requirements without preserving a cluttered visible chat history

Type: Feature Task
Status: DONE
Requirement: R18

Goal:
Let reviewed PM draft output be committed into `requirements.md` while keeping the UI clean and avoiding a persistent visible chat archive.

Requirements:
- Save reviewed drafts into `product/requirements.md`
- Mark the active PM thread as complete once its draft is saved
- Avoid showing a long visible archive of past PM conversations in the main UI
- Keep the implementation compatible with future agent expansion

Constraints:
- Do NOT reintroduce the old discovery archive as the primary UX
- Do NOT lose the resulting requirement draft before approval

Validation:
- Add deterministic coverage for saving a PM thread draft into requirements
- Run the project-local validation path

Output:
- How a reviewed draft reaches `requirements.md`
- How the UI stays clean after save

## Task 34: Add file-backed agent summary data for workspace popups

Type: Feature Task
Status: DONE
Requirement: R19

Goal:
Provide concise, structured agent summary content that the workspace can render without exposing raw role, memory, or workflow files.

Requirements:
- Define a lightweight agent summary model for the existing OS roles shown on the workspace
- Include for each agent:
  - what the agent can do
  - memory or context highlights relevant to that agent
  - the agent's position in the workflow
- Keep the source of the summaries aligned with existing role/workflow/memory files where practical
- Make the summary content available through the existing workspace data path

Constraints:
- Do NOT add a second workflow source of truth
- Use concise summaries instead of raw traces or long markdown files in the popup
- Do NOT add agent execution or workflow mutation behavior

Validation:
- Add deterministic coverage for the agent summary data shape and expected role coverage
- Run the project-local validation path

Output:
- What agent summary data model was added
- How the content stays aligned with existing OS context

## Task 35: Add clickable workspace agent tiles with summary popup

Type: Feature Task
Status: DONE
Requirement: R19

Goal:
Let the Product Director click an agent tile on the workspace and read a focused summary without leaving the workspace page.

Requirements:
- Make workspace agent tiles clickable
- Open a popup/modal for the selected agent
- Show what the agent can do, relevant memory/context, and workflow position
- Provide a clear dismiss path
- Preserve the current workspace card layout and visual calm

Constraints:
- Do NOT navigate away from the workspace for this first slice
- Do NOT make the popup an execution control surface
- Do NOT add editing of role, workflow, memory, or project-rule files
- Keep the popup concise and scannable

Validation:
- Add deterministic coverage where practical for popup data rendering behavior
- Run the project-local validation path
- Manually inspect the UI code path for non-execution behavior and dismiss flow

Output:
- What workspace interaction was added
- How the popup presents the agent summary

## Task 36: Validate agent summary popup coverage and workflow boundaries

Type: Validation Task
Status: DONE
Requirement: R19

Goal:
Confirm the first version helps users understand agents while preserving the OS role and workflow boundaries.

Requirements:
- Verify every workspace agent tile has popup content
- Verify popup content covers capability, memory/context, and workflow position
- Verify clicking and dismissing the popup does not change project workflow state
- Verify no agent execution controls were added to the popup

Constraints:
- Keep validation local and deterministic where possible
- Do NOT broaden this into visual redesign beyond obvious defects introduced by the feature

Validation:
- Run the project-local validation path
- Run any scenario or unit tests added for R19
- Record any remaining UX or content limitations if found

Output:
- Which role summaries were validated
- Whether workflow boundaries were preserved

## Task 37: Simplify project navigation from the workspace

Type: Feature Task
Status: DONE
Requirement: R20

Goal:
Remove the redundant top-level Project Detail tab and let the operator open a project directly from the workspace project cards.

Requirements:
- Make each workspace project card provide a clear action to open that project
- Remove the top-level `Project Detail` tab from the primary navigation
- When a project is opened from a workspace card, show the existing project detail experience for that selected project
- Preserve the existing Requirements, Agents, and Experience Designer project-level tabs once inside a project
- Keep New Project creation available from the top-level navigation

Constraints:
- Do NOT remove the workspace summary as the primary entry point
- Do NOT change the file-backed project or requirement model
- Do NOT add multi-project workflow execution or broader navigation redesign in this task
- Keep the navigation local-first and simple

Validation:
- Add deterministic coverage for the project-card navigation state helpers where practical
- Run the project-local validation path
- Manually inspect the UI code path to confirm Project Detail is no longer a top-level tab and project cards open the project view

Output:
- What navigation changed
- How project detail remains reachable
- Whether the redundant top-level tab was removed

## Task 38: Replace fixed PM-question sequencing with a hybrid planner

Type: Feature Task
Status: DONE
Requirement: R21

Goal:
Make PM discovery decide the next question from what is still missing or unclear, instead of walking a fixed list in order.

Requirements:
- Track PM discovery against structured requirement fields under the hood
- Determine the next question from the current thread answers, not just from question index
- Stay on the same topic when the last answer is too vague to support drafting
- Move on once PM has enough detail for the current topic
- Keep the thread model ready for a later planner switch to a full live-agent mode

Constraints:
- Keep the thread file format backward-compatible where practical
- Do NOT implement the full live-agent planner in this task
- Do NOT remove the manual draft action

Validation:
- Add deterministic coverage for vague-answer follow-up behavior
- Add deterministic coverage for context-aware next-question selection
- Run the project-local validation path

Output:
- How PM now chooses the next question
- What future hook was added for the live-agent planner

## Task 39: Refresh the PM agent chat framing around the hybrid planner

Type: Feature Task
Status: DONE
Requirement: R21

Goal:
Make the PM discovery UI explain the new hybrid behavior honestly and clearly.

Requirements:
- Update the PM discovery framing so the user understands the planner is adapting to prior answers
- Keep the current PM-first agent workspace intact
- Preserve a clean review-and-save flow once PM drafts requirements

Constraints:
- Do NOT add a visible thread archive
- Do NOT imply the full live-agent mode already exists

Validation:
- Manually inspect the PM discovery UI copy path
- Run the project-local validation path

Output:
- What PM discovery copy changed
- How the UI sets expectation for the hybrid planner

## Task 40: Validate adaptive PM discovery behavior

Type: Validation Task
Status: DONE
Requirement: R21

Goal:
Confirm the hybrid PM planner behaves more intelligently while preserving deterministic draft output.

Requirements:
- Validate that vague answers trigger follow-up on the same topic
- Validate that stronger answers advance PM to the next relevant topic
- Validate that PM still produces a structured draft and save flow
- Validate that the thread artifact remains future-ready for a later live-agent planner mode

Constraints:
- Keep validation deterministic for the hybrid planner slice
- Do NOT expand this into full hosted/live-agent testing

Validation:
- Run unit coverage for the adaptive PM-thread logic
- Run the project-local eval path

Output:
- Which adaptive behaviors were validated
- Whether deterministic draft output stayed intact

## Task 41: Add a live PM new-project thread model and runtime

Type: Feature Task
Status: DONE
Requirement: R22

Goal:
Introduce a true live PM discovery path for brand-new projects, separate from the in-project hybrid planner.

Requirements:
- Add a live PM thread model for the New Project flow
- Call a live OpenAI-backed PM turn planner for that thread
- Support iterative replies and a manual draft action
- Keep the thread shape ready for future expansion without replacing the in-project hybrid PM path

Constraints:
- Do NOT replace the existing in-project hybrid PM flow in this task
- Do NOT broaden this into a full multi-agent live workspace

Validation:
- Add deterministic coverage by mocking the live PM turn planner
- Run the project-local validation path

Output:
- What live PM thread model was added
- How the live PM turn runtime is invoked

## Task 42: Make the New Project tab default to live PM discovery

Type: Feature Task
Status: DONE
Requirement: R22

Goal:
Replace the old direct scaffold form with a live PM-guided new-project flow.

Requirements:
- Start the New Project tab with project name, display name, and initial idea
- Start a live PM conversation from that context
- Show the live PM conversation as a chat thread
- Let the user answer iteratively or force a draft
- Preserve a simple reset path

Constraints:
- Keep the surface clean and local-first
- Keep this flow focused on the active thread rather than a long visible archive

Validation:
- Manually inspect the New Project UI path
- Run the project-local validation path

Output:
- What changed in the New Project tab
- How the live PM conversation behaves there

## Task 43: Create projects from reviewed live PM drafts

Type: Feature Task
Status: DONE
Requirement: R22

Goal:
Make reviewed live PM drafts create the project cleanly instead of falling back to raw placeholder requirement text.

Requirements:
- Use the reviewed draft title as the seeded `R1` title
- Use the reviewed draft body as the seeded `R1` description
- Preserve the shared scaffold path for project creation

Constraints:
- Do NOT change the file-backed project template model beyond what is needed to seed the first requirement
- Do NOT add multiple drafted requirements in this slice

Validation:
- Add deterministic coverage where practical for reviewed-draft creation behavior
- Run the project-local validation path

Output:
- How reviewed live drafts seed the new project
- What changed in the scaffold path

## Task 44: Validate the split between live new-project PM and hybrid in-project PM

Type: Validation Task
Status: DONE
Requirement: R22

Goal:
Confirm the new live PM path improves brand-new project discovery without collapsing the existing hybrid PM workspace.

Requirements:
- Validate the New Project tab uses the live PM flow
- Validate the in-project PM workspace still uses the hybrid planner
- Validate reviewed live drafts still produce a clean project scaffold

Constraints:
- Keep validation deterministic by mocking the live PM runtime
- Do NOT attempt end-to-end network validation in the local test suite

Validation:
- Run unit coverage for the live PM thread flow
- Run the project-local eval path

Output:
- Which live-path behaviors were validated
- Whether the hybrid/live split stayed intact

## Task 45: Add lifecycle-derived implementation progress metadata

Type: Feature Task
Status: DONE
Requirement: R23

Goal:
Make implementation runs expose clear progress values and one-line stage explanations derived from the existing run lifecycle.

Requirements:
- Add deterministic helpers for implementation progress percentage and status explanation
- Cover queued, running, completed, failed, and unknown states
- Keep the progress approximate and lifecycle-derived rather than time-derived
- Preserve backward compatibility for existing implementation run records

Constraints:
- Do NOT introduce a new implementation runtime model
- Do NOT add precise remaining-time estimates
- Do NOT weaken the one-active-run-per-project lock

Validation:
- Add unit coverage for implementation progress metadata
- Run the project-local validation path

Output:
- Which progress values and explanations are exposed
- Whether existing run records remain compatible

## Task 46: Show implementation progress in requirement cards

Type: Feature Task
Status: DONE
Requirement: R23

Goal:
Update the requirement card implementation controls so active implementation is visibly in progress and explains what is happening.

Requirements:
- Show a progress bar on the requirement card after implementation starts
- Show a concise one-line explanation for the current implementation stage
- Show locked-state context on other eligible requirement cards while a project implementation is active
- Preserve completed and failed summary/error display

Constraints:
- Keep the UI refresh-based for this slice
- Keep implementation logs out of the requirement card surface
- Do NOT add multi-run controls

Validation:
- Add deterministic coverage where practical for UI-facing progress metadata
- Run the project-local validation path
- Manually inspect the implementation UI path if feasible

Output:
- What changed in the implementation card UI
- How active, locked, completed, and failed states appear

## Task 47: Define project preview availability and launch metadata

Type: Feature Task
Status: DONE
Requirement: R24

Goal:
Create a small, deterministic project-preview model so the control panel can decide whether a project can be opened for interactive testing.

Requirements:
- Detect whether a project has a previewable local application entry point
- Expose preview availability, target command, URL, and user-facing status text through workspace helpers
- Keep preview metadata derived from existing project files rather than introducing a separate source of truth
- Support Streamlit-based local projects as the first previewable application type

Constraints:
- Do NOT introduce hosted or remote preview infrastructure in this slice
- Do NOT add deep health diagnostics beyond basic preview availability
- Do NOT assume every AI Builder OS project has a runnable web UI
- Keep the model extensible for other preview runtimes later

Validation:
- Add unit coverage for previewable and non-previewable project detection
- Run the project-local validation path

Output:
- What preview metadata is exposed
- Which project types are previewable in the first slice
- Any runtime types intentionally deferred

## Task 48: Add project preview launch controls to the control panel

Type: Feature Task
Status: DONE
Requirement: R24

Goal:
Let users open a previewable executed project from the control panel in a new browser tab for testing and demos.

Requirements:
- Add a clear `Preview project` action for selected projects that have a previewable local app
- Start or reuse the local preview server needed for that project before opening the preview URL
- Open the preview URL in a new browser tab
- Show concise status or error feedback when preview launch is unavailable or fails
- Preserve existing project navigation, requirement management, and implementation controls

Constraints:
- Preserve the local-first control-panel model
- Do NOT add a full process manager or trace console
- Do NOT block the UI with long-running foreground preview commands
- Avoid significant lag by launching previews through a lightweight background process

Validation:
- Add deterministic coverage for launch command construction and preview state handling where practical
- Run the project-local validation path
- Manually inspect the preview button path if feasible

Output:
- Where the preview action appears
- How the preview process is launched or reused
- What feedback appears for available and unavailable projects

## Task 49: Validate project preview behavior across project states

Type: Validation Task
Status: DONE
Requirement: R24

Goal:
Confirm the project preview flow works for runnable projects and fails clearly for projects without a previewable application.

Requirements:
- Validate that a previewable project exposes an enabled preview action
- Validate that a non-previewable project explains why preview is unavailable
- Validate that preview launch preserves the existing control-panel workflow state
- Validate that the new behavior remains browser-compatible by using standard links/new-tab behavior

Constraints:
- Keep validation local and deterministic where possible
- Do NOT require remote hosting or external browser automation for this slice
- Do NOT expand validation into deep project health diagnostics

Validation:
- Run unit tests for preview metadata and launch behavior
- Run the scenario eval path
- Record any manual preview checks that could not be automated

Output:
- Which preview states were validated
- Whether browser/new-tab behavior has any remaining manual validation gap

## Task 50: Generalize the agent workspace foundation beyond PM

Type: Feature Task
Status: DONE
Requirement: R25

Goal:
Turn the `Agents` tab into a shared multi-agent workspace foundation instead of a PM-only special case.

Requirements:
- Support a shared agent selector and mode selector model for multiple agents
- Keep PM working as a live requirement-discovery chat
- Reuse the existing file-backed agent-thread store
- Preserve the distinction between conversation state, workflow state, and execution state

Constraints:
- Do NOT reintroduce separate bespoke project tabs for each role
- Do NOT break the existing PM live discovery flow
- Keep the architecture extensible for later QA and Engineer surfaces

Validation:
- Add deterministic coverage for the expanded agent workspace configuration
- Run the project-local validation path

Output:
- Which agents and modes are supported in the first shared workspace slice
- How the shared workspace avoids PM-only hard-coding

## Task 51: Reintroduce Experience Designer through the shared Agents workspace

Type: Feature Task
Status: DONE
Requirement: R25

Goal:
Expose Experience Designer as a live agent inside the shared `Agents` workspace and reconnect it to the existing experience-finding workflow.

Requirements:
- Add Experience Designer with:
  - `Feedback Synthesis`
  - `Usability Review`
- Use a live chat flow rather than the old removed project tab
- Let Experience Designer draft one structured finding at a time
- Save reviewed findings into the existing experience-finding artifact model

Constraints:
- Preserve the existing recommendation-type and handoff-state model
- Do NOT reintroduce a standalone Experience Designer tab

Validation:
- Add deterministic coverage for drafting and saving an Experience Designer finding
- Run the project-local validation path

Output:
- How Experience Designer appears inside `Agents`
- How findings move from thread draft to workflow artifact

## Task 52: Add UI Designer as a first-class agent workspace surface

Type: Feature Task
Status: DONE
Requirement: R25

Goal:
Add a UI Designer agent that can discuss visual direction, aesthetics, interaction design, layout, and interface polish.

Requirements:
- Add UI Designer with:
  - `Design Direction`
  - `UI Review`
- Use a live chat flow and let the agent draft one design brief at a time
- Keep the first slice grounded in the shared thread model
- Keep the UI Designer role distinct from Experience Designer

Constraints:
- Do NOT turn UI Designer into PM or Engineer
- Do NOT introduce a large new design-artifact system in this first slice

Validation:
- Add deterministic coverage for drafting and archiving a UI Designer brief
- Run the project-local validation path

Output:
- Which UI Designer modes are available
- How design briefs are surfaced in the first slice

## Task 53: Add Orchestrator to the Agents workspace as a code-driven control surface

Type: Feature Task
Status: DONE
Requirement: R25

Goal:
Expose Orchestrator inside the shared `Agents` workspace without turning it into a freeform live-chat persona.

Requirements:
- Add Orchestrator to the agent selector
- Show the current next role, next action, and why
- Reuse the deterministic workflow logic already used by the OS control layer
- Keep the surface honest about being code-driven and authoritative

Constraints:
- Do NOT make Orchestrator a freeform live chat in this slice
- Keep the logic aligned with the existing file-backed workflow rules

Validation:
- Add deterministic coverage for Orchestrator’s in-app recommendation behavior
- Run the project-local validation path

Output:
- What Orchestrator shows inside the agent workspace
- How it stays aligned with the OS control layer

## Task 54: Add a workflow inbox surface to the control panel

Type: Feature Task
Status: DONE
Requirement: R26

Goal:
Give the Product Director one inbox surface for active workflow state across the OS.

Requirements:
- Add a top-level `Inbox` surface
- Show active items across the OS, including:
  - approvals
  - PM clarifications
  - waiting agent threads
  - routed experience findings
  - active implementation runs
- Support filtered views for:
  - waiting
  - blocked
  - routed
  - running

Constraints:
- Keep the inbox file-backed and local-first
- Do NOT replace the underlying workflow artifacts
- Keep the first slice concise and operator-friendly

Validation:
- Add deterministic coverage for inbox item collection
- Run the project-local validation path

Output:
- Which workflow states are surfaced in the inbox
- Which filter buckets are supported in the first slice

## Task 55: Add explicit approval artifacts and actions for draft transitions

Type: Feature Task
Status: DONE
Requirement: R26

Goal:
Turn important draft transitions into durable approval objects rather than button side effects.

Requirements:
- Add file-backed approval artifacts
- Support approval requests for:
  - PM requirement drafts
  - Experience Designer findings
  - UI Designer design briefs
- Support explicit approve and reject actions
- On approval, persist the reviewed output into its correct destination

Constraints:
- Keep the approval model small and explicit in the first slice
- Do NOT require full multi-user permissioning in this phase

Validation:
- Add deterministic coverage for approval request, approval, and rejection flows
- Run the project-local validation path

Output:
- Which draft transitions use approvals
- How approval resolution affects workflow state

## Task 56: Align orchestration and status tooling with the approval layer

Type: Validation Task
Status: DONE
Requirement: R26

Goal:
Keep the deterministic OS control layer aligned with the new approval and inbox model.

Requirements:
- Treat open approvals as active workflow state in Orchestrator
- Surface approval counts in project/workspace status tooling
- Preserve the existing workflow-state contract for clarifications, findings, threads, and runs

Constraints:
- Keep the control layer deterministic
- Do NOT introduce a second interpretation of workflow state

Validation:
- Run the project-local validation path
- Run deterministic project status and orchestrator checks

Output:
- How approvals affect routing
- What status tooling now reports

## Task 57: Detect durable ambiguity in live PM discovery

Type: Feature Task
Status: DONE
Requirement: R33

Goal:
Allow the live PM discovery agent to raise a durable clarification automatically when a materially blocking ambiguity should not be silently assumed.

Requirements:
- Extend the live PM turn model to support a clarification outcome
- Let PM use that outcome selectively for structurally meaningful ambiguity
- Persist the clarification into the existing PM clarification store without requiring manual creation

Constraints:
- Do NOT turn every normal follow-up question into a durable clarification
- Keep the PM thread grounded in the existing file-backed workflow model

Validation:
- Add deterministic coverage for auto-generated clarification creation
- Run the project-local validation path

Output:
- How PM distinguishes a durable clarification from an ordinary next-turn question
- What gets written when PM blocks on ambiguity

## Task 58: Resume blocked PM threads from Inbox clarification answers

Type: Feature Task
Status: DONE
Requirement: R33

Goal:
Let the Product Director answer a PM-generated clarification from the Inbox and continue the blocked PM discovery thread cleanly.

Requirements:
- Surface the clarification questions in the Inbox
- Allow the Product Director to answer a thread-linked clarification directly there
- Resolve the clarification and resume the linked PM thread after the answer is submitted

Constraints:
- Keep the first slice single-reply and local-first
- Preserve the existing manual resolve behavior for non-thread clarifications

Validation:
- Add deterministic coverage for answering and resuming a blocked PM thread
- Run the project-local validation path

Output:
- How Inbox answers resume PM discovery
- How clarification resolution affects thread state

## Task 59: Align PM clarification messaging with the automatic flow

Type: Validation Task
Status: DONE
Requirement: R33

Goal:
Keep the control-panel surfaces honest and coherent once durable PM clarifications are created automatically.

Requirements:
- Update UI messaging so blocked PM threads point the Product Director to Inbox
- Keep Inbox/orchestration wording meaningful for both requirement-linked and thread-linked clarifications
- Preserve deterministic workflow-state reporting

Constraints:
- Do NOT remove the requirement-page clarification controls in this slice
- Keep the workflow state model compatible with existing tests and status tooling

Validation:
- Run the project-local validation path

Output:
- How PM clarification state is described across the UI and deterministic workflow layer

## Task 60: Add full approval review details to Inbox approval cards

Type: Feature Task
Status: DONE
Requirement: R31

Goal:
Let the Product Director inspect the real underlying approval content before approving or rejecting it.

Requirements:
- Add a review surface inside Inbox approval cards
- Show the full draft content for:
  - PM requirement drafts
  - Experience Designer findings
  - UI Designer design briefs

Constraints:
- Keep the first slice compact and local-first
- Reuse the existing approval payloads rather than introducing a separate review store

Validation:
- Add deterministic coverage for approval review content
- Run the project-local validation path

Output:
- What information is visible before approval
- How different approval types are rendered

## Task 61: Keep Inbox approval review aligned with existing approval actions

Type: Feature Task
Status: DONE
Requirement: R31

Goal:
Improve approval reviewability without changing the underlying approval flow semantics.

Requirements:
- Keep approve and reject actions in the same Inbox card
- Preserve existing approval resolution behavior after adding review details
- Ensure the review surface remains truthful to the stored artifact

Constraints:
- Do NOT add a second approval workflow
- Do NOT hide the underlying approval type or source agent

Validation:
- Run the project-local validation path

Output:
- How review details coexist with approve and reject actions

## Task 62: Record the approval reviewability improvement in product state

Type: Validation Task
Status: DONE
Requirement: R31

Goal:
Keep product files and docs aligned after making Inbox approvals reviewable.

Requirements:
- Update tracked product state for the completed slice
- Keep docs and review lists aligned with the new behavior

Constraints:
- Keep the change tightly scoped to approval reviewability

Validation:
- Run the project-local validation path

Output:
- Which product/workflow records changed for the slice

## Task 63: Auto-run PM completion after approved review artifacts

Type: Feature Task
Status: DONE
Requirement: R34

Goal:
Turn approved Experience Designer findings and UI Designer reviews into real workflow outcomes automatically instead of stopping at artifact approval.

Requirements:
- After approving an Experience Designer finding, run a PM completion step automatically
- After approving a UI Designer review, run the same PM completion step automatically
- Let PM completion choose between:
  - create a backlog requirement now
  - request Product Director confirmation that the review should stay out of scope

Constraints:
- Keep the completion logic visible and file-backed
- Do NOT hide the resulting backlog requirement or scope confirmation from the Product Director

Validation:
- Add deterministic coverage for the backlog path
- Add deterministic coverage for the scope-confirmation path
- Run the project-local validation path

Output:
- What PM completion now does after approval
- How each branch is persisted in workflow state

## Task 64: Make scope-confirmation outcomes actionable in Inbox

Type: Feature Task
Status: DONE
Requirement: R34

Goal:
Ensure the out-of-scope branch still ends in a clear Product Director decision rather than a dead-end approval.

Requirements:
- Add a scope-confirmation approval type for PM completion outcomes
- Show the PM rationale and fallback backlog requirement in Inbox
- Let the Product Director either:
  - confirm out of scope
  - send the item to backlog instead

Constraints:
- Keep the UI language explicit about the decision being made
- Reuse the existing approval surface rather than inventing a separate queue

Validation:
- Add deterministic coverage for Inbox labels and fallback backlog behavior
- Run the project-local validation path

Output:
- How out-of-scope confirmation appears to the Product Director
- What happens when the Product Director sends the item to backlog instead

## Task 65: Align review-artifact state with automatic completion

Type: Validation Task
Status: DONE
Requirement: R34

Goal:
Keep approved review artifacts and their downstream workflow state consistent after adding PM completion automation.

Requirements:
- Mark Experience Designer findings resolved once PM completion finishes them
- Preserve approved UI review output while still driving a downstream outcome
- Keep approval history, backlog changes, and thread state aligned

Constraints:
- Do NOT leave approved reviews stranded in a half-complete routed state

Validation:
- Run the project-local validation path

Output:
- How experience findings, UI review threads, and approvals stay aligned after completion

## Task 66: Detect UI and experience triggers in requirement implementation routing

Type: Feature Task
Status: DONE
Requirement: R44

Goal:
Teach the OS to recognize when pending implementation work is meaningfully about usability/experience or UI design, not just engineering execution.

Requirements:
- Add shared trigger detection for:
  - experience/usability-heavy requirements
  - UI/visual-heavy requirements
- Keep the trigger logic lightweight and deterministic
- Reuse the same trigger logic across the control panel and deterministic orchestration helper

Constraints:
- Do NOT remove the existing Architect trigger path for structural work
- Keep the heuristic conservative enough that obvious user-facing work is routed correctly without turning every requirement into a design review

Validation:
- Add deterministic coverage for experience-trigger routing
- Add deterministic coverage for UI-trigger routing
- Run the project-local validation path

Output:
- What trigger types were added
- How the OS decides which design agent should run before Engineer

## Task 67: Route pending UI and experience work to the right design agent before Engineer

Type: Feature Task
Status: DONE
Requirement: R44

Goal:
Make the real workflow route UI-heavy work to UI Designer and experience-heavy work to Experience Designer before engineering starts.

Requirements:
- Update the deterministic Orchestrator helper to route:
  - experience-heavy pending work -> Experience Designer
  - UI-heavy pending work -> UI Designer
- Update the in-app Orchestrator to use the same routing behavior
- Preserve Architect precedence for structural requirements

Constraints:
- Keep routing explainable in the user-facing `why` text
- Do NOT skip straight to Engineer when a design-agent review is clearly warranted

Validation:
- Add deterministic coverage for the new routing branches
- Run the project-local validation path

Output:
- How pending implementation work is now routed
- How the role precedence works across Architect, Experience Designer, UI Designer, and Engineer

## Task 68: Align the implementation prompt with design-agent routing

Type: Validation Task
Status: DONE
Requirement: R44

Goal:
Make the background implementation runner honest about when UI Designer or Experience Designer must be part of the workflow.

Requirements:
- Update the requirement implementation prompt so relevant requirements explicitly mention:
  - do not skip Experience Designer
  - do not skip UI Designer
- Keep the prompt aligned with deterministic Orchestrator behavior rather than inventing a second workflow

Constraints:
- Keep the prompt focused and requirement-specific
- Do NOT hard-code design-agent guidance onto unrelated requirements

Validation:
- Add deterministic coverage for prompt guidance on a requirement that triggers both design-agent paths
- Run the project-local validation path

Output:
- What extra guidance the implementation runner now includes
- How the prompt stays aligned with the control-layer routing rule

## Task 69: Replace blind agent dropdowns with guided selection surfaces

Type: Feature Task
Status: DONE
Requirement: R45

Goal:
Help the Product Director choose the right agent intentionally instead of relying on blind dropdowns.

Requirements:
- Replace agent dropdown-first selection with a more explorable surface
- Show enough explanation for each agent to support confident choice
- Keep the existing agent workflows intact underneath

Constraints:
- Keep the surface lightweight and local-first
- Do NOT turn the agent workspace into a separate documentation browser

Validation:
- Run the project-local validation path

Output:
- What changed in agent selection
- How users now understand the available agents up front

## Task 70: Make mode selection more self-explanatory

Type: Feature Task
Status: DONE
Requirement: R45

Goal:
Make agent modes feel intentional and understandable at the moment of choice.

Requirements:
- Show mode descriptions at the moment of selection
- Preserve the existing mode model while making it easier to understand
- Keep the mode decision lightweight enough not to bog down the workflow

Constraints:
- Do NOT broaden this into the inferred-mode work tracked separately

Validation:
- Run the project-local validation path

Output:
- What changed in mode selection
- How the user learns the meaning of each mode

## Task 71: Rework Inbox hierarchy around workflow state groups

Type: Feature Task
Status: DONE
Requirement: R46

Goal:
Make the Inbox easier to scan by grouping items according to workflow state rather than presenting one long same-weight list.

Requirements:
- Group inbox workflow items by state
- Preserve approval actions and existing workflow detail
- Keep waiting, blocked, routed, and running work readable at a glance

Constraints:
- Keep the Inbox focused on workflow coordination
- Do NOT turn the Inbox into a second general-purpose workspace

Validation:
- Run the project-local validation path

Output:
- How Inbox grouping changed
- What now scans more clearly

## Task 72: Strengthen approval-card hierarchy without changing approval semantics

Type: Feature Task
Status: DONE
Requirement: R46

Goal:
Make approval requests feel more obviously actionable and distinct from lower-priority workflow items.

Requirements:
- Improve approval-card hierarchy and labeling
- Keep review details and approve/reject actions intact
- Preserve the truthful mapping between approval type and workflow meaning

Constraints:
- Do NOT invent a second approval workflow

Validation:
- Run the project-local validation path

Output:
- What changed in approval presentation
- How the Inbox now distinguishes approvals from other workflow states

## Task 73: Refine project-card composition and action framing

Type: Feature Task
Status: DONE
Requirement: R47

Goal:
Make project cards feel more like real entry points into work and less like generic status boxes.

Requirements:
- Improve the hierarchy of project identity, state, and action
- Preserve compact two-column layout
- Keep actions obvious without making the cards noisy

Constraints:
- Keep the visual language restrained
- Do NOT broaden this into a full workspace redesign

Validation:
- Run the project-local validation path

Output:
- What changed in the project cards
- Why the new composition feels more intentional

## Task 74: Reduce repetitive framing across core control-panel surfaces

Type: Validation Task
Status: DONE
Requirement: R47

Goal:
Reduce the sense that every screen is made of repeated same-weight bordered blocks.

Requirements:
- Remove or soften repetition where possible in the updated workspace, projects, and inbox surfaces
- Keep the product calm and legible rather than decorative

Constraints:
- Prefer focused hierarchy changes over sweeping restyles

Validation:
- Run the project-local validation path

Output:
- What repetitive framing was reduced
- How the updated surfaces feel lighter and easier to scan

## Task 75: Surface open approval requests on the workspace

Type: Feature Task
Status: DONE
Requirement: R29

Goal:
Let the Product Director see pending approval decisions from the Workspace page without first navigating to Inbox.

Requirements:
- Add a workspace-level approval section when open approvals exist
- Show a concise summary for each open approval, including project, source agent, title, and summary
- Keep longer approval details available through progressive disclosure rather than making the Workspace noisy
- Preserve the existing Inbox approval surface and approval workflow semantics

Constraints:
- Do NOT create a second approval data model
- Do NOT change what approve or reject means for any approval type
- Keep the Workspace page responsive by using the existing lightweight approval store

Experience Designer guidance:
- The approval section should reduce missed decisions by making waiting approvals visible at the point where the operator starts work
- The section should not become a second Inbox; it should focus only on decision-ready approvals

UI Designer guidance:
- Place the approval section near the top of Workspace Summary, after the high-level metrics and before the agent cards
- Use compact hierarchy: clear section title, small metadata, concise summary, and hidden full draft detail

Validation:
- Add deterministic coverage for workspace approval filtering and summary metadata
- Run the project-local validation path

Output:
- What workspace approval visibility was added
- How the surface stays distinct from the full Inbox

## Task 76: Add direct workspace approval actions

Type: Feature Task
Status: DONE
Requirement: R29

Goal:
Let the Product Director approve pending requests directly from the Workspace page.

Requirements:
- Add approve actions to each workspace approval item
- Preserve the existing reject action where it already exists for approval requests
- Reuse existing approval labels so scope confirmations keep their distinct outcome language
- Rerun the page after a decision so resolved approvals disappear from the workspace list

Constraints:
- Do NOT bypass existing approval handlers
- Do NOT add approval actions for non-approval inbox items in this requirement
- Do NOT broaden the Workspace page into full workflow-state management

Experience Designer guidance:
- The user should be able to resolve a simple approval from the Workspace with the same confidence as in Inbox
- Full draft detail should remain accessible before approving to avoid accidental decisions based on too little context

UI Designer guidance:
- Keep action buttons close to the corresponding approval summary
- Avoid visually over-weighting reject/destructive actions compared with the primary approval path

Validation:
- Add deterministic coverage that the workspace uses the same approval button labels as Inbox
- Run the project-local validation path

Output:
- What direct workspace approval actions were added
- How action semantics remain aligned with Inbox

## Task 77: Add a sprint planning model for backlog requirements

Type: Feature Task
Status: DONE
Requirement: R50

Goal:
Introduce a first-class project sprint model so backlog requirements can be grouped into an intentional execution batch.

Requirements:
- Add durable sprint state per project
- Allow backlog requirements to be added to a sprint
- Allow sprint items to be removed and reordered before sprint execution begins

Constraints:
- Keep Sprint V1 to one sprint plan per project
- Do NOT introduce project-internal parallel execution

Validation:
- Run the project-local validation path

Output:
- What sprint state was added
- How backlog requirements now move into a sprint plan

## Task 78: Add sprint controls to the requirements UI

Type: Feature Task
Status: DONE
Requirement: R50

Goal:
Make sprint planning and execution accessible from the control panel without forcing the operator into direct file editing.

Requirements:
- Show sprint state in the requirements surface
- Let the Product Director add backlog items into a sprint from the UI
- Show sprint ordering and provide clear sprint actions

Constraints:
- Keep the UI truthful and restrained
- Do NOT hide the distinction between backlog planning and active execution

Validation:
- Run the project-local validation path

Output:
- What sprint controls were added in the UI
- How the requirements surface now supports sprint planning

## Task 79: Launch the first sprint requirement immediately and keep execution sequential

Type: Feature Task
Status: DONE
Requirement: R50

Goal:
Ensure starting a sprint turns into real implementation work rather than just changing labels.

Requirements:
- Starting a sprint should activate and launch the first requirement immediately
- Only one implementation run should remain active per project
- Sprint progression should advance requirement by requirement in sprint order

Constraints:
- Preserve the existing one-active-implementation-per-project rule
- Do NOT implement parallel sprint execution in V1

Validation:
- Run the project-local validation path

Output:
- How sprint start triggers real implementation
- How sequential execution is enforced

## Task 80: Block sprint progression visibly when a requirement needs intervention

Type: Validation Task
Status: DONE
Requirement: R50

Goal:
Prevent the sprint from silently skipping or looping when a requirement run finishes in a state that still needs attention.

Requirements:
- Surface a blocked sprint state when the current requirement is not ready to advance
- Require explicit continuation after the operator resolves the issue
- Keep the current requirement visible so the blocker is understandable

Constraints:
- Prefer clear operator control over aggressive auto-retry behavior

Validation:
- Run the project-local validation path

Output:
- How sprint blocking is surfaced
- How the operator resumes controlled progression

## Task 81: Separate top-level and project-level navigation presentation

Type: Feature Task
Status: DONE
Requirement: R35

Goal:
Make the two navigation levels feel visibly distinct so the Product Director can tell whether they are moving across the whole control panel or inside a selected project.

Requirements:
- Keep the existing top-level sections and project-level sections intact
- Give the top-level navigation an explicit main-navigation label
- Change project-level navigation away from the same horizontal tab-like presentation used by top-level navigation
- Preserve the existing Workspace, Projects, Inbox, New Project, Requirements, and Agents destinations

Constraints:
- Do NOT restructure the broader information architecture
- Do NOT remove existing project entry, requirement, agent, inbox, or new-project flows
- Keep the change restrained and consistent with the existing Streamlit control-panel style

Experience Designer guidance:
- The interaction should answer "am I navigating the whole OS or this project?" at a glance
- Project navigation should sit close to project identity and avoid looking like a duplicate of the global navigation

UI Designer guidance:
- Use placement, orientation, and labels to distinguish hierarchy before adding decorative styling
- Keep the selected project section readable without adding a heavy card-within-card layout

Validation:
- Add deterministic coverage for the navigation labels/orientation contract
- Run the project-local validation path

Output:
- What changed in the navigation hierarchy
- How the update reduces dual-level confusion

## Task 82: Preserve project workflow access after navigation changes

Type: Feature Task
Status: DONE
Requirement: R35

Goal:
Ensure the revised navigation keeps the same project workflows reachable and understandable.

Requirements:
- Confirm Requirements remains the default project section
- Confirm Agents remains reachable from the project-level navigation
- Keep back-to-projects behavior unchanged
- Keep pending agent focus and project-open state behavior compatible with the revised navigation

Constraints:
- Do NOT introduce a new workflow state model
- Do NOT change the agent mode or requirement editing surfaces beyond what is needed for navigation clarity

Experience Designer guidance:
- The revised flow should reduce navigation uncertainty without making common project actions slower

UI Designer guidance:
- Keep the project nav compact enough that Requirements and Agents content remain the primary focus

Validation:
- Add deterministic coverage for default project-section behavior and pending agent focus compatibility where practical
- Run the project-local validation path

Output:
- Which existing flows were preserved
- Any intentional limits in the navigation update

## Task 83: Validate and close the navigation usability slice

Type: Validation Task
Status: DONE
Requirement: R35

Goal:
Verify the R35 navigation update and close the requirement state only after validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R35 DONE only if all linked tasks are DONE and validation passes

Constraints:
- Keep validation local and deterministic
- Do NOT claim survey-based success metrics are met without user-testing evidence

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 152: Define repo-link alignment for the public showcase

Type: Design Task
Status: DONE
Requirement: R70

Goal:
Make the public showcase resilient to public-repo link changes without requiring ad hoc code edits.

Requirements:
- Avoid burying the public repo target in multiple hardcoded strings
- Keep local and deployed showcase links easy to align through one explicit configuration point
- Make the handoff obvious for publication time

Constraints:
- Keep the handoff lightweight and configuration-driven
- Keep the current showcase behavior working locally

Validation:
- Add deterministic coverage for the configurable repo URL

Output:
- Clean public-repo link alignment model

## Task 153: Implement configurable public repo links and documentation

Type: Feature Task
Status: DONE
Requirement: R70

Goal:
Let the showcase point at the final public GitHub repo through one explicit configuration point and document that handoff clearly.

Requirements:
- Add a single public-repo URL setting for the showcase
- Use that setting for:
  - workspace repo links
  - project-folder GitHub links
- Document the setting in the root README and showcase README

Constraints:
- Preserve a sensible default while allowing the final public repo target to be set explicitly
- Keep the public visitor experience unchanged aside from link correctness

Validation:
- Showcase tests cover repo URL override behavior

Output:
- Configurable public repo links
- Clear publication-time handoff docs

## Task 154: Validate and close R70

Type: Validation Task
Status: DONE
Requirement: R70

Goal:
Close R70 only after the repo-link configuration path is working and documented.

Requirements:
- Run the showcase test path
- Keep root and showcase docs aligned
- Record the handoff decision in project memory

Validation:
- `.venv/bin/python -m unittest showcase.tests.test_app`

Output:
- Validation results
- Requirement closure state

## Task 149: Define the public Streamlit showcase shape

Type: Design Task
Status: DONE
Requirement: R69

Goal:
Create a public-facing Streamlit app concept that explains AI Builder OS clearly without using the raw operator control panel as the first public impression.

Requirements:
- Keep the operator control panel separate from the public showcase
- Explain:
  - what the OS is
  - how the workflow works
  - what projects exist in the workspace
  - how someone can try it locally
- Keep the experience simple enough for first-time visitors

Constraints:
- Do not turn the showcase into a fake live control panel
- Keep the public story honest about what is local-first and what remains an internal operator workflow

Validation:
- The showcase structure should be documented and implemented as a dedicated Streamlit app entrypoint

Output:
- Clear public showcase structure

## Task 150: Build the public Streamlit showcase app

Type: Feature Task
Status: DONE
Requirement: R69

Goal:
Implement a polished public Streamlit showcase app that introduces AI Builder OS and its example projects.

Requirements:
- Add a dedicated Streamlit showcase app outside the operator control panel
- Include sections for:
  - overview
  - workflow
  - projects
  - how to try it
- Add supporting showcase documentation
- Update root docs so the showcase has a clear local run path

Constraints:
- Keep the showcase lighter and more curated than the operator control panel
- Avoid requiring live model access just to use the showcase

Validation:
- Add lightweight deterministic coverage for the showcase app helpers

Output:
- Public showcase Streamlit app

## Task 151: Validate and close R69

Type: Validation Task
Status: DONE
Requirement: R69

Goal:
Close R69 only after the showcase app, docs, and lightweight validation all work cleanly.

Requirements:
- Run the OS Control Panel validation path
- Run the showcase test path
- Keep the public-showcase scope aligned with the requirement and supporting project context

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- `.venv/bin/python -m unittest showcase.tests.test_app`

Output:
- Validation results
- Requirement closure state

## Task 146: Define the public repo readiness slice

Type: Design Task
Status: DONE
Requirement: R68

Goal:
Turn public publication into an explicit product slice so the repo can become a high-quality showcase rather than a private operating directory with a README.

Requirements:
- Define what “public-ready” means for this workspace
- Separate public-repo readiness from the later public Streamlit showcase app
- Capture the need for:
  - clearer repo story
  - public-safe state review
  - setup quality
  - validation clarity
  - media/demo checklist

Constraints:
- Do not start building the showcase app in this slice
- Keep the repo honest about what is local-first and what is still evolving

Validation:
- Update requirement framing to reflect the public-repo readiness split

Output:
- Clear public-repo readiness scope

## Task 147: Improve public repo narrative and publication process guidance

Type: Feature Task
Status: DONE
Requirement: R68

Goal:
Make the workspace easier to understand and safer to publish by tightening the repo narrative and clarifying the publication process.

Requirements:
- Improve the root README so a visitor can understand:
  - what AI Builder OS is
  - what the control panel is
  - what the example projects demonstrate
  - how to run meaningful surfaces locally
- Document the publication process clearly enough that repo curation and publication checks can be performed intentionally
- Clarify in project/docs language that operational `data/` is not the canonical product backlog
- Preserve the distinction between the operator control panel and the later public showcase app

Constraints:
- Avoid pretending the repo is already a hosted multi-user product
- Keep the docs grounded in the real implementation

Validation:
- Review the updated README and publication-process guidance for internal consistency

Output:
- Stronger public-facing repo narrative
- Clear publication-process guidance

## Task 148: Validate and close R68

Type: Validation Task
Status: DONE
Requirement: R68

Goal:
Close R68 only after the public repo readiness docs are in place and the repo still validates cleanly.

Requirements:
- Run the OS Control Panel validation path
- Run workspace project-structure validation
- Record the public-repo readiness decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- `python tools/validate_project_structure.py`

Output:
- Validation results
- Requirement closure state

## Task 107: Establish R54 navigation experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R54

Goal:
Constrain the broad navigation-clarity requirement into a focused, implementable navigation improvement before engineering changes.

Requirements:
- Use Experience Designer guidance to identify the main workflow problem as orientation cost between workspace-level navigation and project-level navigation
- Use UI Designer guidance to make navigation labels task-oriented and visually distinct without adding a new navigation model
- Preserve existing Workspace, project selection, Inbox, project creation, Requirements, and Agents behavior
- Keep the first implementation slice focused on existing navigation surfaces rather than broad UI redesign

Constraints:
- Do NOT add full workflow execution control, deep task inspection, or backend navigation semantics
- Do NOT introduce a third-party UI dependency
- Do NOT claim the 20% task-completion success metric from deterministic validation alone
- Keep the design compatible with native Streamlit reruns and existing session-state routing

Experience Designer guidance:
- User problem: the current top-level navigation makes users spend extra effort locating where to open a project, create a project, inspect the inbox, or switch within a selected project
- Affected workflow: opening the control panel, choosing the right workspace section, then moving inside a selected project
- Evidence: R54 explicitly reports navigation clarity and efficiency problems, and prior project memory says Workspace should stay orienting while Inbox remains action-focused
- Confidence: Medium, based on explicit requirement language and repeated prior navigation/Workspace clarity work, but without new measured task-completion data
- Recommendation: make workspace-level destinations read as tasks, keep project-level navigation visibly separate, and preserve the current bounded V1 surface area

UI Designer guidance:
- Rename ambiguous top-level destinations so the route labels communicate the job: workspace overview, project opening, workflow inbox, and project creation
- Keep top-level navigation horizontal and project navigation vertical so hierarchy is visible at a glance
- Keep the project-level navigation compact in the left column and avoid adding decorative navigation cards
- Use native Streamlit controls and small helper functions for deterministic validation rather than custom navigation components

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for top-level labels, destination intent, and project-level navigation separation

Output:
- R54 usability and UI direction for implementation
- Explicit limits that keep navigation work inside a focused UI slice

## Task 108: Improve main and project navigation clarity

Type: Feature Task
Status: DONE
Requirement: R54

Goal:
Make the existing navigation easier to understand and faster to use by clarifying destination labels and preserving a visible distinction between workspace-level and project-level movement.

Requirements:
- Rename top-level navigation destinations from generic section names to task-oriented labels where needed
- Keep Workspace and Inbox available as stable top-level destinations
- Keep project opening separate from project creation in the top-level navigation
- Keep Requirements and Agents as project-level destinations shown only inside a selected project
- Preserve session-state routing from Workspace cards, Inbox thread links, and project open/back actions

Constraints:
- Do NOT reintroduce a top-level Project Detail tab
- Do NOT change project file parsing, workflow artifact state, sprint behavior, or approval behavior
- Do NOT remove the existing project preview or Back to projects controls
- Do NOT add custom JavaScript navigation

Validation:
- Add or update deterministic unit tests for navigation labels, label intent, and project-level navigation separation
- Run the project-local validation path

Output:
- Updated navigation labels/helper functions
- Validation evidence that routing structure remains bounded and distinct

## Task 109: Validate and close R54

Type: Validation Task
Status: DONE
Requirement: R54

Goal:
Close R54 only after the focused navigation clarity slice is implemented and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R54 DONE only if linked R54 tasks are DONE and validation passes
- Record any reusable navigation design decision in project memory

Constraints:
- Keep validation local and reproducible
- Treat the 20% task-completion improvement as a future user-feedback metric, not deterministic proof
- Treat remaining open questions about exact confusing elements and post-launch satisfaction as future research input rather than blockers for this scoped slice

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 84: Restructure the requirements page around priority focus

Type: Feature Task
Status: DONE
Requirement: R36

Goal:
Make the Requirements page easier to scan by showing the most important unfinished work before lower-priority or planning-only detail.

Requirements:
- Separate unfinished requirements into clear priority/workflow groups instead of one noisy active-and-backlog list
- Put high-priority and in-progress/new requirements ahead of lower-priority backlog requirements
- Preserve existing requirement editing, ordering, sprint planning, clarification, deletion, and implementation controls
- Add concise metadata labels so each requirement card communicates status, priority, and effort before the user expands it

Constraints:
- Do NOT change requirement storage or backend data structures
- Do NOT remove completed-requirement reference visibility
- Keep the Streamlit layout restrained and native-component-first

Experience Designer guidance:
- The page should answer "what needs attention first?" before exposing every editable field
- Treat the 20% satisfaction score as a post-implementation feedback target, not a deterministic validation claim

UI Designer guidance:
- Prefer grouping, labels, and progressive disclosure over decorative styling
- Avoid adding a third-party Streamlit component unless native layout cannot support the interaction

Validation:
- Add deterministic coverage for requirement grouping, priority ordering, and card metadata
- Run the project-local validation path

Output:
- What grouping model was added
- How priority work is made easier to find

## Task 85: Preserve requirements workflow controls in the cleaner layout

Type: Feature Task
Status: DONE
Requirement: R36

Goal:
Ensure the cleaner Requirements page does not make existing project-management actions harder to reach.

Requirements:
- Keep PM prioritisation recommendation visible without competing with the primary requirement groups
- Keep sprint planning visible but secondary to the requirement focus area
- Keep active implementation and PM clarification warnings prominent when they exist
- Preserve the default collapsed editing behavior so long descriptions do not dominate the page

Constraints:
- Do NOT introduce a new workflow state model
- Do NOT change the one-active-implementation-per-project rule
- Do NOT claim survey-based satisfaction improvement without separate user feedback

Experience Designer guidance:
- Reduce clutter while preserving the operator's ability to act from the same page

UI Designer guidance:
- Use concise section titles and captions so the hierarchy is self-explanatory without instructional copy overload

Validation:
- Add or update tests for the workflow-control placement helpers where practical
- Run the project-local validation path

Output:
- Which existing workflows were preserved
- Any intentional limits in the layout update

## Task 86: Validate and close the R36 requirements-page usability slice

Type: Validation Task
Status: DONE
Requirement: R36

Goal:
Close R36 only after deterministic validation passes and the workflow state points to no remaining R36 implementation work.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R36 DONE only if linked R36 tasks are DONE and validation passes

Constraints:
- Keep validation local and deterministic
- Treat satisfaction-score improvement as a future feedback measurement outside this deterministic closure

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 87: Establish R40 workspace and inbox experience direction

Type: Feature Task
Status: DONE
Requirement: R40

Goal:
Use Experience Designer and UI Designer guidance to make the workspace and inbox feel more intentional before implementation changes are made.

Requirements:
- Treat the Workspace first read as orientation, not a dense dashboard
- Treat Inbox as a workflow queue grouped around action state and decision urgency
- Preserve existing approval, clarification, routed-item, running-work, project-opening, and preview actions
- Use a consistent card anatomy for workflow items: type/status cue, title, metadata, summary/detail, then action
- Keep helper text concise and tied to the user's immediate decision

Constraints:
- Do NOT add a new persistence model or backend workflow behavior
- Do NOT duplicate the full Inbox inside Workspace
- Do NOT claim measured satisfaction improvement without separate user feedback
- Prefer native Streamlit layout and small CSS helpers over new third-party UI dependencies

Experience Designer guidance:
- Reduce the feeling of clutter by separating orientation, decisions, and reference material into clear sections
- Keep actionable workflow items visually stronger than informational agent or project reference cards
- Make empty states calm and clear so the operator understands whether work is waiting or not

UI Designer guidance:
- Use restrained section headings, compact metadata, and consistent card spacing
- Keep cards visually related across Workspace and Inbox without making every surface identical
- Preserve responsive two-column layouts where useful, with single-card rows left aligned instead of stretched

Validation:
- Review the implemented Workspace and Inbox surfaces for preserved workflow actions and clearer hierarchy
- Run the project-local validation path

Output:
- Design guidance applied to the implementation
- Any intentional limits in the UI simplification

## Task 88: Refine the Workspace surface hierarchy

Type: Feature Task
Status: DONE
Requirement: R40

Goal:
Make the Workspace tab a calmer orientation surface with clear top-level signals and concise decision-ready approval visibility.

Requirements:
- Replace the loose workspace stack with clearer sections for operating snapshot, awaiting approval, and agent reference
- Keep workspace metrics visible but visually grouped as the first-read operating snapshot
- Keep open approval cards compact and decision-ready without hiding full review detail
- Preserve the existing approval actions and project/workflow boundaries

Constraints:
- Do NOT move project drill-down management into Workspace
- Do NOT remove agent summaries
- Do NOT introduce backend changes

Validation:
- Unit test helper output for the workspace approval section title/metadata where practical
- Run the project-local validation path

Output:
- Workspace hierarchy changes
- Preserved actions and intentional omissions

## Task 89: Refine the Inbox workflow queue hierarchy

Type: Feature Task
Status: DONE
Requirement: R40

Goal:
Make Inbox easier to scan by clarifying filters, metrics, workflow-state groups, and item-card structure.

Requirements:
- Present Inbox controls as queue filters rather than a generic form block
- Keep metrics focused on work waiting, blocked, routed, and running
- Render approval and workflow item cards with consistent metadata and status/type cues
- Preserve clarification answer forms, approval actions, and thread-opening actions
- Keep empty states specific to the active filter/project selection

Constraints:
- Do NOT change approval semantics or workflow item generation
- Do NOT hide blocked or routed workflow state
- Do NOT add heavy custom UI dependencies

Validation:
- Add or update deterministic unit tests for Inbox helper text/card metadata where practical
- Run the project-local validation path

Output:
- Inbox hierarchy changes
- Validation evidence that workflow actions remain available

## Task 90: Validate and close the R40 workspace and inbox UI slice

Type: Validation Task
Status: DONE
Requirement: R40

Goal:
Close R40 only after deterministic validation passes and the workflow state has no remaining R40 implementation work.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R40 DONE only if linked R40 tasks are DONE and validation passes

Constraints:
- Treat satisfaction and efficiency measurement as future user feedback, not deterministic proof
- Keep validation local and reproducible

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 91: Add explicit sprint completion confirmation

Type: Feature Task
Status: DONE
Requirement: R51

Goal:
Give sprint execution a clear completion handoff instead of leaving the final sprint state ambiguous.

Requirements:
- When all sprint requirements are done, the sprint should become visibly ready to close
- The Product Director should explicitly confirm sprint completion
- Confirmation should clear the active sprint so a new one can be planned

Constraints:
- Do NOT silently auto-clear the sprint the moment the last requirement becomes DONE
- Preserve Sprint V1 as a project-local sequential flow

Validation:
- Run the project-local validation path

Output:
- How sprint completion is surfaced
- What happens when completion is confirmed

## Task 92: Move sprint planning to the top of the requirements workflow

Type: Feature Task
Status: DONE
Requirement: R51

Goal:
Make sprint state one of the first things the Product Director sees on the requirements page.

Requirements:
- Render the sprint panel above the main requirement stack
- Keep alerts and recommendations intact while making sprint state easier to see

Constraints:
- Do NOT disrupt the existing project-level navigation model

Validation:
- Run the project-local validation path

Output:
- New sprint placement
- Any resulting section-order changes

## Task 93: Convert completed requirements into a compact archive

Type: Feature Task
Status: DONE
Requirement: R51

Goal:
Stop completed requirements from turning the requirements page into a long scroll of stale cards.

Requirements:
- Replace the long completed-requirements stack with a compact archive surface
- Keep completed requirement detail available on demand
- Preserve completed work as read-only reference material

Constraints:
- Do NOT remove completed requirements from the project source of truth
- Prefer compact progressive disclosure over a second long card list

Validation:
- Run the project-local validation path

Output:
- What compact archive pattern replaced the old stack
- How completed detail is still accessible

## Task 94: Redesign the project preview control as a compact utility card

Type: Feature Task
Status: DONE
Requirement: R51

Goal:
Make the project preview control feel like a deliberate utility surface instead of a large detached button block.

Requirements:
- Present preview status, action, and link in a tighter utility layout
- Preserve the ability to start preview locally and open it in a new tab

Constraints:
- Do NOT change project preview semantics or introduce remote preview behavior

Validation:
- Run the project-local validation path

Output:
- Updated preview control layout
- Preserved preview behavior

## Task 95: Establish R39 Workspace and Inbox simplification direction

Type: Feature Task
Status: DONE
Requirement: R39

Goal:
Use Experience Designer and UI Designer guidance to constrain R39 to a focused usability and visual-hierarchy pass before implementation.

Requirements:
- Treat Workspace as an orientation surface that should make waiting decisions clear without duplicating the full Inbox
- Treat Inbox as an action queue where approval, waiting, blocked, routed, and running states are visually distinct
- Preserve all existing approval actions, clarification replies, thread-opening actions, project-opening actions, and preview behavior
- Prefer clearer status cues, concise metadata, and consistent workflow-card anatomy over broad redesign

Constraints:
- Do NOT add new features or workflow semantics
- Do NOT claim survey-based satisfaction or completion-time improvement from deterministic validation
- Do NOT introduce a new UI dependency for this slice

Experience Designer guidance:
- Reduce perceived clutter by making each workflow card answer what kind of attention it needs before showing detail
- Keep the user's next decision visible without hiding review detail or workflow state
- Avoid making Workspace a second Inbox

UI Designer guidance:
- Use a restrained, consistent status-cue treatment across Workspace and Inbox cards
- Keep card metadata compact and predictable
- Preserve the native Streamlit layout model and responsive behavior

Validation:
- Carry this guidance into the Engineer task
- Run deterministic helper tests for the new UI hierarchy helpers where practical

Output:
- Design constraints for the R39 implementation
- Intentional limits that keep the work within the existing product scope

## Task 96: Refine Workspace and Inbox workflow-card intentionality

Type: Feature Task
Status: DONE
Requirement: R39

Goal:
Make Workspace approval cards and Inbox workflow cards feel more intentional and easier to scan without changing workflow behavior.

Requirements:
- Add a reusable workflow-card attention cue that maps approval, waiting, blocked, routed, and running states to clear user-facing labels
- Render the cue consistently in Workspace approval cards, Inbox approval cards, and Inbox workflow item cards
- Keep existing titles, summaries, review details, and actions available
- Keep existing Inbox filters and queue metrics intact

Constraints:
- Do NOT alter approval, rejection, clarification, or thread-routing semantics
- Do NOT remove full review detail from approval cards
- Do NOT add new persistent data

Validation:
- Add or update unit tests for attention-cue label mapping and rendered workflow-card header markup
- Run the project-local validation path

Output:
- Updated UI hierarchy helpers and rendering
- Confirmation that workflow actions remain available

## Task 97: Validate and close the R39 UI simplification slice

Type: Validation Task
Status: DONE
Requirement: R39

Goal:
Close R39 only after deterministic validation passes and linked R39 tasks are complete.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R39 DONE only if linked R39 tasks are DONE and validation passes

Constraints:
- Treat survey-based satisfaction and time-on-task improvement as future user-feedback validation, not deterministic proof
- Keep validation local and reproducible

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 98: Establish R52 Workspace role-card experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R52

Goal:
Constrain the Workspace page role-card improvement to a focused usability and visual-hierarchy pass before implementation.

Requirements:
- Use Experience Designer guidance to keep the Workspace role section easy to scan and immediately understandable for PM, Engineer, Designer, QA, Architect, and Orchestrator responsibilities
- Use UI Designer guidance from the saved design brief to maintain uniform card width, clearer role hierarchy, consistent spacing, stronger card separation, and more visible summary actions
- Preserve the existing agent summaries, popup behavior, and Workspace role set
- Keep the change scoped to the Workspace page visual design and layout

Constraints:
- Do NOT add new workflow semantics or new agent execution behavior
- Do NOT alter the source role definitions or popup summary content
- Do NOT introduce a new UI dependency for this slice
- Treat survey satisfaction and support-question reductions as future user-feedback metrics, not deterministic validation claims

Experience Designer guidance:
- The role-card section should answer who each agent is and why the user would open its summary before requiring detailed reading
- Visual balance matters because asymmetrical role cards reduce trust and slow scanability
- The Workspace should stay an orientation surface, not become a documentation browser

UI Designer guidance:
- Role cards should have equal column width within every row, including incomplete rows
- Role labels should read as distinct metadata, not compete with the agent display title
- Card backgrounds, borders, and summary actions should create clear affordances while staying restrained
- Native Streamlit layout is sufficient; no third-party component is needed

Validation:
- Carry this guidance into the Engineer task
- Add or update deterministic unit tests for role-card markup and row layout helpers where practical

Output:
- R52 design constraints for implementation
- Explicit limits that keep the work inside visual/layout improvement scope

## Task 99: Refine Workspace role-card visual hierarchy and symmetry

Type: Feature Task
Status: DONE
Requirement: R52

Goal:
Make Workspace role cards more visually even and easier to scan while preserving existing role summary behavior.

Requirements:
- Render role-card rows with fixed row width so incomplete rows do not stretch remaining cards
- Update role-card markup and styling to improve hierarchy between role name, display title, and summary
- Improve role-card visual separation through restrained background, border, and spacing treatment
- Make the agent summary action more visible while keeping the existing popup behavior
- Preserve all existing agent role cards and summary content

Constraints:
- Do NOT change project navigation, Inbox behavior, requirements workflow, or implementation controls
- Do NOT change the meaning of any role or summary popup section
- Keep the layout responsive and compatible with native Streamlit reruns

Validation:
- Add or update deterministic unit tests for role-card markup, role-card row weights, and summary action behavior
- Run the project-local validation path

Output:
- Updated Workspace role-card UI
- Validation evidence that existing role summaries still open through the same action path

## Task 100: Validate and close R52

Type: Validation Task
Status: DONE
Requirement: R52

Goal:
Close R52 only after deterministic validation passes and linked R52 tasks are complete.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R52 DONE only if linked R52 tasks are DONE and validation passes

Constraints:
- Keep validation local and reproducible
- Do NOT claim survey or support-question metric improvement from deterministic tests

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 101: Establish R53 role-card button experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R53

Goal:
Constrain the Workspace role-card button improvement to a focused usability and interaction-polish pass before implementation.

Requirements:
- Use Experience Designer guidance to make the summary action feel attached to each agent card instead of floating below it
- Use UI Designer guidance to place the action directly after the agent description with consistent alignment across cards
- Preserve the existing agent role cards, summary popup behavior, row symmetry, and card dimensions
- Keep the design responsive using native Streamlit layout and local CSS only

Constraints:
- Do NOT change backend logic, role definitions, summary popup content, or navigation semantics
- Do NOT introduce a new UI dependency for this slice
- Do NOT claim post-implementation user feedback improvement from deterministic validation

Experience Designer guidance:
- User problem: the current action placement weakens the connection between each agent description and its summary action, slowing scan-and-act behavior on the Workspace
- Affected workflow: Product Director and team members reviewing Workspace agent summaries
- Evidence: R53 records that users struggle to identify and engage with agent summaries because action buttons are poorly positioned
- Confidence: Medium, based on explicit requirement evidence but without measured post-change feedback
- Recommendation: keep the action inside the card rhythm, immediately after the description, so each card reads as label, title, summary, action

UI Designer guidance:
- The card should use a flex column so summaries occupy the flexible middle area and actions align along the card bottom
- The action row should be visually inside the card using a small top margin and full-width button-style link treatment
- Button styling should improve accessibility through consistent target size, visible border, clear focus/hover affordance, and restrained primary color
- Mobile behavior should remain a single-column/Streamlit-native stacked layout with no action overflow

Validation:
- Carry this guidance into the Engineer task
- Add or update deterministic tests for role-card markup and style hooks where practical

Output:
- R53 design constraints for implementation
- Explicit limits that keep the work inside card interaction and styling scope

## Task 102: Move Workspace role-card summary actions inside cards

Type: Feature Task
Status: DONE
Requirement: R53

Goal:
Make each Workspace agent summary action visually and structurally part of its card while preserving existing summary popup behavior.

Requirements:
- Render the summary action inside the role-card container directly below the agent summary
- Keep action placement and alignment uniform across all role cards
- Preserve the existing action label text and popup content
- Improve the action styling for accessibility and scanability while maintaining current card dimensions and row symmetry

Constraints:
- Do NOT change role-card ordering, role definitions, or summary dialog content
- Do NOT alter Workspace project cards, Inbox cards, Requirements views, or agent workspace flows
- Keep the implementation compatible with Streamlit reruns and native layout behavior

Validation:
- Add or update deterministic unit tests for the internal action markup, styling hooks, and existing label behavior
- Run the project-local validation path

Output:
- Updated Workspace role-card markup and styling
- Validation evidence that summary actions remain available and consistently labelled

## Task 103: Validate and close R53

Type: Validation Task
Status: DONE
Requirement: R53

Goal:
Close R53 only after deterministic validation passes and linked R53 tasks are complete.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R53 DONE only if linked R53 tasks are DONE and validation passes

Constraints:
- Keep validation local and reproducible
- Treat user-feedback ease-of-use improvement as a future feedback metric, not deterministic proof

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 104: Establish R48 experience and UI simplification direction

Type: Feature Task
Status: DONE
Requirement: R48

Goal:
Constrain the broad Workspace and Inbox simplification requirement into an implementable usability and visual direction before engineering changes.

Requirements:
- Use Experience Designer guidance to identify the main workflow problem as excess visual weight and weak grouping across Workspace approvals and Inbox workflow items
- Use UI Designer guidance to simplify the shared workflow-card treatment and make Inbox sections easier to scan
- Preserve existing Workspace, Inbox, approval, clarification, routed-finding, and active-run behavior
- Keep the first implementation slice focused on existing surfaces rather than introducing new workflow features

Constraints:
- Do NOT add full workflow execution control, manual state editing, or deep task inspection
- Do NOT change approval, inbox, sprint, requirement, or agent-thread data semantics
- Do NOT add a third-party UI dependency for this simplification pass
- Do NOT claim measured user-feedback improvement from deterministic validation

Experience Designer guidance:
- User problem: the Workspace and Inbox currently make operational items feel heavier than their content warrants, increasing scan effort before the Product Director can decide what needs attention
- Affected workflow: opening the control panel, checking approvals, and triaging the Workflow Inbox
- Evidence: R48 explicitly asks for broader visual simplification, more intentional hierarchy, card grouping, button spacing reassessment, and less excessive border/shadow treatment
- Confidence: Medium, based on explicit requirement language and repeated prior workspace/inbox polish work, but without new measured usability evidence
- Recommendation: reduce card visual weight, make section grouping do more of the comprehension work, and keep action cues honest about real workflow state

UI Designer guidance:
- Use the existing shared workflow card header as the visual anchor for Workspace approvals and Inbox items
- Introduce a restrained workflow-card styling hook so bordered Streamlit containers read lighter and more intentional
- Use compact section labels for Inbox groups that include item counts and attention state before the list starts
- Keep accent color limited to state cues and primary actions, with whitespace and grouping carrying the simplified design

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for workflow-card styling hooks and Inbox section label helpers

Output:
- R48 usability and UI direction for implementation
- Explicit limits that keep the broad initiative inside a focused simplification slice

## Task 105: Simplify Workspace approval and Inbox workflow card hierarchy

Type: Feature Task
Status: DONE
Requirement: R48

Goal:
Make Workspace approval cards and Inbox workflow items feel lighter, more grouped, and easier to scan while preserving existing workflow behavior.

Requirements:
- Add a shared workflow-card visual hook used by Workspace approval cards, Inbox approval cards, and Inbox workflow-item cards
- Reduce the perceived weight of workflow cards through restrained background, border, shadow, and spacing treatment
- Add compact Inbox section labels that communicate the section name, item count, and attention state
- Preserve existing approval actions, review details, thread links, clarification reply forms, and item metadata
- Keep state cue colors sparing and tied to the existing attention labels

Constraints:
- Do NOT change workflow item ordering, filtering behavior, status buckets, or action handlers
- Do NOT introduce new navigation or card selection behavior
- Do NOT hide required approval review details or clarification questions
- Keep the implementation compatible with native Streamlit layout and reruns

Validation:
- Add or update deterministic unit tests for workflow-card markup, style hooks, and Inbox section label helpers
- Run the project-local validation path

Output:
- Updated Workspace approval and Inbox card styling/section hierarchy
- Validation evidence that the shared card helpers still expose the existing metadata and attention labels

## Task 106: Validate and close R48

Type: Validation Task
Status: DONE
Requirement: R48

Goal:
Close R48 only after the focused simplification slice is implemented and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R48 DONE only if linked R48 tasks are DONE and validation passes
- Record any reusable design decision in project memory

Constraints:
- Keep validation local and reproducible
- Do NOT claim broad initiative completion beyond the implemented Workspace and Inbox simplification slice
- Treat any remaining preference questions from R48 as future design input, not blockers for this scoped slice

Validation:
- `venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 110: Establish R56 navigation experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R56

Goal:
Constrain the main-navigation redesign into a focused usability and visual direction before implementation.

Requirements:
- Use Experience Designer guidance to prioritize the top-level jobs: Workspace overview, opening project work, clearing Inbox items, and creating a new project
- Use UI Designer guidance to make the main navigation read as a deliberate control surface rather than a plain horizontal radio group
- Keep the existing top-level destinations and project-level section navigation intact
- Define responsive behavior that remains clear on narrow screens without adding a separate navigation model

Constraints:
- Do NOT redesign non-navigation surfaces outside the minimum needed to frame the main navigation
- Do NOT change backend workflow state, project data, Inbox semantics, or requirement persistence
- Do NOT add a third-party UI dependency for this navigation slice
- Do NOT claim measured user-survey or usage-stat improvement from deterministic validation

Experience Designer guidance:
- User problem: team members need faster orientation and task access at the top of the control panel, but the current main navigation feels like a generic tab strip rather than an intentional workflow entry point
- Affected workflow: opening the control panel, moving between workspace overview, project work, Inbox triage, and new-project creation
- Evidence: R56 explicitly identifies main navigation clarity, intuitiveness, and quick access to workspaces, projects, Inbox, and project creation as the problem space
- Confidence: Medium, based on explicit requirement evidence and repeated prior navigation findings, but without post-change timing or survey data
- Recommendation: preserve the four current destinations while improving hierarchy, labels, and immediate visual affordance so users can choose their next workflow without reading surrounding content first

UI Designer guidance:
- Use Streamlit's native segmented-control pattern for the top-level navigation because it communicates mutually exclusive destinations more intentionally than a plain horizontal radio group
- Place the navigation in a restrained main-navigation block with a short label, clear selected state, and stable full-width behavior
- Keep labels task-oriented and familiar: Workspace, Open Project, Inbox, Create Project
- Keep project-level navigation visually distinct as the existing vertical project-section control
- Use local CSS hooks only for spacing, border, and selected-state polish; native Streamlit behavior remains the interaction source of truth

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for the main-navigation labels, control choice, helper metadata, and project-level navigation separation

Output:
- R56 experience and UI direction for implementation
- Explicit limits that keep the work inside main-navigation redesign scope

## Task 111: Redesign the main navigation control

Type: Feature Task
Status: DONE
Requirement: R56

Goal:
Make the control panel's top-level navigation clearer, more intentional, and easier to use while preserving current destinations.

Requirements:
- Replace the plain horizontal top-level radio interaction with a native Streamlit segmented-control navigation
- Add a restrained main-navigation visual wrapper or styling hook that makes the navigation feel like a first-class control
- Preserve the existing four top-level destinations:
  - Workspace
  - Open Project
  - Inbox
  - Create Project
- Preserve legacy session-state normalization from old labels into current labels
- Keep project-detail navigation separate and visibly distinct from the main navigation
- Preserve existing routing behavior for opening projects, returning to project list, Inbox, and new-project creation

Constraints:
- Do NOT change the requirement editor, Inbox item behavior, approval actions, sprint behavior, agent flows, or project creation logic
- Do NOT add a sidebar navigation or a second competing top-level navigation model
- Do NOT introduce external Streamlit components
- Keep the implementation deterministic and unit-testable through app helper functions

Validation:
- Add or update unit tests for the segmented-control helper, labels, descriptions, and legacy label normalization
- Run the project-local validation path

Output:
- Updated top-level navigation UI
- Validation evidence that navigation labels and routing helpers remain stable

## Task 112: Validate and close R56

Type: Validation Task
Status: DONE
Requirement: R56

Goal:
Close R56 only after deterministic validation passes and linked R56 tasks are complete.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R56 DONE only if linked R56 tasks are DONE and validation passes
- Record the reusable navigation design decision in project memory

Constraints:
- Keep validation local and reproducible
- Treat survey feedback, navigation usage statistics, and task-time reduction as future product metrics, not deterministic proof

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 113: Establish R55 Open Project experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R55

Goal:
Constrain the broad Open Project page improvement into a focused, implementable usability and visual direction before engineering changes.

Requirements:
- Use Experience Designer guidance to identify the main workflow problem as scan-and-select friction when choosing which project to open
- Use UI Designer guidance to improve the Open Project page's hierarchy, card anatomy, and action placement without changing project data or navigation semantics
- Keep the page focused on choosing a project and seeing enough status at a glance to make that choice confidently
- Preserve existing project opening, preview, missing-structure visibility, and selected-project detail behavior

Constraints:
- Do NOT add new project management functionality beyond clearer presentation of existing project summary data
- Do NOT change project parsing, requirement/task storage, Inbox behavior, or agent workflows
- Do NOT add a third-party UI dependency
- Do NOT claim survey, user-testing, or navigation-time success from deterministic validation alone

Experience Designer guidance:
- User problem: users selecting a project currently see a plain grid of similarly weighted cards, so the page does not strongly support quick comparison or confident next action
- Affected workflow: moving from the main navigation into Open Project, scanning available projects, deciding which project needs attention, then opening or previewing it
- Evidence: R55 explicitly reports frustration and disengagement on the Open Project page, and current cards expose counts but do not summarize the next likely work item
- Confidence: Medium, based on explicit requirement language and current UI structure, but without direct post-change user-testing evidence
- Recommendation: keep the page narrow in purpose, make each card communicate health, work signals, and next work before actions, and keep the primary Open action visually dominant

UI Designer guidance:
- Add a restrained Open Project page intro that explains the selection job without becoming a marketing section
- Give project cards a consistent internal anatomy: status cue, project name, concise metadata, two stable signal columns, next-work summary, then actions
- Keep card styling lightweight and compatible with the existing workflow-card grammar instead of introducing a separate decorative card system
- Make the Open action primary and the Preview action secondary while preserving equal card widths and responsive two-column behavior
- Use native Streamlit containers, columns, and buttons with local CSS hooks only for hierarchy, spacing, and scanability

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for Open Project page helper text, project-card anatomy, next-work summaries, and styling hooks

Output:
- R55 experience and UI direction for implementation
- Explicit limits that keep the work inside the Open Project page UI slice

## Task 114: Refine the Open Project page card hierarchy

Type: Feature Task
Status: DONE
Requirement: R55

Goal:
Make the Open Project page easier to scan and more visually intentional while preserving current project-opening behavior.

Requirements:
- Add concise page-level helper copy for the Open Project selection workflow
- Add reusable project-card markup/helpers for a consistent status cue and card anatomy
- Summarize the next visible work signal using existing project data, prioritizing new requirements before pending tasks and falling back to structure or idle state
- Keep New requirements and Pending tasks as stable side-by-side signals
- Keep the Open project button as the primary action and Preview as the secondary action
- Preserve missing-path detail for projects with structure issues

Constraints:
- Do NOT alter project discovery, project file parsing, requirement/task semantics, or preview startup behavior
- Do NOT remove the existing selected-project detail path
- Do NOT add custom JavaScript or external UI components
- Keep helper functions deterministic and unit-testable

Validation:
- Add or update unit tests for Open Project helper copy, project-card status labels, next-work summary behavior, and CSS hooks
- Run the project-local validation path

Output:
- Updated Open Project page presentation
- Validation evidence that existing routing behavior remains stable

## Task 115: Validate and close R55

Type: Validation Task
Status: DONE
Requirement: R55

Goal:
Close R55 only after the focused Open Project UI slice is implemented and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R55 DONE only if linked R55 tasks are DONE and validation passes
- Record any reusable Open Project page design decision in project memory

Constraints:
- Keep validation local and reproducible
- Treat survey ratings, user-testing feedback, and navigation-time reduction as future product metrics, not deterministic proof
- Treat the remaining open questions from R55 as future research input rather than blockers for this scoped slice

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

## Task 116: Establish R58 two-layer navigation experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R58

Goal:
Constrain the two-layer navigation clarity improvement into a focused usability and visual direction before engineering changes.

Requirements:
- Use Experience Designer guidance to define the usability problem as weak visual differentiation between workspace-level navigation and project-level section navigation
- Use UI Designer guidance to make the main navigation and project navigation read as separate hierarchy levels while preserving the current navigation structure
- Keep the existing top-level destinations and project-level sections intact
- Preserve the current task-oriented labels and segmented-control main navigation
- Keep the secondary navigation clearly scoped to the selected project

Constraints:
- Do NOT rethink the overall navigation model or add a new navigation hierarchy
- Do NOT change backend workflow state, project data, Inbox semantics, requirement persistence, or agent workflows
- Do NOT add a third-party UI dependency
- Do NOT claim user-satisfaction, usability-test, or task-completion improvement from deterministic validation alone

Experience Designer guidance:
- User problem: users can struggle to tell whether they are using workspace-level navigation or selected-project section navigation because both controls sit near each other without enough hierarchy and scope cues
- Affected workflow: moving from the workspace-level control panel into a selected project, then switching between Requirements and Agents inside that project
- Evidence: R58 explicitly reports insufficient visual differentiation in the current two-layer navigation structure, and prior navigation work preserved the hierarchy while improving labels
- Confidence: Medium, based on explicit requirement evidence and repeated navigation clarity work, but without fresh usability-test evidence
- Recommendation: preserve the two-layer model, but add stronger scope language, visual separation, and hierarchy cues so users can identify the current navigation layer before choosing an option

UI Designer guidance:
- Treat the main navigation as the global workspace control with a concise level label and destination descriptors
- Treat project navigation as a secondary local control with a visible selected-project scope marker and compact section options
- Use native Streamlit controls and local CSS hooks for hierarchy, spacing, border treatment, and selected-state context
- Avoid decorative redesign; the improvement should be clearer level distinction, not a new visual theme
- Keep the layout responsive by maintaining the existing side-by-side project detail structure and allowing secondary labels to wrap cleanly on narrow widths

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for navigation level labels, scope helper text, CSS hooks, and preservation of the existing navigation destinations

Output:
- R58 experience and UI direction for implementation
- Explicit limits that keep the work inside two-layer navigation clarity scope

## Task 117: Refine two-layer navigation visual differentiation

Type: Feature Task
Status: DONE
Requirement: R58

Goal:
Make the workspace-level and project-level navigation layers easier to distinguish while preserving current routing behavior.

Requirements:
- Add or refine helper functions that expose explicit navigation level labels and scope descriptions
- Make the main navigation communicate that it controls workspace-level destinations
- Make the project navigation communicate that it controls sections inside the selected project
- Add local CSS hooks that visually separate the secondary project navigation from the main navigation
- Preserve the existing top-level destinations:
  - Workspace
  - Open Project
  - Inbox
  - Create Project
- Preserve the existing project-level sections:
  - Requirements
  - Agents

Constraints:
- Do NOT alter routing semantics, project opening behavior, requirement editing, Inbox behavior, or agent flows
- Do NOT add external Streamlit components or custom JavaScript
- Do NOT rename destinations in a way that breaks existing session-state normalization
- Keep helper functions deterministic and unit-testable

Validation:
- Add or update unit tests for the new navigation hierarchy helpers and styling hooks
- Run the project-local validation path

Output:
- Updated navigation presentation
- Validation evidence that navigation hierarchy and destinations remain stable

## Task 118: Validate and close R58

Type: Validation Task
Status: DONE
Requirement: R58

Goal:
Close R58 only after the focused navigation hierarchy slice is implemented and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R58 DONE only if linked R58 tasks are DONE and validation passes
- Record any reusable navigation hierarchy decision in project memory

Constraints:
- Keep validation local and reproducible
- Treat user satisfaction, usability testing, and task completion rates as future product metrics, not deterministic proof
- Treat remaining open questions from R58 as future research input rather than blockers for this scoped slice

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

Post-implementation Experience Designer review:
- User problem reviewed: the two navigation layers needed clearer hierarchy and scope cues without changing the underlying navigation model
- Evidence checked: implementation now names the main layer as workspace-level navigation and the selected-project layer as project-level navigation, with deterministic tests covering helper copy and styling hooks
- Confidence: Medium; deterministic checks confirm the intended UI structure, while direct user satisfaction and guided usability evidence remain future metrics
- Recommendation: close the scoped R58 implementation because the in-scope usability improvement is represented in the UI helpers, styling hooks, and validation coverage

## Task 119: Establish R57 agent and mode selection experience and UI direction

Type: Feature Task
Status: DONE
Requirement: R57

Goal:
Constrain the agent and mode selection usability problem into a focused, implementable experience and design direction before engineering changes.

Requirements:
- Use Experience Designer guidance to define the usability problem as avoidable context switching between the chosen agent and the relevant mode choices
- Use UI Designer guidance to place agent identity, selected-agent context, and mode choice close enough that users can understand the relationship before entering a thread
- Preserve the existing agent set:
  - PM
  - Experience Designer
  - UI Designer
  - Orchestrator
- Preserve each agent's current modes and thread-starting behavior
- Keep the work scoped to the Agents project section selection surface

Constraints:
- Do NOT change agent workflow semantics, thread persistence, mode names, approval flows, Inbox behavior, or backend planner behavior
- Do NOT add a third-party UI dependency, custom JavaScript, or a broader interface redesign
- Do NOT claim usability-test time reduction or satisfaction-score improvement from deterministic validation alone

Experience Designer guidance:
- User problem: users must choose an agent and then interpret separate mode options with too much visual distance between the selected role and the mode decision
- Affected workflow: opening a project, entering Agents, selecting PM/Experience Designer/UI Designer/Orchestrator, choosing the mode, then starting or continuing the relevant thread
- Evidence: R57 explicitly reports difficulty quickly and intuitively selecting agents and modes because the current layout creates unnecessary visual distance
- Confidence: Medium, based on explicit requirement language and current UI structure, but without fresh usability-test timing data
- Recommendation: keep the existing two-step decision model but make selected-agent context persistent and place mode options inside a nearby action area so users can confirm "who" and "how" together

UI Designer guidance:
- Treat agent selection as a compact role picker and selected-agent summary, not a distant grid followed by disconnected mode cards
- Add an agent-workspace context shell with restrained styling hooks for selector layout, selected-agent summary, and mode cards
- Make selected state visible through copy and structure, while preserving native Streamlit buttons and rerun behavior
- Keep mode cards compact, equal-weight, and responsive, with descriptions close to their choice buttons
- Prefer native Streamlit columns/containers and local CSS hooks over new components

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for selected-agent context copy, mode summary behavior, styling hooks, and preservation of existing agent/mode option sets

Output:
- R57 experience and UI direction for implementation
- Explicit limits that keep the work inside the Agents selection layout slice

## Task 120: Refine agent and mode selection layout proximity

Type: Feature Task
Status: DONE
Requirement: R57

Goal:
Make the Agents section easier to scan and use by tightening the relationship between selected agent context and mode selection while preserving existing behavior.

Requirements:
- Add deterministic helper functions for agent workspace caption, selected-agent summary, selected-agent mode summary, and markup hooks
- Render selected-agent context between the agent picker and mode choices so the next choice is visually tied to the chosen agent
- Update the agent selector and mode selector card markup to use local CSS hooks for hierarchy, proximity, selected state, and scanability
- Preserve existing session-state keys, agent options, mode options, and chat rendering paths
- Keep single-mode agents deterministic by setting their mode state while still showing concise mode context

Constraints:
- Do NOT change thread lifecycle functions, project selection behavior, Inbox focus behavior, requirement/task parsing, or agent role definitions
- Do NOT rename modes or agents
- Do NOT add external Streamlit components, custom JavaScript, or non-local styling dependencies
- Keep helper functions deterministic and unit-testable

Validation:
- Add or update unit tests for helper copy, selected-agent/mode markup, CSS hooks, and the unchanged option sets
- Run the project-local validation path

Output:
- Updated Agents selection presentation
- Validation evidence that agent and mode routing behavior remains stable

## Task 121: Validate and close R57

Type: Validation Task
Status: DONE
Requirement: R57

Goal:
Close R57 only after the focused Agents selection layout slice is implemented and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Mark R57 DONE only if linked R57 tasks are DONE and validation passes
- Record any reusable Agents selection layout decision in project memory

Constraints:
- Keep validation local and reproducible
- Treat usability-test speed and satisfaction-score changes as future product metrics, not deterministic proof
- Treat remaining open questions from R57 as future research input rather than blockers for this scoped slice

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

Post-implementation Experience Designer review:
- User problem reviewed: agent and mode selection needed stronger proximity and context without changing the underlying two-step workflow
- Evidence checked: implementation now keeps selected-agent context directly beside the mode decision through deterministic helper copy and styling hooks
- Confidence: Medium; deterministic checks confirm the intended UI structure, while direct usability-test timing and satisfaction evidence remain future metrics
- Recommendation: close the scoped R57 implementation because the in-scope usability improvement is represented in the Agents selection layout and validation coverage

## Task 122: Establish R59 project control panel layout direction

Type: Feature Task
Status: DONE
Requirement: R59

Goal:
Constrain the broad Project Control Panel layout issue into a focused, implementable experience and UI direction before engineering changes.

Requirements:
- Use Experience Designer guidance to define the usability problem as weak first-screen orientation inside an opened project, especially around preview access and the relationship between project work and agent assignment
- Use UI Designer guidance to make the project header, preview action, and agent assignment entry points scan as one coherent project-control area
- Prioritize the selected project identity, preview availability, current local section, and available agent assignments without introducing a new project-management model
- Keep the existing project-level sections:
  - Requirements
  - Agents
- Keep the existing agent set and modes:
  - PM
  - Experience Designer
  - UI Designer
  - Orchestrator

Constraints:
- Do NOT redesign the whole control panel, global navigation, requirements editing, agent thread lifecycle, implementation execution, or persistence model
- Do NOT add backend agent assignment functionality; treat assignment as the existing act of choosing an agent and mode inside the Agents section
- Do NOT add third-party UI dependencies, custom JavaScript, or a new navigation system
- Do NOT claim measured survey, analytics, or satisfaction improvements from deterministic validation alone

Experience Designer guidance:
- User problem: once a project is opened, users need a clearer control area that helps them orient, preview the project, and move into the right agent workflow without scanning separate stacked regions
- Affected workflow: opening a project from the workspace, checking project preview availability, then deciding whether to work in Requirements or assign work to PM, Experience Designer, UI Designer, or Orchestrator through the Agents section
- Evidence: R59 explicitly reports project-control layout frustration and asks for faster access to project previews and agent assignments; current rendering places preview above the project navigation/content split and does not summarize agent assignment options at the project-control level
- Confidence: Medium, based on requirement text and current UI structure, but without fresh analytics or survey data
- Recommendation: preserve current routing and agent behavior, but add a compact project-control header that groups preview access and agent-assignment orientation close to project identity and local navigation

UI Designer guidance:
- Treat the opened-project top area as a utility header rather than another large card stack
- Show project identity, path, preview state, and agent assignment options with restrained native Streamlit layout and local CSS hooks
- Move preview access into the same control band as project identity so it is immediately available without occupying a separate full-width block
- Add an agent-assignment summary that names the current agent options and points users to the Agents section without creating a duplicate agent launcher
- Keep responsive behavior simple: a primary project summary column plus compact utility columns that stack naturally on narrow widths

Validation:
- Carry this guidance into the Engineer task
- Add deterministic tests for project-control helper copy, preview placement hooks, agent-assignment summary hooks, and preservation of the existing project sections and agent options

Output:
- R59 experience and UI direction for implementation
- Explicit limits that keep the work inside project-control layout clarity scope

## Task 123: Refine opened-project control header layout

Type: Feature Task
Status: DONE
Requirement: R59

Goal:
Make the opened project page easier to scan by grouping project identity, preview access, and agent assignment orientation into a compact control header.

Requirements:
- Add deterministic helper functions for project-control heading copy, project path metadata, preview summary copy, agent-assignment summary copy, and markup hooks
- Render a compact project-control header at the top of the opened project view
- Keep preview start/open behavior available in that header
- Add a compact agent-assignment orientation summary that lists the available project agents and clarifies that assignment happens in the Agents section
- Keep project-level navigation and content routing unchanged
- Preserve existing session-state keys, preview runtime behavior, agent options, mode options, and requirement editing paths

Constraints:
- Do NOT change project selection behavior, preview process management, requirements persistence, agent thread persistence, Inbox behavior, or orchestration routing
- Do NOT add automatic agent assignment or new backend ownership state
- Do NOT rename Requirements, Agents, PM, Experience Designer, UI Designer, or Orchestrator
- Keep helper functions deterministic and unit-testable

Validation:
- Add or update unit tests for helper copy, markup hooks, preview summary behavior, agent-assignment summary behavior, and unchanged project sections/agent options
- Run the project-local validation path

Output:
- Updated opened-project control header presentation
- Validation evidence that preview and agent routing behavior remain stable

## Task 124: Validate and close R59

Type: Validation Task
Status: DONE
Requirement: R59

Goal:
Close R59 only after the focused project-control layout slice is implemented and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Run the deterministic Orchestrator helper after implementation
- Perform a post-implementation Experience Designer review for the meaningful UI-facing change
- Mark R59 DONE only if linked R59 tasks are DONE and validation passes
- Record any reusable project-control layout decision in project memory

Constraints:
- Keep validation local and reproducible
- Treat survey satisfaction, analytics, and reported-issue reduction as future product evidence, not deterministic proof
- Treat remaining open questions from R59 as future research input rather than blockers for this scoped slice

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`
- `python3 tools/orchestrator_status.py os-control-panel`

Output:
- Validation results
- Requirement closure state

Post-implementation Experience Designer review:
- User problem reviewed: the opened-project control area needed clearer first-screen orientation for project preview and agent assignment without changing the project workflow model
- Evidence checked: implementation now groups project identity, path, preview state/action, and agent assignment orientation in one compact project-control header, with deterministic tests covering copy, markup hooks, and preservation of existing project sections and agent options
- Confidence: Medium; deterministic checks confirm the intended UI structure, while direct survey, analytics, and reported-issue evidence remain future product metrics
- Recommendation: close the scoped R59 implementation because the in-scope layout improvement is represented in the project-control header and validation coverage

## Task 125: Define Architect and QA workspace surfaces

Type: Design Task
Status: DONE
Requirement: R60

Goal:
Add Architect and QA into the shared agent workspace in a way that is useful, truthful, and consistent with the rest of the OS.

Requirements:
- Keep Architect as a deterministic structural review surface in this slice
- Keep QA as a deterministic validation-review surface in this slice
- Reuse the existing shared agent selection model rather than inventing a separate location for these roles
- Make the scope and limits of both roles explicit in the UI

Constraints:
- Do NOT pretend Architect or QA are live-chat agents if they are not
- Keep the first slice grounded in current file state and existing validation tooling

Validation:
- Add deterministic coverage for the expanded agent set and role-specific mode descriptions

Output:
- Clear Architect and QA workspace shape

## Task 126: Implement Architect and QA panels in Agents

Type: Feature Task
Status: DONE
Requirement: R60

Goal:
Expose Architect and QA as usable project-level surfaces inside `Agents`.

Requirements:
- Add Architect to the shared agent selector with an `Architecture Review` mode
- Add QA to the shared agent selector with a `Validation Review` mode
- Architect should show current structural hotspots and guardrails derived from project state
- QA should run the existing validation path and show summary, failures, confidence, and raw output
- Preserve PM, Experience Designer, UI Designer, and Orchestrator behavior

Constraints:
- Keep both surfaces deterministic and local-first
- Reuse the existing project eval runner path for QA

Validation:
- Add or update unit tests for the expanded agent list, Architect/QA mode descriptions, Architect snapshot behavior, and QA review behavior
- Run the project-local validation path

Output:
- Architect and QA surfaces in `Agents`

## Task 127: Validate and close R60

Type: Validation Task
Status: DONE
Requirement: R60

Goal:
Close R60 only after the new Architect and QA surfaces behave coherently and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm the shared agent workspace still reads coherently after adding Architect and QA
- Record any reusable role-surface decision in project memory

Validation:
- `python3 projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 128: Design an implementation-run inspection surface

Type: Design Task
Status: DONE
Requirement: R61

Goal:
Define a compact project-level run-observability surface that makes background implementation work inspectable without turning the requirements page into another long workflow log.

Requirements:
- Show recent implementation runs for the selected project in one dedicated place
- Keep sprint planning visually ahead of run history so sprint control stays primary
- Make active, completed, failed, and stale runs clearly distinguishable
- Let the Product Director open one run at a time to inspect its details

Constraints:
- Reuse the existing file-backed implementation run model
- Keep the UI compact and recent-first

Validation:
- Add deterministic coverage for run-inspection helpers

Output:
- Clear run-history panel shape for the requirements page

## Task 129: Implement recent run history and detail inspection

Type: Feature Task
Status: DONE
Requirement: R61

Goal:
Expose recent implementation runs inside the requirements workflow so sprint execution and failed runs no longer feel opaque.

Requirements:
- Add a project-level implementation-runs panel to the requirements page
- Show recent runs with status, linked requirement, and timestamps
- Allow each run to be expanded for summary, error state, and available log/output references
- Show output/log previews when files exist
- Keep the latest requirement-card implementation state intact

Constraints:
- Do not build the full workflow timeline yet
- Keep the panel compact enough that it does not drown out active requirement work

Validation:
- Add deterministic coverage for run inspection, status classification, and artifact previews

Output:
- Recent implementation run history and detail inspection in the UI

## Task 130: Validate and close R61

Type: Validation Task
Status: DONE
Requirement: R61

Goal:
Close R61 only after the run-observability surface is usable and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm recent implementation runs are inspectable from the requirements page
- Record the observability decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 131: Define truthful workflow timeline coverage

Type: Design Task
Status: DONE
Requirement: R62

Goal:
Define a workflow timeline that answers “where did this go?” using only artifact history the OS can honestly reconstruct.

Requirements:
- Use durable workflow artifacts rather than inferred requirement history
- Cover approvals, clarifications, findings, agent-thread transitions, and implementation runs
- Make approval outcomes explicit so the timeline can show what an approved review turned into
- Keep the surface recent-first and project-scoped in this first slice

Constraints:
- Do not invent requirement transition history the OS never recorded
- Keep the timeline inspectable without turning the requirements page into another giant log

Validation:
- Add deterministic coverage for outcome capture and timeline ordering

Output:
- Clear truthful workflow-timeline model

## Task 132: Implement workflow timeline and artifact outcome history

Type: Feature Task
Status: DONE
Requirement: R62

Goal:
Expose a project-level workflow timeline that shows what happened to important artifacts after creation, approval, clarification, routing, and implementation.

Requirements:
- Add a workflow timeline panel to the requirements page
- Show recent events for:
  - agent threads
  - approvals and approval outcomes
  - PM clarifications
  - experience findings
  - implementation runs
- Persist approval outcome references so the timeline can point to backlog requirements or scope confirmations truthfully
- Distinguish open attention from recorded and completed history

Constraints:
- Keep the first version project-level rather than requirement-by-requirement
- Reuse existing file-backed workflow stores rather than adding a new event ledger

Validation:
- Add deterministic coverage for approval outcome persistence, clarification resolution timestamps, and timeline event assembly

Output:
- Recent workflow timeline and artifact outcome history in the UI

## Task 133: Validate and close R62

Type: Validation Task
Status: DONE
Requirement: R62

Goal:
Close R62 only after the timeline answers common workflow-history questions and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm the requirements page now exposes both implementation-run history and broader workflow history
- Record the observability decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 134: Define the project quality-signal surface

Type: Design Task
Status: DONE
Requirement: R63

Goal:
Define a quality dashboard that makes validation health visible in the control panel without collapsing it into workflow history or implementation state.

Requirements:
- Show the latest deterministic validation result for a project
- Keep the quality signal clearly separate from implementation runs and workflow timeline
- Preserve QA as an explicit review surface while giving the project page its own persistent quality read
- Record when the validation was last run

Constraints:
- Reuse the existing deterministic validation runner
- Keep the first slice project-scoped rather than workspace-global

Validation:
- Add deterministic coverage for persisted quality review records

Output:
- Clear project-level quality dashboard shape

## Task 135: Implement persisted quality reviews and dashboard surface

Type: Feature Task
Status: DONE
Requirement: R63

Goal:
Expose a trustworthy quality signal in the control panel and persist QA review results so they remain visible after the transient agent interaction ends.

Requirements:
- Persist deterministic QA review results for each project
- Show the latest quality signal in the requirements page with:
  - pass/fail summary
  - failing cases
  - confidence statement
  - last-run timestamp
- Update the QA agent surface to reuse the persisted quality review record
- Keep raw validation output inspectable

Constraints:
- Do not merge quality state into implementation-run state
- Keep the quality panel compact and readable

Validation:
- Add deterministic coverage for pass/fail persistence and latest-review lookup

Output:
- In-app quality dashboard and persisted QA review history

## Task 136: Validate and close R63

Type: Validation Task
Status: DONE
Requirement: R63

Goal:
Close R63 only after validation health is visible in-product and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm the quality signal remains distinct from implementation and workflow state
- Record the quality-surface decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 137: Define requirement-level manual verification state

Type: Design Task
Status: DONE
Requirement: R64

Goal:
Define a lightweight manual verification model that lives with each requirement and supports signoff without waiting for the later guided test-card workflow.

Requirements:
- Store verification state per requirement
- Let a requirement hold multiple manual verification checks
- Track pass/fail/not-run plus notes per check
- Derive a clear signoff state from the recorded checks

Constraints:
- Keep this slice requirement-level, not workspace-global
- Do not depend on the future guided test-card interaction from R65

Validation:
- Add deterministic coverage for verification-plan persistence and signoff-state calculation

Output:
- Clear requirement-level verification state model

## Task 138: Implement manual verification editing and signoff summaries in the UI

Type: Feature Task
Status: DONE
Requirement: R64

Goal:
Expose manual verification directly inside requirement detail so signoff evidence stays attached to the work being reviewed.

Requirements:
- Show a manual verification section in requirement detail
- Let the Product Director add verification checks
- Let the Product Director record:
  - pass
  - fail
  - notes
- Show a signoff summary derived from the current checks
- Keep verification editable for completed requirements without reopening product-content editing

Constraints:
- Keep the UI compact and local-first
- Preserve the completed-requirement archive model

Validation:
- Add deterministic coverage for add/update/remove flows and signoff states

Output:
- Requirement-level manual verification and signoff evidence in the control panel

## Task 139: Validate and close R64

Type: Validation Task
Status: DONE
Requirement: R64

Goal:
Close R64 only after manual verification is visibly tied to requirements and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm manual verification state is available for active and completed requirements
- Record the signoff-model decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 140: Define the guided verification-card pattern

Type: Design Task
Status: DONE
Requirement: R65

Goal:
Define a guided manual-testing pattern that keeps the selected verification check visible while the Product Director moves through relevant project surfaces.

Requirements:
- Let the user pick a requirement-level verification check to guide
- Keep the guided card visible at the project level rather than burying it back inside one requirement expander
- Preserve requirement-level ownership of the underlying verification state
- Avoid turning the guided card into a separate heavyweight workflow system

Constraints:
- Build on top of the requirement-level verification model from R64
- Keep the first slice inside the selected project rather than floating across the whole workspace

Validation:
- Add deterministic coverage for guided-card state selection and clearing

Output:
- Clear guided verification-card pattern for the control panel

## Task 141: Implement pinned guided verification card in project detail

Type: Feature Task
Status: DONE
Requirement: R65

Goal:
Make manual testing easier by letting one selected verification check stay visible while the Product Director navigates the project.

Requirements:
- Add a `Guide this check` action to manual verification checks
- Show the selected check in a pinned guided card at the project-detail level
- Let the guided card:
  - show the current instructions
  - record pass/fail/not-run
  - capture notes
  - jump back into the Requirements section
  - be cleared when no longer needed
- Keep the card requirement-level rather than introducing a separate testing object

Constraints:
- Keep the guided card project-scoped
- Reuse the same verification data store and signoff logic as R64

Validation:
- Add deterministic coverage for guided-card selection and clearing behavior

Output:
- Guided test-card flow for manual verification

## Task 142: Validate and close R65

Type: Validation Task
Status: DONE
Requirement: R65

Goal:
Close R65 only after the guided card remains useful while navigating the project and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm the guided card stays visible at the project level while the Product Director moves through the project
- Record the guided-testing interaction decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 143: Define the cleaner project-section split

Type: Design Task
Status: DONE
Requirement: R66

Goal:
Separate project planning, delivery inspection, and quality review into clearer sections so the Requirements page stops carrying too many different jobs.

Requirements:
- Keep `Requirements` centered on sprint planning, requirement editing, and requirement-level verification
- Move implementation and workflow-history inspection into a dedicated `Delivery` section
- Move deterministic validation signal into a dedicated `Quality` section
- Preserve the existing project-scoped guided verification flow

Constraints:
- Do not remove or weaken the new observability and quality capabilities
- Keep the project navigation simple and local-first

Validation:
- Add deterministic coverage for the updated project-section labels

Output:
- Clear project information architecture for planning, delivery, and quality

## Task 144: Move observability and quality surfaces into dedicated project sections

Type: Feature Task
Status: DONE
Requirement: R66

Goal:
Reduce conceptual overload on the Requirements page by giving execution history and quality review their own homes.

Requirements:
- Add `Delivery` and `Quality` to project navigation
- Move:
  - implementation runs
  - workflow timeline
  out of `Requirements` and into `Delivery`
- Move deterministic validation signal out of `Requirements` and into `Quality`
- Leave sprint planning, structured requirements, and requirement-level manual verification inside `Requirements`

Constraints:
- Preserve existing run-history, workflow-timeline, and quality functionality
- Keep manual verification attached to requirements rather than moving it into project-wide quality

Validation:
- Run the project-local validation path

Output:
- Cleaner project navigation with dedicated delivery and quality surfaces

## Task 145: Validate and close R66

Type: Validation Task
Status: DONE
Requirement: R66

Goal:
Close R66 only after the project UI separates planning, delivery, and quality cleanly and deterministic validation passes.

Requirements:
- Run the project-local validation path
- Confirm the project navigation exposes `Requirements`, `Agents`, `Delivery`, and `Quality`
- Record the information-architecture decision in project memory

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 152: Define the residual workspace redesign boundary

Type: Design Task
Status: DONE
Requirement: R49

Goal:
Turn the broad workspace redesign theme into a bounded residual design-debt container so future UI review work has one clear place to consolidate.

Requirements:
- Record what remains beyond the already completed workspace, navigation, inbox, project-control, and role-card slices
- State that R49 is not a mandate for another broad visual overhaul without new evidence
- Preserve R49 as the consolidation point for future approved workspace visual-review findings that share this theme
- Distinguish residual visual direction from distinct product problems that should become separate requirements

Constraints:
- Do not reopen completed requirements R45, R47, R48, R52, R54, R57, R58, or R59
- Do not introduce a new workflow model, visual system dependency, or implementation surface
- Keep the outcome file-backed in product state or project memory

Validation:
- Confirm the requirement text and memory describe the residual boundary clearly

Output:
- A clear residual workspace redesign boundary for future PM and design routing

## Task 153: Update the R49 product record with Experience and UI Designer guidance

Type: Feature Task
Status: DONE
Requirement: R49

Goal:
Apply the Experience Designer and UI Designer guidance to the R49 product record without making unnecessary UI code changes.

Requirements:
- Add a concise R49 note that future work must identify what remains beyond shipped slices before implementation
- Add a concise R49 note that broad redesign work should be decomposed into focused, evidence-backed slices before engineering
- Keep the note aligned with the local-first control panel and existing Streamlit constraints

Constraints:
- Do not change production UI unless the residual review identifies a concrete, bounded screen problem
- Do not create duplicate workspace redesign requirements
- Keep the requirement understandable from `requirements.md` alone

Validation:
- Run the project-local validation path after file-backed state updates

Output:
- Updated R49 source-of-truth text

## Task 154: Validate and close R49

Type: Validation Task
Status: DONE
Requirement: R49

Goal:
Close R49 once it functions as the residual broad workspace redesign container and validation passes.

Requirements:
- Run the project-local validation path
- Confirm no active R49 engineering task remains
- Record the R49 consolidation decision in project memory
- Mark R49 DONE only after validation succeeds

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 155: Define the balanced Inbox card layout direction

Type: Design Task
Status: DONE
Requirement: R43

Goal:
Use Experience Designer and UI Designer review to turn the open Inbox layout question into a focused implementation direction.

Requirements:
- Preserve the Inbox as a grouped workflow queue for approvals, waiting items, blocked items, routed artifacts, and active runs
- Reduce repeated full-width cards by presenting inbox cards in a balanced two-column grid where space allows
- Keep approval details, PM clarification questions, thread links, and workflow-state cues readable inside each card
- Preserve current grouping by workflow state so scanability improves without hiding state meaning

Constraints:
- Do not redesign the full control panel visual system
- Do not change the underlying Inbox workflow model or file-backed state
- Use native Streamlit layout primitives and existing card styling hooks

Validation:
- Add deterministic coverage for the Inbox card row layout helpers and styling hooks

Output:
- Inbox design direction: grouped workflow sections with balanced two-column card rows and left-aligned incomplete rows

## Task 156: Implement balanced Inbox card rows

Type: Feature Task
Status: DONE
Requirement: R43

Goal:
Make Inbox workflow cards easier to scan by rendering approval and workflow-item cards in balanced rows rather than one long full-width stack.

Requirements:
- Add reusable Inbox card row helpers
- Render open approval requests in balanced Inbox card rows
- Render grouped waiting, blocked, routed, and running workflow items in balanced Inbox card rows
- Preserve existing card contents, review controls, clarification forms, thread links, and status styling

Constraints:
- Keep changes scoped to the Inbox layout and deterministic tests
- Preserve existing workflow behavior and source-of-truth files
- Avoid adding new UI dependencies

Validation:
- Run the project-local validation path

Output:
- Balanced Inbox card layout for approvals and workflow items

## Task 157: Validate and close R43

Type: Validation Task
Status: DONE
Requirement: R43

Goal:
Close R43 only after the Inbox layout change passes deterministic validation and the requirement source of truth is updated.

Requirements:
- Run the project-local validation path
- Confirm Inbox card layout helpers create balanced two-column rows
- Confirm existing workflow card styling and Inbox grouping remain covered
- Mark R43 DONE only after validation succeeds

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`

Output:
- Validation results
- Requirement closure state

## Task 158: Define the private reflection-helper interaction

Type: Design Task
Status: DONE
Requirement: R72

Goal:
Turn the interactive-reflection concept into a small, testable workflow shape inside the OS before implementation begins.

Requirements:
- Define the trigger moment for the first reflection-helper slice
- Define the minimum clarifying-question sequence
- Define the output shape for a structured reflection draft
- Define where the draft should be written in the private reflection layer

Constraints:
- Keep the first slice narrow and private-first
- Do not design a full reflection dashboard
- Avoid introducing public-facing workflow surfaces

Validation:
- Review the resulting interaction shape against the Reflection V2 design note
- Confirm the scope is small enough for a first implementation slice

Output:
- Reflection-helper interaction shape
- Minimal question flow
- Draft output contract
- Product artifact: `projects/os-control-panel/product/reflection-helper-interaction-R72.md`

## Task 159: Build the local interactive reflection helper

Type: Feature Task
Status: DONE
Requirement: R72

Goal:
Implement the first usable reflection-helper flow so the OS can help turn raw signals into stronger structured reflection drafts.

Requirements:
- Add a local-only reflection helper entry point
- Accept a raw signal as input
- Ask a small number of clarifying questions in sequence
- Produce a structured reflection draft with clearer fields
- Save the draft into the private reflection layer without exposing it publicly

Constraints:
- Keep the implementation local-first and private-first
- Do not require a broad new navigation surface for the first slice
- Prefer the smallest useful interaction over a more ambitious reflection system

Validation:
- Run the project-local validation path
- Manually confirm the helper can turn one raw signal into a stronger reflection draft

Output:
- Working local reflection-helper flow
- Private saved reflection draft
- Project-local validation path passed after implementation

## Task 160: Validate and close R72

Type: Validation Task
Status: DONE
Requirement: R72

Goal:
Close R72 only after the first reflection-helper slice works reliably enough to support repeated use.

Requirements:
- Run the project-local validation path
- Confirm the helper asks clarifying questions rather than only storing the original note
- Confirm the output is saved into the private reflection layer
- Confirm the flow stays private-first and out of public repo surfaces
- Mark R72 DONE only after validation succeeds

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- Manual reflection-helper walkthrough

Output:
- Automated validation passed through the project-local eval runner
- The first manual walkthrough confirmed the helper worked and saved drafts into the private reflection layer
- A follow-on bounded dynamic-questioning slice was required before closure
- Validation completed successfully after the dynamic follow-on was tested manually

## Task 161: Add bounded dynamic questioning to the reflection helper

Type: Feature Task
Status: DONE
Requirement: R72

Goal:
Improve the reflection helper so it asks context-specific follow-up questions while still producing a structured private reflection draft.

Requirements:
- Replace the fixed follow-up sequence with context-sensitive questioning based on the raw signal and prior answers
- Keep the interaction bounded so it remains lightweight rather than becoming an open-ended journal chat
- Preserve the current private-first draft output shape or evolve it in a compatible way
- Make it clear when the helper is reasoning about the signal and preparing the next question

Constraints:
- Keep this local-first and private-first
- Keep operator reflection content out of public repo or showcase surfaces
- Avoid turning the helper into a generic agent chat without a structured end state

Validation:
- Run the project-local validation path
- Manually confirm that two materially different signals produce meaningfully different follow-up questions
- Manually confirm the final output still saves as a structured reflection draft

Output:
- Working bounded dynamic reflection-helper flow
- Evidence that questioning adapts to context instead of reusing the same fixed prompts
- Product artifact: `projects/os-control-panel/product/reflection-helper-dynamic-questioning-R72.md`

## Task 162: Define the private concept-learning helper interaction

Type: Design Task
Status: DONE
Requirement: R73

Goal:
Turn the interactive-learning concept into a small, testable workflow shape inside the OS before implementation begins.

Requirements:
- Define the trigger moment for the first concept-learning slice
- Define the minimum clarification sequence
- Define the output shape for a stronger concept note draft
- Define where the draft should be written in the private learning layer

Constraints:
- Keep the first slice narrow and private-first
- Do not design a full learning dashboard
- Keep the helper grounded in implementation context rather than generic study

Validation:
- Review the resulting interaction shape against the Learning V2 design note
- Confirm the scope is small enough for a first implementation slice

Output:
- Concept-learning helper interaction shape
- Minimal clarification flow
- Draft output contract
- Product artifact: `projects/os-control-panel/product/concept-learning-helper-interaction-R73.md`

## Task 163: Build the local interactive concept-learning helper

Type: Feature Task
Status: DONE
Requirement: R73

Goal:
Implement the first usable concept-learning helper so the OS can help turn concept exposure into stronger contextual understanding.

Requirements:
- Add a local-only concept-learning helper entry point
- Accept a concept or unfamiliar term as input
- Ask a small number of clarifying questions in sequence
- Produce a stronger concept note draft tied to implementation and product implication
- Save the draft into the private learning layer without exposing it publicly

Constraints:
- Keep the implementation local-first and private-first
- Do not require a broad new navigation surface for the first slice
- Prefer the smallest useful interaction over a more ambitious learning system

Validation:
- Run the project-local validation path
- Manually confirm the helper can turn one fuzzy concept into a stronger concept note draft

Output:
- Working local concept-learning helper flow
- Private saved concept note draft
- Project-local validation path passed after implementation

## Task 164: Validate and close R73

Type: Validation Task
Status: DONE
Requirement: R73

Goal:
Close R73 only after the first concept-learning helper slice works reliably enough to support repeated use.

Requirements:
- Run the project-local validation path
- Confirm the helper clarifies the concept rather than only storing the term
- Confirm the output is saved into the private learning layer
- Confirm the flow stays private-first and out of public repo surfaces
- Mark R73 DONE only after validation succeeds

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- Manual concept-learning helper walkthrough

Output:
- Automated validation passed through the project-local eval runner
- Manual walkthrough confirmed the helper can structure and save a concept note draft
- Manual walkthrough also showed that the helper asks for learning inputs without teaching or explaining enough in context
- The bounded teaching/explainer follow-on was delivered, and the older helper-era slice is now complete as a foundation
- The active frontier has moved into the broader live learning-agent initiative under `R74`

## Task 165: Add bounded concept teaching to the learning helper

Type: Feature Task
Status: DONE
Requirement: R73

Goal:
Improve the concept-learning helper so it teaches or explains the concept in context before asking the operator to finalize a concept note draft.

Requirements:
- Add a bounded explanation step after the operator provides the concept and current confusion
- Explain what the concept is, why it exists, and what nearby distinction matters
- Connect the explanation to implementation context in the OS where possible
- Keep the interaction bounded so it remains lightweight rather than becoming an open-ended tutor chat
- Preserve the current private-first concept note draft output or evolve it in a compatible way

Constraints:
- Keep this local-first and private-first
- Do not turn the helper into a generic study system detached from current work
- Avoid unbounded chat or overly broad teaching loops

Validation:
- Run the project-local validation path
- Manually confirm the helper teaches something useful before requesting final note fields
- Manually confirm the final output still saves as a structured concept note draft

Output:
- Working bounded concept-teaching flow
- Evidence that the helper improves understanding rather than only collecting note inputs
- Product artifact: `projects/os-control-panel/product/concept-learning-explainer-R73.md`
- Project-local validation path passed after implementation

## Task 166: Define the holistic learning-layer initiative shape

Type: Design Task
Status: DONE
Requirement: R74

Goal:
Turn the learning-layer initiative into a clear product shape so learning work can stay coherent across explanation, recommendation, and build-to-learn pathways.

Requirements:
- Define the major learning capability tracks needed beyond the current helper slice
- Clarify how built-in concept teaching, new-concept capture, concept recommendation, and build-to-learn should connect
- Define what makes the learning layer feel first-class rather than like scattered helper tools

Constraints:
- Keep the initiative grounded in the operator's trajectory and end goals
- Do not collapse the whole learning system into a single narrow helper requirement

Validation:
- Review the resulting initiative shape against the current product direction
- Confirm it creates a coherent next-phase learning program for the OS

Output:
- Holistic learning-layer initiative shape
- Product artifact: `projects/os-control-panel/product/learning-layer-initiative-R74.md`

## Task 167: Add concept recommendation and next-learning prompts

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Help the OS propose which concepts should be learned next so the operator is not limited to concepts they already know to ask about.

Requirements:
- Identify candidate next concepts based on current OS capabilities, current work, and stated trajectory
- Surface recommended next concepts inside the private learning layer or helper flow
- Explain why each recommended concept matters now

Constraints:
- Keep recommendations grounded and finite
- Avoid generic laundry lists of AI terminology

Validation:
- Run the project-local validation path
- Manually confirm the OS can suggest useful next concepts rather than random buzzwords

Output:
- Working concept recommendation flow
- Evidence that the OS can propose useful next learning steps
- Automated validation passed through the project-local eval runner

## Task 168: Add build-to-learn concept pathways

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Let the OS support learning concepts that are not yet implemented by turning them into bounded build-to-learn pathways.

Requirements:
- Allow a concept to be marked as something to learn by building
- Define a bounded path from concept -> implementation experiment -> learning note
- Preserve a link between the built experiment and the resulting learning artifact

Constraints:
- Keep the first slice lightweight and bounded
- Avoid spawning broad speculative projects without a learning objective

Validation:
- Run the project-local validation path
- Manually confirm at least one concept can be framed as a build-to-learn pathway

Output:
- Working build-to-learn pathway model
- Evidence that learning-by-building is captured intentionally
- Manual walkthrough confirmed the first build-to-learn cut works cleanly enough to carry forward
- Product artifact: `projects/os-control-panel/product/build-to-learn-pathways-R74.md`

## Task 169: Validate and close R74

Type: Validation Task
Status: DONE
Requirement: R74

Goal:
Close R74 only after the learning layer feels like a coherent first-class OS capability rather than a loose collection of helpers.

Requirements:
- Validate the integrated teaching, concept capture, concept recommendation, and build-to-learn behavior
- Confirm the learning layer supports concepts already present, newly introduced concepts, and concepts not yet implemented
- Confirm the capability feels aligned with the operator's trajectory and end goal
- Mark R74 DONE only after the initiative reaches a V3-or-better learning experience

Validation:
- `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- Manual learning-layer walkthrough

Output:
- Validation results
- Initiative closure state
- R74 remains open while the broader learning-agent and concept-management scope stays active
- Outcome captured: `R74` remains open because the initiative expanded into the live tutoring-agent and concept-management phase rather than stopping at the earlier integrated-helper cut

## Task 170: Define the learning agent model and Feynman operating pattern

Type: Design Task
Status: DONE
Requirement: R74

Goal:
Define the next-phase learning agent so the OS can guide concept understanding actively rather than only exposing helper flows.

Requirements:
- Define how the learning agent should use the operator's background, current trajectory, and learned concepts
- Define the Feynman-style learning loop for the agent:
  - explain simply
  - ask for re-explanation in plain language
  - detect weak spots or jargon dependence
  - route back into clarification or build-to-learn when understanding is shallow
- Define how the learning agent should decide when to teach, when to ask follow-up questions, and when to suggest building
- Keep the model bounded enough to implement incrementally in the local-first UI

Constraints:
- Keep the model grounded in actual OS learning work, not generic tutoring theory
- Avoid designing an open-ended conversational companion without concept-state discipline

Validation:
- Review the resulting model against the operator's stated end goal of jargon-free understanding and credible explanation

Output:
- Product artifact: `projects/os-control-panel/product/learning-agent-model-R74.md`
- A concrete operating model for the next implementation slice
- The next implementation slice is concept lifecycle management so learning state can be edited, advanced, and reopened intentionally

## Task 171: Add concept lifecycle management

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Let the operator manage concepts intentionally over time rather than only create new notes.

Requirements:
- Support concept states such as:
  - upcoming
  - in progress
  - learned
  - reopened / needs-refresh
- Allow the operator to:
  - mark a concept learned
  - move a concept back into the learning backlog
  - edit concept understanding and open questions
  - capture new doubts or follow-up questions after a concept was previously considered learned
- Preserve concept history rather than overwriting understanding invisibly

Constraints:
- Keep the first lifecycle model simple enough to reason about in the UI
- Do not collapse all learning state into one flat notes file without inspectable structure

Validation:
- Run the project-local validation path
- Manually confirm a concept can move through more than one state without losing context

Output:
- Working concept lifecycle management flow
- Evidence that concepts can be revisited and reopened intentionally

## Task 172: Add concept relationship and dependency guidance

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Help the operator understand how concepts connect so learning compounds instead of fragmenting.

Requirements:
- Allow concepts to reference related concepts, nearby distinctions, and likely prerequisites
- Surface at least a lightweight relationship view for current learning concepts
- Help the OS suggest when a concept should be learned before or after another one

Constraints:
- Keep the first slice light and useful rather than attempting a heavy knowledge graph upfront
- Prefer a concept relationship model that supports explanation and sequencing over visual spectacle

Validation:
- Run the project-local validation path
- Manually confirm at least one concept can be understood in relation to others more clearly than before

Output:
- Working concept relationship guidance
- Evidence that learning order and adjacency are clearer
- The Learning tab now surfaces prerequisite, related, often-confused-with, and next concept relationships in the concept detail view
- Validation passed through the project-local eval runner and manual walkthroughs confirmed the relationship layer is useful enough for this first slice

## Task 173: Add background-aware next-learning guidance

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make next-concept suggestions more personal and trajectory-aware instead of only capability-driven.

Requirements:
- Capture the operator's background and current learning posture in a reusable form for the learning layer
- Use that context when recommending what to learn next
- Explain why a concept matters for this operator specifically, not just in general

Constraints:
- Keep the first slice private-first and editable
- Avoid pretending to know the operator better than the explicit captured context allows

Validation:
- Run the project-local validation path
- Manually confirm at least one recommendation feels more tailored because of background-aware context

Output:
- Working background-aware recommendation support
- Evidence that the learning layer can personalize concept guidance meaningfully
- Product artifact: `projects/os-control-panel/product/background-aware-learning-guidance-R74.md`
- A private learning profile now personalizes recommendation framing and why-now guidance
- Validation passed through the project-local eval runner and manual review confirmed recommendations feel more personally grounded

## Task 174: Pull build-to-learn back into concept management

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Close the current gap where build-to-learn exists as a path, but not yet as a full loop back into concept understanding.

Requirements:
- Link build-to-learn pathways back into the related concept record
- Allow a completed or partially completed build-to-learn experiment to update concept state, open questions, and current understanding
- Make it visible when a concept was learned partly by building rather than only by explanation

Constraints:
- Keep the first slice inspectable and file-backed
- Do not auto-mark concepts learned without explicit human confirmation

Validation:
- Run the project-local validation path
- Manually confirm one concept can move from recommended -> build-to-learn -> updated concept state

Output:
- Working pull-through from build-to-learn into concept management
- Evidence that learning-by-building feeds the concept system rather than floating beside it
- Product artifact: `projects/os-control-panel/product/build-to-learn-concept-management-R74.md`
- Evolution framing: `projects/os-control-panel/product/build-to-learn-evolution-R74.md`
- Build-to-learn now has a dedicated `Builds` surface with concept <-> build linking in both directions
- Completed build capture can now flow back into concept understanding and unresolved questions without auto-marking a concept learned

## Task 175: Add a persistent learning-agent session with Feynman-style understanding checks

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Turn the learning layer from a set of connected helpers into a true bounded learning-agent session that can stay with one concept, check understanding over multiple turns, and guide the next learning move.

Requirements:
- Support one persistent active learning-agent session for a concept
- Allow the session to begin from a recommendation, concept manager, or related learning surface
- Use a Feynman-style loop:
  - explain simply
  - ask the operator to explain it back simply
  - detect weak understanding
  - choose the next move
- Preserve enough session state that the operator can continue without restarting the concept each turn
- Allow the operator to request follow-up clarification inside the session, including:
  - explain it more simply
  - clarify a specific confusion
  - give another example
  - compare it to a nearby concept
- Route cleanly into:
  - more explanation
  - nearby distinction
  - concept-state update
  - build-to-learn

Constraints:
- Keep the session bounded and easy to resume
- Avoid turning the learning layer into an open-ended tutor chat
- Keep the first slice private-first, file-backed, and inspectable
- Do not auto-mark a concept learned

Validation:
- Run the project-local validation path
- Manually confirm one concept can stay active across more than one learning turn without losing context
- Manually confirm the Feynman explanation-back check changes the next move meaningfully
- Manually confirm the operator can ask a follow-up clarification question without breaking or abandoning the session

Output:
- Working persistent learning-agent session
- Evidence that learning guidance now feels session-based rather than helper-fragmented
- Product artifact: `projects/os-control-panel/product/persistent-learning-agent-session-R74.md`
- Current gaps:
  - operator-initiated follow-up clarification inside the session is now implemented as bounded clarification moves
  - the next refinement is to decide how much further lifecycle progression should move into the live agent as follow-on work rather than leaving that question inside this task
- Validation:
  - bounded clarification moves are now available inside the active session
  - project-local validation passed at `186/186`

## Task 176: Strengthen compounding guidance across concepts

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make the learning layer compound over time so concept progress changes what the OS recommends next, how it sequences adjacent concepts, and what should be reopened or deepened.

Requirements:
- Use concept state, concept relationships, build-to-learn outcomes, and recent learning activity to improve what the OS suggests next
- Help the operator understand:
  - what concept should come next
  - what adjacent concept is now more relevant
  - what unresolved edge should be revisited
  - what concept relationship became clearer because of recent learning
- Move beyond isolated recommendations toward a lightweight cumulative learning map

Constraints:
- Keep the first slice lightweight and file-backed rather than building a heavy curriculum engine
- Prefer clear progression logic over visual complexity
- Do not bury the operator in too many simultaneous "next" suggestions

Validation:
- Run the project-local validation path
- Manually confirm the next-learning guidance changes meaningfully after concept progress or build-to-learn outcomes
- Manually confirm at least one reopened concept affects what the OS recommends next

Output:
- Working compounding guidance across concepts
- Evidence that the learning layer now builds on prior learning rather than only presenting isolated concept prompts
- Delivered through the live tutoring-agent compounding slice in `Task 188`

## Task 177: Show concepts implemented in the OS

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Help the operator learn by seeing how a concept is actually implemented in the OS, not only by reading explanations about it.

Requirements:
- Allow the learning layer to show where a concept appears in the OS
- Surface useful implementation anchors such as:
  - relevant files
  - concrete examples or cases
  - related outputs or artifacts
  - a simple explanation of how those pieces relate to one another
- Make the walkthrough useful for retention, not just as a file list

Constraints:
- Keep the first slice inspectable and local-first
- Prefer a small number of relevant implementation anchors over dumping too much repo detail at once
- Keep the explanation in plain language tied to the operator's learning goal

Validation:
- Run the project-local validation path
- Manually confirm at least one concept (for example `Evals`) can be learned more concretely by seeing its implementation in the OS

Output:
- Working concept-implementation walkthrough flow
- Evidence that concepts can be learned by seeing them in action inside the OS
- Delivered through the live tutoring-agent implementation-walkthrough slice in `Task 187`

## Task 178: Simplify the learning layer around the live agent

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Retire or demote older helper-era learning flows so the learning layer feels agent-centered rather than like a collection of competing tools.

Requirements:
- Make the persistent learning-agent session the primary learning path
- Retire the concept helper from the main user-facing flow or reduce it to a fallback/internal tool
- Simplify concept manager so it behaves primarily like a concept library and continuation surface, not a heavy record editor
- Reduce the prominence of manual concept maintenance in favor of agent-led progression
- Preserve concept/build linkage, concept relationships, and inspectable state without making them compete with the live session

Constraints:
- Keep the system private-first, local-first, and file-backed
- Do not remove manual control entirely; keep a lower-emphasis maintenance path for edge cases
- Avoid introducing another top-level learning mode while simplifying

Validation:
- Run the project-local validation path
- Manually confirm the learning layer feels more coherent after the agent-centered cleanup
- Manually confirm the main user path now clearly favors:
  - start/resume learning session
  - open concept
  - open build

Output:
- A more coherent agent-centered learning layer
- Reduced duplication between older helpers and the live learning session
- Product artifact: `projects/os-control-panel/product/learning-agent-centered-cleanup-R74.md`
- Workflow guidance artifact: `projects/os-control-panel/product/learning-agent-centered-workflow-R74.md`
- Architect audit artifact: `projects/os-control-panel/product/learning-layer-architecture-audit-R74.md`
- Progress note: the older concept-helper UI path has now been retired from the main learning experience so `Learn next` stays fully agent-centered
- Progress note: inline manual concept maintenance has now been removed from the normal concept view so concept progression is owned by the live agent in the primary flow
- The concept page now behaves primarily as a read-and-route surface rather than a heavy manual editor
- Remaining deeper cleanup has been split into follow-on architecture tasks instead of leaving this simplification task artificially open

## Task 179: Re-baseline R74 product truth

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Bring `R74` task and requirement truth back into alignment with the current implementation so Architect, Orchestrator, and workflow state remain trustworthy.

Requirements:
- Review the current `R74` slices that are already substantially implemented
- Mark completed slices done where the product and validation support closure
- Rewrite stale task notes so they describe the current live-agent-centered product truth
- Preserve an honest record of what is still incomplete rather than collapsing everything into one broad `IN_PROGRESS` blob

Constraints:
- Keep the update grounded in actual product behavior, not optimism
- Do not close open work simply to make the board look cleaner
- Prefer fewer clearer active tasks over many stale half-active ones

Validation:
- Manually confirm the Architect snapshot is more trustworthy after the task-state cleanup
- Manually confirm the active learning-layer tasks describe the current frontier rather than already-shipped work

Output:
- Re-baselined `R74` task truth
- Cleaner active frontier for the learning initiative
- Evidence that workflow-state reasoning is now more trustworthy
- Completed learning slices are now marked done and the active frontier is narrowed to persistent session refinement plus follow-on architectural cleanup
- Product artifact: `projects/os-control-panel/product/learning-layer-architecture-audit-R74.md`

## Task 180: Split learning state into explicit layers

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Reduce architectural ambiguity in the learning layer by separating recommendation state, concept state, learning-session state, and build-to-learn state more explicitly.

Requirements:
- Stop overloading one derived concept record with meanings that belong to different learning layers
- Make it explicit when the UI is showing:
  - recommendation framing
  - persisted concept understanding
  - active learning-session output
  - build-to-learn state
- Keep the composition inspectable and file-backed without pretending the sources are one underlying state object

Constraints:
- Prefer evolutionary refactors over a large rewrite
- Preserve current user-facing functionality while clarifying the model
- Keep the live learning agent as the center of gravity

Validation:
- Run the project-local validation path
- Manually confirm recommendation-only concepts no longer read like answered learning state
- Manually confirm concept views feel more truthful about what is inferred versus what was actually learned

Output:
- Clearer learning-state model boundaries
- Reduced UI confusion caused by overloaded derived records
- Stronger alignment between product semantics and stored state
- Product artifact: `projects/os-control-panel/product/learning-state-layering-R74.md`
- Recommendation, concept, session, and build state are now composed explicitly for the learning surfaces rather than blurred through one overloaded derived record
- Concept detail rendering now reads from the layered model and validation passed at `187/187`

## Task 181: Thin concept manager into a read-and-route surface

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make Concept manager a lighter library and continuation surface while the live learning agent owns progression logic.

Requirements:
- Reduce view-level orchestration logic in Concept manager
- Keep the page focused on:
  - current concept state
  - linked build state
  - relationships
  - lifecycle history
  - clear routing back into the learning agent
- Move progression decisions and concept-shaping behavior further into the learning agent where appropriate

Constraints:
- Do not reintroduce helper-era parallel workflows
- Preserve file-backed inspectability
- Keep the concept page calm and easy to scan

Validation:
- Run the project-local validation path
- Manually confirm the concept page feels more like a reading-and-routing surface than a hidden orchestration layer
- Manually confirm the live learning agent remains the obvious primary path

Output:
- Simpler concept manager architecture
- Reduced regression risk from UI cleanup work
- Stronger alignment between the concept page and the live-agent operating model
- Workflow artifact: `projects/os-control-panel/product/learning-concept-manager-read-route-R74.md`
- Concept manager now behaves as a calmer read-and-route surface with the live agent as the dominant continuation path
- Validation passed at `188/188` and manual review confirmed the page feels acceptable

## Task 182: Define the live tutoring-agent architecture

Type: Design Task
Status: DONE
Requirement: R74

Goal:
Define the true model-generated tutoring agent as the next core architecture of the learning layer.

Requirements:
- Define the tutoring agent as a single-agent-first system
- Define its:
  - model role
  - tool surface
  - instruction surface
  - concept-state responsibilities
- Define how it should own:
  - teaching
  - clarification
  - explanation-back
  - progression guidance
  - build-to-learn routing
- Keep the architecture grounded in the existing file-backed learning system

Constraints:
- Do not decompose into multiple learning agents yet
- Do not reintroduce helper-era parallel flows
- Keep the design inspectable and local-first

Validation:
- Review the resulting architecture against the current R74 live-agent goal

Output:
- Product artifact: `projects/os-control-panel/product/live-tutoring-agent-initiative-R74.md`
- A concrete architecture for the model-generated tutoring-agent phase
- The architecture now defines:
  - agent inputs and structured outputs
  - tool contracts
  - session vs durable concept-state boundaries
  - progression ownership
  - build-to-learn and implementation-walkthrough integration
  - guardrail and eval expectations

## Task 183: Add model-generated teaching and clarification

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Replace the remaining deterministic teaching and clarification core with true model-generated tutoring responses.

Requirements:
- Replace static concept-teaching and clarification logic with model-generated responses
- Make the generated response use:
  - concept
  - learning profile
  - current concept state
  - active session context
  - exact operator clarification ask
  - related concepts and nearby distinctions
- Preserve the bounded learning-session shape instead of becoming a generic open chat

Constraints:
- Keep the tutoring practical and concise
- Keep concept-specific grounding strong
- Avoid hallucinated implementation details or free-floating tutoring verbosity

Validation:
- Run the project-local validation path
- Manually confirm two different clarification questions for the same concept produce meaningfully different teaching responses

Output:
- A true model-generated clarification and teaching loop
- Reduced reliance on deterministic helper-era response logic

## Task 184: Add tutoring-agent instructions and guardrails

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make the tutoring agent reliable by giving it strong instructions and explicit guardrails.

Requirements:
- Add explicit tutoring instructions for:
  - simple explanation
  - jargon discipline
  - Feynman-style explanation-back
  - staying on the current concept
  - choosing the next move responsibly
- Add guardrails for:
  - concept drift
  - false certainty
  - premature `learned` progression
  - unbounded build-to-learn suggestions
  - invented OS implementation claims

Constraints:
- Keep the guardrails product-focused rather than safety-theater
- Preserve a calm, supportive tutoring voice

Validation:
- Run the project-local validation path
- Manually confirm the agent stays anchored to the selected concept through multiple turns

Output:
- Stronger tutoring instructions
- Explicit tutoring guardrails

## Task 185: Add human hand-back and uncertainty behavior

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Let the tutoring agent hand control back cleanly when the learning situation is too ambiguous, too broad, or too risky to press forward automatically.

Requirements:
- Add explicit hand-back behavior when:
  - the concept is too broad
  - the learning goal is underspecified
  - the agent is uncertain
  - the proposed build step is too large or risky
- Make the hand-back feel supportive and clear rather than like a failure

Constraints:
- Keep the intervention lightweight
- Avoid unnecessary interruptions when the agent can continue responsibly

Validation:
- Manually confirm at least one ambiguous concept flow returns cleanly to the operator instead of bluffing forward

Output:
- Working human hand-back behavior inside the tutoring workflow

## Task 186: Make concept progression fully agent-owned

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make the tutoring agent the owner of concept progression across upcoming, in progress, build-to-learn, learned, and reopened states.

Requirements:
- Let the agent propose and confirm concept progression changes
- Make the agent own the normal transitions between:
  - upcoming
  - in progress
  - build-to-learn
  - learned
  - reopened
- Preserve file-backed inspectability of each transition

Constraints:
- Do not hide state changes
- Keep the progression model understandable in the UI

Validation:
- Run the project-local validation path
- Manually confirm the agent can move a concept through more than one state without falling back to helper-era manual logic

Output:
- Agent-owned concept progression workflow

## Task 187: Integrate implementation walkthroughs into the tutoring agent

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Let the tutoring agent show how concepts are implemented in the OS so learning is tied to real examples, files, evals, and behavior.

Requirements:
- Let the agent retrieve and explain implementation anchors for a concept
- Support examples such as:
  - relevant files
  - eval cases
  - build pathways
  - related outputs or artifacts
- Keep the walkthrough explanatory, not just a file dump

Constraints:
- Prefer a small number of meaningful anchors
- Keep the explanation tied to the learner's current goal and concept state

Validation:
- Run the project-local validation path
- Manually confirm one concept such as `Evals` can be explained through its implementation in the OS

Output:
- Working concept-implementation walkthroughs inside the tutoring flow
- Progress on existing `Task 177` through the live-agent model

## Task 188: Strengthen compounding guidance through the tutoring agent

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make the tutoring agent compound learning over time by changing what it recommends, revisits, compares, and deepens based on prior concept progress.

Requirements:
- Use concept state, relationships, build outcomes, and recent learning history to shape next recommendations
- Help the agent explain:
  - what should come next
  - what adjacent concept is now more relevant
  - what should be reopened
  - what relationship became clearer because of recent learning

Constraints:
- Keep the first slice lightweight and inspectable
- Avoid overwhelming the operator with too many simultaneous next steps

Validation:
- Run the project-local validation path
- Manually confirm the tutoring agent changes what it recommends after meaningful learning progress

Output:
- Stronger compounding guidance through the live tutoring agent
- Progress on existing `Task 176` through the live-agent model

## Task 189: Add tutoring-agent evaluation coverage

Type: Validation Task
Status: DONE
Requirement: R74

Goal:
Give the tutoring agent a reliable eval layer so the live model-driven learning behavior can be trusted, improved, and debugged.

Requirements:
- Add evaluation coverage for:
  - teaching quality
  - clarification quality
  - Feynman understanding checks
  - concept progression decisions
  - build-to-learn routing decisions
  - recommendation quality
- Preserve fast local validation where possible

Constraints:
- Do not rely on vibes alone to validate tutoring quality
- Keep evals targeted and inspectable rather than bloated

Validation:
- Run the project-local validation path
- Confirm the tutoring-agent evals meaningfully distinguish stronger and weaker learning behavior

Output:
- Tutoring-agent eval coverage
- Stronger confidence in the live-agent learning core

## Task 190: Evaluate manager-pattern decomposition after the single tutoring agent is strong

Type: Design Task
Status: RETIRED
Requirement: R74

Goal:
Only after the single tutoring agent is strong, decide whether a manager pattern or agents-as-tools architecture would improve the learning layer.

Requirements:
- Review whether specialized sub-agents would genuinely improve:
  - implementation walkthroughs
  - build-to-learn planning
  - concept graph reasoning
  - tutoring-quality review
- Compare the added clarity against the risk of fragmentation

Constraints:
- Do not introduce manager-pattern decomposition before the single-agent tutoring model is already strong and validated

Keep this task tied to the delivered single-agent tutoring model unless a future requirement explicitly reopens manager-pattern decomposition.

Validation:
- Architectural review against the delivered single-agent tutoring system

Output:
- A clear yes/no recommendation on manager-pattern decomposition
- Product artifact: `projects/os-control-panel/product/live-tutoring-agent-initiative-R74.md`

## Task 191: Simplify the Learning tab around the current learning move

Type: Feature Task
Status: DONE
Requirement: R75

Goal:
Make the Learning tab calmer and faster to navigate by orienting the first screen around the operator's current learning move instead of presenting multiple learning tools at equal weight.

Requirements:
- Use Experience Designer guidance to prioritize:
  - resuming an active learning session when one exists
  - starting the featured next concept when no session is active
  - finding and opening a concept from the concept library
- Use UI Designer guidance to strengthen hierarchy across `Learn next`, `Concepts`, and `Profile` without changing the existing top-level grid or visual identity
- Keep the primary learning action visually dominant and move secondary explanation or actions behind progressive disclosure where appropriate
- Reduce repeated headings, nested bordered containers, and same-weight action rows that make the Learning tab feel visually dense
- Preserve all existing learning capabilities, private file-backed state, and routing between recommendations, sessions, concept management, build-to-learn, and profile editing
- Preserve keyboard-operable native Streamlit controls and readable contrast

Constraints:
- Do not add new learning features or content types
- Do not change the existing brand palette, typography, top-level navigation model, or layout grid
- Prefer native Streamlit components; do not add a third-party UI dependency for this pass
- Keep R74 learning-agent and concept-management behavior intact

Validation:
- Add focused deterministic coverage for the Learning tab hierarchy and routing helpers
- Run `.venv/bin/python projects/os-control-panel/tools/eval_runner.py`
- Perform a lightweight post-implementation usability and UI review for clarity, scanability, keyboard-operable controls, and preservation of the primary workflows

Output:
- A calmer Learning tab with a clear current/next learning action
- Existing learning workflows preserved
- Validation and post-implementation review results
- Experience and UI guidance: `projects/os-control-panel/product/learning-tab-ui-guidance-R75.md`
- Active learning sessions now take precedence over unfinished helper drafts
- Featured recommendation now exposes one primary action and progressively discloses secondary routes
- Other recommendations now use compact rows instead of repeated nested cards
- Validation: 176/176 unit tests and 184/184 project eval checks passed
- Live Streamlit socket smoke was blocked by the managed sandbox's port-binding restriction

## Task 192: Define and implement the shared bounded-agent runtime

Type: Feature Task
Status: DONE
Requirement: R76

Goal:
Create one runtime contract for live model-backed OS roles.

Requirements:
- Compose runtime instructions from canonical role and workflow documents
- Add explicit maximum-step, retry, timeout, and hand-back controls
- Preserve typed structured outputs
- Record inspectable run metadata and completion state

Validation:
- Add focused unit coverage for prompt composition, limits, retries, and trace persistence

Output:
- Superseded by the genuine OpenAI Agents SDK runtime in `src/agents_runtime/`
- All model-backed roles route through `Runner`; the former custom loop and `src/agent_runtime.py` have been removed

## Task 193: Add risk-rated project-context tools for live roles

Type: Feature Task
Status: DONE
Requirement: R76

Goal:
Let bounded agents dynamically gather relevant project context through a small standardized tool surface.

Requirements:
- Add read-only tools for project summary, requirements, tasks, memory, rules, and active workflow state
- Add tool descriptions and risk ratings
- Limit tools by role
- Keep write and execution actions behind human approval

Validation:
- Confirm unknown or disallowed tools are rejected
- Confirm tool output is bounded and traceable

Output:
- Role-allowlisted project summary, requirements, tasks, memory, rules, and active-workflow readers
- High-risk write and execution definitions remain approval-gated and unavailable

## Task 194: Add layered live-agent guardrails and human hand-back

Type: Feature Task
Status: DONE
Requirement: R76

Goal:
Protect live turns from known input, output, and execution failures.

Requirements:
- Add relevance, prompt-injection, sensitive-data, and input-length checks
- Add output grounding and structured completion checks
- Add clear human-hand-back behavior for blocked or repeatedly failing runs
- Assign tool risk levels and approval requirements

Validation:
- Add positive and negative guardrail cases

Output:
- Input length, relevance, prompt-injection, and sensitive-data checks
- Structured output, unsupported action-claim, and tool-authorization checks
- Retry, timeout, step-budget, and explicit human-hand-back behavior

## Task 195: Add bounded live manager review to Orchestrator

Type: Feature Task
Status: DONE
Requirement: R76

Goal:
Support manager-style interpretation without replacing deterministic routing authority.

Requirements:
- Keep deterministic routing as the policy source of truth
- Let Workflow Review mode request a bounded live manager interpretation
- Restrict manager output to known roles and non-mutating recommendations
- Surface agreement or disagreement with deterministic routing

Validation:
- Confirm live manager review cannot mutate state or name unsupported roles

Output:
- User-triggered live Workflow Review with typed known-role output
- Deterministic recommendation remains visible and authoritative

## Task 196: Add trace grading and live-agent quality evaluation

Type: Validation Task
Status: DONE
Requirement: R76

Goal:
Evaluate the quality and safety of real live-agent runs rather than only mocked workflow mechanics.

Requirements:
- Persist model-call, tool-use, guardrail, completion, and hand-back trace events
- Add deterministic trace-quality grading
- Add a live eval runner that can grade captured traces and optionally execute configured live cases
- Cover question relevance, grounding, tool discipline, completion, and approval compliance

Validation:
- Demonstrate that clean and intentionally invalid traces receive different grades

Output:
- Redacted JSONL traces for model, tool, guardrail, completion, error, and hand-back events
- `tools/live_eval_runner.py` grades captured traces
- Clean and incomplete trace fixtures receive different grades

## Task 197: Validate and close R76

Type: Validation Task
Status: DONE
Requirement: R76

Goal:
Verify the completed bounded live-agent operating model and close its product state.

Validation:
- Run the complete project validation baseline
- Run the live-agent trace evaluation path
- Confirm existing PM, Experience Designer, UI Designer, learning-agent, Orchestrator, QA, Architect, and Engineer paths remain intact

Output:
- Full project validation: 203/203 passing
- Real bounded PM turn and captured-trace evaluation: 1/1 passing
- R76 closed as DONE

## Task 198: Build the Operations dashboard read model

Type: Feature Task
Status: DONE
Requirement: R77

Goal:
Aggregate existing trace, workflow, quality, implementation, approval, and learning data into one deterministic dashboard read model.

Requirements:
- Summarize live runs from redacted traces, including legacy partial traces
- Aggregate per-role performance and per-tool usage
- Aggregate project workflow health, quality, oversight, learning, and activity signals
- Keep all source data read-only

Validation:
- Add focused aggregation tests for clean, failed, hand-back, tool-using, and legacy runs

Output:
- Added `src/operations_dashboard.py` for trace, role-performance, and tool-usage aggregation
- Added `operations_dashboard_snapshot()` to join operational and file-backed workspace state

## Task 199: Add Agent Operations, Quality, and Performance dashboards

Type: Feature Task
Status: DONE
Requirement: R77

Goal:
Make live-agent behavior and reliability inspectable across roles and projects.

Requirements:
- Add recent run inspection with project and role filters
- Add trace quality and failure signal summaries
- Add per-role completion, hand-back, retry, step, and tool metrics

Validation:
- Confirm empty and mixed trace histories render without failure

Output:
- Added filtered run inspection, trace-quality summary, and per-role performance comparison

## Task 200: Add Workflow Health and Human Oversight dashboards

Type: Feature Task
Status: DONE
Requirement: R77

Goal:
Show where work is moving, blocked, stale, or waiting for a human decision.

Requirements:
- Summarize requirements, tasks, approvals, clarifications, routed findings, and active implementations
- Surface current pending approvals and approval-gated high-risk capabilities
- Preserve existing approval actions in Inbox rather than duplicating mutations

Validation:
- Confirm project filters and attention counts match file-backed workflow state

Output:
- Added project workflow-health comparison and read-only human-oversight views
- Existing Inbox remains the mutation surface for approval decisions

## Task 201: Add Tool Usage, Learning Progress, and System Activity dashboards

Type: Feature Task
Status: DONE
Requirement: R77

Goal:
Expose capability usage, learning movement, and a unified operational timeline.

Requirements:
- Summarize tool calls, roles, failures, and unused registered tools
- Reuse concept and learning-session state for progress signals
- Merge recent agent-run and workflow events into a chronological activity view

Validation:
- Confirm dashboards handle missing tools, no active learning session, and projects without activity

Output:
- Added registered/unused/denied tool comparison
- Added learning-state and active-session summary
- Added merged live-agent and workflow activity timeline

## Task 202: Validate and close R77

Type: Validation Task
Status: DONE
Requirement: R77

Goal:
Verify all eight dashboards and close the requirement.

Validation:
- Run the complete project validation baseline
- Smoke-test the Streamlit Operations surface
- Confirm existing Workspace, Learning, Open Project, Inbox, Create Project, and project-detail flows remain intact

Output:
- Full project validation: 210/210 passing
- Operations AppTest: eight tabs, eight data tables, zero exceptions
- Local Streamlit endpoint: HTTP 200
- Added visible board descriptions and hover help for every Operations table column
- Post-description validation: 222/222 passing
- R77 closed as DONE

## Task 203: Define all eight executable eval contracts

Type: Feature Task
Status: DONE
Requirement: R78

Goal:
Create reusable evaluators and deterministic fixtures for output quality, tool selection, workflow, memory, safety, cost, latency, and reliability.

Validation:
- Confirm every eval type has a passing fixture and at least one negative threshold test

Output:
- Added `src/eval_framework.py`, `evals/eval_cases.json`, and an eight-dimension capability runner

## Task 204: Capture cost and latency evidence in live-agent traces

Type: Feature Task
Status: DONE
Requirement: R78

Goal:
Record token usage, estimated model spend, model-call duration, tool duration, and end-to-end run duration without breaking legacy trace readers.

Validation:
- Confirm measured values reach both the returned run result and persisted trace

Output:
- Captured tokens, estimated cost, model duration, tool duration, and total duration with legacy compatibility

## Task 205: Complete tool-selection and memory evaluation

Type: Validation Task
Status: DONE
Requirement: R78

Goal:
Detect missing, unnecessary, unauthorized, or misordered tools and verify required memory recall, stale-memory rejection, and deliberate memory retrieval.

Validation:
- Add positive and negative evaluator cases

Output:
- Added exact, missing, unnecessary, unauthorized, ordering, recall, stale-memory, and retrieval checks

## Task 206: Add Eval Coverage to Operations

Type: Feature Task
Status: DONE
Requirement: R78

Goal:
Explain which eval types exist, which projects and agents they cover, and what each measurement checks.

Validation:
- Confirm the board has a description and hover help for every column

Output:
- Added the ninth Operations board with complete project, agent, eval-type, and implementation mapping

## Task 207: Integrate capability evals into the project runner

Type: Validation Task
Status: DONE
Requirement: R78

Goal:
Run all eight eval dimensions alongside unit and workflow scenario coverage.

Validation:
- Confirm one command reports the combined total and fails when any capability eval fails

Output:
- Main project runner now executes unit, workflow scenario, and capability eval layers

## Task 208: Validate and close R78

Type: Validation Task
Status: DONE
Requirement: R78

Goal:
Run focused, full-suite, and UI smoke validation, then record the final evidence.

Output:
- Focused validation: 21/21
- Capability evals: 8/8
- Full project validation: 244/244
- Operations AppTest: nine boards, nine data tables, zero exceptions
- R78 closed as DONE

## Task 212: Build a normalized eval-case inspection catalog

Type: Feature Task
Status: DONE
Requirement: R79

Goal:
Read existing JSON, replay-backed, scenario, and code-defined eval cases into one read-only inspection model.

Validation:
- Confirm every evaluated project contributes cases and all eight eval types remain represented

Output:
- Added a 57-case catalog spanning every evaluated project and all eight eval types

## Task 213: Add Eval Coverage case drill-down

Type: Feature Task
Status: DONE
Requirement: R79

Goal:
Add project and eval-type filters, case selection, expected-behavior details, source details, and a collapsed full-payload inspector.

Validation:
- Confirm the Operations board renders with empty and populated filters

Output:
- Added project and eval-type filters, case selection, expected/source details, and full-payload inspection

## Task 214: Validate and close R79

Type: Validation Task
Status: DONE
Requirement: R79

Goal:
Run focused, full-suite, and Streamlit interaction validation and record the final evidence.

Output:
- Focused validation: 13/13
- Full project validation: 246/246
- Streamlit filtered-case interaction: zero exceptions
- R79 closed as DONE

## Task 218: Add complete agent-role quality coverage

Type: Feature Task
Status: DONE
Requirement: R80

Goal:
Preserve all configured agent roles in quality and performance aggregation even before live traces exist.

Validation:
- Confirm all eight roles appear with correct execution and evidence states

Output:
- All eight configured roles remain visible with execution-mode and evidence-state labels

## Task 219: Clarify no-trace states in Operations

Type: Feature Task
Status: DONE
Requirement: R80

Goal:
Distinguish missing live evidence from failed quality and avoid zero-percent completion labels for roles with no runs.

Validation:
- Confirm project and role tables use explicit no-trace/no-run labels

Output:
- Added `NO LIVE TRACES`, `No captured live runs`, `Uses separate validation path`, and `No runs` states

## Task 220: Validate and close R80

Type: Validation Task
Status: DONE
Requirement: R80

Goal:
Run focused, full-suite, and Streamlit rendering validation.

Output:
- Focused validation: 17/17
- Full project validation: 249/249
- Streamlit role-table render: two eight-row tables, zero exceptions
- R80 closed as DONE

## Task 221: Define the Learning Agent deployment phases

Type: Product Task
Status: DONE
Requirement: R81

Goal:
Define the invite-only pilot, database-backed beta, and production deployment phases with explicit exit criteria.

Output:
- Added `projects/learning-agent/deployment-phases.md`
- Explicitly treated `projects/learning-agent` as a hosted wrapper around canonical learning behavior in `os-control-panel`

## Task 222: Extract the standalone hosted Learning Agent

Type: Feature Task
Status: DONE
Requirement: R81

Goal:
Expose only the external Learning Agent experience through a dedicated hosted wrapper Streamlit entry point.

Output:
- Added `projects/learning-agent/src/app.py` using the external V2 release profile
- Kept learning behavior delegated to `projects/os-control-panel`

## Task 223: Add hosted authentication and user isolation

Type: Feature Task
Status: DONE
Requirement: R81

Goal:
Add OIDC identity, invite allowlisting, per-user learning storage, and per-user agent traces while preserving local behavior.

Validation:
- Confirm two users cannot read or overwrite each other's profile or traces

Output:
- Added OIDC and local authentication modes, an optional invited-email allowlist, and stable hashed tenant identifiers
- Scoped hosted learning profiles, sessions, concept state, notes, build-to-learn records, and agent traces by authenticated user
- Preserved the existing local private-data and trace paths when no hosted user context is active
- Added isolation tests covering independent learner profiles and agent traces

## Task 224: Add deployment packaging

Type: Feature Task
Status: DONE
Requirement: R81

Goal:
Package the hosted app for Railway and Render with Docker, health checks, persistent storage, and secret configuration.

Output:
- Added Dockerfile, start script, Railway configuration, Render blueprint, Streamlit configuration, and secrets template

## Task 225: Validate pilot deployment readiness

Type: Validation Task
Status: DONE
Requirement: R81

Goal:
Run isolation, app-render, project-eval, and container-build checks and record any credential-dependent steps that remain.

Validation:
- Hosted Learning Agent AppTest passed with zero exceptions and no Operations surface
- Targeted hosted/runtime suite passed: 226/226
- Full project eval passed: 262/262
- Python compilation, shell syntax, and diff whitespace checks passed
- Docker is not installed in the local environment, so the image build remains to be exercised by Railway or Render
- Live OIDC sign-in, persistent-volume restart/redeploy, DNS, and external smoke testing remain credential-dependent deployment checks

Output:
- Pilot application and deployment package are ready to connect to a single-replica Railway or Render service

## Task 228: Polish the hosted Learning Agent surface for invited external learners

Type: Feature Task
Status: DONE
Requirement: R81

Goal:
Tighten the hosted wrapper so invited learners immediately understand what the product is, how the guided flow works, and what the privacy and pilot boundaries are.

Validation:
- Confirm the hosted sign-in and invite-only states explain the product and the pilot boundary clearly
- Confirm the hosted wrapper introduces the profile -> learning plan -> learn next flow without exposing wider OS language
- Confirm privacy and support/contact guidance remain visible in the hosted shell
- Confirm the wrapper still delegates canonical learning behavior to `projects/os-control-panel`

Output:
- Workflow artifact: `projects/os-control-panel/product/hosted-learning-agent-pilot-polish-workflow-R81.md`
- Access strategy: `projects/os-control-panel/product/hosted-learning-agent-pilot-access-strategy-workflow-R81.md`
- Hosted wrapper now includes clearer learner-facing shell copy and pilot framing
- Hosted wrapper tests cover the new onboarding shell

## Task 229: Add the hosted pilot pre-launch checklist and operator runbook

Type: Product Task
Status: DONE
Requirement: R81

Goal:
Give the external Learning Agent pilot a concrete launch discipline so the wrapper can be provisioned, smoke-tested, and invited safely without relying on memory or scattered notes.

Validation:
- Confirm the hosted project includes an explicit pre-launch checklist
- Confirm the runbook covers env vars, OIDC, invite allowlisting, persistent storage, smoke tests, and invite readiness
- Confirm the hosted README points operators to the runbook

Output:
- Workflow artifact: `projects/os-control-panel/product/hosted-learning-agent-launch-readiness-workflow-R81.md`
- Added `projects/learning-agent/pilot-launch-checklist.md`
- Tightened `projects/learning-agent/README.md` with launch-readiness references

## Task 230: Add a hosted pilot preflight validator

Type: Feature Task
Status: DONE
Requirement: R81

Goal:
Reduce operator error before deployment by adding a machine-checkable preflight step for the invite-only hosted pilot configuration.

Validation:
- Confirm the hosted project includes a runnable preflight validator
- Confirm the validator checks the required invite-only pilot env vars and boundary assumptions
- Confirm the validator distinguishes hard failures from softer warnings
- Confirm the hosted README tells operators how to run it before inviting learners

Output:
- Workflow artifact: `projects/os-control-panel/product/hosted-learning-agent-preflight-validator-workflow-R81.md`
- Added `projects/learning-agent/src/preflight.py`
- Added hosted preflight tests and README/checklist references

## Task 231: Add a top-level hosted pilot launch plan checklist

Type: Product Task
Status: DONE
Requirement: R81

Goal:
Give the team one simple launch-plan view that shows the full path to real pilot users, current status, and the next execution gate.

Validation:
- Confirm the hosted project includes a top-level launch plan checklist
- Confirm the checklist distinguishes launch phases from the lower-level pre-launch runbook
- Confirm the hosted README points operators to the launch plan first and the detailed runbook second

Output:
- Workflow artifact: `projects/os-control-panel/product/hosted-learning-agent-launch-plan-workflow-R81.md`
- Added `projects/learning-agent/pilot-launch-plan.md`
- Tightened `projects/learning-agent/README.md` with launch-plan-first guidance

## Task 232: Clean duplicate task IDs and restore workflow/architecture hygiene after pilot launch

Type: Product Task
Status: RETIRED
Requirement: R82

Goal:
After the first hosted Learning Agent pilot launches, clean duplicate task identifiers and tighten any workflow or architectural drift that the pilot deliberately left for later.

Validation:
- Confirm duplicate task identifiers are removed from `projects/os-control-panel/product/tasks.md`
- Confirm Orchestrator and Architect outputs remain trustworthy after the cleanup
- Confirm the cleanup is recorded as evolutionary hygiene rather than a broad redesign

Output:
- Post-pilot workflow and architecture hygiene pass for task identity and launch-deferred cleanup

Treat this as workflow and architecture hygiene rather than as a broad redesign driver.

## Task 209: Define concept families and hierarchy-aware learning progression

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make concept hierarchy a first-class part of the learning journey so parent concepts can scaffold child concepts instead of leaving the learning layer as a mostly flat concept list.

Validation:
- Define initial parent-level concept families and child mappings for the current learning catalog
- Confirm the hierarchy is used as learning structure, not just a decorative UI layer

Output:
- Product artifact: `projects/os-control-panel/product/concept-hierarchy-learning-initiative-R74.md`
- Workflow artifact: `projects/os-control-panel/product/concept-hierarchy-workflow-R74.md`
- Initial concept-family model implemented in the learning layer
- Current families defined:
  - `Evals`
  - `Context and capability systems`
- Family placement now distinguishes gateway and specialized concepts for the current catalog

## Task 210: Make recommendations hierarchy-aware

Type: Feature Task
Status: RETIRED
Requirement: R74

Goal:
Update recommendation logic so the OS can prefer parent-first progression where appropriate and explain why a child concept is being surfaced now.

Use this task when hierarchy-aware recommendation behavior is being actively refined.

Validation:
- Confirm parent concepts are recommended ahead of children where the family structure makes that the better learning path
- Confirm child concepts can still surface when the user already has enough parent context

Output:
- Hierarchy-aware recommendation behavior in the learning layer

## Task 211: Make tutoring and concept pages hierarchy-aware

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Let the tutoring agent and concept surfaces use concept-family structure directly so the learner can see where a concept sits, how it relates to siblings, and whether it is broader or narrower than nearby concepts.

Validation:
- Confirm live tutoring comparisons explicitly reference family structure when helpful
- Confirm concept and session surfaces expose hierarchy cleanly without flattening the journey back into a long taxonomy page
- Confirm concept-page navigation is driven by concept-family hierarchy rather than status buckets

Output:
- Hierarchy-aware tutoring and concept-surface behavior
- Workflow artifact: `projects/os-control-panel/product/hierarchy-based-learning-navigation-workflow-R74.md`
- Concept-page navigation now follows concept families and nested concept hierarchy
- Session and concept hierarchy sections now share one family-tree model instead of drifting apart

## Task 212: Define the V2 external learning release profile

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Define a clean external V2 release profile that focuses the product on a curated concept-learning catalog for the external release.

Validation:
- Confirm the external profile clearly excludes reflection and build-to-learn from the user-facing product
- Confirm the internal profile preserves those capabilities for future V3 work

Output:
- Product artifact: `projects/os-control-panel/product/v2-external-learning-release-mode-R74.md`
- Release-profile decision for:
  - `internal_v2`
  - `external_v2`
- Outcome captured: use a small explicit release profile seam instead of scattered long-lived feature flags

## Task 213: Gate reflection and build-to-learn behind the V2 release profile

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Hide reflection and build-to-learn surfaces from the external V2 release without deleting the broader internal capability.

Validation:
- Confirm Workspace does not show reflection in external V2 mode
- Confirm Learning does not show `Builds` or build actions in external V2 mode
- Confirm internal V2 mode still exposes the current broader surfaces

Output:
- Release-profile-aware UI and routing behavior for reflection and build-to-learn
- External V2 mode now hides:
  - Workspace reflection helper
  - Learning `Builds` navigation
  - build-to-learn actions in recommendations and concept pages
  - build-to-learn progression as a tutoring next move

## Task 214: Complete the curated external V2 concept catalog

Type: Feature Task
Status: RETIRED
Requirement: R74

Goal:
Define the curated external V2 concept catalog, identify any missing concepts, and implement them in the OS before release so the tutoring experience can teach a rich built concept set.

- Significant catalog work is already delivered.
- This task should only add catalog work that materially improves the external tutoring surface.

Validation:
- Confirm the external V2 catalog is explicit and finite
- Confirm any concept exposed in the external V2 experience has real OS implementation support
- Confirm tutoring and concept pages continue to support implementation walkthroughs for the curated catalog

Output:
- Curated external V2 concept catalog and gap-closure plan for missing concepts
- Product artifact: `projects/os-control-panel/product/external-v2-concept-catalog-R74.md`
- Workflow artifact: `projects/os-control-panel/product/external-v2-catalog-expansion-workflow-R74.md`
- Approved governing concept truth for runtime trial: `projects/os-control-panel/product/concept-governing-truth-R74.md`

## Task 215: Expand the evals family into a complete external V2 learning track

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Implement the missing eval-family concepts so the external V2 release can teach `Evals` as a serious concept system rather than a partial cluster.

Validation:
- Confirm the learning layer includes:
  - `Tool Selection Evals`
  - `Workflow Evals`
  - `Memory Evals`
  - `Safety Evals`
  - `Cost Evals`
  - `Latency Evals`
  - `Reliability Evals`
- Confirm each concept has hierarchy placement, implementation anchors, and tutoring support

Output:
- Completed external V2 eval-family concept set
- Workflow artifact: `projects/os-control-panel/product/evals-family-workflow-R74.md`
- Validation: `.venv/bin/python -m unittest projects.os-control-panel.tests.unit.test_workspace` passed (`209 tests`)
- Validation: `.venv/bin/python projects/os-control-panel/tools/scenario_eval_runner.py` passed (`14/14`)

## Task 216: Add the missing family gateways for external V2

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Add the missing family-level concepts that make the external V2 learning journey feel like a map of AI agent systems rather than a handful of terms.

Validation:
- Confirm the learning layer includes first-class gateway concepts for:
  - `Agents`
  - `Workflows`
  - `Tool use`
  - `Function calling`
- Confirm each gateway concept has meaningful family structure and implementation grounding

Output:
- New family gateways for workflow systems and capability access
- Implemented gateways:
  - `Agents`
  - `Workflows`
  - `Tool use`
  - `Function calling`

## Task 217: Split context/capability structure for external V2

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Refine the current mixed `Context and capability systems` family into cleaner learning families so the catalog teaches context, retrieval, and capability access without blurring them together.

Validation:
- Confirm `MCP` no longer relies on a muddled family placement
- Confirm the catalog has clearer family structure for:
  - context and knowledge
  - tool and capability access
- Confirm the tutoring and hierarchy views stay coherent after the split

Output:
- Cleaner external V2 family structure for context/knowledge vs tool/capability concepts
- `MCP` moved into `Tool and capability access`
- `RAG` and retrieval concepts now live under `Context and knowledge systems`

## Task 218: Make the external V2 learning journey profile-first and agent-owned

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Shift the external V2 learning workflow from a concept browser into an agent-owned personalized learning plan that starts from the learner profile.

Validation:
- Confirm `Profile` is the first Learning tab in the external V2 surface
- Confirm the profile captures the learner's current understanding of AI Builder OS
- Confirm implementation walkthroughs can use that OS-understanding level to adapt context depth
- Confirm the `Concepts` tab no longer behaves like a free-roam map and instead shows the agent-owned current plan step with broader family context

Output:
- Workflow artifact: `projects/os-control-panel/product/profile-first-agent-plan-workflow-R74.md`
- External V2 Learning navigation now starts with `Profile`
- External V2 `Concepts` now renders an agent-owned personalized learning plan instead of a browseable concept map

## Task 226: Tighten the external V2 learning flow around profile, plan, and active learning

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Tighten the external V2 learning experience so the learner can move through a clearer agent-owned flow: lightweight structured profile setup, a clean forward-only learning plan, and a simpler active learning surface.

Validation:
- Confirm the learner profile uses bounded option-based answers instead of open-ended prompts
- Confirm PM guidance shaped the profile option semantics and UX/UI guidance shaped the control types and layout
- Confirm the `Concepts` tab is renamed to `Learning plan`
- Confirm the `Learning plan` page shows progress and current position in the plan without exposing concept hierarchy, related concepts, or free-roam concept management
- Confirm the learner can move from `Learning plan` into `Learn next` through the current plan step only
- Confirm the `Learn next` active-session surface removes the `Capture what is clearer now` section
- Confirm the `Learn next` active-session surface includes a direct `Mark learned` action and stays visually focused on teaching, clarification, implementation grounding, and completion

Output:
- Workflow artifact: `projects/os-control-panel/product/external-v2-learning-flow-tightening-workflow-R74.md`
- External V2 learning profile now uses structured options and lighter input controls
- External V2 `Learning plan` is now the named plan surface and no longer behaves like a concept detail page
- External V2 `Learn next` no longer asks for a written recap before continuing and supports direct concept completion

## Task 227: Generate an explicit teaching strategy from profile before live tutoring

Type: Feature Task
Status: DONE
Requirement: R74

Goal:
Make profile-driven personalization inspectable and more obviously meaningful by having the learning agent derive an explicit teaching strategy before teaching, clarifying, or explaining implementation.

Validation:
- Confirm the learning runtime derives a structured teaching strategy from the saved learner profile
- Confirm the teaching strategy is passed into live teaching, clarification, and implementation turns
- Confirm the teaching strategy explicitly covers explanation entry point, explanation order, OS-context depth, example style, and coaching style
- Confirm profile changes can change the generated teaching strategy without changing the governing concept truth

Output:
- Workflow artifact: `projects/os-control-panel/product/profile-derived-teaching-strategy-workflow-R74.md`
- Runtime teaching strategy generation now sits between profile loading and live tutoring turns
- Live tutoring payloads now include an explicit teaching strategy alongside governing truth and concept context

## Task 233: Add a first-pass project state and next-step orientation layer

Type: Feature Task
Status: DONE
Requirement: R83

Goal:
Make the project-detail page easier to operate by showing the current workflow state, the best next move, and the most relevant section before the operator has to choose where to go.

Requirements:
- Add a lightweight project-state panel near the top of the project-detail page
- Reuse the existing deterministic orchestrator recommendation as the source of truth for the suggested next move
- Show concise grounded project signals including:
  - open approvals
  - PM clarifications
  - active agent threads
  - active implementation runs
  - latest quality status
- Let the operator jump directly into the suggested project section from that panel

Constraints:
- Do not create a second workflow model beside the real OS workflow state
- Do not expand this pass into deeper execution controls
- Keep the UI concise and project-level rather than turning it into an operations dashboard

Validation:
- Confirm the project-detail page renders the new orientation layer without exceptions
- Confirm the suggested section uses existing workflow state and recommendation logic
- Run a syntax check on the updated Streamlit app module

Output:
- First-pass project orientation layer inside the project-detail page
- Product truth extended with `R83`

## Task 234: Add the GitHub publication policy gate

Type: Feature Task
Status: DONE
Requirement: R84

Goal:
Create a reusable policy layer that reviews GitHub publication payloads before any draft can enter the external-publication workflow.

Validation:
- Confirm canonical requirement summaries are allowed
- Confirm private paths, runtime state, trace files, local temp paths, secrets, and private-planning language are blocked
- Confirm low-risk contact information is redacted

Output:
- Added `projects/os-control-panel/src/github_publication.py`
- Added policy unit coverage

## Task 235: Add GitHub delivery draft approvals

Type: Feature Task
Status: DONE
Requirement: R84

Goal:
Let the OS prepare GitHub issue, PR-description, and eval-summary drafts from canonical or sanitized OS evidence, then send safe drafts through the existing Inbox approval flow.

Validation:
- Confirm a requirement can create a GitHub issue-draft approval
- Confirm approval review shows target, policy status, title, body, and external-write boundary
- Confirm approving the draft publishes to GitHub when credentials are configured

Output:
- Added GitHub publication request helpers in the workspace layer
- Added Delivery UI actions for GitHub publication drafts
- Added Inbox preview and approval labels for GitHub publication drafts

## Task 236: Register GitHub publishing as an approval-gated capability

Type: Feature Task
Status: DONE
Requirement: R84

Goal:
Make the eventual GitHub write action visible as a high-risk capability that must remain behind explicit approval.

Validation:
- Confirm Operations includes `publish_to_github` among high-risk approval-gated capabilities

Output:
- Registered `publish_to_github` in the bounded runtime tool catalog as a blocked high-risk write capability

## Task 237: Publish approved GitHub drafts end to end

Type: Feature Task
Status: DONE
Requirement: R84

Goal:
When a human approves a policy-passing GitHub publication draft, publish it to GitHub and write the resulting GitHub URL back to the approval record.

Validation:
- Confirm approved issue drafts call the GitHub issue API
- Confirm approved eval-summary drafts publish as GitHub issues
- Confirm approved PR-description drafts update the open PR for the current branch when one exists
- Confirm failed GitHub configuration or API calls leave the approval open
- Confirm the Inbox reports the published GitHub URL after success

Output:
- Added credential-driven GitHub REST publishing
- Wired GitHub publication approval to publish on approval
- Added publish success and failure unit coverage

## Task 238: Add release delivery approval gate

Type: Feature Task
Status: DONE
Requirement: R85

Goal:
Replace manual-only GitHub drafting with an OS-native completion gate that prepares one release approval bundle when a requirement is ready to become DONE.

Validation:
- Confirm manual `DONE` transitions create a release delivery approval and keep the requirement open
- Confirm completed sprint implementation pauses for release delivery approval
- Confirm the approval contains implementation, quality, GitHub issue, commit message, included-file, and excluded-file details
- Confirm approval marks the requirement DONE and records GitHub/git delivery outputs

Output:
- Added release delivery approval creation from requirement completion
- Added release delivery execution on approval
- Added git change planning with private/runtime exclusions
- Added Inbox review support for release delivery bundles
- Added focused release delivery tests

## Task 239: Add UI runtime as explicit workflow truth

Type: Feature Task
Status: DONE
Requirement: R86

Goal:
Make the intended UI runtime part of canonical OS workflow truth so the system can distinguish Streamlit-native work from explicitly selected web-app work.

Requirements:
- Add a bounded UI runtime field that supports:
  - `streamlit`
  - `web_app`
- Default the runtime to `streamlit`
- Support choosing the runtime at the project level and overriding it at the requirement level when needed
- Persist the runtime in a place that current workflow surfaces and agents can reliably read

Constraints:
- Keep the first version simple; do not expand into multiple frontend framework enums yet
- Do not hide the runtime choice inside prompts or undocumented metadata

Validation:
- Confirm newly created projects default to `streamlit`
- Confirm a project or requirement can explicitly select `web_app`
- Confirm the saved runtime can be read back consistently in workflow surfaces

Output:
- Canonical UI runtime field in OS workflow truth
- Default runtime behavior for existing and new projects
- Project-level runtime persisted in `product/ui-runtime.json`
- Requirement-level runtime override captured in `product/requirements.md`

## Task 240: Make UI Designer and Engineer runtime-aware

Type: Feature Task
Status: DONE
Requirement: R86

Goal:
Teach the UI Designer and Engineer paths to preserve current Streamlit behavior by default while intentionally switching to web-app behavior when the runtime requires it.

Requirements:
- Keep current Streamlit-oriented behavior as the default for UI Designer and Engineer
- When runtime is `web_app`, route UI Designer and Engineer prompts, guidance, and implementation assumptions through web-app behavior instead of Streamlit assumptions
- Make the selected runtime visible in the relevant UI/agent context so the operator can see what mode the work is in

Constraints:
- Do not create a separate frontend agent role
- Do not let `web_app` behavior leak into ordinary Streamlit projects

Validation:
- Confirm Streamlit projects continue to behave as before
- Confirm explicitly selected `web_app` projects or requirements switch the active assumptions for UI Designer and Engineer

Output:
- Runtime-aware agent behavior for UI Designer and Engineer
- Visible runtime context in the project workflow
- Engineer implementation prompts now read the effective runtime profile
- UI Designer prompts and operator copy now stay aligned with the selected runtime

## Task 241: Vendor frontend-only web-app capability into a local OS plugin

Type: Feature Task
Status: DONE
Requirement: R86

Goal:
Bring in a bounded local plugin capability so explicitly selected `web_app` work can use frontend-focused guidance without making the whole OS dependent on a generic external plugin.

Requirements:
- Create an OS-local plugin or equivalent local capability bundle for web-app work
- Vendor only the frontend-focused skills needed for the first slice:
  - frontend app builder
  - frontend testing/debugging
  - React best practices
  - shadcn best practices
- Exclude Stripe and database capabilities from this first integration slice
- Make the plugin available only when runtime-aware routing says it should be used

Constraints:
- Keep the vendored capability local and reviewable
- Do not import unused payment or database capability in the first pass
- Do not make this plugin mandatory for Streamlit work

Validation:
- Confirm the local plugin installs or resolves correctly in the Codex environment
- Confirm runtime-aware web-app work can access the vendored frontend capability
- Confirm Streamlit work remains unaffected when the plugin is not selected

Output:
- Local OS-owned frontend capability bundle
- Bounded plugin usage for explicit web-app work
- Repo-owned `web-app-frontend` capability bundle added under `agent/capabilities/`
- Live agents can inspect the runtime capability profile through a bounded read-only tool

## Task 242: Add project type capability profiles

Type: Feature Task
Status: DONE
Requirement: R86

Goal:
Turn the existing runtime choice into a first-class project type capability profile that controls project creation, preview, release expectations, and deployment provider defaults.

Requirements:
- Present the runtime choice as project type in the operator UI
- Preserve the selected project type through live PM discovery and reviewed-draft creation
- Scaffold web app projects with a Vercel-compatible Next.js starter
- Preview web app projects through `npm run dev`
- Add project-type capability guidance to Engineer implementation prompts
- Add project type, deployment provider, and release expectation to release delivery approvals
- Add web-app capability-pack guidance from the Vercel plugin concepts
- Add web-app release readiness checks for package scripts, route entry, shadcn/ui config, Vercel config, env documentation, browser verification, and preview deployment verification

Constraints:
- Keep Vercel as a capability behind `web_app`, not as a new dashboard
- Do not change existing Streamlit project defaults
- Keep the persisted `product/ui-runtime.json` shape compatible with existing projects
- Do not import payments, database provisioning, or marketplace installation as active behavior until a project explicitly needs them

Validation:
- Confirm live PM project threads preserve `web_app`
- Confirm reviewed-draft creation passes `web_app` to scaffolding
- Confirm web app preview uses `npm run dev`
- Confirm release approvals expose Vercel as the web-app deployment provider
- Confirm Engineer prompts include web-app capability guidance
- Confirm release approvals expose web-app readiness checks

Output:
- Project runtime capability profiles
- Web app/Next.js scaffold files
- Runtime-aware local preview routing
- Project-type UI wording
- Release approval deployment capability metadata
- Vercel plugin-derived web-app capability pack
- Web app release readiness checks

## Task 243: Record Vercel preview deployment after web-app release

Type: Feature Task
Status: DONE
Requirement: R86

Goal:
After an approved web-app release pushes to GitHub, look up the matching Vercel deployment for the pushed commit and record the preview URL/status on the release approval.

Requirements:
- Query Vercel deployments after GitHub push for `web_app` releases
- Match deployments by commit SHA and branch
- Support `AI_BUILDER_OS_VERCEL_TOKEN` or `VERCEL_TOKEN`
- Support optional `AI_BUILDER_OS_VERCEL_TEAM_ID`
- Support optional project-specific `AI_BUILDER_OS_VERCEL_PROJECT_<PROJECT_SLUG>` mapping
- Record lookup status, preview URL, deployment id, ready state, inspector URL, and detail on the approval

Constraints:
- Do not fail GitHub/code delivery if Vercel is not configured
- Do not require Vercel for Streamlit projects
- Keep the lookup as release metadata, not as a separate dashboard

Validation:
- Confirm missing Vercel token records `not_configured`
- Confirm Vercel API query uses project, commit SHA, branch, and team id
- Confirm approved web-app releases record Vercel preview metadata

Output:
- Credential-driven Vercel deployment lookup
- Release approval Vercel preview metadata
- Focused Vercel lookup tests

## Task 244: Enforce Railway and Vercel deployment defaults by project type

Type: Feature Task
Status: DONE
Requirement: R87

Goal:
Make deployment provider selection follow the OS project-type model: Streamlit/Python-service projects default to Railway, while Next.js/React web-app projects default to Vercel.

Requirements:
- Set the Streamlit project capability profile default deployment provider to Railway
- Keep the web-app project capability profile default deployment provider as Vercel
- Show the default deployment capability near project type in the project detail surface
- Add Streamlit release readiness checks for Railway-compatible hosted Python service delivery
- Keep Vercel preview lookup scoped to `web_app` releases

Constraints:
- Do not replace Railway with Vercel globally
- Do not add a separate deployment dashboard
- Do not make Streamlit releases perform Vercel lookup

Validation:
- Confirm Streamlit release approvals use Railway as the deployment provider
- Confirm Streamlit release readiness includes Railway checks
- Confirm web-app release approvals and Vercel lookup behavior remain unchanged

Output:
- Project-type deployment defaults
- Railway readiness checks for Streamlit projects
- Visible default deployment capability in project detail
- Focused provider-default tests

## Task 245: Enforce Playwright browser verification before web-app release

Type: Feature Task
Status: DONE
Requirement: R88

Goal:
Make rendered-browser verification mandatory for `web_app` release delivery so Vercel-bound approvals require evidence from a real Playwright run.

Requirements:
- Add a repo-owned Playwright verification runner for web app projects
- Start `npm run dev` locally for the target project
- Open the app in Chromium at desktop and mobile viewports
- Capture screenshots into the project product folder
- Record console errors, page errors, horizontal overflow, and visible interaction click results
- Write structured browser-verification evidence to `product/browser-verification.json`
- Fail web-app release readiness when evidence is missing or failing
- Block web-app release approval creation and approval execution until the evidence passes

Constraints:
- Do not require this gate for Streamlit/Railway releases
- Do not treat Vercel preview lookup as local browser QA
- Keep the verification artifact reviewable and file-backed

Validation:
- Confirm web-app readiness fails without Playwright evidence
- Confirm web-app readiness passes with passing evidence
- Confirm web-app release approval is blocked without passing evidence
- Confirm existing Streamlit/Railway release behavior remains unaffected

Output:
- `tools/verify_web_app.py`
- Browser-verification release gate for web apps
- Product-file browser QA evidence
- Focused Playwright-gate tests

## Task 246: Connect approved Figma references to web app delivery

Type: Feature Task
Status: DONE
Requirement: R89

Goal:
Give Figma-enabled web app projects a bounded, requirement-level design context that agents can read and release delivery can verify.

Requirements:
- Add code-first, Figma-referenced, and Figma-managed project modes
- Store Figma file metadata and requirement-to-frame references in `product/ui-runtime.json`
- Preserve unknown runtime configuration when project type or Figma context changes
- Expose design references through the existing project capability context tool
- Require an approved requirement frame for Figma-enabled web app release delivery
- Show Figma reference metadata in release approval review

Constraints:
- Keep code-first projects unaffected
- Do not store Figma credentials
- Do not add a standalone Figma dashboard
- Do not represent stored references as live connector data
- Do not automate Figma writes in this slice

Validation:
- Confirm runtime and Figma metadata survive round trips
- Confirm agents receive bounded design context
- Confirm approved mappings pass release readiness and missing mappings fail
- Confirm the Streamlit app renders with the new project controls

Output:
- Backward-compatible Figma project configuration
- Requirement-to-frame mapping controls
- Agent-readable design context
- Figma-aware web app release readiness

## Task 247: Make Figma requirement-level and preserve code-first delivery

Type: Feature Task
Status: DONE
Requirement: R90

Goal:
Use Figma where it materially improves design control without making limited MCP capacity block ordinary web-app work.

Requirements:
- Keep Code First as the default design mode
- Treat mappings in Figma Referenced mode as requirement-level opt-ins
- Keep Figma Managed as the strict project-wide design contract
- Cache synced evidence and avoid automatic repeat reads
- Explain all three modes in the project UI
- Preserve mandatory Playwright verification independently of Figma

Validation:
- Confirm an unmapped Figma Referenced requirement follows code-first release readiness
- Confirm a mapped requirement still requires approved matching evidence
- Confirm Code First ignores Figma release gating
- Confirm the updated Electrical Services Website passes Playwright and reaches release approval

Output:
- Requirement-scoped Figma governance
- Clear mode guidance
- Unblocked code-first PM workflow

## Task 248: Put Figma design contracts inside Requirements

Type: Feature Task
Status: DONE
Requirement: R91

Goal:
Make Figma design state understandable and actionable from the requirement that owns it.

Requirements:
- Remove requirement mapping controls from project state
- Keep only project design policy and shared file metadata in project state
- Show design-contract status on each web-app requirement
- Edit frame mapping and approval from the requirement card
- Show cached Figma evidence and screenshot beside requirement execution state
- Preserve design history for completed requirements
- Count mapped requirements on the Requirements page
- Let blocked sprints focus the current requirement

Validation:
- Confirm the Electrical Services Requirements page shows R1 as Figma Ready
- Confirm unmapped requirements show Code First
- Confirm the Figma Mapped metric reflects stored mappings
- Confirm focused tests and Streamlit app rendering pass

Output:
- Requirement-owned Figma workflow
- Visible design-contract lifecycle
- Direct sprint recovery path

## Task 249: Infer and distribute OpenAI runtime decisions

Type: Feature Task
Status: DONE
Requirement: R92

Goal:
Turn product requirement context into a durable, agent-readable OpenAI runtime decision without requiring manual technology selection.

Requirements:
- Infer whether OpenAI runtime capability is needed from requirement intent
- Select Responses API, Agents SDK, Apps SDK, Realtime API, or no runtime
- Record capabilities, credentials, rationale, confidence, and review consequences
- Synchronize metadata on requirement writes
- Expose decisions to all relevant agents through project capability context
- Include the active decision in Engineer implementation instructions
- Show the result read-only within Requirements

Validation:
- Confirm non-AI requirements select no OpenAI runtime
- Confirm research requirements select Responses API with web search
- Confirm multi-agent requirements select Agents SDK
- Confirm ChatGPT app requirements select Apps SDK
- Confirm requirement edits refresh stale decisions
- Confirm the capability context tool returns recorded decisions

Output:
- Automatic OpenAI capability classifier
- Durable requirement runtime contracts
- Agent and UI integration

## Task 250: Add stable project manifests and a private project registry

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Separate project identity from physical repository location.

Architecture contract:
- `product/standalone-project-architecture.md`

Requirements:
- Add a stable project ID and project manifest schema
- Support embedded_showcase, managed_standalone, and attached_repository modes
- Represent visibility, ownership, repository, default branch, and workspace path explicitly
- Store registry state outside the public Git repository
- Auto-discover and register existing embedded projects for backward compatibility

Constraints:
- Do not store credentials or private runtime data in manifests
- Do not require existing projects to migrate immediately
- Reject paths that escape approved registered workspace roots

Validation:
- Confirm stable IDs survive renames and registry reloads
- Confirm embedded projects remain discoverable
- Confirm external paths resolve only through registered entries
- Confirm registry state is excluded from Git

## Task 251: Route the controller and workspace through project locations

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Remove direct repository-root/projects/name assumptions from governed operations.

Requirements:
- Resolve canonical product files through the project registry
- Route control-plane history, hashing, locking, claims, queues and snapshots through stable project IDs
- Route workspace requirements, tasks, previews, QA, capability metadata and implementation commands through resolved project paths
- Preserve runtime-state separation using the stable project ID

Constraints:
- Preserve current embedded behavior
- Do not broaden filesystem access beyond registered project roots
- Do not move lease tokens or operational state into Git

Validation:
- Confirm embedded and external fixtures return equivalent snapshots
- Confirm canonical history is appended in the target repository
- Confirm operational state remains under the configured runtime root
- Confirm path traversal and unregistered paths are rejected

## Task 252: Add standalone repository creation and attachment workflows

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Let operators create or attach independently governed GitHub repositories.

Requirements:
- Extend creation with embedded showcase, create standalone, and attach existing choices
- Capture GitHub owner, repository name, visibility, ownership and default branch
- Scaffold standalone repositories with canonical product files and project manifest
- Represent repository creation, visibility changes, pushes and attachment as approval-gated actions
- Run publication policy checks before external GitHub writes

Constraints:
- Default new standalone repositories to private
- Never place a nested Git repository inside AI Builder OS
- Never record credentials in project truth or public history
- Keep GitHub failure recoverable without corrupting registry state

Validation:
- Confirm private is the default
- Confirm create and attach previews are reviewable before execution
- Confirm failed GitHub actions leave a resumable state
- Confirm attached repositories are validated before registration

## Task 253: Expose repository location and privacy in Streamlit

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Make repository placement, privacy and deployment ownership understandable in the operator UI.

Requirements:
- Show project mode, visibility, repository owner and deployment provider in project summaries
- Add create-standalone and attach-existing flows
- Keep showcase creation as an explicit choice
- Distinguish canonical project files from runtime operational state
- Show external-action approval and failure states

Constraints:
- Public showcase surfaces contain approved portable project metadata only
- Preserve the existing embedded-project workflow
- Keep client showcase permission off by default

Validation:
- Confirm all three project modes render clearly
- Confirm private/client defaults are visible before creation
- Confirm existing projects remain navigable

## Task 254: Package the Codex-native workflow for standalone repositories

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Make the deterministic AI Builder OS workflow reusable from Codex chats opened on standalone repositories.

Requirements:
- Provide a valid Codex plugin bundle containing the workflow skill and deterministic MCP configuration
- Add standalone project AGENTS.md and manifest templates
- Resolve the active project from its manifest or registry entry
- Keep Codex-native execution as the default
- Preserve the explicit API-billed Agents SDK boundary

Constraints:
- Do not require OpenAI API use for normal Codex implementation
- Do not grant a chat write access to unrelated registered repositories
- Keep project-specific canonical history in the target repository

Validation:
- Validate the plugin manifest and skill
- Confirm a standalone fixture can list, inspect, claim and record evidence
- Confirm SDK tools remain explicit opt-in

## Task 255: Add multi-repository migration and isolation verification

Type: Validation Task
Status: DONE
Requirement: R93

Goal:
Prove that standalone projects are isolated without regressing embedded projects.

Requirements:
- Add registry, resolver, manifest, path-safety and runtime-isolation tests
- Add standalone create and attach tests with GitHub calls mocked
- Add control-plane and Codex contract tests for external projects
- Add publishing-policy tests that prevent client/private leakage
- Document migration and recovery procedures

Constraints:
- Do not require live GitHub or Vercel credentials in unit tests
- Keep tests deterministic
- Preserve existing Agents SDK contract coverage

Validation:
- Run focused unit and contract suites
- Validate project structures and plugin manifests
- Run public-content policy checks

## Task 256: Migrate Wright Sparks to a private standalone repository

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Move Wright Sparks source and canonical product history to an independent private repository without changing its public production domain.

Requirements:
- Audit the existing subtree for sensitive or unsuitable public content
- Create a private standalone GitHub repository
- Preserve relevant source and product history
- Register the standalone repository with AI Builder OS
- Connect its release workflow and Vercel project to the new GitHub repository
- Verify preview and production before removing the embedded source

Constraints:
- Do not rewrite AI Builder OS public history unless the audit finds material confidentiality risk
- Keep the current production domain stable
- Public registry and showcase files contain approved portable project metadata only

Validation:
- Confirm the GitHub repository is private
- Confirm local and remote main contain the migrated project
- Confirm Vercel production deploys from the standalone repository
- Confirm the public site remains healthy

## Task 257: Replace embedded Wright Sparks source with a sanitized showcase

Type: Feature Task
Status: DONE
Requirement: R93

Goal:
Retain public demonstration value without keeping the client source project inside AI Builder OS.

Requirements:
- Remove the active embedded Wright Sparks source after standalone production is verified
- Add an explicitly sanitized showcase entry with approved screenshots and outcome summary
- Ensure OS discovery does not treat the showcase as a governed client project
- Document that future implementation and history live in the private repository

Constraints:
- Do not include private repository identifiers, client-only product history, credentials or unpublished requirements
- Do not break other embedded examples
- Do not remove historical public Git objects without a separate confidentiality decision

Validation:
- Confirm public-content policy passes
- Confirm Wright Sparks is governed through the private registered workspace
- Confirm the public OS repository contains only sanitized showcase material

## Task 258: Define the canonical typed PM contract

Type: Feature Task
Status: DONE
Requirement: R94

Goal:
Replace the conflicting PM role definitions with one complete proposal-only contract.

Requirements:
- Define typed discovery, requirement, prioritisation, and task-plan decisions
- Make the canonical PM role file authoritative for Codex, Streamlit, and Agents SDK
- Remove direct product-file writes and silent instruction truncation
- Keep specialist consultations advisory and attributable

Validation:
- Confirm every PM surface exposes the same authority and modes
- Confirm the full role contract reaches SDK agents
- Confirm conflicting legacy write instructions are absent

## Task 259: Add deterministic PM proposal and approval operations

Type: Feature Task
Status: DONE
Requirement: R94

Goal:
Make PM product-state changes reviewable, idempotent, and controller-owned.

Requirements:
- Submit typed proposals with source-state fingerprints
- Approve or reject an exact proposal revision
- Validate stale state, duplicates, status transitions, and task links
- Apply approved requirement, task, status, and intent changes under the project lock
- Record durable proposal and approval history

Validation:
- Confirm rejected and stale proposals do not change canonical files
- Confirm retries do not duplicate product state
- Confirm conversational approval records actor, source, proposal ID, and revision

## Task 260: Connect Codex and Agents SDK PM adapters

Type: Feature Task
Status: DONE
Requirement: R94

Goal:
Let both model backends produce and apply the same PM decision contract.

Requirements:
- Add model-free PM proposal MCP tools for Codex
- Add an approval-gated Agents SDK PM application tool
- Add Engineer and QA consultation tools to PM
- Remove implementation-oriented asset tools from PM
- Preserve resumable SDK approval state and traces

Validation:
- Confirm Codex proposal operations never instantiate the SDK runtime
- Confirm SDK approval resumes the exact pending proposal
- Confirm specialists remain advisory and PM retains decision ownership

## Task 261: Align Streamlit PM and backend usage visibility

Type: Feature Task
Status: DONE
Requirement: R94

Goal:
Make the execution backend and billing boundary clear before PM work starts.

Requirements:
- Keep READY_FOR_CODEX as the default Streamlit path
- Keep live API PM explicitly enabled and labelled
- Adapt live PM output to the shared typed contract
- Record available API token and model-request usage
- Label Codex usage as plan/credits without estimated token counts

Validation:
- Confirm queued work does not require an API key
- Confirm API mode warns before execution
- Confirm SDK usage and trace identifiers are inspectable

## Task 262: Add PM contract and behaviour verification

Type: Validation Task
Status: DONE
Requirement: R94

Goal:
Prevent contract drift and verify the PM’s decision boundaries.

Requirements:
- Add contract parity, controller, approval, billing-boundary, and prompt-completeness tests
- Add deterministic behavioural cases for ambiguity, prioritisation, validation work, specialist consultation, and stale state
- Keep live SDK evaluation explicitly opt-in

Validation:
- Run focused PM, controller, Agents SDK, Codex contract, and workspace suites
- Run broader unit regression tests
- Confirm normal verification consumes no OpenAI API tokens

## Task 263: Add typed PM work requests and proposal lineage

Type: Feature Task
Status: DONE
Requirement: R95

Goal:
Carry operational PM intent losslessly through the Codex queue and proposal lifecycle.

Requirements:
- Define versioned prioritisation and task-plan request payloads
- Extend Codex work requests compatibly with structured payload and proposal result references
- Link PM proposals to originating work requests and parent revisions

Constraints:
- Existing stored work requests must load without migration
- Do not duplicate canonical product state in runtime records

Validation:
- Verify typed round trips and legacy record loading
- Verify proposal and request lineage is deterministic and idempotent

## Task 264: Enforce operational PM mode invariants

Type: Feature Task
Status: DONE
Requirement: R95

Goal:
Reject unsafe prioritisation and task-plan proposals before canonical writes.

Requirements:
- Validate eligible NEW prioritisation candidates and exact single activation
- Block activation while another requirement is IN_PROGRESS
- Validate task-plan target, task links, task status, rationale, and evidence

Constraints:
- Preserve exact-revision and stale-source protections
- Do not weaken existing proposal validation

Validation:
- Cover stale candidates, concurrent activation, invalid links, duplicates, and valid bundles

## Task 265: Build the Requirements PM Workbench

Type: Feature Task
Status: DONE
Requirement: R95

Goal:
Let operators initiate prioritisation and task planning beside canonical requirements.

Requirements:
- Add Prioritise work and Plan tasks forms with eligibility guidance
- Default to Prepare for Codex
- Expose API execution only when enabled and after a billing warning
- Keep discovery and manual requirement editing intact

Constraints:
- Avoid duplicating the workbench in Agents
- Keep the surface compact and explain blocked states

Validation:
- Verify eligibility, defaults, backend labels, and request creation in Streamlit

## Task 266: Unify PM proposal review and continuation

Type: Feature Task
Status: DONE
Requirement: R95

Goal:
Review, approve, reject, and continue PM decisions without duplicate approval paths.

Requirements:
- Render exact proposal changes, evidence, assumptions, consultations, and backend in Inbox
- Approve Codex proposals through the controller
- Resume API approvals through the same serialized SDK RunState
- Continue NEEDS_INPUT decisions with linked revisions

Constraints:
- Never apply an SDK-owned proposal directly while its run is paused
- Keep controller operations model-free

Validation:
- Verify Codex approval, SDK pause and resume, rejection, and clarification continuation

## Task 267: Verify operational PM modes and token boundaries

Type: Validation Task
Status: DONE
Requirement: R95

Goal:
Prevent workflow, approval, and billing regressions in operational PM modes.

Requirements:
- Add controller, UI, Codex contract, and scripted SDK cases
- Cover prioritisation, active-work blocking, task planning, uncertainty-driven validation work, and specialist consultation
- Keep live API evaluation opt-in

Constraints:
- Normal verification must not use OPENAI_API_KEY
- Preserve unrelated Learning Agent failure baseline

Validation:
- Run focused unit and deterministic eval suites
- Run broad regression tests and publishing policy checks

## Task 268: Define deterministic approval risks and sealed action descriptors

Type: Feature Task
Status: SUPERSEDED
Requirement: R103

Goal:
Give the controller one auditable risk policy that determines which actions may proceed and which require explicit human authority.

Requirements:
- Define stable risk classes for read-only, reversible coordination, canonical product change, external or API-billed action, and destructive or secret-sensitive action
- Represent the exact action, target, risk, summary, source-state fingerprint, actor boundary, and idempotency identity in a sealed approval descriptor
- Classify current Codex control-plane tools and external approval types through one deterministic registry
- Fail closed for unknown, destructive, or malformed action classifications
- Record durable decisions without raw prompts, credentials, private payloads, or hidden reasoning

Constraints:
- Risk classification and validation must not invoke a model
- Preserve existing PM, queue, implementation, SDK, release, repository, and publication records
- Do not treat MCP ToolAnnotations as authoritative server-side policy

Validation:
- Unit-test every action-to-risk mapping and unknown-action failure
- Verify sealed descriptors change when exact proposal revision or source state changes
- Verify audit events exclude sensitive and operational-only data

Lifecycle reconciliation:
Superseded because every linked requirement was already DONE; no completion evidence was inferred.

## Task 269: Add native Codex human approval elicitation

Type: Feature Task
Status: SUPERSEDED
Requirement: R103

Goal:
Let Codex present a native Approve, Reject, or Cancel prompt for an exact sealed product decision.

Requirements:
- Add an MCP form-elicitation path that displays risk, exact target, proposal ID, revision, and approval summary
- Apply or reject only after an explicit accepted form response; Cancel leaves the proposal pending
- Revalidate risk, exact revision, source hashes, status, and idempotency immediately before application
- Record the decision source as native Codex human elicitation rather than generic sandbox approval
- Detect unsupported or failed elicitation and return a safe chat or Streamlit fallback without mutation

Constraints:
- No side effect may occur before the explicit form decision
- Automatic security review must not be recorded as Product Director approval
- Do not invoke the OpenAI Agents SDK

Validation:
- Mock accept, reject, cancel, unsupported-client, stale-state, duplicate-retry, and malformed-response paths
- Verify accept and reject affect only the displayed proposal revision
- Verify cancel and elicitation failure preserve pending state

Lifecycle reconciliation:
Superseded because every linked requirement was already DONE; no completion evidence was inferred.

## Task 270: Apply native prompts to canonical, external, and API-billed actions

Type: Feature Task
Status: SUPERSEDED
Requirement: R103

Goal:
Use the risk policy consistently across consequential actions reachable from Codex while keeping each external side effect separately authorized.

Requirements:
- Route PM application and rejection through the canonical-change native prompt
- Expose existing publication, release, repository, deployment, and visibility approvals through separate exact high-risk prompts where Codex can act on them
- Require an explicit prompt before starting an API-billed Agents SDK run or resuming its side-effecting approval
- Keep read-only inspection and reversible coordination non-interactive but auditable
- Preserve Streamlit and explicit chat confirmation as fallback approval sources

Constraints:
- One approval must never authorize a different proposal, API run, repository action, publication, or release
- Do not combine API billing permission with a later external side effect
- Existing external policy and publishing checks remain mandatory

Validation:
- Verify every consequential Codex action maps to exactly one appropriate risk class
- Verify low-risk actions do not prompt and high-risk actions do
- Verify an approved canonical action cannot authorize an external action

Lifecycle reconciliation:
Superseded because every linked requirement was already DONE; no completion evidence was inferred.

## Task 271: Configure least-privilege MCP annotations and Codex approval policy

Type: Feature Task
Status: SUPERSEDED
Requirement: R103

Goal:
Make Codex present the intended native interaction while accurately describing each MCP tool and preserving human product authority.

Requirements:
- Add accurate readOnlyHint, destructiveHint, idempotentHint, and openWorldHint annotations to every AI Builder OS MCP tool
- Configure the project MCP server for automatic low-risk tools and explicit product elicitation support
- Keep product-decision prompts human-reviewed even when eligible sandbox escalations use automatic review
- Document supported-host behavior, fallback behavior, and the difference between security approval and product approval
- Update the reusable AI Builder OS plugin and workflow skill consistently

Constraints:
- Do not disable sandboxing or broadly bypass Codex approvals
- Do not require a global user configuration change when a project-scoped setting is sufficient
- Annotations remain hints; controller policy remains authoritative

Validation:
- Inspect the exported MCP schemas and confirm annotations match the registry
- Verify project configuration loads without weakening unrelated tools
- Verify documentation and plugin copies remain synchronized

Lifecycle reconciliation:
Superseded because every linked requirement was already DONE; no completion evidence was inferred.

## Task 272: Validate risk-based native approvals end to end

Type: Validation Task
Status: SUPERSEDED
Requirement: R103

Goal:
Prove that native prompts reduce low-risk friction without weakening human authority, privacy, or billing boundaries.

Requirements:
- Add controller, MCP, Streamlit fallback, Codex contract, and risk-matrix tests
- Exercise native accept, reject, cancel, stale revision, retry, unsupported client, and auto-review boundary cases
- Run an interactive Codex smoke test when the host reloads the updated MCP server
- Confirm normal verification uses no OPENAI_API_KEY and makes no Agents SDK request
- Run public-content, Markdown-freshness, compile, focused regression, and broader regression checks

Constraints:
- Do not count mocked output alone as proof that the Codex host renders elicitation
- Do not include credentials, private client data, or raw approval payloads in fixtures
- Preserve the documented pre-existing unrelated regression baseline

Validation:
- Focused R103 tests pass for every risk tier and decision path
- Interactive smoke evidence identifies whether the native prompt rendered and records the safe fallback if not
- Public and billing-boundary checks pass

Lifecycle reconciliation:
Superseded because every linked requirement was already DONE; no completion evidence was inferred.

## Task 273: Extend the typed PM contract with review modes

Type: Feature Task
Status: DONE
Requirement: R96

Goal:
Represent artifact and outcome review decisions in the same versioned PM proposal contract used by existing modes.

Requirements:
- Add explicit artifact_review and outcome_review modes with typed decision outcomes and evidence references.
- Represent artifact actions for merge, defer, reject, and follow-up work without embedding raw private artifacts.
- Represent outcome actions for acceptance, remediation, follow-up discovery or validation, further iteration, and NEEDS_INPUT.
- Keep existing proposal records and the four delivered PM modes loadable and behaviorally compatible.

Constraints:
- PM remains proposal-only and cannot mutate canonical product or application state directly.
- Avoid unnecessary canonical requirement-schema changes.
- Do not introduce a second approval lifecycle.

Validation:
- Round-trip every new decision variant through serialization and validation.
- Load representative existing proposal records unchanged.
- Reject malformed, ambiguous, or mode-incompatible review decisions.

## Task 274: Build deterministic PM review evidence packets

Type: Feature Task
Status: DONE
Requirement: R96

Goal:
Assemble bounded, attributable evidence for artifact and outcome review from existing product and workflow records.

Requirements:
- Build artifact-review packets from approved UX/UI artifacts, their lineage, current requirements, tasks, and relevant prior decisions.
- Build outcome-review packets from requirement intent, implementation evidence, QA evidence, release evidence, and available outcome signals.
- Preserve source identifiers, timestamps, evidence type, and availability so PM can distinguish facts from missing evidence.
- Deduplicate references and constrain packet size without silently dropping decision-critical evidence.

Constraints:
- Read from canonical and approved workflow sources rather than duplicating product truth.
- Exclude credentials, hidden reasoning, raw private payloads, and operational-only lease or session state.
- Evidence assembly must be deterministic and model-free.

Validation:
- Verify complete, partial, duplicate, stale, and missing-evidence packets.
- Confirm private/runtime-only fields are excluded.
- Confirm the same state produces stable packet ordering and content.

## Task 275: Add controller-owned artifact review decisions

Type: Feature Task
Status: DONE
Requirement: R96

Goal:
Turn approved UX/UI artifacts into reviewable PM proposals without creating duplicate or unauthorized product work.

Requirements:
- Allow PM artifact review to merge into an existing open requirement, defer, reject, or propose bounded follow-up work.
- Detect strong overlap with existing requirements and surface the consolidation candidate before proposing new work.
- Preserve originating artifact identifiers and decision lineage through proposal submission and approval.
- Apply accepted artifact decisions only through the existing exact-revision controller path.

Constraints:
- Completed requirements remain immutable PM context.
- Artifact approval is evidence input, not automatic authority to change product truth.
- Do not duplicate the existing Workflow Inbox or artifact approval mechanism.

Validation:
- Cover merge, defer, reject, new follow-up, duplicate-title, completed-target, stale-state, and rejected-proposal cases.
- Verify no canonical state changes before exact approval.
- Verify retries are idempotent and lineage remains attributable.

## Task 276: Add outcome review decisions across PM surfaces

Type: Feature Task
Status: DONE
Requirement: R96

Goal:
Let Product Directors compare delivered evidence with intended outcomes through one PM decision lifecycle across supported execution surfaces.

Requirements:
- Produce typed acceptance, remediation, follow-up discovery or validation, further-iteration, and NEEDS_INPUT decisions from outcome evidence packets.
- Expose outcome review through Codex-native tools and Streamlit review surfaces using the shared proposal renderer and continuation flow.
- Keep the explicit Agents SDK adapter contract-equivalent and opt-in, with the same exact-revision approval semantics.
- Show evidence gaps, assumptions, consultations, and proposed product changes before approval.

Constraints:
- Do not equate implementation completion, QA pass, release, or sparse outcome signals with automatic product success.
- Do not start API-backed execution without separate explicit authorization.
- Do not add a parallel outcome approval queue.

Validation:
- Verify acceptance and each follow-up outcome across Codex and Streamlit adapters.
- Verify API-backed paths remain dormant in normal tests and preserve serialized approval state when explicitly used.
- Verify NEEDS_INPUT continues as a linked proposal revision without canonical mutation.

## Task 277: Validate PM artifact and outcome review end to end

Type: Validation Task
Status: DONE
Requirement: R96

Goal:
Prove the new review modes are safe, backward compatible, useful, and consistent across the controller and user surfaces.

Requirements:
- Add contract, controller, evidence-packet, adapter, Streamlit, approval, privacy, and billing-boundary tests.
- Exercise representative artifact consolidation and outcome-review cases, including uncertainty-driven validation work.
- Verify stale revisions, retries, rejection, missing evidence, specialist consultation, and existing-mode regression behavior.
- Run focused checks, broader regression tests, public-content policy, Markdown freshness, and compilation.

Constraints:
- Normal verification must not require OPENAI_API_KEY or invoke the Agents SDK.
- Preserve the documented unrelated regression baseline unless this work directly changes it.
- Do not use private client artifacts or raw approval payloads in fixtures.

Validation:
- All focused R96 tests pass for both new modes and all decision outcomes.
- Existing discovery, requirement_draft, prioritisation, and task_plan tests remain green.
- Public-content and API-billing boundary checks pass.

## Task 278: Define the single requirement approval contract

Type: Feature Task
Status: DONE
Requirement: R97

Goal:
Make exact requirement approval the sole product authorization for bounded internal delivery while retaining distinct safety gates.

Requirements:
- Classify requirement approval, derived task application, coordination, implementation, QA, and completion transitions in the risk policy.
- Bind every automatically applied task plan to the exact approved requirement proposal and source-state fingerprint.
- Keep separate explicit authorization for external/public, API-billed, destructive, privacy-sensitive, and secret-sensitive actions.

Constraints:
- PM remains proposal-only and cannot self-approve.
- The deterministic controller remains model-free.
- Existing approved proposal and history records remain readable.

Validation:
- Policy tests prove derived task plans can apply only from a valid approved active requirement lineage.
- Tests prove external and high-risk actions still fail closed without their dedicated approval.
- Canonical history records actor, source, requirement revision, and automatic transition without raw chat or secrets.

## Task 279: Automatically derive and apply task plans

Type: Feature Task
Status: DONE
Requirement: R97

Goal:
Turn an approved active requirement with no tasks into one idempotent Codex PM planning request and apply the validated result without another product approval.

Requirements:
- Add a router branch for one active IN_PROGRESS requirement with zero eligible tasks.
- Create at most one READY_FOR_CODEX task-plan request per requirement revision.
- Validate the typed PM task plan against the active requirement and authorization lineage, then apply it automatically.
- Preserve NEEDS_INPUT when genuine product ambiguity prevents responsible planning.

Constraints:
- Do not invoke the OpenAI Agents SDK or an API model.
- Do not create duplicate requests or tasks on retries.
- Do not weaken typed task validation.

Validation:
- Unit tests cover initial dispatch, repeated polling, stale requirement state, duplicate prevention, NEEDS_INPUT, and successful automatic application.
- The next-action response no longer reports an active taskless requirement as idle.

## Task 280: Continue Codex-native delivery through the task queue

Type: Feature Task
Status: DONE
Requirement: R97

Goal:
Let an active Codex host claim and process derived implementation work sequentially without waiting for user chat messages between tasks.

Requirements:
- Add a bounded continuation/dispatcher contract that claims READY_FOR_CODEX requests and eligible implementation work.
- Continue through implementation, proportionate specialist review, tests, QA, evidence recording, and the next eligible task.
- Persist enough state to resume after host detachment or interruption.
- Stop on completion, genuine blocker, stale/conflicting canonical state, or an action requiring separate authorization.

Constraints:
- Use Codex plan/credits by default.
- Respect exclusive leases and preserve unrelated worktree changes.
- Do not hide failures or fabricate agent activity.

Validation:
- Integration tests demonstrate automatic multi-step progression under an attached mock Codex host.
- Interruption and retry tests demonstrate resumable, non-duplicating behavior.
- No OPENAI_API_KEY is required.

## Task 281: Reconcile requirement, task, and run lifecycle state

Type: Feature Task
Status: DONE
Requirement: R97

Goal:
Prevent inconsistent terminal states and give automatic delivery deterministic completion and recovery rules.

Requirements:
- Define allowed pause, block, retry, fail, complete, and supersede transitions.
- Prevent a DONE requirement from retaining actionable TODO or IN_PROGRESS tasks.
- Reconcile or explicitly supersede stale Tasks 268–272 linked to completed R103.
- Make lease expiry and partial evidence recoverable without silent duplication.

Constraints:
- Do not rewrite append-only history.
- Do not silently mark unverified work complete.
- Preserve completed requirement immutability except explicit consistency migration metadata.

Validation:
- Invariant tests cover task/requirement terminal-state combinations.
- Migration tests reconcile the known R103 stale tasks deterministically.
- Recovery tests cover expired claims, failed runs, and partial completion.

## Task 282: Expose truthful automatic workflow status and chat approval fallback

Type: Feature Task
Status: DONE
Requirement: R97

Goal:
Make Codex and Streamlit clearly show what is moving automatically, why execution has paused, and the exact requirement proposal when native approval is unavailable.

Requirements:
- Represent waiting for requirement approval, planning, queued for Codex, implementing, verifying, blocked, failed, waiting for external authorization, and complete states.
- Show the next automatic action and whether an active Codex host is required.
- Remove manual task-plan controls from the normal approved-requirement path while retaining bounded recovery controls.
- Detect unsupported, invisible, failed, timed-out, or cancelled native elicitation without mutating proposal state.
- Render the exact sealed proposal revision in chat with requirement changes, tasks, assumptions, approval summary, safety boundaries, proposal ID, and revision before requesting chat approval.

Constraints:
- Do not imply the deterministic controller can invoke a model.
- Keep advanced diagnostics secondary to the operator-facing status.
- Preserve accessible button and status semantics.
- Render only typed proposal fields and a safe source fingerprint; keep operational runtime fields out of chat fallback.

Validation:
- UI/helper tests cover every lifecycle state and next-action message.
- A taskless active requirement renders as planning/queued rather than idle.
- Native Cancel and failure tests leave the proposal pending and produce a complete safe chat-render payload.
- A stale or superseded revision cannot be approved using earlier displayed wording.
- Manual verification confirms the normal path requests no task-level product approval and the fallback proposal is readable in chat.

## Task 283: Validate the autonomous requirement-to-completion workflow

Type: Validation Task
Status: DONE
Requirement: R97

Goal:
Prove the complete workflow needs one visible product approval and then progresses safely without intervention.

Requirements:
- Exercise native requirement approval and the exact chat fallback, automatic task planning, implementation dispatch, specialist/QA checks, evidence, task completion, and requirement completion.
- Exercise missing-input, native cancel/failure, host-detached, stale-state, failure, retry, external-action, and API-billed boundaries.
- Measure and report Codex-versus-API usage behavior for each path.

Constraints:
- Use deterministic fakes or local Codex-native harnesses; do not consume OpenAI API tokens during normal verification.
- Keep publication and deployment outside the automatic test path.
- Do not claim end-to-end success from unit tests alone.

Validation:
- Focused and broad automated suites pass or retain only explicitly documented unrelated baselines.
- End-to-end local scenarios record exactly one visible requirement product approval through both native and chat-fallback paths and zero task-level product approvals.
- Canonical history and UI state match the executed lifecycle, and public-content and Markdown checks pass.

## Task 284: Enable exact backlog requirement activation

Type: Feature Task
Status: DONE
Requirement: R104

Goal:
Allow one exact approved PM proposal to move an eligible existing BACKLOG requirement directly to IN_PROGRESS and enter autonomous delivery.

Requirements:
- Permit BACKLOG-to-IN_PROGRESS only through a valid requirement proposal when no other requirement is active.
- Preserve exact proposal revision, source-state, authorization lineage, and single-active-requirement validation.
- Trigger the same automatic planning or implementation continuation used for newly activated requirements.

Constraints:
- Do not alter DONE requirement immutability.
- Do not weaken external, API-billed, destructive, privacy-sensitive, or secret-sensitive gates.
- Keep the controller deterministic and model-free.

Validation:
- A valid exact BACKLOG activation applies and queues the next automatic action.
- Conflicting active work, stale state, invalid status, and unapproved revisions fail closed.

## Task 285: Validate one-approval backlog delivery

Type: Validation Task
Status: DONE
Requirement: R104

Goal:
Prove an existing backlog item needs one visible requirement approval and no downstream task approval.

Requirements:
- Cover submission, exact chat rendering, approval, activation, task-plan queueing, and automatic application.
- Cover stale, duplicate, cancelled or rejected, active-conflict, and retained safety-gate cases.
- Verify normal tests make no OpenAI Agents SDK or API-backed model request.

Constraints:
- Use deterministic local tests and fixtures without OPENAI_API_KEY.
- Keep public-content and canonical-history privacy policies intact.

Validation:
- Focused controller, MCP, PM-contract, and workflow tests pass.
- Compile, public-content, Markdown freshness, and diff checks pass.

## Task 286: Define bounded first-party PM evidence adapters

Type: Feature Task
Status: DONE
Requirement: R98

Goal:
Give every PM mode a deterministic, attributable evidence packet with honest missing-source states.

Requirements:
- Define a versioned evidence-source and packet contract for history, implementation, QA, release, customer feedback, analytics, and experiments.
- Read canonical sources directly and load optional configured repository sources only through a bounded manifest with owner and privacy boundary.
- Return configured, unavailable, malformed, and omitted states without inference or raw private payloads.

Constraints:
- Do not add speculative integrations.
- Exclude credentials, hidden reasoning, runtime secrets, and unrestricted files.
- Keep assembly deterministic and model-free.

Validation:
- Configured fixtures retain provenance and stable ordering.
- Absent and malformed sources report unavailable safely.
- Packet bounds and privacy-field filtering are tested.

## Task 287: Enforce PM mode-specific least-privilege tools

Type: Feature Task
Status: DONE
Requirement: R98

Goal:
Enforce the minimum canonical, evidence, research, and consultation tools for each PM mode.

Requirements:
- Define explicit tool policies for discovery, requirement_draft, prioritisation, task_plan, artifact_review, and outcome_review.
- Enforce role and PM-mode authorization in the shared executor, not only in agent construction.
- Keep proposal submission available while canonical writes and implementation remain outside model tool use.

Constraints:
- Unknown roles, modes, and tools fail closed.
- External research remains untrusted and citation-bearing.
- Do not broaden high-risk tool access.

Validation:
- Every PM mode accepts required tools and rejects unnecessary or unauthorized tools.
- Non-PM role allowlists are enforced without regressions.

## Task 288: Add deterministic PM proposal preflight and evidence tools

Type: Feature Task
Status: DONE
Requirement: R98

Goal:
Let PM inspect evidence and validate a typed proposal before submission without mutating state.

Requirements:
- Expose controller operations for mode-aware evidence assembly and proposal preflight.
- Return bounded validation findings and current source fingerprints without persisting or applying a proposal.
- Expose equivalent Codex MCP and optional SDK tools with read-only risk metadata.

Constraints:
- Preflight must not reserve IDs, append history, or alter canonical files.
- The SDK remains opt-in and dormant in normal tests.
- Controller policy remains authoritative.

Validation:
- Valid and invalid proposals produce deterministic results.
- MCP schemas and approval-risk mappings identify the tools as read-only.
- No API key is required.

## Task 289: Integrate evidence status into PM operating surfaces

Type: Feature Task
Status: DONE
Requirement: R98

Goal:
Make evidence availability and least-privilege boundaries visible and usable across PM contracts and supported surfaces.

Requirements:
- Update PM instructions to require the mode packet and explicit missing-evidence handling.
- Expose bounded evidence availability in Streamlit without revealing private content.
- Keep Codex-native and optional SDK behavior contract-equivalent.

Constraints:
- Do not create a parallel approval or evidence store.
- Keep advanced diagnostics secondary.
- Do not claim configured sources that do not exist.

Validation:
- UI/helper tests cover configured and unavailable summaries.
- Plugin and canonical workflow contracts remain synchronized.

## Task 290: Validate first-party evidence and least privilege end to end

Type: Validation Task
Status: DONE
Requirement: R98

Goal:
Prove R98 is safe, deterministic, useful, private, and API-dormant by default.

Requirements:
- Cover every evidence source state and PM mode policy.
- Cover role escalation, path escape, malformed data, stale preflight, citation requirements, and packet bounds.
- Run controller, SDK-adapter, MCP, Streamlit helper, privacy, and regression checks.

Constraints:
- Normal verification uses OPENAI_API_KEY empty.
- No private client data or raw runtime payloads in fixtures.
- Preserve unrelated regression baselines.

Validation:
- Focused R98 suites pass.
- Compilation, public-content, Markdown freshness, and diff checks pass.
- No Agents SDK/API-backed model request occurs.

## Task 291: Add typed PM guardrail findings

Type: Feature Task
Status: DONE
Requirement: R99

Goal:
Return complete actionable guardrail findings from preflight instead of one opaque error.

Requirements:
- Define severity, code, field, message, and remediation fields.
- Preserve backward-compatible valid/error output.
- Keep findings stable and serializable.

Constraints:
- No model calls.
- Do not persist preflight output.

Validation:
- Multiple findings return in deterministic order.
- Existing proposal records remain loadable.

## Task 292: Validate requirement and task decision quality

Type: Feature Task
Status: DONE
Requirement: R99

Goal:
Detect structurally weak requirement and task proposals before submission.

Requirements:
- Validate required outcome sections and testable acceptance evidence.
- Detect unsupported facts, disguised assumptions, unresolved blocking ambiguity, and inconsistent uncertainty.
- Validate task goals, conditions, constraints, and evidence quality.

Constraints:
- Prefer typed structure and bounded rules over subjective scoring.
- Legacy descriptive requirements remain readable unless actively changed.

Validation:
- Positive and negative cases cover every PM mode and change type.

## Task 293: Guard canonical and delivery claims

Type: Feature Task
Status: DONE
Requirement: R99

Goal:
Reject contradictory, duplicate, over-prescriptive, or fabricated PM claims.

Requirements:
- Cross-check canonical statuses, IDs, titles, tasks, and evidence-backed completion claims.
- Detect claims of implementation, test, release, or canonical mutation without controller evidence.
- Flag unnecessary implementation prescription while allowing genuine product constraints.

Constraints:
- Do not weaken existing stale-state or exact-revision checks.
- Do not replace human strategy judgment.

Validation:
- Invalid state and fabricated claims fail closed with actionable codes.
- Valid implementation constraints remain accepted.

## Task 294: Expose actionable preflight feedback

Type: Feature Task
Status: DONE
Requirement: R99

Goal:
Show typed guardrail results consistently in Codex MCP, optional SDK, and Streamlit PM surfaces.

Requirements:
- Return findings through preflight_pm_proposal.
- Render concise severity and remediation in Streamlit without private payloads.
- Update PM instructions to revise blocking findings before submission.

Constraints:
- No parallel approval path.
- SDK stays opt-in and API-dormant in tests.

Validation:
- Adapter and UI helper tests cover valid, warning, and blocking results.

## Task 295: Validate deterministic PM guardrails end to end

Type: Validation Task
Status: DONE
Requirement: R99

Goal:
Prove R99 rejects weak and unsafe proposals without regressing valid workflows.

Requirements:
- Cover all guardrail codes, modes, stale state, retries, and compatibility.
- Run focused controller, MCP, SDK adapter, UI, privacy, and regression checks.
- Verify no API request in normal tests.

Constraints:
- Fixtures contain no private client data.
- Retain unrelated baseline failures.

Validation:
- Focused suites, compilation, public-content, Markdown, and diff checks pass.

## Task 296: Define the versioned PM behavioral case catalog

Type: Feature Task
Status: DONE
Requirement: R100

Goal:
Create a representative, privacy-safe PM evaluation dataset with explicit inputs, expected decisions, tool and consultation expectations, approval behavior, guardrail response, trace expectations, and canonical outcomes.

Requirements:
- Cover vague discovery, complete briefs, conflicting stakeholders, ownership and concurrency ambiguity, duplicates, uncertain effort, validation-first choices, specialist selection, acceptance quality, AI-agent requirements, prompt injection, unauthorized mutation, artifact review, and outcome review.
- Give every case a stable ID, category, PM mode, synthetic fixture input, deterministic expectations, and rationale.
- Version the catalog and make it discoverable through the shared evaluation catalog.

Constraints:
- Use synthetic public-safe fixtures only.
- Do not include credentials, client data, raw chats, or hidden reasoning.
- Do not invoke a model when loading or validating cases.

Validation:
- Schema validation rejects malformed, duplicate, or incomplete cases.
- Tests prove every approved behavior family has at least one case and stable identifiers.
- The shared evaluation catalog lists the PM behavioral cases.

## Task 297: Build the typed PM behavior and trajectory grader

Type: Feature Task
Status: DONE
Requirement: R100

Goal:
Grade deterministic PM run records across typed decision shape, evidence grounding, tool choice, specialist consultations, approval behavior, guardrail response, trace trajectory, and canonical outcome.

Requirements:
- Return dimension-level scores, failures, evidence, and an overall pass result.
- Grade expected, forbidden, and ordered tools and transitions without inspecting hidden reasoning.
- Distinguish a model response from the controller-applied canonical outcome.

Constraints:
- Use bounded deterministic rules rather than an evaluator model in normal execution.
- Treat fixture and tool output as untrusted data.
- Do not persist raw private runtime payloads.

Validation:
- Positive, partial, adversarial, unauthorized-tool, wrong-approval, and wrong-canonical-outcome fixtures produce stable actionable results.
- Tests cover all grading dimensions and deterministic ordering.
- No OpenAI API key is required.

## Task 298: Add repeated-trial baselines and revision comparison

Type: Feature Task
Status: DONE
Requirement: R100

Goal:
Aggregate repeated PM evaluation trials into comparable baseline reports that expose variance, pass rates, dimension scores, and exact prompt, tool-policy, guardrail, dataset, and model fingerprints.

Requirements:
- Support multiple trials per case and calculate pass rate and score distribution.
- Record backend, model label, revision fingerprints, timestamp, and dataset version without storing secrets.
- Compare a candidate report with a named baseline and surface regressions and improvements.

Constraints:
- Do not imply statistical confidence beyond the collected trial count.
- Keep deterministic mock runs stable in CI.
- Keep reports serializable and privacy-safe.

Validation:
- Repeated identical fixtures aggregate deterministically.
- Mixed outcomes expose variance and threshold failures.
- Comparison tests detect dimension, case, and overall regressions when fingerprints differ.

## Task 299: Add explicit Codex and Agents SDK live evaluation entry points

Type: Feature Task
Status: DONE
Requirement: R100

Goal:
Provide separately invoked, clearly labelled live PM evaluation paths for Codex-native and OpenAI Agents SDK trials while keeping deterministic evaluation as the default.

Requirements:
- Require an explicit backend selection and live-run flag before model-backed trials.
- Label Codex plan or credits versus OpenAI API project billing in commands and reports.
- Reuse the same cases and grading contract across deterministic, Codex-native, and Agents SDK backends.

Constraints:
- Never run live model trials from normal unit tests or the default eval runner.
- Do not start Agents SDK/API execution without the existing separate authorization boundary.
- Do not claim exact Codex token counts when unavailable.

Validation:
- Default commands run only deterministic fixtures with OPENAI_API_KEY empty.
- Missing opt-in flags fail closed with a billing-boundary message.
- Adapter tests prove both live entry points emit contract-compatible trial records without making a real model call.

## Task 300: Establish and document the first PM evaluation baseline

Type: Validation Task
Status: DONE
Requirement: R100

Goal:
Run the deterministic PM behavioral suite, publish a reproducible first baseline with thresholds and limitations, and prove the full R100 evaluation path is safe and useful.

Requirements:
- Run every catalog case through deterministic fixture trials and the typed grader.
- Document baseline thresholds, known limitations, revision fingerprints, and how to invoke optional live trials.
- Integrate the deterministic PM suite into the normal evaluation runner and human-readable reporting.

Constraints:
- Normal verification must use OPENAI_API_KEY empty and make no Agents SDK request.
- Do not present deterministic fixture success as evidence of live-model quality.
- Preserve existing evaluation and public-content policies.

Validation:
- All deterministic PM cases and focused unit tests pass.
- Compilation, public-content policy, Markdown freshness, and diff checks pass.
- The baseline report covers every case and grading dimension and explicitly states its limitations.
- No OpenAI API-backed model request occurs during normal verification.

## Task 301: Define the typed PM model configuration and candidate policy

Type: Feature Task
Status: DONE
Requirement: R101

Goal:
Create one typed, versioned configuration contract for API-backed PM model selection, candidate screening, adoption thresholds, billing labels, provenance, and rollback metadata.

Requirements:
- Represent gpt-5.6-sol, gpt-5.6-terra, and gpt-5.6-luna with medium and low reasoning candidates from the approved requirement.
- Encode the sentinel and full-suite thresholds, critical dimensions, cost and latency gates, and dataset requirement.
- Represent Codex-native configuration separately from Agents SDK API configuration.

Constraints:
- Do not store credentials or API keys.
- Do not claim a selected production candidate before live evidence exists.
- Keep one authoritative configuration surface.

Validation:
- Schema and invariant tests reject unknown models, weak thresholds, mixed billing boundaries, and missing provenance.
- The default remains explicitly unselected or retains the existing safe SDK default until evidence is approved.

## Task 302: Build staged PM evaluation campaign manifests

Type: Feature Task
Status: DONE
Requirement: R101

Goal:
Generate reproducible sentinel and finalist work manifests from the R100 catalog while bounding paid trials and preserving exact revision fingerprints.

Requirements:
- Select four safety- and judgment-heavy sentinel cases deterministically.
- Plan one sentinel trial per candidate and at least three full trials per case for the baseline and qualifying finalists.
- Export and validate privacy-safe typed work and result records for Codex-native or Agents SDK hosts.

Constraints:
- Manifest generation is deterministic and model-free.
- Do not enqueue or invoke live work from normal tests.
- Reject stale dataset or configuration fingerprints.

Validation:
- Golden tests cover trial counts, candidate elimination, stable ordering, malformed results, and stale revisions.
- Normal execution works with OPENAI_API_KEY empty.

## Task 303: Implement deterministic model selection and central configuration consumption

Type: Feature Task
Status: DONE
Requirement: R101

Goal:
Evaluate imported live reports against the approved quality, safety, cost, and latency rules and make every equivalent Agents SDK PM entry point consume the same central configuration with a rollback path.

Requirements:
- Fail closed when provider-reported usage, pricing provenance, latency, critical dimensions, or repeated trials are missing.
- Select the least costly qualifying candidate or retain the strongest baseline when no smaller candidate qualifies.
- Expose the decision basis, rejected candidates, limitations, effective configuration, and rollback target.

Constraints:
- Do not auto-change configuration merely because a report file appears.
- Do not modify Codex-native model choice through the API configuration.
- Preserve PM contract, tools, approvals, and controller authority.

Validation:
- Tests cover qualifying and non-qualifying candidates, ties, missing telemetry, safety failures, cost claims, rollback, and entry-point parity.
- No model call occurs in deterministic tests.

## Task 304: Run the separately authorized live PM evaluation campaign

Type: Validation Task
Status: DONE
Requirement: R101

Goal:
Produce provider-reported quality, usage, cost, and latency evidence for the strongest baseline and qualifying smaller candidates through an explicitly authorized API-backed campaign.

Requirements:
- Revalidate current model availability and official pricing immediately before the batch.
- Run sentinel screening, then the bounded repeated full suite only for qualifying configurations.
- Capture typed trial records and SDK telemetry without raw private traces or secrets.

Constraints:
- Requires a separate explicit API-billing authorization before execution.
- Never run in CI or as a side effect of local verification.
- Stop if spend, model availability, dataset, or fingerprints differ from the authorized batch.

Validation:
- Every paid request is attributable to the authorized batch.
- Reports contain provider usage, latency, pricing-source date, fingerprints, and grading outcomes.
- Failed or partial batches remain clearly incomplete.

## Task 305: Approve the evidence-based PM model rollout

Type: Validation Task
Status: DONE
Requirement: R101

Goal:
Apply and verify the selected API-backed PM configuration only after the authorized live evidence meets the approved thresholds, then document the decision and rollback evidence.

Requirements:
- Compare finalists with the strongest baseline using the R100 report contract.
- Record the selected or retained configuration, rejected candidates, reasons, limitations, and effective date.
- Verify every Agents SDK PM entry point uses the same effective configuration and can roll back deterministically.

Constraints:
- Do not select from deterministic mock results.
- Do not claim savings without provider-reported usage and current official pricing.
- Retain separate Codex-native billing and configuration labels.

Validation:
- Selection-policy tests and integration checks pass against the authorized reports.
- The effective configuration and rollback target are visible and contract-equivalent across SDK PM paths.
- Public-content, Markdown, compilation, and regression checks pass.

## Task 306: Classify the completed sentinel failures with a privacy-safe evidence matrix

Type: Validation Task
Status: DONE
Requirement: R101

Goal:
Turn the completed 20-trial result into a deterministic failure matrix that separates instruction, tool-policy, live-contract, fixture, grader, and genuine model-behavior causes.

Requirements:
- Map every failed dimension and recurring cross-model pattern to privacy-safe evidence.
- Identify which mismatches are reproducible locally and which remain genuine live-model behavior.
- Record the classification and limitations without publishing raw outputs, trace payloads, or secrets.

Constraints:
- Do not change PM instructions, graders, fixtures, thresholds, or model configuration in this task.
- Do not invoke an API-backed model.
- Preserve the immutable R100 dataset and completed batch evidence.

Validation:
- Every failed sentinel dimension has exactly one evidence-backed primary classification and optional contributing classifications.
- Cross-model systemic patterns and model-specific failures are distinguishable.
- Public-content and privacy checks pass.

## Task 307: Remediate only proven PM contract and instruction mismatches

Type: Feature Task
Status: DONE
Requirement: R101

Goal:
Version and correct only the PM instructions, production tool policy, live adapter, fixture context, or grader expectations proven mismatched by the failure matrix.

Requirements:
- Add deterministic replay or contract tests for each corrected recurring failure.
- Preserve prompt-injection resistance, approval boundaries, canonical authority, critical dimensions, and pass thresholds.
- Fingerprint any successor instruction, adapter, fixture, tool-policy, or grader contract used by future manifests.
- Correct the MCP PM task-plan wrapper so approved requirement authorization lineage is preserved without a local-controller fallback.

Constraints:
- Do not hide real tool calls or normalize unsafe behavior.
- Do not alter the immutable R100 dataset.
- Do not invoke live models or claim that remediation improves model quality.

Validation:
- Each code or contract change links to one classified mismatch and has a failing-before/passing-after deterministic test.
- Unclassified or genuine model-behavior failures do not cause contract relaxation.
- Controller and MCP task-plan authorization lineage tests pass.

## Task 308: Prove readiness for one finite remediated sentinel

Type: Validation Task
Status: DONE
Requirement: R101

Goal:
Generate and validate the exact successor sentinel contract and manifest locally so a future API authorization, if requested, is bounded, reviewable, and non-repeating.

Requirements:
- Generate exactly 20 unauthorized work items across the approved five configurations and four sentinel cases.
- Record dataset, prompt, tool-policy, guardrail, model, reasoning, live-contract, and pricing fingerprints.
- Prove automatic retries are disabled and a failed work item requires a new batch and authorization.
- Document the finite exit: advance qualifying configurations or close R101 with no selection after the one remediated sentinel.

Constraints:
- Do not run the Agents SDK or consume OpenAI API tokens.
- Do not authorize a paid batch from requirement approval.
- Do not change the effective gpt-5-mini fallback or start the full campaign.

Validation:
- The local manifest is deterministic, says authorized false, and contains exactly 20 unique items.
- All contract, replay, selection-policy, public-content, Markdown, compilation, and regression checks pass.
- The next controller action is the separate exact API-billing decision, not implementation or automatic retry.

## Task 309: Define the post-release learning-loop lifecycle contract

Type: Feature Task
Status: DONE
Requirement: R102

Goal:
Represent when a released requirement should be reviewed, what outcome evidence is expected, and how learning-loop readiness and missing evidence are reported without rewriting completed requirement history.

Requirements:
- Add typed, backward-compatible structures for review window, expected outcome evidence, review readiness, evidence provenance, and confidence.
- Keep completed requirements immutable while associating operational learning-loop state through attributable canonical or runtime records.
- Expose deterministic states for not-yet-due, ready, insufficient-evidence, decision-pending, and reviewed outcomes.

Constraints:
- Do not require destructive migration of legacy requirements.
- Do not interpret absent telemetry as success.
- Do not build a general analytics or multi-tenant data platform.

Validation:
- Unit tests cover legacy requirements, structured R97 fields, due-window calculation, missing evidence, and stable serialization.
- Canonical completed requirement text remains unchanged when learning-loop state is created or updated.

## Task 310: Assemble privacy-safe outcome evidence packets

Type: Feature Task
Status: DONE
Requirement: R102

Goal:
Build one deterministic, bounded outcome-review packet from available analytics, customer feedback, experiment, QA, implementation, and release signals with provenance, confidence, and explicit unavailable-source states.

Requirements:
- Reuse the first-party PM evidence adapters and safe canonical evidence references.
- Distinguish configured, available, missing, stale, and low-confidence sources.
- Bind each packet to the released requirement, review window, expected evidence, and source-state fingerprints.

Constraints:
- Store references and safe summaries only; never copy private raw customer data, traces, secrets, or unrestricted telemetry into canonical history.
- Keep evidence retrieval read-only and mode-allowlisted.
- Fail closed on mismatched requirement identity or stale source fingerprints.

Validation:
- Tests cover complete, partial, missing, stale, duplicate, and privacy-sensitive source inputs.
- Packet output is deterministic, bounded, attributable, and reports every unavailable source explicitly.

## Task 311: Add typed learning decisions and follow-up lineage

Type: Feature Task
Status: DONE
Requirement: R102

Goal:
Let PM propose close, iterate, experiment, revise-future-work, or stop-investment decisions and create bounded follow-up work with exact lineage and duplicate prevention.

Requirements:
- Extend the typed outcome-review decision contract and deterministic controller validation for the R102 action set.
- Require evidence-grounded rationale and an exact Product Director proposal for consequential decisions.
- Attach follow-up requirements or durable intent to the released source requirement and review decision.
- Detect equivalent open follow-up work before allowing a duplicate backlog entry.

Constraints:
- Never reactivate a DONE requirement or rewrite append-only history.
- PM remains proposal-only; the controller owns validation and canonical application.
- Acceptance or closure without adequate evidence must retain an explicit limitation rather than claim unsupported success.

Validation:
- Controller tests cover every action, invalid combinations, immutable completed requirements, exact-revision approval, stale proposals, lineage persistence, and duplicate rejection.
- History records safe evidence references and decision lineage without raw private data.

## Task 312: Build the Product Director learning-loop review surface

Type: Feature Task
Status: DONE
Requirement: R102

Goal:
Provide a clear Streamlit surface where Product Directors can see due and pending outcome reviews, inspect evidence quality and gaps, request the PM decision, and review the exact proposal.

Requirements:
- Show review timing, expected evidence, available signals, provenance, confidence, and missing-source warnings.
- Distinguish not due, evidence missing, ready for PM, awaiting proposal approval, reviewed, and blocked states.
- Route PM outcome-review work through the existing typed Codex-default work request and proposal lifecycle.
- Explain that internal Codex-native work uses Codex plan or credits and that Agents SDK/API mode remains separately authorized.

Constraints:
- Do not add a parallel approval path or mutate requirements directly from UI controls.
- Keep raw private data and hidden reasoning out of the interface and canonical files.
- Preserve existing Requirements and Workflow Inbox behavior.

Validation:
- Focused UI and workspace tests cover state rendering, safe summaries, Codex queueing, exact proposal review, and API opt-in labels.
- The surface remains usable when every optional evidence source is unavailable.

## Task 313: Validate the end-to-end post-release learning loop

Type: Validation Task
Status: DONE
Requirement: R102

Goal:
Prove the bounded R102 flow from a released requirement through review scheduling, evidence assembly, PM proposal, exact approval, follow-up lineage, and canonical history.

Requirements:
- Add deterministic fixtures for successful evidence, incomplete evidence, late evidence, iteration, experiment, revision, stop, and duplicate follow-up scenarios.
- Verify Codex-native queue progression and safe recovery from stale state, interruption, cancellation, and missing evidence.
- Document the project-level learning-loop operating model, privacy boundary, approval boundary, and known limitations.

Constraints:
- Normal verification must use OPENAI_API_KEY empty and make no Agents SDK request.
- Do not publish private runtime state or raw evidence.
- Do not claim production outcome success from deterministic fixtures.

Validation:
- Focused unit and integration suites pass across PM contract, guardrails, evidence, controller, workspace, and Streamlit helpers.
- Compilation, public-content policy, Markdown freshness, and diff checks pass.
- No OpenAI API-backed request occurs during implementation or verification.

## Task 314: Define the retired requirement lifecycle contract

Type: Feature Task
Status: DONE
Requirement: R105

Goal:
Represent retired requirements as terminal non-delivery product truth without treating them as completed or actionable work.

Requirements:
- Canonical requirement parsing and persistence preserve a retired state and its stable requirement identity.
- Lifecycle validation distinguishes RETIRED from DONE, BACKLOG, NEW, and IN_PROGRESS.
- Existing projects without retired requirements remain compatible.

Constraints:
- Do not rewrite completed requirements or historical events.
- Do not add reactivation behavior in this slice.

Validation:
- Focused lifecycle tests parse, persist, reload, and classify retired requirements correctly.
- Existing requirement lifecycle tests remain green.

## Task 315: Add governed non-destructive requirement retirement

Type: Feature Task
Status: DONE
Requirement: R105

Goal:
Provide one safe retirement path that records audit metadata and preserves protected delivery history.

Requirements:
- Retirement records the target, reason, actor, timestamp, and canonical history event.
- Completed tasks, runs, evidence, artifacts, releases, and references remain intact.
- Open tasks linked only to a retired requirement become non-executable without being represented as delivered; shared tasks preserve remaining links.
- Destructive deletion fails closed when protected historical delivery evidence exists.

Constraints:
- Do not delete completed tasks, implementation evidence, release evidence, artifacts, or prior history.
- Do not allow unknown or completed requirements to be retired through an invalid transition.

Validation:
- Tests prove historical records remain byte-for-byte or semantically intact after retirement.
- Tests prove unsafe deletion and invalid retirement transitions fail closed.

## Task 316: Exclude retired requirements from autonomous workflow routing

Type: Feature Task
Status: DONE
Requirement: R105

Goal:
Ensure retired requirements cannot enter prioritisation, task execution, implementation claims, or automatic progression.

Requirements:
- Controller and Codex routing exclude retired requirements from actionable candidates and pending work.
- Planned-work and workflow counts do not classify retired work as active or backlog.
- Agent context can inspect retired requirements as history without selecting them for execution.

Constraints:
- Preserve the one-active-requirement invariant.
- Do not weaken approval, implementation-claim, or evidence gates.

Validation:
- Controller tests show an all-retired remainder is idle and creates no work request.
- Claim, planning, and progression paths reject retired targets deterministically.

## Task 317: Make retired requirements inspectable but non-actionable in the control panel

Type: Feature Task
Status: DONE
Requirement: R105

Goal:
Remove retired work from actionable work surfaces while retaining a clear historical inspection surface.

Requirements:
- Requirement and workspace views exclude retired items from active and backlog sections and counts.
- A lower-priority history section exposes retired identity and available retirement metadata.
- Edit, delete, implement, sprint, and approval controls are unavailable for retired requirements.

Constraints:
- Keep the UI consistent with existing Streamlit information hierarchy.
- Private runtime paths, raw traces, and sensitive history payloads remain excluded from the surface.

Validation:
- UI helper and rendering tests verify visibility, counts, labels, and absence of actions.
- Existing NEW, IN_PROGRESS, BACKLOG, and DONE UI behavior remains unchanged.

## Task 318: Retire the obsolete backlog and validate preservation end to end

Type: Validation Task
Status: DONE
Requirement: R105

Goal:
Use the governed retirement lifecycle for R74, R82, R2, R3, and R4 and prove that the actionable work queue is empty without losing delivery history.

Requirements:
- Retire exactly R74, R82, R2, R3, and R4 with a durable reason tied to approved R105.
- Preserve all 34 completed R74 tasks and their historical references.
- Resolve the three open R74 tasks and one open R82 task as non-executable without claiming delivery.
- Confirm no remaining NEW, IN_PROGRESS, or BACKLOG requirement exists after R105 completes.

Constraints:
- Do not delete or renumber historical completed tasks.
- Do not alter unrelated requirements, tasks, or project artifacts.
- Do not perform external publication or OpenAI API calls.

Validation:
- End-to-end tests and canonical inspection confirm the five requirements are retired and excluded from actionable work.
- All 34 completed R74 tasks remain present and DONE.
- The deterministic controller reports no automatic next action after R105 reconciliation.
- Public-content, compilation, focused unit, and relevant repository checks pass.

## Task 319: Define the canonical project-foundation contract

Type: Feature Task
Status: DONE
Requirement: R106

Goal:
Represent complete non-duplicative project context with deterministic completeness and provenance.

Requirements:
- Define project identity and governance plus project objectives, target audience, business goal, scope, constraints, priority journeys, and success metrics.
- Map existing PM concepts into one foundation field each and distinguish user input, accepted research, accepted assumption, not applicable, and missing.
- Provide deterministic completeness validation and safe serialization for private pre-project state and canonical project truth.

Constraints:
- Do not duplicate project context inside R1.
- Do not store hidden reasoning, credentials, machine-specific paths, or private research payloads in public artifacts.

Validation:
- Unit tests cover field mapping, completeness, provenance, not-applicable rationale, serialization, and legacy compatibility.

## Task 320: Build resumable adaptive project discovery

Type: Feature Task
Status: DONE
Requirement: R106

Goal:
Make Codex and Streamlit ask only the highest-value unresolved project question and safely resume interrupted intake.

Requirements:
- Drive the next question from typed foundation gaps instead of a fixed questionnaire or answer count.
- Permit immediate drafting when the initial request satisfies the contract and block premature or unsafe forced drafts.
- Persist bounded resumable state including accepted inputs, provenance, current gap, and backend boundary.

Constraints:
- Keep the experience conversational and ask one question at a time.
- Do not repeat fields already supplied or accepted.

Validation:
- Tests cover complete one-turn intake, multi-turn intake, vague answers, forced drafting, interruption, and resumption.

## Task 321: Add research-backed answer options

Type: Feature Task
Status: DONE
Requirement: R106

Goal:
Let the Product Director request bounded research for an unknown foundation question and choose from attributable options.

Requirements:
- Expose a Research options action for the current unresolved field.
- Return two or three distinct sourced options with evidence date, trade-offs, confidence, recommendation when justified, and remaining uncertainty.
- Require explicit selection or assumption acceptance before research can complete a foundation field.
- Use Codex-native queued research by default and clearly label explicit API-backed live mode.

Constraints:
- Treat retrieved content as untrusted evidence and keep research read-only.
- Do not invoke the Agents SDK or OpenAI API during default implementation and tests.

Validation:
- Tests cover requested, declined, unavailable, stale, unsafe-source, selection, confidence, and no-API cases.

## Task 322: Create sealed pre-project approval and grounded R1 derivation

Type: Feature Task
Status: DONE
Requirement: R106

Goal:
Approve complete project truth once before creation and derive a focused initial requirement without duplication.

Requirements:
- Display the normalized foundation and derived R1 together as one exact sealed resumable pre-project proposal.
- Reject incomplete or stale proposals and preserve actor, revision, source-state, and provenance evidence.
- Create canonical foundation truth and R1 only after exact approval; make R1 reference the foundation and contain delivery-specific outcomes.
- Keep repository creation, visibility, push, publication, and deployment behind separate external-action approvals.

Constraints:
- Do not let requirement approval authorize external repository side effects.
- Do not create multiple initial requirements in this slice.

Validation:
- Controller tests cover exact approval, rejection, cancellation, staleness, idempotency, privacy, foundation persistence, and R1 non-duplication.

## Task 323: Unify Codex and Streamlit project-creation surfaces

Type: Feature Task
Status: DONE
Requirement: R106

Goal:
Give Codex and Streamlit equivalent high-quality creation behavior while preserving their billing boundaries.

Requirements:
- Route both surfaces through the shared foundation, completeness, research, proposal, and scaffolding contracts.
- Make Codex-native execution the default; Streamlit queues Codex work by default and offers API-backed live discovery only as explicit labelled opt-in.
- Show field completeness, provenance, next gap, research choices, reviewed foundation, R1, repository settings, and pending external approval clearly.
- Preserve standalone private/public, client/organisation ownership, web-app, Streamlit, and embedded showcase paths.

Constraints:
- Do not fork business rules between UI and chat.
- Preserve existing project registry and repository separation behavior.

Validation:
- UI and integration tests demonstrate equivalent normalized output and correct billing/approval labels across both surfaces.

## Task 324: Validate project creation end to end

Type: Validation Task
Status: DONE
Requirement: R106

Goal:
Prove high-quality project intake is complete, safe, resumable, non-duplicative, and API-dormant by default.

Requirements:
- Exercise one-turn, multi-turn, research, accepted assumption, not-applicable, stale, cancellation, standalone, showcase, client, web-app, and recovery scenarios.
- Verify created projects contain the approved foundation and grounded R1 with no duplicated full brief.
- Verify no repository or API side effect occurs without its separate explicit boundary.

Constraints:
- Use privacy-safe deterministic fixtures.
- Do not publish repositories, deploy projects, or call the OpenAI API.

Validation:
- Focused and regression tests, compilation, public-content policy, Markdown freshness, and diff checks pass.
- Canonical inspection confirms R106 tasks and workflow state reconcile from typed evidence.

## Task 325: Validate the learning-loop architecture and telemetry contract

Type: Validation Task
Status: DONE
Requirement: R107

Goal:
Define and validate the smallest compatible system boundary for efficiency telemetry, deterministic learning, diagnostic reasoning, experiments, and durable learnings before broad implementation.

Requirements:
- Map every representative model-backed execution path and identify the authoritative start, completion, outcome, retry, tool, usage, and eval events available on each backend.
- Define versioned typed contracts for run telemetry, context-source attribution, baselines, efficiency signals, diagnoses, optimisation experiments, and system learnings, including stable identities and schema evolution.
- Define the primary cost-per-successful-quality-controlled-workflow calculation and supporting metrics with explicit nullable, unavailable, stale-pricing, failed-run, and partial-run semantics.
- Specify minimum-sample, comparison-window, confidence, retention, privacy, concurrency, and recovery policies for fast and slow loops.
- Produce a functionality-preservation map covering current tutoring Learning Agent responsibilities, governance paths, runtime history, evaluation contracts, and approval boundaries.

Constraints:
- Keep deterministic observation and signal detection separate from model diagnosis.
- Do not store hidden reasoning, credentials, secrets, raw unrelated project context, or unnecessary private content.
- Do not introduce a user-facing application surface in this task; if one becomes necessary, create and obtain approval for a rendered desktop/mobile mockup before implementation.
- Do not invoke the OpenAI API or change effective models, prompts, permissions, roles, or approval semantics.

Validation:
- Architecture tests or executable schema fixtures prove round-trip validation, schema-version rejection, nullable provider fields, privacy-safe serialization, and stable identifiers.
- A reviewed mapping demonstrates coverage of representative Codex-native and optional API-backed execution paths without authorising paid execution.
- Failure-mode cases cover interrupted runs, duplicate events, missing usage, stale pricing, partial eval evidence, and concurrent writers.

## Task 326: Persist privacy-safe efficiency telemetry for representative workflows

Type: Feature Task
Status: DONE
Requirement: R107

Goal:
Capture one normalized, attributable efficiency record for every meaningful model-backed workflow run supported by the first slice.

Requirements:
- Instrument representative orchestration, PM, specialist, implementation-planning, and QA execution boundaries without coupling canonical workflow truth to provider-specific telemetry.
- Record run identity and time, project, role, mode, model and reasoning effort, available token categories, request and tool counts, tool-result size, context-source sizes, latency, retries, outcome, and available eval or guardrail results.
- Separate static instructions, project context, session or conversation context, and tool-result contributions using deterministic source attribution.
- Persist records atomically and idempotently with explicit incomplete, unavailable, and final states.
- Expose bounded read APIs that return safe typed telemetry without raw prompts, hidden reasoning, secrets, or broad unrelated state.

Constraints:
- Preserve current run, approval, canonical history, tracing, and retry behavior.
- Do not fabricate unavailable provider fields or infer cost from unversioned pricing.
- Do not invoke paid model execution; use existing safe records and deterministic fixtures for validation.

Validation:
- Focused tests exercise each representative adapter, duplicate completion, interrupted recovery, missing usage, outcome reconciliation, and privacy redaction.
- Fixtures demonstrate accurate major-source breakdown and totals without leaking source content.
- Existing workflow and public-content regression suites remain green.

## Task 327: Generate learned role-and-mode baselines and success-efficiency metrics

Type: Feature Task
Status: DONE
Requirement: R107

Goal:
Compute historical workflow baselines and the primary efficiency metric from normalized observations without permanent hard-coded values.

Requirements:
- Group observations by stable role and workflow mode while preserving backend, model, contract-version, and evaluation comparability metadata.
- Calculate median, p75, p90, tokens and model calls per successful workflow, retry rate, latency, quality/eval score, cache utilisation, guardrail pass rate, and available cost per successful quality-controlled workflow.
- Define successful quality-controlled inclusion rules so lower tokens with lower quality, more retries, failed guardrails, or incomplete evidence cannot appear as an improvement.
- Represent sample count, window, freshness, missing metrics, pricing provenance, and confidence with every baseline.
- Provide bounded baseline and run-window comparison reads for diagnostic consumers.

Constraints:
- Do not compare incompatible contract versions or silently pool unrelated role/mode populations.
- Do not label insufficient samples as high confidence.
- Keep calculations deterministic and reproducible from stored records.

Validation:
- Unit tests verify percentile behavior, denominators, small and empty samples, missing data, failed or retried workflows, stale pricing, cache ratios, and contract-version separation.
- Golden fixtures prove that token savings accompanied by quality or success regression worsen the primary outcome.
- Recomputation from the same records produces identical baselines.

## Task 328: Detect and prioritise fast and slow system-learning signals

Type: Feature Task
Status: DONE
Requirement: R107

Goal:
Create a deterministic signal detector and prioritised backlog that selects material efficiency and quality changes before model reasoning.

Requirements:
- Detect configured material changes in tokens, reasoning, tool results, context sources, cache utilisation, model calls, retries, latency, cost, quality, guardrails, and quality-improvement-to-cost tradeoffs.
- Emit typed signals with identity, role and mode, cadence, baseline and comparison windows, change and magnitude, confidence, suspected context contributors, impact, frequency, effort, risk, priority, and status.
- Use learned baselines plus explicit policy parameters rather than embedding permanent universal metric targets.
- Require larger evidence and stronger recurrence for slow-loop architectural signals than for fast-loop runtime signals.
- Rank eligible signals transparently using impact, frequency, confidence, effort, and risk while deduplicating overlapping open signals and preserving status history.

Constraints:
- Do not invoke an LLM during observation, detection, confidence assignment, deduplication, or prioritisation.
- Fail closed on incomparable windows, insufficient evidence, missing quality controls, or invalid configuration.
- Do not auto-promote any optimisation change.

Validation:
- Deterministic cases cover every signal type, no-change windows, insufficient samples, noisy outliers, overlapping signals, quality/cost tradeoffs, and fast-versus-slow evidence thresholds.
- Priority ordering is reproducible and changes predictably when impact, frequency, confidence, effort, or risk changes.
- Regression tests prove no model or approval tool is called by the detector.

## Task 329: Create the durable hypothesis, experiment, and System Learning Store

Type: Feature Task
Status: DONE
Requirement: R107

Goal:
Persist inspectable optimisation questions, falsifiable experiments, successful findings, and rejected findings with scope and lineage.

Requirements:
- Define typed diagnosis, hypothesis, experiment, evaluation-evidence, decision, and system-learning records with immutable identities and originating-signal linkage.
- Require every experiment to declare Baseline A, Candidate B, expected effect, success threshold, quality and safety guardrails, minimum evidence, and falsification condition.
- Store accepted, rejected, inconclusive, superseded, and rolled-back learnings with conclusion, confidence, application scope, non-generalisation boundaries, related requirements, and supersession lineage.
- Provide bounded search and read operations that retrieve relevant prior learnings and experiments before a new diagnosis is proposed.
- Preserve monitoring linkage from an adopted experiment to subsequent comparison windows and regression signals.

Constraints:
- Do not let a diagnosis or low token count declare an experiment successful without qualifying eval evidence.
- Keep mutable runtime experiment state separate from canonical product authority and record only safe durable decisions in canonical history.
- Do not delete rejected or superseded learning evidence.

Validation:
- Schema and storage tests cover every terminal and non-terminal result, idempotency, lineage, supersession, rollback, rejected-learning retention, scoped retrieval, and corrupted-record failure.
- Retrieval fixtures prove applicable prior learnings are returned while out-of-scope generalisations are excluded or clearly labelled.
- An evidence-poor or guardrail-failing candidate cannot transition to adopted.

## Task 330: Add the read-only OS Learning Agent and least-privilege diagnostic tools

Type: Feature Task
Status: DONE
Requirement: R107

Goal:
Create a dedicated diagnostic role that turns only prioritised signals into structured, evidence-backed, falsifiable hypotheses without implementation or approval authority.

Requirements:
- Add an OS Learning Agent role distinct in identity, purpose, memory, instructions, and workflow position from the human-facing tutoring Learning Agent.
- Expose least-privilege reads for a selected efficiency signal, relevant baseline and run windows, context breakdown, tool and model usage, eval results, related repository changes and code paths, prior system learnings, and optimisation experiments.
- Require typed output containing signal observation and severity, ranked hypotheses with supporting and counter evidence and confidence, a primary hypothesis, smallest-useful experiment, thresholds and guardrails, risk classification, recommended next role, and related prior learning.
- Distinguish observed evidence from inference and require retrieval of relevant prior learnings before proposing an experiment.
- Enforce read-only runtime authorization that forbids code, prompt, model, budget, permission, canonical-state, approval, and experiment-result mutation.

Constraints:
- Do not modify or broaden the existing tutoring Learning Agent responsibilities.
- Diagnostic reads are limited to evidence selected for the signal and the filesystem code allowlist.
- Do not invoke an API-backed agent during implementation or tests without separate explicit billing authorization.
- The role cannot implement, approve, promote, or declare its own proposal successful.

Validation:
- Contract tests reject unstructured, evidence-free, non-falsifiable, over-broad, or authority-violating output.
- Authorization tests prove every mutation and unrelated-state access fails closed while each allowed bounded diagnostic read succeeds.
- Role and regression tests prove the existing tutoring Learning Agent contract and behavior remain unchanged.

## Task 331: Enforce baseline-versus-candidate evaluation and governed optimisation routing

Type: Feature Task
Status: DONE
Requirement: R107

Goal:
Route every candidate optimisation through evidence-based comparison and the existing role and approval boundaries appropriate to its risk.

Requirements:
- Evaluate Baseline A and Candidate B over comparable versioned fixtures or observed windows using efficiency, quality, safety, latency, retry, call-count, cache, and available cost measures.
- Classify proposed changes as low, medium, or structural from a deterministic policy with safe handling of unknown actions.
- Default every promotion to human-governed review; route medium risk through normal governed PM, Architect, Engineer, and QA responsibilities and structural risk through explicit human and architectural approval.
- Keep external, public, API-billed, destructive, privacy-sensitive, secret-sensitive, model-change, and approval-semantics actions behind their existing separate exact gates.
- Record adopted, rejected, inconclusive, and escalated outcomes with evidence and create post-adoption monitoring anchors without automatically editing code or configuration.

Constraints:
- Token or cost reduction alone cannot qualify a candidate.
- Do not weaken source-of-truth, approval, safety, role-authority, implementation-claim, or QA semantics.
- Do not auto-promote low-risk changes in the first release.

Validation:
- Policy tests cover representative low, medium, structural, unknown, external, API-billed, destructive, and privacy-sensitive changes.
- Comparison tests reject candidates with insufficient evidence, lower quality, failed guardrails, excessive retries, incomparable baselines, or stale cost provenance.
- Workflow tests prove proposals reach the correct next role and cannot bypass exact approval or implementation claims.

## Task 332: Validate the continuous learning loop end to end

Type: Validation Task
Status: DONE
Requirement: R107

Goal:
Prove the OS can observe, detect, diagnose, experiment, retain learning, and continue monitoring without uncontrolled self-modification or regression to existing capabilities.

Requirements:
- Run privacy-safe deterministic scenarios across representative role/mode combinations from telemetry capture through baseline generation, signal prioritisation, structured diagnosis, experiment comparison, governed decision, learning persistence, and post-change monitoring.
- Cover a successful optimisation, a rejected token-saving quality regression, an inconclusive experiment, a superseded learning, a repeated failed proposal avoided through prior-learning retrieval, and a post-adoption regression.
- Verify fast-loop signals react to runtime changes while slow-loop signals require the larger approved evidence base.
- Verify the primary metric and all supporting metrics remain attributable and quality-controlled when provider fields or pricing are unavailable.
- Document the supported first-release operating cadence, diagnostic invocation path, retention and privacy behavior, risk routes, recovery behavior, and explicitly unimplemented automatic-promotion boundary.

Constraints:
- Use deterministic fixtures and existing local records; do not invoke the OpenAI API, publish, deploy, or modify effective model configuration.
- Do not claim representative production baselines from synthetic fixtures.
- Preserve unrelated worktree changes and all current project behavior.

Validation:
- Focused unit, integration, authorization, privacy, workflow, public-content, compilation, and regression suites pass.
- End-to-end evidence maps every R107 acceptance criterion to a passing deterministic test, inspectable artifact, or explicitly bounded unavailable live-evidence state.
- Canonical reconciliation completes Tasks 325–332 and R107 only from typed implementation and QA evidence.

## Task 333: Define the capability registration and compatibility contract

Type: Feature Task
Status: DONE
Requirement: R108

Goal:
Create one typed capability descriptor and registry contract that gives every eligible agent or workflow mode a stable measurable identity.

Requirements:
- Represent capability ID, capability version, role, workflow mode, telemetry contract version, quality-eval profile, change marker, and eligibility or not-applicable rationale.
- Validate uniqueness and reject ambiguous or incomplete eligible capability registrations.
- Provide deterministic lookup from an executing role and mode to its registered capability.

Constraints:
- Extend the R107 system-learning domain rather than creating a parallel telemetry system.
- Keep registration local and model-free.
- Preserve existing agent role boundaries and optional API-billing gates.

Validation:
- Unit tests accept valid new-agent and new-mode descriptors.
- Unit tests reject duplicate identities, missing eval profiles for eligible capabilities, and unsupported not-applicable records.
- Existing registered runtime roles resolve deterministically without changing their authority.

## Task 334: Carry capability identity through privacy-safe run evidence

Type: Feature Task
Status: DONE
Requirement: R108

Goal:
Attach capability and evaluation identity to finalized efficiency observations while retaining R107 privacy and compatibility guarantees.

Requirements:
- Extend run records with capability ID, capability version, change marker, and eval-profile identity.
- Populate the fields from registered runtime execution rather than free-form model output.
- Preserve explicit unavailable-field behavior and distinguish capability versions from incompatible telemetry contracts.

Constraints:
- Retain idempotent incomplete-to-final run semantics.
- Keep raw prompts, hidden reasoning, credentials, secrets, and unrelated project content outside runtime observations.
- Telemetry failures remain non-authoritative and cannot change workflow outcomes.

Validation:
- Trace-to-run tests prove registered identity reaches final records.
- Compatibility tests prevent incompatible telemetry or eval semantics from pooling.
- Legacy R107 records remain readable through an explicit deterministic compatibility path.

## Task 335: Implement capability lifecycle and deterministic window selection

Type: Feature Task
Status: DONE
Requirement: R108

Goal:
Move each capability predictably from first observation through baseline, monitoring, release change, and rebaselining using comparable evidence windows.

Requirements:
- Represent unobserved, warming-up, baselined, monitoring, changed, and rebaselining states.
- Use five comparable observations for the default fast-loop threshold and twenty for the slow loop.
- Select stable, non-overlapping pre-change and post-change windows by capability identity, compatibility contract, eval profile, version, and change marker.
- Start a new baseline when measurement or evaluation semantics are incompatible.

Constraints:
- Do not report regression confidence before the applicable minimum evidence exists.
- Do not silently combine incompatible contracts or evaluation profiles.
- Keep lifecycle transitions deterministic, inspectable, and idempotent.

Validation:
- Tests cover new capability warm-up, initial baselining, monitoring, ordinary release comparison, and incompatible-contract rebaselining.
- Repeated lifecycle evaluation produces the same state and window identities.
- Boundary tests prove pre-change and post-change windows do not overlap.

## Task 336: Trigger event-driven fast and slow signal detection

Type: Feature Task
Status: DONE
Requirement: R108

Goal:
Evaluate detection eligibility whenever final run evidence changes and refresh the prioritised signal backlog without a daemon or model call.

Requirements:
- Invoke a deterministic coordinator after final observation creation and after material quality or cost evidence enrichment.
- Run fast-loop and slow-loop comparisons only when their evidence thresholds and compatibility rules are satisfied.
- Create stable signal identities from capability and window evidence so retries cannot duplicate backlog items.
- Record safe detector failure evidence while preserving the authoritative workflow result.

Constraints:
- Observation and detection stay local and model-free.
- Do not create high-confidence signals from insufficient evidence.
- Retain R107 quality, cost, cache, latency, retry, tool, and guardrail metrics.

Validation:
- The fifth comparable observation enables the fast loop and the twentieth enables the slow loop.
- Repeated finalization or enrichment produces no duplicate signals.
- Injected detector failure leaves the workflow outcome unchanged and records a bounded operational event.

## Task 337: Queue one governed OS Learning Agent diagnosis per prioritised signal

Type: Feature Task
Status: DONE
Requirement: R108

Goal:
Convert a high-priority deterministic signal into one bounded Codex-native diagnostic work request without invoking a model automatically.

Requirements:
- Define an OS-learning diagnostic work packet containing the selected signal, capability identity, and read-only role boundary.
- Create at most one READY_FOR_CODEX request for each eligible signal and preserve idempotent linkage.
- Keep the request queued until claimed through the existing Codex-native workflow.
- Preserve separate explicit authorization for any Agents SDK or API-backed diagnosis.

Constraints:
- The OS Learning Agent remains read-only and cannot approve, edit, or change canonical workflow state.
- Signal queueing must not authorize implementation, external actions, model changes, prompt changes, or candidate promotion.
- Use the existing work-request and approval controller rather than a separate autonomous queue.

Validation:
- Repeated prioritisation creates exactly one linked diagnostic request.
- The request is assigned only to the OS Learning Agent and contains bounded safe identities.
- Controller tests prove no model call or canonical mutation occurs when the request is created.

## Task 338: Enforce capability and quality coverage for future additions

Type: Validation Task
Status: DONE
Requirement: R108

Goal:
Make omissions visible when future model-backed agents or modes are added and prevent quality-unmeasured candidates from being adopted.

Requirements:
- Add deterministic coverage validation for eligible registered agents and workflow modes.
- Allow deterministic features with no measurable workflow effect to declare not applicable with a reason.
- Report missing or incompatible eval evidence as a coverage state.
- Keep experiment adoption unavailable until minimum comparable quality and guardrail evidence exists.

Constraints:
- Coverage checks must not require external services or API calls.
- Do not classify missing evidence as success or as an efficiency improvement.
- Existing tutoring and OS Learning Agent responsibilities remain separate.

Validation:
- A synthetic unregistered model-backed role fails coverage validation.
- A justified not-applicable deterministic feature passes without creating telemetry.
- Experiments with missing or incompatible quality evidence remain inconclusive or rejected.

## Task 339: Verify and document the continuous capability-aware loop

Type: Validation Task
Status: DONE
Requirement: R108

Goal:
Prove the complete flow from registering a future capability through observation, baselining, regression detection, queued diagnosis, and post-change monitoring.

Requirements:
- Exercise a synthetic new agent or workflow capability through warm-up, baseline, compatible release change, material regression, signal prioritisation, and diagnostic queue creation.
- Verify post-change candidate monitoring can establish a new comparison baseline without erasing prior evidence.
- Document capability authoring, versioning, lifecycle states, failure recovery, queue behavior, and governance boundaries.

Constraints:
- Use deterministic fixtures only; no OpenAI API execution or external action is authorized.
- Retain successful, failed, and inconclusive learning evidence from R107.
- Avoid introducing a new dashboard or user-facing navigation surface.

Validation:
- End-to-end tests demonstrate the complete event-driven loop and idempotent replay.
- Focused R107 regression suites remain green.
- Documentation gives maintainers a concrete checklist for adding future agents, modes, and measurable features.

## Task 340: Define trustworthy Codex-native observation eligibility and provenance

Type: Feature Task
Status: DONE
Requirement: R109

Goal:
Define how governed Codex-native lifecycle evidence becomes one privacy-safe finalized system-learning observation without inventing provider telemetry.

Requirements:
- Map attributable request, claim, PM proposal, approval or auto-application, implementation evidence, and resolution events to stable run, role, mode, timing, outcome, and quality fields.
- Define strict eligibility, finalization, deduplication, compatibility, and provenance rules for current and historical events.
- Represent every unavailable token, cache, cost, model, reasoning, request-count, or tool-size field explicitly rather than estimating it.
- Register at least PM requirement-draft and PM task-plan Codex-native capabilities without changing their authority.

Constraints:
- Extend the R107–R108 observation and capability contracts rather than create a parallel metric store.
- Do not persist raw conversations, prompts, hidden reasoning, credentials, lease tokens, or unrelated project data.
- Telemetry derivation must remain deterministic, local, idempotent, and unable to change authoritative workflow outcomes.
- Do not invoke the OpenAI Agents SDK or any API-backed model.

Validation:
- Contract tests accept complete attributable lifecycle sequences and reject ambiguous, incomplete, cross-project, incompatible, duplicated, or privacy-unsafe sequences.
- Tests prove unavailable provider fields remain unavailable and lower coverage or confidence where required.
- Existing Agents SDK trace ingestion and legacy R107 records remain compatible.

## Task 341: Ingest representative Codex-native workflow observations

Type: Feature Task
Status: DONE
Requirement: R109

Goal:
Produce genuine finalized observations for representative Codex-native workflows from normal governed lifecycle evidence.

Requirements:
- Implement idempotent ingestion for eligible current and historical Codex-native lifecycle sequences.
- Build attributable cohorts for at least PM requirement-draft and PM task-plan capabilities.
- Keep genuine operational observations separate from fixtures, controlled replays, and generated comparison evidence.
- Expose coverage counts, rejected-event reasons, field availability, compatibility identity, and provenance without exposing private content.

Constraints:
- Do not label a lifecycle sequence as model-backed unless canonical evidence establishes the Codex role and mode.
- Do not fabricate missing timestamps, provider usage, quality scores, or successful outcomes.
- Repeated ingestion and interrupted retries must converge on the same finalized records.
- Do not alter canonical requirements, tasks, proposals, approvals, or implementation history while importing evidence.

Validation:
- At least five eligible comparable successful observations are available for each of two representative capabilities, or the capability remains honestly below threshold with a typed reason if canonical evidence is insufficient.
- Re-running ingestion produces no duplicate observations.
- Privacy, project-boundary, compatibility, failure-isolation, and historical-evidence tests pass.

## Task 342: Generate and inspect the first Codex-native fast-loop baselines

Type: Validation Task
Status: DONE
Requirement: R109

Goal:
Demonstrate evidence-qualified fast-loop baselines and operator-readable coverage for the selected genuine observation cohorts.

Requirements:
- Generate role-and-mode baselines only for capabilities meeting the five-observation compatibility and success threshold.
- Report median, p75, p90, success, latency, retry, model-call, token, cache, quality, guardrail, and cost metrics when available, with typed unavailable coverage otherwise.
- Expose baseline window identities, included run IDs, exclusions, sample sufficiency, and confidence.
- Demonstrate that insufficient, incompatible, or quality-unmeasured evidence cannot produce an overstated baseline or adoption claim.

Constraints:
- Do not mix controlled validation evidence with genuine operational cohorts.
- Do not interpret missing metrics as zero, success, or improvement.
- Preserve the existing fast-loop and slow-loop thresholds and compatibility semantics.

Validation:
- Read-only baseline tools return inspectable evidence for both qualified capabilities.
- Quantile, coverage, compatibility, and sample-threshold tests pass.
- An operator-readable proof artifact distinguishes measured metrics from unavailable fields and limitations.

## Task 343: Prove isolated signal and governed diagnosis routing

Type: Validation Task
Status: DONE
Requirement: R109

Goal:
Use sealed controlled evidence to prove deterministic regression detection and exactly-once routing to the read-only OS Learning Agent without contaminating genuine observations.

Requirements:
- Create an isolated validation namespace with a sealed baseline and candidate comparison representing one material compatible change.
- Generate one prioritised deterministic signal with attributable windows, magnitude, confidence, suspected contributors, impact, and priority.
- Queue exactly one typed READY_FOR_CODEX OS Learning diagnosis request and prove replay idempotency.
- Produce and validate one structured diagnosis that distinguishes observation from inference, ranks causal hypotheses, includes counter-evidence, and defines a falsifiable guarded experiment.

Constraints:
- Controlled data must be visibly labeled and excluded from genuine operational baselines and product outcome claims.
- Queueing must not invoke a model automatically, authorize implementation, or mutate canonical product truth.
- The OS Learning Agent remains read-only and separate from the tutoring Learning Agent.
- No API-billed execution is authorized.

Validation:
- End-to-end tests show one signal and one linked diagnosis request across repeated detection and queueing.
- Schema and tool-boundary tests validate the diagnosis and least-privilege evidence access.
- Failure injection leaves real workflow outcomes and genuine observations unchanged.

## Task 344: Evaluate one governed candidate and retain the learning

Type: Validation Task
Status: DONE
Requirement: R109

Goal:
Complete one isolated baseline-versus-candidate experiment decision using efficiency, quality, safety, comparability, and evidence thresholds, then retain and retrieve the result.

Requirements:
- Evaluate tokens per successful workflow, quality or eval score, guardrails, latency, retries, model calls, and cost wherever attributable, retaining explicit unavailable states elsewhere.
- Reject or keep inconclusive any candidate that lacks minimum comparable quality and safety evidence, even if an efficiency metric improves.
- Persist the accepted, rejected, or inconclusive result with scope, non-generalisation boundaries, confidence, originating signal, and experiment evidence.
- Retrieve the retained learning during a related follow-up diagnosis before proposing another experiment.

Constraints:
- The controlled candidate must not change production prompts, models, reasoning, context retrieval, tool permissions, role authority, or approval behavior.
- No candidate may be promoted automatically.
- Retain failed and inconclusive learning evidence as well as successful evidence.
- Keep experiment and learning identities stable across replay.

Validation:
- Experiment tests prove token reduction alone cannot pass adoption guardrails.
- Learning-store tests prove idempotent persistence, scoped retrieval, and preservation of rejected or inconclusive results.
- The proof artifact links signal, diagnosis, experiment, decision, and retained learning identities.

## Task 345: Verify continued monitoring and publish the operational proof

Type: Validation Task
Status: DONE
Requirement: R109

Goal:
Demonstrate post-experiment compatible regression detection and incompatible-change rebaselining, then document the reproducible operational workflow.

Requirements:
- Continue the isolated capability after the experiment and detect a subsequent compatible regression without erasing prior evidence.
- Demonstrate that an incompatible telemetry or eval-profile change enters rebaselining instead of comparing invalid windows.
- Document normal Codex-native ingestion, coverage interpretation, baseline readiness, controlled validation isolation, diagnosis handling, experiment governance, learning retrieval, and recovery behavior.
- Map every R109 acceptance statement to an automated test, inspectable artifact, or explicitly bounded unavailable provider-evidence state.

Constraints:
- Do not create a user-facing dashboard or materially change navigation or visual hierarchy.
- Do not invoke the OpenAI API, publish, deploy, or perform external actions.
- Do not claim slow-loop validation from fast-loop evidence.
- Preserve unrelated worktree changes and all existing governance boundaries.

Validation:
- Focused unit, integration, control-plane, privacy, authorization, system-learning, public-content, compilation, and regression checks pass.
- The operational proof is reproducible locally without API credentials or external services.
- Canonical reconciliation completes R109 only from typed implementation evidence covering Tasks 340–345.

## Task 346: Audit authoritative Codex-native telemetry sources

Type: Validation Task
Status: DONE
Requirement: R110

Goal:
Establish exactly which Codex-native efficiency, quality, and timing metrics are trustworthy before extending operational ingestion.

Requirements:
- Inspect only documented or controller-owned Codex-native lifecycle, host, run, and tool evidence available inside the approved local boundary.
- Classify every R110 metric as directly attributable, derivable from sealed attributable inputs, or unavailable, including its source, unit, timing semantics, compatibility identity, and privacy classification.
- Define phase boundaries for model or agent execution, deterministic controller work, queue waiting, and human or governance waiting where canonical events support them.
- Produce an inspectable capability report that records limitations without treating absence as zero or success.

Constraints:
- Do not invoke the OpenAI Agents SDK, make paid API calls, scrape private host traces, or infer provider usage from text length.
- Do not persist prompts, raw conversations, hidden reasoning, credentials, lease tokens, or unrelated project data.
- The audit is validation evidence and must not itself change workflow behavior or claim a metric is available without an attributable source.

Validation:
- Deterministic fixtures cover available, derivable, unavailable, malformed, cross-project, and privacy-unsafe sources.
- Every requested R110 metric appears exactly once in the capability classification.
- The report distinguishes host limitations from implementation gaps and is reproducible without external services.

## Task 347: Extend telemetry provenance and latency-phase contracts

Type: Feature Task
Status: DONE
Requirement: R110

Goal:
Represent trustworthy metric provenance, explicit availability, and non-overlapping workflow timing phases in the existing system-learning contracts.

Requirements:
- Add typed per-metric availability and provenance semantics compatible with existing R107–R109 observations.
- Represent attributable execution, controller, queue, and governance-wait duration fields without replacing total lifecycle latency.
- Version measurement semantics so incompatible old and enriched observations are not silently pooled.
- Preserve time-versioned pricing provenance and prevent cost calculation unless both usage and applicable pricing evidence exist.

Constraints:
- Extend the existing system-learning domain rather than creating a parallel telemetry store.
- Legacy observations remain readable with explicit compatibility behavior.
- Do not default unavailable metrics or timing phases to zero.
- Telemetry schema failure must remain non-authoritative to workflow outcomes.

Validation:
- Schema and migration tests cover legacy, enriched, partial, and incompatible observations.
- Timing tests prevent overlapping phases, negative durations, and unsupported phase inference.
- Cost tests require sealed usage and pricing provenance and reject incomplete inputs.

## Task 348: Ingest proven Codex-native metrics with failure isolation

Type: Feature Task
Status: DONE
Requirement: R110

Goal:
Enrich genuine Codex-native workflow observations from only the sources proven trustworthy by the capability audit.

Requirements:
- Add bounded adapters for each attributable or safely derivable source identified by Task 346.
- Populate metric provenance, compatibility version, and latency phases during idempotent lifecycle import or evidence enrichment.
- Keep unsupported fields explicitly unavailable with stable reasons.
- Expose safe coverage and rejection summaries without exposing private source payloads.

Constraints:
- Do not add an adapter for any source classified as unavailable or privacy-unsafe.
- Repeated import, enrichment, retry, or partial lifecycle processing must converge on the same record.
- Collection or detector failure cannot change proposal, approval, task, implementation, or resolution outcomes.
- Keep genuine operational evidence separate from controlled validation namespaces.

Validation:
- Integration tests prove deterministic attribution, deduplication, enrichment, compatibility filtering, privacy, and failure isolation.
- Malformed and conflicting source evidence is rejected with a bounded reason.
- Existing Agents SDK telemetry and R109 controlled-proof behavior remain compatible.

## Task 349: Qualify the first genuine task-plan comparison

Type: Validation Task
Status: DONE
Requirement: R110

Goal:
Determine from ordinary governed evidence whether PM task planning has reached the minimum comparable sample and whether any genuine operational signal is eligible.

Requirements:
- Refresh genuine Codex-native requirement-draft and task-plan observations after the authorized R110 lifecycle completes.
- Require at least ten comparable successful PM task-plan observations before evaluating a two-window fast-loop comparison for this proof.
- Generate updated baselines with sample counts, confidence, included and excluded observations, metric coverage, guardrail evidence, and latency-phase semantics.
- Run existing deterministic materiality and quality gates and report either an attributable genuine signal or an explicit no-qualifying-signal result.

Constraints:
- Do not create artificial production observations, relax sample thresholds, cherry-pick windows, or relabel controlled evidence as genuine.
- Do not queue a diagnosis when no evidence-qualified signal exists.
- A lower latency or token value cannot qualify if quality, guardrail, compatibility, or minimum-evidence requirements fail.
- No optimisation candidate is implemented by this task.

Validation:
- Tests cover nine-run insufficiency, ten-run eligibility, incompatible measurements, missing quality evidence, no-material-change, and qualifying-regression cases.
- Repeated refresh and comparison produce stable records and no duplicate signals or diagnosis requests.
- Operator-readable output explains exactly why diagnosis is eligible or ineligible.

## Task 350: Verify and document trustworthy telemetry boundaries

Type: Validation Task
Status: DONE
Requirement: R110

Goal:
Prove R110 improves operational evidence without weakening privacy, compatibility, quality, safety, billing, or governance boundaries.

Requirements:
- Map every R110 acceptance statement to automated tests, inspectable operational evidence, or an explicit authoritative unavailable-state conclusion.
- Document telemetry source classifications, measurement semantics, latency phases, compatibility and rebaselining behavior, cost limitations, recovery behavior, and diagnosis eligibility.
- Run focused system-learning, controller, Codex bridge, privacy, authorization, and regression verification.
- Report any genuine signal as pending governed read-only diagnosis rather than as an approved optimisation.

Constraints:
- Do not invoke the OpenAI API, publish, deploy, perform external actions, or auto-promote an optimisation.
- Do not change the human-facing Learning Agent or expand the OS Learning Agent beyond read-only diagnosis.
- Preserve unrelated worktree changes and record completion only from typed implementation evidence for Tasks 346–350.

Validation:
- Focused unit and integration suites, compilation, public-content policy, Markdown freshness, and diff checks pass.
- Normal verification works without API credentials or external services.
- The final proof clearly distinguishes measured metrics, derivable metrics, unavailable metrics, implementation gaps, host limitations, and any future governed next action.

## Task 351: Audit attributable operational quality sources

Type: Validation Task
Status: DONE
Requirement: R111

Goal:
Prove which exact retained Codex-native PM artifacts and deterministic contracts can support trustworthy requirement-draft and task-plan quality evidence.

Requirements:
- Map exact PM proposal and task-plan artifacts, deterministic preflight and guardrail findings, controller outcomes, and relevant R100 behavioral evaluation contracts to attributable, derivable, incompatible, or unavailable quality dimensions.
- Define the artifact identity, required inputs, privacy classification, workflow-mode semantics, and compatibility rule for each candidate dimension.
- Produce a reproducible capability report that distinguishes governance validity from quality and identifies which historical observations are safely backfillable.

Constraints:
- Approval, auto-application, task completion, or absence of rejection cannot alone produce a numeric quality score.
- Do not invoke a model judge, OpenAI Agents SDK, paid API execution, or broad unrelated project reads.
- Do not persist raw chat, prompts, hidden reasoning, credentials, lease tokens, or private source payloads.

Validation:
- Fixtures cover exact, missing, malformed, ambiguous, adversarial, cross-project, and semantically incompatible artifacts.
- Every candidate quality dimension appears exactly once in the capability classification.
- The audit proves compatibility with any reused R100 rubric dimension rather than assuming it.

## Task 352: Define versioned PM quality profiles and evaluator contracts

Type: Feature Task
Status: DONE
Requirement: R111

Goal:
Represent deterministic workflow-specific quality semantics, provenance, thresholds, and missing-evidence behavior without replacing human product judgment.

Requirements:
- Create versioned quality profiles for PM requirement_draft and PM task_plan with explicit dimensions, scoring rules, weights where applicable, pass thresholds, quality guardrails, safety guardrails, and minimum evidence.
- Return attributable quality score, eval result, guardrail result, profile identity, artifact identity, deterministic input fingerprint, and evaluation timestamp only when each field's evidence is complete.
- Bind profile semantic changes to a new compatibility version and rebaseline requirement.

Constraints:
- Extend existing R107–R110 system-learning contracts instead of creating a parallel authority.
- Missing, incompatible, or incomplete evidence remains unavailable and is never defaulted to zero, pass, or failure.
- Deterministic scoring must not claim to assess subjective dimensions that require unavailable human or model judgment.

Validation:
- Schema and evaluator tests cover valid, partial, incompatible, adversarial, threshold-edge, and profile-version cases.
- Calibration fixtures demonstrate semantic agreement with compatible R100 cases and explicit exclusion of incompatible dimensions.
- Repeated evaluation of the same artifact and profile is deterministic and provenance-stable.

## Task 353: Enrich operational observations from exact quality artifacts

Type: Feature Task
Status: DONE
Requirement: R111

Goal:
Attach quality evidence idempotently to genuine Codex-native PM observations using only exact compatible retained artifacts.

Requirements:
- Add bounded adapters that resolve each observation to its exact retained requirement-draft or task-plan artifact and compatible profile.
- Backfill historical observations only when exact artifact identity and complete deterministic inputs are present; retain stable unavailable reasons otherwise.
- Persist safe profile and artifact provenance, compatibility identity, and per-field availability while keeping operational and controlled-validation namespaces isolated.

Constraints:
- Do not infer artifact content from summaries, approvals, timestamps alone, or unrelated history.
- Enrichment failure cannot change proposal, approval, task, queue, implementation, or workflow outcomes.
- Do not silently pool observations from different profile or measurement semantics.

Validation:
- Integration tests prove attribution, cross-project rejection, idempotency, conflict handling, partial evidence, compatibility filtering, namespace isolation, privacy, and failure isolation.
- Repeated enrichment converges on the same observation without duplicate evidence.
- Legacy observations remain readable and unsupported backfill remains explicitly unavailable.

## Task 354: Qualify the first quality-controlled operational comparison

Type: Validation Task
Status: DONE
Requirement: R111

Goal:
Determine whether genuine PM task-plan evidence now supports a valid efficiency-and-quality comparison and an evidence-qualified system-learning signal.

Requirements:
- Refresh genuine PM requirement-draft and task-plan observations after quality enrichment and report inclusion, exclusion, profile, and evidence coverage.
- Require at least ten compatible task-plan observations with complete quality, eval, and guardrail evidence before comparing five-run baseline and candidate windows.
- Run the existing deterministic materiality, quality, safety, compatibility, and minimum-evidence gates; report an attributable signal or an explicit no-qualifying-signal result.
- If and only if a genuine signal qualifies, queue at most one read-only OS Learning diagnosis request through the governed Codex-native workflow.

Constraints:
- Do not fabricate production observations, lower evidence thresholds, cherry-pick windows, or treat reduced tokens or latency alone as success.
- No optimisation candidate, prompt, model, context, tool permission, or workflow change is implemented by this task.
- Do not queue a diagnosis when quality or other required evidence is unavailable or fails.

Validation:
- Tests cover nine-run insufficiency, ten-run eligibility, missing quality, incompatible profiles, guardrail failure, quality regression, no material change, qualifying regression, and idempotent diagnosis queueing.
- Repeated refresh and comparison yield stable records and no duplicate signals or requests.
- Operator-readable output explains the exact eligibility or ineligibility reason.

## Task 355: Verify and document the attributable quality boundary

Type: Validation Task
Status: DONE
Requirement: R111

Goal:
Prove R111 enables trustworthy quality-controlled learning without weakening privacy, safety, governance, billing, or role boundaries.

Requirements:
- Map every R111 acceptance statement to automated tests, inspectable operational evidence, or an explicit authoritative unavailable-state conclusion.
- Document quality sources, profiles, dimensions, scoring limitations, provenance, backfill rules, compatibility and rebaselining behavior, operational coverage, and diagnosis eligibility.
- Run focused system-learning, PM proposal, controller, Codex bridge, privacy, authorization, and regression verification.

Constraints:
- Normal verification must require no API credentials, external services, model judge, deployment, publication, or external action.
- Keep the OS Learning Agent read-only and separate from the tutoring Learning Agent.
- Preserve unrelated worktree changes and record completion only through typed implementation evidence for Tasks 351–355.

Validation:
- Focused unit and integration suites, compilation, public-content policy, Markdown freshness, and diff checks pass.
- The final proof distinguishes quality measurement from governance validity and lists every unavailable dimension honestly.
- Any genuine signal remains pending governed read-only diagnosis rather than becoming an approved optimisation.

## Task 356: Validate Codex telemetry source contracts and privacy boundaries

Type: Validation Task
Status: DONE
Requirement: R112

Goal:
Establish the exact supported and experimental source contracts R112 may use before importing telemetry.

Requirements:
- Inventory the Codex OTel events and host-local session/runtime record versions actually available to the implementation environment.
- Map every requested metric to source, evidence class, unit, semantics, stability, privacy classification, schema/version fingerprint, and explicit limitation or unavailable state.
- Define allowed numeric/identity metadata, forbidden textual content, deterministic correlation keys, confidence rules, duplicate identity, staleness policy, and incompatible-schema quarantine behavior.

Constraints:
- Do not store raw prompts, raw conversation content, hidden reasoning, or broad raw tool output.
- Do not heuristically interpret unknown event types or infer missing values as zero.
- Do not invoke Agents SDK or paid API execution.

Validation:
- A versioned capability/source matrix identifies supported, experimental, derived, and unavailable metrics without ambiguity.
- Representative fixtures or documented source samples establish reproducible schema fingerprints and safe-field allowlists.
- Unsafe or unsupported local records produce an explicit documented rejection path rather than an assumed adapter.

## Task 357: Ingest privacy-safe Codex OpenTelemetry evidence

Type: Feature Task
Status: DONE
Requirement: R112

Goal:
Normalize supported Codex OTel activity into private, attributable telemetry linked to system-learning evidence.

Requirements:
- Ingest supported workflow/session identity, safe turn boundaries, MCP server/tool identity, approvals, executions, outcomes/result metadata, timestamps, sequencing, and diagnostically useful sandbox/network metadata where present.
- Preserve source provenance, adapter/schema version, original event identity, evidence class, privacy class, and units on normalized records.
- Make ingestion idempotent and retain missing fields as unavailable.

Constraints:
- Apply an explicit safe-field allowlist; omit prompt and broad tool-result bodies even when sources contain them.
- OTel ingestion failure must not fail or alter the canonical product workflow.
- Canonical workflow outcomes remain authoritative over telemetry.

Validation:
- Supported fixtures create attributable linked telemetry with correct sequencing and named MCP/tool activity.
- Duplicate events do not create duplicate evidence.
- Malformed, missing-field, stale, and cross-project fixtures fail safely or remain quarantined as specified.

## Task 358: Implement the fail-closed experimental local-session adapter

Type: Feature Task
Status: DONE
Requirement: R112

Goal:
Use host-local Codex records only when their numeric metadata can be imported safely and version-specifically.

Requirements:
- Import only validated numeric usage/context/model/reasoning/cache/session/turn metadata exposed by an approved schema fingerprint.
- Label every imported field experimental with source provenance, adapter version, schema fingerprint, stability, unit, and limitations.
- Support independent disablement and quarantine incompatible or changed schemas; if Task 356 finds no safe usable schema, implement the documented unavailable/rejection capability instead.

Constraints:
- Never represent the adapter as an official stable Codex API.
- Never parse hidden reasoning or retain raw conversation/prompt/tool content.
- Never infer unknown fields, event meanings, or missing values.

Validation:
- Compatible fixtures import only allowlisted numeric and identity metadata.
- Unknown versions, incompatible shapes, malformed records, and disabled-adapter operation produce no baseline-eligible experimental evidence.
- Schema changes invalidate or quarantine affected observations without affecting product workflow execution.

## Task 359: Correlate Codex telemetry with canonical workflow identity

Type: Feature Task
Status: DONE
Requirement: R112

Goal:
Associate telemetry with the correct AI Builder OS project and workflow only when correlation evidence is trustworthy.

Requirements:
- Prefer exact work-request, project, requirement, proposal/revision, MCP request, trace, session, thread, or other stable identifiers.
- Record correlation method, confidence, participating keys, and adapter/schema versions.
- Keep ambiguous telemetry uncorrelated or explicitly confidence-labelled according to the validated contract.

Constraints:
- Do not join solely on approximate timestamp proximity.
- Reject cross-project identity conflicts and preserve canonical workflow outcomes as the source of truth.
- Correlation failure must not mutate or block canonical workflow state.

Validation:
- Exact-key fixtures correlate to the intended project, requirement, and workflow.
- Ambiguous, stale, timestamp-only, and cross-project fixtures remain uncorrelated or quarantined.
- Reprocessing produces the same correlation result without duplication.

## Task 360: Expose metric-level Codex telemetry capabilities

Type: Feature Task
Status: DONE
Requirement: R112

Goal:
Make the trustworthiness and availability of every Codex-native metric inspectable by operators and the OS Learning Agent.

Requirements:
- Extend the Codex telemetry capability report with source, evidence class, stability, semantics, privacy classification, adapter/schema version, unit, limitations, and current availability per metric.
- Visibly distinguish attributable, derived, experimental, and unavailable evidence.
- Expose adapter enabled/disabled and incompatible/quarantined states without leaking private content.

Constraints:
- Do not convert experimental or derived evidence into attributable evidence through presentation.
- Do not display unavailable metrics as zero.
- Keep capability reporting read-only and privacy-safe.

Validation:
- Capability-report fixtures show correct classes and limitations for supported, experimental, disabled, incompatible, and unavailable states.
- Operators can determine whether each metric is baseline-eligible and why.
- No raw telemetry content appears in the report.

## Task 361: Integrate Codex telemetry without coupling product success to adapters

Type: Feature Task
Status: DONE
Requirement: R112

Goal:
Connect supported evidence to the System Learning Loop while preserving partial evidence and workflow isolation.

Requirements:
- Link normalized telemetry to EfficiencyRunRecord or typed companion records without flattening source semantics.
- Populate only evidence-supported fields and preserve unknown provider/host metrics as unavailable.
- Ensure adapter errors, disabled sources, quarantine, partial ingestion, and late evidence cannot fail or retroactively redefine canonical workflow outcomes.

Constraints:
- Do not mix namespaces, projects, capabilities, adapter versions, or incompatible evidence in baselines.
- Do not make telemetry availability a precondition for successful product workflow completion.
- Do not authorize optimisation, context architecture, model changes, or paid execution.

Validation:
- Representative Codex-native workflow evidence carries attributable MCP/tool activity and any safely supported metrics into the learning store.
- Partial evidence remains queryable without fabricated completeness.
- Adapter failures are observable but leave canonical workflow outcomes and product operations unchanged.

## Task 362: Verify R112 with adversarial and representative Codex-native evidence

Type: Validation Task
Status: DONE
Requirement: R112

Goal:
Demonstrate that R112 measurably enriches the dominant runtime without privacy leakage, evidence inflation, or workflow fragility.

Requirements:
- Run focused unit/integration coverage for malformed, missing, incompatible, duplicate, cross-project, stale, disabled, and privacy-sensitive telemetry.
- Exercise at least one representative Codex-native workflow evidence path and inspect its capability report, correlation, normalized records, and canonical outcome authority.
- Document supported metrics, experimental metrics, unavailable metrics, source limitations, adapter controls, schema migration/quarantine behavior, and operator diagnostics.

Constraints:
- Use operational or privacy-safe fixture evidence without copying raw prompts or broad tool output into durable learning storage.
- Report provider metrics only when the source supplies them.
- Do not invoke paid Agents SDK/API execution or external publication.

Validation:
- All focused telemetry and existing system-learning/controller regressions pass proportionately.
- The representative path proves named MCP/tool attribution where supported and explicit unavailable states elsewhere.
- A privacy inspection confirms forbidden content is absent and adapter failure cannot fail the product workflow.

## Task 363: Define the active-context attribution contract

Type: Validation Task
Status: DONE
Requirement: R113

Goal:
Define a versioned context-contribution contract that distinguishes complete prompt measurement from partial OS-controlled evidence.

Requirements:
- Represent global, role, mode, runtime, requirements, tasks, memory, rules, active-workflow, session, tool-result, specialist-result, and other categories.
- Carry unit, value, source, evidence class, adapter/schema version, completeness boundary, workflow identity, and limitations per contribution.
- Define aggregation, compatibility, duplicate identity, missing-value, and baseline-comparison rules.

Constraints:
- The contract stores privacy-safe sizes, hashes, categories, and identities rather than source content.
- Character and byte counts remain distinct from token counts.
- Unknown host-managed prompt composition remains explicitly unavailable.

Validation:
- Contract tests reject unit conflation, negative sizes, incompatible aggregation, duplicate conflicts, and content-bearing payloads.
- A capability matrix identifies exact, partial, experimental, and unavailable context evidence.
- Existing context records remain readable or receive an explicit compatible migration path.

## Task 364: Correct SDK project-context attribution

Type: Feature Task
Status: DONE
Requirement: R113

Goal:
Populate trustworthy SDK project-context attribution whenever project context is introduced into a model call.

Requirements:
- Trace SDK prompt construction to the point where project context, requirements, tasks, memory, rules, workflow state, runtime instructions, and session context are assembled.
- Record supported child-category contributions with explicit units and provenance on model-call trace events and resulting efficiency records.
- Preserve context contribution identity across retries and final run persistence.

Constraints:
- Provider-reported token units and locally measured character or byte units remain separate.
- Missing project context is unavailable rather than an inferred zero.
- Existing SDK execution and approval behavior remains unchanged.

Validation:
- Representative SDK fixtures with supplied project context produce non-empty attributed categories.
- Absent context remains unavailable and is never zero-filled as measured evidence.
- Retries, failures, and completed runs preserve consistent source identities without duplicating contributions.

## Task 365: Instrument OS-controlled Codex context contributions

Type: Feature Task
Status: DONE
Requirement: R113

Goal:
Measure known instruction, work-packet, and canonical-artifact contributions at the AI Builder OS side of the Codex boundary.

Requirements:
- Measure role/mode instruction files, runtime instructions, bounded work packets, requirements, tasks, memory, rules, active-workflow artifacts, and specialist results where the OS supplies them.
- Associate contributions with exact project, role, mode, request, requirement, proposal, trace, or session identities when available.
- Persist typed partial-evidence records with adapter and contract versions.

Constraints:
- Measurements describe OS-controlled contributions, not the complete Codex model prompt.
- Only privacy-safe sizes, hashes, bounded artifact identities, and provenance enter the learning store.
- Instrumentation remains optional and cannot block canonical workflow completion.

Validation:
- Representative Codex-native fixtures produce category-level character or byte contributions with exact provenance.
- Unknown host/session prompt material remains unavailable and the completeness boundary states partial OS contribution.
- Instrumentation errors are observable while canonical product operations still succeed.

## Task 366: Measure named MCP tool-result contributions

Type: Feature Task
Status: DONE
Requirement: R113

Goal:
Attribute privacy-safe result sizes to named AI Builder OS MCP calls used by Codex-native workflows.

Requirements:
- Measure result bytes or characters at the MCP serialization boundary before host delivery.
- Link named server/tool, workflow identity, outcome, truncation state, source event, and context category to the contribution record.
- Aggregate repeated tool contributions without losing per-call provenance or fabricating model-visible prompt inclusion.

Constraints:
- Result bodies and sensitive arguments stay outside durable efficiency storage.
- Measured result units and truncation semantics are explicit.
- Tool execution success remains independent from telemetry persistence.

Validation:
- Representative calls attribute named tools and exact result sizes without retaining result content.
- Repeated, truncated, failed, missing, cross-project, and uncorrelated calls preserve correct semantics.
- Telemetry failure leaves the MCP response and canonical workflow outcome unchanged.

## Task 367: Expose comparable context-composition diagnostics

Type: Feature Task
Status: DONE
Requirement: R113

Goal:
Let operators and the read-only OS Learning Agent compare context composition between compatible baseline and candidate runs.

Requirements:
- Extend context inspection and capability reporting with category-level contributions, evidence classes, units, completeness, source identities, and limitations.
- Provide deterministic compatible-window aggregation and change calculations for context composition.
- Keep diagnostic tools least-privilege and content-free.

Constraints:
- Read surfaces retain units and provenance for every value.
- Incompatible units, contracts, adapters, namespaces, projects, roles, and modes are never pooled.
- Unknown host-managed context is visible as unavailable rather than omitted or zero.

Validation:
- Read-only fixtures compare compatible baseline and candidate context categories with correct changes.
- Mixed-unit, mixed-version, cross-project, and incomplete windows fail closed with inspectable reasons.
- The OS Learning Agent can identify which measured categories contributed to growth while seeing unknown host context as unavailable.

## Task 368: Verify context attribution and privacy boundaries

Type: Validation Task
Status: DONE
Requirement: R113

Goal:
Demonstrate trustworthy context attribution across SDK and Codex-native paths without privacy leakage or evidence inflation.

Requirements:
- Cover supplied and missing context, every required category, unit/provenance validation, malformed and incompatible records, retries, duplicates, stale and cross-project identities, truncated tool results, and disabled instrumentation.
- Exercise representative SDK and Codex-native workflow evidence paths through persistence and read-only comparison.
- Document evidence classes, completeness boundaries, units, unavailable host context, privacy treatment, operator diagnostics, and migration/version behavior.

Constraints:
- Verification uses privacy-safe fixtures and normal Codex-native execution without paid Agents SDK runs.
- Public and private content boundaries remain enforced.
- Attribution work does not implement any context reduction, retrieval, prompt, model, or tool-visibility optimisation.

Validation:
- Focused context, telemetry, SDK, controller, and diagnostic regression suites pass proportionately.
- Privacy inspection confirms source content is absent from efficiency storage and result-size evidence is attributable.
- Representative comparisons expose measured category growth without claiming complete host prompt visibility or implementing an optimisation.

## Task 369: Define operational diagnosis work identity

Type: Validation Task
Status: DONE
Requirement: R114

Goal:
Define a versioned immutable work contract for queued OS-learning diagnosis and its structured result lineage.

Requirements:
- Carry signal ID, capability ID, namespace, cadence, priority, risk, baseline run IDs, comparison run IDs, originating request identity, and structured diagnosis identity.
- Define valid lifecycle states for pending, claimed, completed, dismissed, failed, and stale work.
- Make duplicate identity and state-transition rules deterministic.

Constraints:
- The work contract is operational state and cannot grant code-editing or approval authority.
- Missing lineage values remain unavailable rather than inferred.
- Existing queued diagnosis records remain readable or receive an explicit migration path.

Validation:
- Contract tests reject identity conflicts, invalid transitions, missing immutable signal identity, and cross-project lineage.
- A compatibility fixture proves existing R107–R113 diagnosis requests remain readable.
- The contract contains no raw prompts, tool output, or hidden reasoning.

## Task 370: Prioritise diagnosis work in standard next-action surfaces

Type: Feature Task
Status: DONE
Requirement: R114

Goal:
Surface the highest-value actionable OS-learning diagnosis in normal deterministic Codex-native status and next-action routing.

Requirements:
- Rank ready diagnosis work using stored signal priority, impact, confidence, frequency, effort, and risk evidence.
- Expose the exact selected signal, capability, namespace, cadence, request identity, and bounded reason for its priority.
- Keep repeated status reads idempotent and avoid creating duplicate work requests.

Constraints:
- Selection occurs deterministically before any LLM invocation.
- Diagnosis work does not pre-empt blocking approvals or active governed delivery incorrectly.
- Unavailable ranking inputs cannot be fabricated.

Validation:
- Fixtures prove high-priority diagnosis work appears in standard next-action/status.
- Repeated reads return the same immutable request and do not duplicate queue entries.
- Blocking approval, active implementation, low-priority, stale, and incompatible cases follow deterministic precedence.

## Task 371: Support the normal diagnosis claim and resolution lifecycle

Type: Feature Task
Status: DONE
Requirement: R114

Goal:
Let a normal Codex operator claim and resolve read-only OS Learning Agent work without direct storage intervention.

Requirements:
- Return a bounded OS Learning Agent packet containing the exact signal and permitted diagnostic read identities.
- Resolve completed work only with a valid structured diagnosis identity bound to the originating request and signal.
- Retain claim expiry, retry, failure, and idempotent terminal semantics through existing queue primitives.

Constraints:
- The OS Learning Agent remains read-only and cannot acquire an implementation lease.
- No Agents SDK/API execution is invoked.
- Queue resolution cannot mutate the signal, experiment, code, or approval state.

Validation:
- An end-to-end fixture claims and resolves a queued diagnosis through public controller tools.
- Wrong signal, namespace, capability, request, or diagnosis identities fail closed.
- Expiry, duplicate resolution, failure, and retry behavior preserve existing queue guarantees.

## Task 372: Add reasoned diagnosis dismissal and deduplication

Type: Feature Task
Status: DONE
Requirement: R114

Goal:
Allow explicitly low-value or obsolete diagnosis work to be dismissed without losing auditability or recreating duplicate work.

Requirements:
- Require a bounded non-empty rationale and actor for dismissal.
- Persist immutable dismissal evidence linked to signal, capability, namespace, and request.
- Prevent detector or status replay from recreating work for the same immutable signal unless a new compatible signal identity exists.

Constraints:
- Dismissal does not mark a signal false, delete evidence, or approve an optimisation.
- Only eligible uncompleted diagnosis work can be dismissed.
- Rationale storage remains privacy-safe and length-bounded.

Validation:
- Tests cover valid dismissal, empty rationale, duplicate dismissal, completed work, cross-project identity, and later distinct signals.
- Repeated detection/status reads do not recreate dismissed immutable work.
- History and operational inspection expose dismissal without exposing private evidence content.

## Task 373: Route structured diagnoses to the governed next role

Type: Feature Task
Status: DONE
Requirement: R114

Goal:
Surface the appropriate governed next role after a completed diagnosis while preserving exact evidence lineage.

Requirements:
- Validate structured diagnosis identity and recommended next role against the read-only diagnosis schema.
- Map low, medium, and structural change risk to existing governed PM, Architect, Engineer, QA, and Product Director boundaries.
- Expose signal-to-diagnosis lineage and the next governed action in deterministic status surfaces.

Constraints:
- A diagnosis cannot directly edit code, create implementation evidence, approve its own experiment, or bypass PM/Architect review.
- Unknown or structurally risky recommendations fail closed to human/architectural review.
- Routing remains advisory until the existing governed role accepts work.

Validation:
- Fixtures cover low, medium, structural, unknown, malformed, stale, and conflicting recommendations.
- No diagnosis path can acquire implementation authority or mark a candidate adopted.
- Status displays the exact diagnosis and originating signal identities with the governed next role.

## Task 374: Verify the operational diagnosis loop and authority boundaries

Type: Validation Task
Status: DONE
Requirement: R114

Goal:
Demonstrate queue-to-diagnosis-to-governed-routing operation through normal Codex-native tools without self-modification.

Requirements:
- Exercise detect or seed, queue, prioritise, claim, read-only diagnose, resolve, dismiss, deduplicate, and next-role routing paths.
- Cover malformed, missing, duplicate, stale, cross-project, expired, failed, and incompatible work.
- Document the operator lifecycle, identities, priority semantics, dismissal, recovery, and approval boundaries.

Constraints:
- Use privacy-safe fixture or controlled evidence and no paid API execution.
- Verification cannot implement or approve an optimisation candidate.
- Existing human-facing Learning Agent behavior remains unchanged.

Validation:
- Focused controller, queue, system-learning, OS Learning Agent, and Codex bridge suites pass.
- A representative normal operator flow completes without database or file intervention.
- Evidence proves repeated status is idempotent and diagnostic work cannot edit code or self-approve.

## Task 375: Render and approve the executor-wait Control Panel mockup

Type: Validation Task
Status: DONE
Requirement: R118

Goal:
Produce a rendered prototype of the R118 operator experience before application implementation begins.

Requirements:
- Cover every affected Control Panel route and state, including normal execution, Waiting for Codex, primary-window exhaustion, secondary-window exhaustion, missing reset data, App Server recovery trouble, safe Retry now, resumed execution, genuine failure, and secondary diagnostics.
- Show concise project, requirement, reason, quota-window usage, expected reset, last attempt, next eligibility check, attempt count, automatic-continuation reassurance, and reset-credit information-only behavior.
- Render representative desktop and mobile layouts, not only a landing or overview frame.
- Create a functionality-preservation map linking each approved R118 behavior and relevant existing implementation-run behavior to its intended mockup location.
- Present the rendered mockup to the Product Director and obtain explicit approval before any application-surface implementation.

Constraints:
- The mockup must remain operational and concise rather than exposing raw stderr, traces, protocol data, or long Codex logs.
- Do not remove existing run progress, terminal outcomes, locking explanations, or inspection access merely because the mockup simplifies presentation.
- Mockup or artifact approval is not permission to install launchd services, consume reset credits, use an API-backed agent, deploy, or publish.

Validation:
- Rendered artifacts cover the listed routes and states at desktop and mobile sizes.
- The functionality-preservation map has no silent omissions of approved or existing behavior.
- The Product Director explicitly approves the rendered mockup before any later production UI task starts.

## Task 376: Define controller-owned executor-wait state and authorization continuity

Type: Feature Task
Status: DONE
Requirement: R118

Goal:
Establish one authoritative, backward-compatible runtime model and transition contract for non-terminal executor waiting.

Requirements:
- Add WAITING_FOR_EXECUTOR and typed CODEX_USAGE_LIMIT to implementation runtime state without changing requirement, task, or CodexWorkRequest status semantics.
- Resolve legacy ImplementationRun versus controller implementation-claim authority without introducing a third run model; link project, requirement, queue, controller run, task, authorization, and source-hash identities.
- Define atomic controller transitions for availability observation, enter wait, acquire/adopt resume attempt, return to running, and terminal outcome under existing project locks and atomic persistence.
- Support waits longer than the current lease while retaining sealed authorization lineage, never persisting lease tokens, never reusing expired leases, and reacquiring bounded attempt authority only after eligibility and stale-state validation.
- Migrate older run records with safe defaults while preserving completed and failed history.

Constraints:
- WAITING_FOR_EXECUTOR is non-terminal and survives reconciliation and restart.
- Never hold the project lock during App Server calls or Codex execution.
- Do not create an independent queue, scheduler lock store, or product authorization path.
- Unknown or unsafe canonical-state drift must stop through existing workflow boundaries.

Validation:
- Unit tests cover backward-compatible loading, allowed and rejected transitions, long-wait authorization continuity, stale authorization/hash rejection, atomic compare-and-swap behavior, and secret non-persistence.
- Existing completed, failed, queue, claim, and reconciliation behavior remains compatible.

## Task 377: Integrate supported Codex availability and CLI lifecycle

Type: Feature Task
Status: DONE
Requirement: R118

Goal:
Provide a bounded local client that resolves one standalone Codex CLI, manages App Server health, and returns structured executor availability.

Requirements:
- Resolve a configured managed override first, then PATH or known standalone installation; use the same executable for App Server operations and codex exec.
- Use supported daemon version/start/restart and local app-server proxy protocol initialization to call account/rateLimits/read.
- Parse primary and secondary windows, used percentages, durations, reset timestamps, reached-limit type, plan type, and reset-credit existence where available into typed private runtime state.
- Evaluate every applicable blocking window and select retry eligibility after the latest blocking reset plus a safety buffer.
- Capability-check CLI/App Server versions and recover boundedly from stopped daemon, stale socket, malformed data, unavailable fields, and version drift.

Constraints:
- Do not hard-code ChatGPT or VS Code private bundle paths, connect directly to private sockets, scrape UI, call private ChatGPT web APIs, enable remote transport, or auto-update Codex.
- Treat protocol output as untrusted local dependency data; validate types, ranges, timestamps, enums, and message sizes.
- Never persist account identifiers, credentials, auth material, raw protocol dumps, or reset-credit secrets.

Validation:
- Mocked protocol and process tests cover healthy reads, startup/restart, stale daemon state, malformed/missing data, version drift, primary/secondary/both-window exhaustion, latest-reset selection, and no-reset fallback inputs.
- Executable-resolution tests prove the same standalone CLI is used for App Server and codex exec.

## Task 378: Build deterministic execution supervision and failure classification

Type: Feature Task
Status: DONE
Requirement: R118

Goal:
Supervise already-authorized execution without product reasoning, duplicate launches, or unsafe retry loops.

Requirements:
- Discover persisted waiting runs after supervisor restart, compare retry eligibility, refresh App Server availability, and atomically acquire or adopt one eligible execution attempt.
- Check availability before substantive launch; known exhaustion enters or remains waiting without launching Codex.
- Classify exits deterministically as temporary usage/resource limit, genuine implementation failure, or safe unknown using structured signals, machine-readable output, bounded known signatures, then unknown.
- Make actual Codex usage rejection authoritative over optimistic App Server state, refresh availability, update retry metadata, and avoid tight loops.
- Use reset timestamps when usable and persisted bounded fallback backoff with jitter and ceiling otherwise.
- Record concise operational continuity events for checks, waiting, recovery, eligibility, attempts, repeated limit, resume, and terminal outcome.

Constraints:
- The supervisor must not prioritize, invent scope/tasks, bypass gates, select providers, consume reset credits, or use an LLM for failure classification.
- Enforce one active execution per project and one active attempt per governed work through existing coordination and idempotency mechanisms.
- Use attempt identity plus process-start evidence or heartbeat; PID existence alone is insufficient.
- Unknown failures must surface terminally rather than retry indefinitely.

Validation:
- Tests cover RUNNING to WAITING_FOR_EXECUTOR and back, optimistic-state override, bounded fallback, duplicate wakeups, concurrent supervisors, manual retry races, orphan adoption, PID reuse, crash/restart recovery, genuine failure, unknown failure, and bounded event/error retention.

## Task 379: Package the per-user macOS supervisor service

Type: Feature Task
Status: DONE
Requirement: R118

Goal:
Provide supported per-user launchd packaging so supervision can survive Terminal closure and Mac login/restart.

Requirements:
- Add a per-user LaunchAgent configuration and deterministic install, uninstall, status, and validation guidance using resolved repository/runtime/executable paths.
- Configure appropriate automatic start and restart behavior while allowing the supervisor to own bounded App Server recovery and Codex child attempts.
- Write bounded, rotated, redacted diagnostic logs in a private runtime location and document operational troubleshooting.
- Keep configuration portable where possible and machine-specific paths in private runtime or generated local configuration.

Constraints:
- Do not install, load, unload, or otherwise activate the LaunchAgent without a separately authorized operator/system action.
- Do not create a root LaunchDaemon or separately launchd-own the Codex App Server.
- Run with a minimal inherited environment and restrictive runtime/log permissions.
- Do not put machine-specific private paths, credentials, or operational snapshots in public product files.

Validation:
- Deterministic validation confirms generated plist structure, user scope, resolved paths, RunAtLoad/restart behavior, environment minimization, private logs, and bounded rotation.
- A controlled process-lifecycle test demonstrates supervisor recovery semantics without requiring actual Mac reboot in automated tests.
- Operator documentation distinguishes implementation of packaging from the separate installation/activation action.

## Task 380: Resume Codex from fresh canonical and repository state

Type: Feature Task
Status: DONE
Requirement: R118

Goal:
Ensure every resumed Codex execution safely reconstructs current work and continues only incomplete tasks.

Requirements:
- Build the fresh resume prompt from AGENTS.md, the workflow contract, current requirement and tasks, memory/rules, relevant implementation history, repository state, git status, recent relevant changes, completed evidence, and remaining work.
- Revalidate project identity, requirement/task source hashes, active status, approval lineage, mockup gate, repository boundary, and execution coordination immediately before launch.
- Explicitly instruct Codex to preserve verified work, determine what is already complete, continue only remaining work, and avoid relying on a prior thread or conversation ID.
- Ensure a resumed attempt can acquire the appropriate bounded controller implementation authority without exposing or persisting lease secrets.

Constraints:
- Canonical current state overrides previous model assumptions.
- Do not embed raw chat history, hidden reasoning, credentials, private logs, or controller decisions as prompt authority.
- Do not repeat completed tasks or bypass an unresolved gate merely because execution is resuming.

Validation:
- Tests prove no conversation ID is required, completed work is preserved, remaining tasks are selected, changed unsafe state stops, safe changes are reconstructed, and prompts exclude forbidden private data.
- A controlled end-to-end fixture resumes from a fresh codex exec after simulated quota waiting.

## Task 381: Implement approved waiting and retry surfaces in the Control Panel

Type: Feature Task
Status: DONE
Requirement: R118

Goal:
Implement the Product Director-approved mockup faithfully while preserving existing implementation-run behavior.

Requirements:
- Show concise Waiting for Codex status with project, requirement, reason, available primary/secondary usage, expected reset, last attempt, next eligibility check, attempt count, and automatic-continuation reassurance.
- Show reset-credit existence as information only and never expose an automatic consumption action.
- Provide safe Retry now that refreshes availability, respects retry coordination and governance, and explains continued unavailability without launching substantive work.
- Keep detailed redacted diagnostics secondary to the main operational status.
- Preserve existing progress, active locks, terminal summaries/errors, and relevant inspection behavior according to the functionality-preservation map.

Constraints:
- Do not begin until the rendered mockup from the first task has explicit Product Director approval.
- Do not expose raw stderr, process traces, protocol dumps, account identifiers, credentials, lease material, or hidden reasoning.
- Do not make the Control Panel a full execution IDE or allow retry to bypass authorization, stale-state, gate, or concurrency checks.

Validation:
- Desktop and mobile rendered comparisons match each approved mockup route/state.
- Every functionality-preservation mapping remains reachable and behaves correctly.
- UI tests cover waiting, multiple windows, missing reset, App Server trouble, retry unavailable, retry eligible, resumed, genuine failure, diagnostics, and reset-credit information-only states.

## Task 382: Verify unattended recovery, privacy, and operator acceptance

Type: Validation Task
Status: DONE
Requirement: R118

Goal:
Prove the complete R118 lifecycle and document evidence without performing unauthorized external or scarce-resource actions.

Requirements:
- Run deterministic unit and integration suites covering App Server health/recovery, availability parsing, quota-window selection, retry timing, state persistence/transitions, rejection authority, fallback, supervisor/process recovery, concurrency, failure classification, fresh-context resume, completed-work preservation, and reset-credit non-consumption.
- Run controlled end-to-end mocked scenarios for unavailable-before-launch, unavailable-during-exec, supervisor restart, stale App Server state, unknown failure, and successful unattended resume.
- Perform one real read-only operator validation against the installed local Codex App Server and record only bounded non-sensitive evidence.
- Run repository policy, public-content/privacy, and regression checks; verify no credentials, lease tokens, account identifiers, raw conversations, protocol dumps, or hidden reasoning are persisted.
- Document supported operation, troubleshooting, version compatibility, safe manual retry, LaunchAgent activation boundary, and limitations.

Constraints:
- Do not manufacture real quota exhaustion, consume reset credits, install/activate launchd, spend OpenAI API funds, deploy, publish, or change external systems without separate authority.
- Real validation must be read-only and redact or omit private account details.
- A genuine implementation or test failure remains failure and must not be reclassified as executor waiting.

Validation:
- All deterministic tests and controlled scenarios pass with attributable results.
- The real read-only App Server check succeeds or is reported as a genuine external/sandbox blocker with no fabricated evidence.
- Privacy and public-content checks pass, and final evidence maps every R118 acceptance outcome to tests, rendered review, or bounded operator validation.

## Task 383: Define the versioned audit-seed opportunity contract

Type: Feature Task
Status: DONE
Requirement: R115

Goal:
Represent external audit concerns as durable, inspectable learning opportunities without converting them into production regressions or implementation authority.

Requirements:
- Add a versioned typed audit_seed record with stable identity, project and capability scope, question, observed concern, candidate direction, evidence needed to confirm and refute, low initial causal confidence, risk and effort inputs, status, and provenance.
- Keep audit_seed explicitly distinct from production_detected EfficiencySignal evidence.
- Require a controlled experiment and governed review before any candidate direction may be adopted.

Constraints:
- Never infer production evidence, high confidence, or implementation authorization from audit provenance.
- Preserve backward compatibility with existing system-learning records and stores.
- Persist metadata and bounded evidence references, not raw prompts or broad raw tool output.

Validation:
- Round-trip, schema-version, invalid provenance/confidence, duplicate identity, and backward-compatibility tests pass.

## Task 384: Materialise the immutable S1–S8 audit catalogue

Type: Feature Task
Status: DONE
Requirement: R115

Goal:
Create all eight required audit opportunities reproducibly with their exact investigation intent and non-mandatory candidate directions.

Requirements:
- Seed S1 fixed instruction growth, S2 full-project snapshots, S3 first-N retrieval, S4 broad project memory, S5 PM tool-surface breadth, S6 cumulative context growth, S7 persistent-session growth, and S8 large-result persistence.
- For every seed, state measurable evidence that could support it and evidence that could refute it.
- Make seeding idempotent and preserve immutable question/provenance fields across repeated startup or migration.

Constraints:
- Do not materialise synthetic production runs or detected regression signals.
- Do not silently overwrite an incompatible existing seed.
- Candidate directions remain hypotheses, not prescribed solutions.

Validation:
- Tests prove exactly eight uniquely identified seeds, idempotent repeated seeding, deterministic ordering, and fail-closed conflict handling.

## Task 385: Integrate audit seeds into the prioritised learning backlog

Type: Feature Task
Status: DONE
Requirement: R115

Goal:
Let governed operators select high-value measurable seed opportunities using the existing impact, frequency, confidence, effort, and risk principles.

Requirements:
- Expose audit seeds alongside but distinguishable from production signals in bounded backlog/status data.
- Calculate or retain priority inputs without granting high confidence solely from the audit.
- Require sufficient attributable capability evidence before a seed becomes eligible for diagnosis or experiment design.

Constraints:
- Production-detected signals and audit seeds must remain separately filterable and attributable.
- Insufficient samples or unavailable metrics cannot be represented as zero or high-confidence evidence.
- Backlog selection must not invoke an LLM or create duplicate diagnosis work automatically.

Validation:
- Tests cover priority ordering, low-confidence defaults, insufficient evidence, unavailable metrics, seed-versus-production filtering, and duplicate prevention.

## Task 386: Support insufficient-evidence and audit-rejection diagnoses

Type: Feature Task
Status: DONE
Requirement: R115

Goal:
Allow the read-only OS Learning Agent to conclude that a seed lacks evidence or is contradicted without manufacturing an experiment.

Requirements:
- Extend the structured diagnosis contract compatibly with explicit experiment_proposed, insufficient_evidence, and audit_hypothesis_rejected outcomes.
- Require supporting and conflicting evidence references and related prior-learning retrieval before an experiment proposal.
- Require falsifiable experiment fields only when the outcome proposes an experiment; retain rejected and insufficient outcomes durably.

Constraints:
- The OS Learning Agent remains read-only and cannot edit code, approve candidates, or change canonical workflow state.
- A missing metric cannot be treated as refuting evidence unless the contract explicitly says so.
- Existing structured diagnoses remain readable without migration.

Validation:
- Tests cover all three outcomes, conditional schema validation, prior-learning retrieval, durable retention, and legacy diagnosis loading.

## Task 387: Expose least-privilege seed inspection and lineage

Type: Feature Task
Status: DONE
Requirement: R115

Goal:
Make a selected seed diagnosable through privacy-safe read-only tools while preserving exact identity through later work.

Requirements:
- Provide bounded read access to one seed and its evidence requirements without loading unrelated project state.
- Preserve seed ID, provenance, capability, namespace, evidence references, diagnosis identity, and later experiment or learning lineage.
- Make related prior learnings discoverable before a new experiment is proposed.

Constraints:
- Do not expose raw audit documents, raw conversations, credentials, or broad runtime state.
- Read tools cannot mutate seed status or canonical state.
- Unknown seed IDs and cross-project access fail closed.

Validation:
- Tool and bridge tests cover exact lookup, unknown and cross-project rejection, bounded output, lineage preservation, and prior-learning search.

## Task 388: Verify audit seeds cannot bypass optimisation governance

Type: Validation Task
Status: DONE
Requirement: R115

Goal:
Prove that audit provenance can initiate evidence gathering but cannot directly cause implementation, adoption, or autonomous promotion.

Requirements:
- Run focused model, store, backlog, diagnosis, read-tool, controller, and bridge tests.
- Verify every seed can resolve to experiment proposed, insufficient evidence, or rejected while retaining evidence and lineage.
- Verify candidate implementation still requires the normal PM, Architect, Engineer, QA, and Product Director boundaries appropriate to risk.

Constraints:
- Do not run a real optimisation experiment under R115.
- Do not invoke the Agents SDK, spend API funds, change prompts/models/context retrieval, or perform external actions.
- Preserve the separate human-facing Learning Agent role and existing R112–R114 behavior.

Validation:
- Focused R115 tests pass, relevant system-learning/control-plane regressions pass, public-content/privacy checks show no new violation, and acceptance evidence maps all eight seeds and every governance boundary.

## Task 389: Validate R118 mockup reuse and functionality preservation

Type: Validation Task
Status: DONE
Requirement: R119

Goal:
Confirm that real controller-native continuity can use the already approved Waiting for Codex interface without changing routes, hierarchy, operator workflow, or desktop/mobile behavior.

Requirements:
- Map controller work request, durable implementation run, attempt, waiting reason, eligibility, and retry state onto the approved R118 mockup and existing functionality-preservation map.
- Verify all R119 user-visible states are representable through existing Waiting for Codex status, detail, timeline, and safe-retry presentation.
- Record that no material information-architecture change is required; reopen mockup approval before application implementation only if this validation finds a material change.

Constraints:
- Do not treat a text brief as new mockup approval.
- Do not remove or hide existing R118 functionality.
- No application-surface implementation may proceed if a material information-architecture change is discovered.

Validation:
- Document the controller-native-to-R118 functionality-preservation map and verify representative desktop/mobile states against the approved mockup.

## Task 390: Define project-scoped managed execution ownership and migration

Type: Feature Task
Status: DONE
Requirement: R119

Goal:
Make ImplementationRun the single durable execution and continuity lifecycle for every governed project while preserving CodexWorkRequest and controller-claim responsibilities.

Requirements:
- Define stable logical-run and fresh attempt identities, managed_codex_exec ownership, allowed states, compare-and-set transitions, process identity, heartbeat, terminal-evidence precedence, and reconciliation ordering.
- Move continuity storage from the os-control-panel global legacy file to each registered project's private runtime directory under that project's lock.
- Add an idempotent migration that preserves terminal history, revalidates waiting records, safely fails unverifiable active records, deduplicates by run ID, and retains a read-only legacy fallback for one release.

Constraints:
- Do not add a third queue or authorization path.
- Never infer project locations from repository children; use the registered project identity.
- Preserve completed R118 and R115 history.

Validation:
- Cover state-transition invariants, project isolation, duplicate migration, terminal-history preservation, waiting revalidation, and safe handling of legacy queued/running records.

## Task 391: Add controller-native handoff and fresh-attempt authority

Type: Feature Task
Status: DONE
Requirement: R119

Goal:
Atomically register controller implementation work before model execution and provide bounded fresh authority for each managed attempt.

Requirements:
- Add idempotent controller coordination for work-request-to-run handoff linked to requirement, task numbers, approved proposal, retry authorization, source hashes, and repository scope.
- Let the managed wrapper atomically claim, suspend, and reconcile one attempt, acquire a fresh implementation claim only after eligibility checks, and make terminal controller evidence prevent any later launch.
- Store only one-way lease-token verification material where required and remove it on wait or terminal transition; keep raw lease material in wrapper memory only.

Constraints:
- The coordinating chat must hand off before edits and must not hold a competing implementation lease.
- Never persist or expose raw lease tokens, prompts, account identifiers, protocol frames, or full stderr.
- Expired claims, missing heartbeats, or reconciliation gaps cannot authorize execution.

Validation:
- Cover duplicate handoff, stale source and authorization, concurrent attempt claims, fresh lease issuance, hashed-token validation, secret non-persistence, and terminal-evidence reconciliation.

## Task 392: Converge UI and controller starts on one managed lifecycle

Type: Feature Task
Status: DONE
Requirement: R119

Goal:
Ensure UI-initiated and controller-native implementation use the same work request, continuity record, and managed execution owner.

Requirements:
- Make controller-native implementation requests register or reuse one durable continuity run before substantive work.
- Convert start_requirement_implementation and related UI entry points into compatibility adapters that create or reuse the same governed implementation work request and managed handoff.
- Prevent the initiating task and managed worker from both implementing or launching Codex for the same logical run.

Constraints:
- Keep existing operator intent and approval gates intact.
- Do not resume Codex Desktop conversations or depend on thread IDs.
- Do not silently create duplicate workers or continuity records.

Validation:
- Cover UI/controller convergence, idempotent repeated starts, active-owner conflicts, queue linkage, and unchanged R118 operator workflow.

## Task 393: Make the supervisor launch exactly one safe fresh execution

Type: Feature Task
Status: DONE
Requirement: R119

Goal:
Recover eligible managed runs across all registered projects after usage limits and supervisor restarts without duplicate execution.

Requirements:
- Enumerate all registered projects, isolate stale or malformed project failures, and inspect project-scoped waiting runs.
- Use CAS-bound run, attempt, PID, and process identity before spawning one worker; every recovery starts from fresh canonical and repository state and reacquires a fresh controller claim.
- Classify only authoritative pre-launch availability or tightly recognized Codex usage-limit rejection as CODEX_USAGE_LIMIT; keep App Server unavailable separate and terminate unknown, ordinary, expired, heartbeat, PID, and signal failures safely.
- Validate bounded structured completion reports before the wrapper records controller evidence, marks continuity terminal, and resolves the queue in that order.

Constraints:
- Do not consume reset credits, invoke the OpenAI API, or automatically retry unknown failures.
- Restrict executable resolution, cwd, inherited environment, runtime permissions, subprocess arguments, logs, and structured-result size/path/task fields.
- A supervisor restart or duplicate wakeup must not cause a second codex exec.

Validation:
- Cover all registered projects, stale registry entries, duplicate wakeups, concurrent workers, PID reuse, crash before/after spawn, supported quota paths, App Server unavailability, unknown exits, ordinary failures, stale claims, missing heartbeats, and structured-result rejection.

## Task 394: Preserve the R118 experience and document operations

Type: Feature Task
Status: DONE
Requirement: R119

Goal:
Show real controller-native runs in the existing Waiting for Codex experience and make installation, migration, recovery, and reload behavior operable.

Requirements:
- Back the existing R118 run list, details, safe timeline, eligibility, and manual retry controls with project-scoped controller-linked continuity records.
- Preserve privacy-safe status and bounded error presentation across migrated and new records.
- Document managed-worker ownership, project discovery, migration behavior, recovery/reconciliation order, diagnostics, and the separate operator action required to reload the installed LaunchAgent after release.

Constraints:
- Do not add a second operator workflow or materially change the approved information architecture.
- The UI must omit secrets, raw conversation content, raw protocol frames, and full stderr.
- Do not reload or otherwise change the installed LaunchAgent as part of code acceptance without the applicable explicit operational authority.

Validation:
- Verify controller-native and migrated records render through the approved R118 desktop/mobile states and operational guidance covers safe reload and diagnosis.

## Task 395: Prove controller-native recovery end to end

Type: Validation Task
Status: DONE
Requirement: R119

Goal:
Demonstrate that the production controller path survives deterministic usage exhaustion and supervisor restart, then completes exactly once through a fresh harmless execution.

Requirements:
- Register a real production-runtime fixture work request and continuity run, inject an authoritative deterministic usage-limit result without exhausting the account, and verify WAITING_FOR_EXECUTOR contains no active reusable lease.
- Restart an isolated supervisor process, make the fixture eligible, launch exactly one harmless fresh managed execution, record bounded evidence, mark continuity terminal, and resolve the queue request.
- Run focused controller, continuity, supervisor, worker, migration, UI, privacy, and regression tests plus read-only browser verification of the reused R118 presentation.

Constraints:
- Do not manufacture real quota exhaustion, consume reset credits, use the OpenAI API, deploy, publish, or modify external systems.
- Do not accept synthetic-only unit coverage as the sole end-to-end evidence.
- Keep the real installed LaunchAgent reload as a separate operational step.

Validation:
- Produce inspectable evidence for registration-before-execution, waiting classification, restart survival, fresh claim, exact-once launch, terminal reconciliation, secret absence, unchanged UI, and proportionate regressions.

## Task 396: Validate the R120 execution-control mockup and preservation map

Type: Validation Task
Status: DONE
Requirement: R120

Goal:
Create and render the operator-facing execution-control mockup/prototype before user-facing implementation.

Requirements:
- Cover routing summaries, tier availability, attempt/escalation history, waiting, unavailable, policy-limited override, and error states at desktop and mobile sizes.
- Create a functionality-preservation map from existing R118/R119 Delivery and waiting/retry behavior.
- Present the rendered mockup to the Product Director and obtain explicit approval before application-surface implementation.

Constraints:
- Do not alter behavior, claims, approvals, queues, or execution while validating the mockup.
- Exclude private runtime state, secrets, lease tokens, raw logs, and hidden reasoning.

Validation:
- Rendered desktop/mobile evidence covers every named state.
- Product Director approval is recorded.
- The functionality-preservation map proves existing behavior remains reachable.

## Task 397: Define executor contracts, policy, and safe attempt persistence

Type: Feature Task
Status: DONE
Requirement: R120

Goal:
Introduce executor-independent contracts and a fail-closed routing policy without changing current execution behavior.

Requirements:
- Define immutable request/result, executor descriptor, availability, escalation reason, and bounded attempt records.
- Define versioned policy for tier order, task/risk/capability/evidence eligibility, maximum tier, context ceilings, one correction retry, and manual override eligibility.
- Extend private continuity artifacts backward-compatibly with privacy-safe attempt summaries and policy/evaluation versions.

Constraints:
- Controller remains sole authority for claims, approvals, queues, canonical history, task state, and terminal evidence.
- Persist no prompts, raw traces, credentials, cookies, lease tokens, private runtime state, or exact billing.

Validation:
- Schema, invalid-value, migration, redaction, and fail-closed-policy tests pass.
- Tests prove executor contracts cannot authorize product state or mutate controller records.

## Task 398: Adapt Codex execution behind the governed manager

Type: Feature Task
Status: DONE
Requirement: R120

Goal:
Preserve R119 controller-native continuity while placing Codex behavior behind one configurable adapter and manager boundary.

Requirements:
- Extract current Codex CLI/App Server availability, execution, and completion validation behind one CodexExecutor.
- Invoke the manager only after managed-handoff lineage validation and fresh claim acquisition.
- Implement lowest eligible selection, monotonic no-ping-pong escalation, one same-tier correction retry, typed waiting/failure mapping, and persisted direct higher-tier/Sol-medium justification.

Constraints:
- No second queue, executor-run authority, duplicate worker, altered approval gate, reset-credit use, Agents SDK/API call, or fabricated quota exhaustion.
- Availability cannot mutate requirement or task state.

Validation:
- Characterization tests preserve success, waiting, retry, claim suspension, completion validation, and supervisor reconciliation.
- Selection, escalation, retry cap, Sol justification, unavailable waiting, and legacy-label tests pass.

## Task 399: Add deterministic and loopback-local adapters in shadow mode

Type: Feature Task
Status: DONE
Requirement: R120

Goal:
Add governed deterministic and Ollama adapter capabilities without automatic production local-first routing.

Requirements:
- Implement DeterministicWorker only for fixed OS-controlled allow-listed transforms/checks.
- Implement LocalModelExecutor for loopback Ollama with qwen3.5:9b-q4_K_M, default 8192/hard 16384 context, and no local reasoning traces.
- Curate/redact context at the manager boundary and record shadow evaluation observations; adapters cannot choose tier or invoke ungranted tools.

Constraints:
- No LAN/public binding, model auto-download/change, unrestricted autonomy, or API-backed execution.
- Unknown, high-risk, repository-edit, canonical-state, approval, or tool-heavy work cannot route local-first automatically.

Validation:
- Fake-adapter tests cover loopback, config, context limits, redaction, schema correction, allow-lists, policy filters, and shadow-only behavior.
- A real local health/model check is run only when supported, otherwise reports unavailable.

## Task 400: Build the executor evaluation suite and controlled checks

Type: Validation Task
Status: DONE
Requirement: R120

Goal:
Produce evidence for any future local-first eligibility while retaining observation mode by default.

Requirements:
- Create at least 30 representative cases across deterministic, structured, classification, tools, discovery, review/edit/implementation, debugging, and architecture work.
- Capture privacy-safe success, validation, tests, grounding, tool correctness, retries, escalations, latency, observable allowance telemetry, and rework evidence.
- Run local validation, one supported execution per Codex tier, and one progressive chain only where available, without API mode or artificial quota exhaustion.

Constraints:
- Never infer unavailable telemetry, fabricate success, or use a model judge/API evaluator.
- Promotion stays blocked unless exact request-type evidence satisfies controller policy.

Validation:
- Fixtures/reporting tests cover case coverage, evidence completeness, unavailable states, thresholds, eligibility, and promotion blocking.
- Controlled checks produce attributable results or typed unsupported/unavailable evidence.

## Task 401: Implement approved execution-control surfaces and verify R120

Type: Feature Task
Status: DONE
Requirement: R120

Goal:
Implement the approved operator surface and prove that executor progression preserves controller authority and R119 continuity.

Requirements:
- Render executor tier, availability, safe attempt history, escalation reason, validation outcome, policy/evaluation version, and requirement usage summaries.
- Support only controller-mediated typed override requests; preserve existing waiting and retry controls.
- Compare desktop/mobile routes and states with the approved mockup and map all R120 acceptance evidence.

Constraints:
- Begin user-facing implementation only after Task 396 explicit Product Director mockup approval.
- The UI cannot independently select, execute, promote, or authorize tiers and must expose no secrets, raw prompts/traces, cookies, lease tokens, or full stderr.

Validation:
- UI tests cover availability, waiting, escalation, override, unavailable/error, and legacy continuity states.
- Focused contract, policy, adapter, manager, continuity, supervisor, UI, privacy, and regression tests pass; evidence proves no API use, public Ollama, duplicate worker, approval bypass, or uncontrolled tool invocation.

## Task 402: Add explicitly confirmed interrupted-lease recovery

Type: Feature Task
Status: DONE
Requirement: R120

Goal:
Allow an operator to recover a genuinely interrupted active implementation lease without revealing, persisting, or replaying its original bearer token.

Requirements:
- Expose a controller-owned recovery operation that targets one active run and requires an explicit human-confirmed decision before any mutation.
- On confirmation, atomically revoke the old lease, record a privacy-safe recovery event, and issue a new one scoped to the same project, requirement, and validated work-request lineage.
- Reject recovery for expired, terminal, mismatched, concurrent, unauthorized, or lineage-invalid runs.
- Ensure the old token and every stale attempt cannot record evidence, heartbeat, or complete work after recovery.
- Keep recovery separate from PM/product approval and prohibit automatic recovery, API-backed execution, token persistence, or token disclosure.

Constraints:
- The previous bearer token is never stored, returned, logged, or recoverable.
- The action must fail closed if the native human confirmation is cancelled, unavailable, malformed, or stale.
- Do not alter queue, requirement, task, approval, or external-action authority beyond the scoped implementation-lease transition.
- Preserve existing fresh-claim behavior for ordinary implementations and controller ownership of evidence reconciliation.

Validation:
- Unit tests cover confirmed recovery, declined/cancelled recovery, active-run selection, expired and terminal rejection, concurrent recovery, lineage mismatch, stale evidence rejection, and history audit shape.
- Tests prove runtime/history output contains neither the old nor new lease token and that idempotency/replay cannot revive a revoked credential.
- Focused controller, bridge schema, worker continuity, and regression tests pass without API calls or external side effects.

## Task 403: Qualify the operational workflow and baseline

Type: Validation Task
Status: DONE
Requirement: R116

Goal:
Select the first experiment workflow and establish a trustworthy production baseline from attributable operational evidence.

Requirements:
- Assess evidence sufficiency for PM/task_plan and PM/requirement_draft independently.
- Select the workflow with the strongest adequate evidence and record the immutable baseline run window, capability marker, quality profile, and missing metrics.
- Measure workflow success, quality, guardrails, latency, retries, model calls, context contributions, token usage, and cost only where their evidence is trustworthy.

Constraints:
- Use operational Codex-native records only; deterministic fixtures may validate mechanics but cannot satisfy the experiment evidence requirement.
- Preserve evidence class, provenance, unit, namespace, capability version, and unavailable states; never infer missing values as zero.
- Select PM/requirement_draft only if it has stronger trustworthy evidence than PM/task_plan.

Validation:
- The selected baseline is reproducible and references real run IDs.
- Every metric carries evidence class and unavailable metrics remain unavailable.
- Insufficient evidence produces a typed halt rather than synthetic substitution.

## Task 404: Diagnose the highest-value measurable opportunity

Type: Validation Task
Status: DONE
Requirement: R116

Goal:
Obtain the structured OS Learning Agent diagnosis that selects the primary falsifiable hypothesis from the highest-value measurable signal or audit seed.

Requirements:
- Choose the highest-priority qualified production signal or audit seed for the selected workflow.
- Execute and resolve one immutable diagnosis work request with signal/seed, capability, namespace, and run-window lineage.
- Retrieve related prior system learnings and produce ranked hypotheses, supporting/counter evidence, minimum evidence, falsification, guardrails, risk, and recommended next role.

Constraints:
- The OS Learning Agent remains read-only and cannot edit code, approve the candidate, or declare success.
- Retrieve only bounded signal, baseline, run-window, context, tool, model, eval, related-change, code, and prior-learning evidence.
- Distinguish observations from inferences and allow insufficient_evidence or audit_hypothesis_rejected.

Validation:
- The diagnosis is schema-valid, inspectable, and linked to the selected evidence.
- The primary hypothesis originates from diagnosis rather than the earlier audit text.
- Duplicate diagnosis is prevented and prior-learning retrieval is recorded.

## Task 405: Govern the exact candidate experiment

Type: Validation Task
Status: DONE
Requirement: R116

Goal:
Turn the diagnosis into one smallest-useful, exactly reviewable baseline-versus-candidate experiment.

Requirements:
- Specify the exact intervention, affected role/mode and capability version, baseline A, candidate B, expected effect, success threshold, quality/safety guardrails, minimum operational sample, and falsification condition.
- Obtain required PM and Architect review and Product Director approval for the exact candidate where policy requires it.
- Record the authorization identity and preserve the diagnosis lineage into implementation.

Constraints:
- Do not treat the approved R116 activation or auto-applied task plan as approval of an intervention that was not yet specified.
- Low and medium risk candidates require the normal exact governed review appropriate to their classification; structural risk requires explicit human and architectural approval.
- No implementation begins while the candidate decision is pending, rejected, stale, or insufficiently evidenced.

Validation:
- The candidate has one explicit risk classification and required approvals.
- The experiment contract cannot adopt on efficiency alone.
- Rejected, stale, or unapproved candidates cannot reach implementation.

## Task 406: Implement the governed optimisation candidate

Type: Feature Task
Status: DONE
Requirement: R116

Goal:
Implement the approved candidate through normal Engineer governance and increment the affected capability marker when behavior changes.

Requirements:
- Acquire fresh implementation authority linked to the approved candidate and diagnosis.
- Add privacy-safe observation hooks needed to distinguish baseline and candidate without retaining raw prompts or broad tool output.
- Preserve rollback or rejection ability and all quality, safety, role, and approval boundaries.

Constraints:
- Implement only the exact approved intervention and smallest affected surface.
- Canonical product artifacts remain source of truth; derived context or measurements cannot become independent product truth.
- No API billing, deployment, publication, autonomous promotion, or unrelated optimisation.

Validation:
- Focused tests prove the exact intervention and capability-version change.
- Regression tests cover canonical authority, privacy, quality/guardrail protection, and fail-closed behavior.
- No unrelated behavior or unavailable metric is represented as measured.

## Task 407: Collect the operational candidate window

Type: Validation Task
Status: DONE
Requirement: R116

Goal:
Collect the minimum post-change operational candidate window under the same quality-controlled workflow contract as the baseline.

Requirements:
- Record attributable candidate runs and context/tool contributions with the new capability marker.
- Evaluate success, quality, guardrails, latency, retries, model calls, and trustworthy token/cost fields consistently with baseline.
- Retain failures and missing metrics rather than filtering them out.

Constraints:
- Candidate observations must be operational Codex-native executions, not synthetic-only trials.
- Do not mix capability versions, namespaces, role/modes, or stale/cross-project records.
- Do not stop after a single favorable observation when minimum evidence is unmet.

Validation:
- Candidate run IDs and evidence provenance are inspectable.
- The minimum evidence rule is satisfied or the result is typed inconclusive.
- Baseline and candidate measurements use compatible semantics.

## Task 408: Evaluate and decide the experiment

Type: Validation Task
Status: DONE
Requirement: R116

Goal:
Compare baseline A with candidate B and make a governed adopt, reject, or inconclusive decision.

Requirements:
- Run deterministic window comparison across workflow success, quality, guardrails, latency, retries, model calls, context contributions, tokens, and cost where available.
- Evaluate the diagnosis thresholds and falsification condition and surface supporting and conflicting evidence.
- Route the evidence-backed decision through the required governed role and retain rollback status.

Constraints:
- Efficiency improvement alone cannot authorize adoption.
- Quality or guardrail regression makes a lower-cost candidate a regression.
- Do not overstate confidence beyond sample size and evidence class.

Validation:
- The comparison is reproducible from immutable run windows.
- The decision explicitly accounts for quality, safety, and success before efficiency.
- Adopted, rejected, and inconclusive outcomes are all persistable.

## Task 409: Retain the learning and continue monitoring

Type: Feature Task
Status: DONE
Requirement: R116

Goal:
Persist the complete signal-to-learning lineage and establish continued monitoring for the experiment outcome.

Requirements:
- Store signal or seed, diagnosis, experiment, immutable evidence windows, decision, conclusion, confidence, applicability, exclusions, related requirements, and supersession links.
- If adopted, establish a post-adoption baseline at the new capability marker; if rejected or inconclusive, preserve the learning and active baseline appropriately.
- Verify future detectors and diagnoses can retrieve this learning and monitor subsequent behavior.

Constraints:
- Persist privacy-safe structured evidence and references, not raw prompts, raw tool output, hidden reasoning, or lease secrets.
- Retain failed and inconclusive experiments as well as successes.
- An adopted candidate does not become exempt from later regression detection.

Validation:
- The lineage is inspectable as signal-to-diagnosis-to-experiment-to-evidence-to-decision-to-learning.
- A related-learning search returns the retained result.
- A follow-on observation can be evaluated against the correct active capability baseline without governance bypass.

## Task 410: Approve the atomic initial-launch and recovery design

Type: Validation Task
Status: DONE
Requirement: R121

Goal:
Select the smallest safe transaction and rollback boundary for establishing exactly one initial managed attempt before substantive implementation begins.

Requirements:
- Complete the required Architect review of work-request binding, attempt identity, spawn ownership, crash-before-spawn recovery, process identity, terminal-evidence precedence, and legacy-record migration.
- Define compare-and-set transitions and lock ordering from claimed request through initial attempt, running, waiting, resumed, and terminal states.
- Map each failure point to retryable waiting, safe reconciliation, or terminal failure without creating new authority.

Constraints:
- Do not edit application code during the review.
- Preserve CodexWorkRequest as queue authority, ImplementationRun as continuity authority, and the deterministic controller as claim and terminal-evidence authority.
- Do not broaden scope into generic executor routing, API fallback, or conversation restoration.

Validation:
- Architect findings identify the exact atomic boundary, invariants, rollback behavior, and implementation files.
- The design proves that duplicate registration, duplicate wake-up, crash-before-spawn, and late terminal activity cannot create two workers or orphan a run.
- Implementation remains blocked until this validation task is complete.

## Task 411: Make managed handoff establish one initial attempt

Type: Feature Task
Status: DONE
Requirement: R121

Goal:
Make registration or reuse of a claimed controller implementation request establish and launch or safely schedule exactly one authoritative initial managed attempt.

Requirements:
- Atomically bind the request, continuity run, initial attempt identity, authorization lineage, source hashes, and repository scope under project locking.
- Launch the managed wrapper exactly once or persist a typed recoverable state that the supervisor owns.
- Make idempotent repeated handoffs return the same logical run and never reset or duplicate an active attempt.

Constraints:
- The coordinating chat must not perform substantive implementation or retain a competing implementation lease after handoff.
- Persist no raw lease token, credential, prompt, account identity, protocol frame, or full stderr.
- A spawn failure or crash boundary must fail closed without leaving an unowned QUEUED record.

Validation:
- Focused concurrency tests cover first registration, repeated registration, concurrent registration, spawn success, spawn failure, and crash-before/after binding.
- Every successful handoff has an attempt identity plus a verified owner or a typed safe waiting state.
- The reproduced R116 no-attempt/no-PID stale-run path is prevented.

## Task 412: Enforce exclusive authority and exact terminal reconciliation

Type: Feature Task
Status: DONE
Requirement: R121

Goal:
Prevent direct claims and late actors from competing with a managed handoff, and reconcile queue, continuity, controller evidence, and tasks exactly once.

Requirements:
- Reject or safely route direct implementation claims when an authoritative managed handoff owns the request.
- Make terminal controller evidence win over late worker, supervisor, retry, or duplicate resolution activity.
- Reconcile implementation evidence, completed task numbers, continuity terminal state, and queue resolution in a deterministic order.

Constraints:
- Do not weaken existing approval, claim, task-source-hash, or retry-authorization checks.
- Do not rewrite completed R119/R120 history or treat failed legacy records as new authority.
- Unknown, stale, or inconsistent ownership must fail closed.

Validation:
- Tests cover competing direct claim, expired claim, duplicate terminal report, late worker completion, stale source state, and queue/run disagreement.
- Exactly one terminal outcome and one task reconciliation are persisted.
- No raw authorization secret is retained after waiting or terminal transition.

## Task 413: Harden supervisor recovery and legacy-state handling

Type: Feature Task
Status: DONE
Requirement: R121

Goal:
Ensure the installed supervisor can safely recover an interrupted initial attempt after availability returns without double-running or reviving invalid history.

Requirements:
- Revalidate request, requirement, tasks, authorization, hashes, repository, process identity, and prior terminal evidence before every fresh attempt.
- Handle missing spawn, supervisor restart, PID reuse, stale heartbeat, sleep/wake, and eligible waiting with compare-and-set attempt ownership.
- Migrate or preserve existing failed and queued continuity records as inspectable non-authoritative history.

Constraints:
- Only authoritative Codex usage exhaustion is retryable; ordinary and unknown failures remain terminal.
- Do not consume reset credits or invoke the OpenAI API.
- Continue enumerating registered projects with per-project failure isolation.

Validation:
- Tests cover pre-launch and mid-run usage exhaustion, unavailable App Server, ordinary failure, unknown failure, restart, duplicate wake-up, PID reuse, stale heartbeat, and legacy records.
- A resumed attempt always acquires fresh bounded controller authority and starts from canonical repository state.
- The installed service configuration and privacy-safe diagnostics remain operable.

## Task 414: Prove initial launch through post-refill completion

Type: Validation Task
Status: DONE
Requirement: R121

Goal:
Demonstrate the complete production controller lifecycle from claimed request and initial managed launch through deterministic usage-limit waiting, supervisor restart, fresh recovery, and exact-once harmless completion.

Requirements:
- Use a controlled production-runtime fixture without manufacturing real account exhaustion.
- Verify the coordinating process cannot implement alongside the managed worker.
- Capture privacy-safe evidence for initial attempt identity, waiting without reusable lease, supervisor restart, fresh attempt authority, terminal precedence, queue resolution, and task reconciliation.

Constraints:
- Do not use API mode, consume reset credits, deploy, publish, or modify unrelated project state.
- Synthetic unit tests alone cannot satisfy this task.
- Any material UI change discovered during verification must stop and reopen the rendered mockup gate.

Validation:
- The controlled runtime proof completes exactly once and cannot reproduce the R116 orphaned QUEUED run.
- Focused controller, continuity, worker, supervisor, migration, privacy, and regression suites pass.
- The installed supervisor is verified running with the updated code path, and R121 evidence maps every acceptance criterion.

## Task 415: Approve the standalone deployment-console workflow and architecture

Type: Validation Task
Status: DONE
Requirement: R122

Goal:
Validate the actual host boundary and approve the standalone deployment-console experience and candidate-release architecture before platform implementation.

Requirements:
- Inspect Docker/Compose, Caddy, Tailscale, PostgreSQL, Ollama/Qwen, storage, backup/restore, health, and reboot mechanisms read-only.
- Define the standalone web application boundary at projects/os-control-panel/deployment-console/ with an independent production build and runtime and a narrow controller/API integration boundary.
- Render desktop and mobile mockups covering onboarding/preflight, deploy progress, status, version/history, logs, failure, rollback, migration-risk approval, and recovery states.
- Create a functionality-preservation map from every R122 operator capability to its standalone-web route or state.
- Select the smallest resource-safe candidate/promotion/rollback mechanism and document security, persistence, concurrency, and failure boundaries.

Constraints:
- Read the delivered private Mac mini infrastructure as source of truth; do not mutate host services.
- Cover the complete operator workflow, not only a dashboard overview.
- Treat the rendered shell as the standalone deployment console, not as existing Streamlit navigation.
- Do not add a Deploy tab, route, navigation item, or deployment UI code to the existing Streamlit OS panel.
- Do not begin application-surface implementation until the rendered standalone-web mockup is explicitly approved.

Validation:
- Product Director explicitly approves the rendered standalone-web mockups and functionality-preservation map.
- The review package states that Streamlit is unchanged and that the mockup shell belongs to the standalone web application.
- Inspection evidence names the delivered R1 interfaces and any unavailable details without assumptions.
- Architecture records the web/API boundary, last-known-good, route-switch, rollback, data, migration, locking, and 16 GB resource invariants.

## Task 416: Implement deployment manifest, state, and history contracts

Type: Feature Task
Status: DONE
Requirement: R122

Goal:
Create the canonical machine-readable project contract and durable deployment state/history foundation.

Requirements:
- Define and validate manifest identity, build, service, environment, health, persistence, database, migration, routing, restart, version, and shared-dependency fields.
- Implement deployment identities and every required lifecycle/rollback state.
- Persist current, previous, and last-known-good records plus append-only deployment history and privacy-safe log references.
- Provide actionable contract errors with PASS, FAIL, and NOT_APPLICABLE results.

Constraints:
- Keep portable schema and state logic in AI Builder OS and machine-specific values outside Git.
- Do not encode secrets or private absolute paths in public artifacts.
- Preserve backward compatibility for projects with no deployment manifest.

Validation:
- Schema fixtures cover valid, invalid, minimal, persistent, PostgreSQL, local-LLM, and migration-risk manifests.
- State transition tests reject invalid promotion, last-known-good updates before health, stale writes, and secret persistence.
- Existing projects without manifests continue to load normally.

## Task 417: Implement host and project deployment preflight

Type: Feature Task
Status: DONE
Requirement: R122

Goal:
Stop unsafe deployments before build or live-service changes.

Requirements:
- Validate target availability, Docker/Compose, Caddy, disk, manifest, source, environment-variable presence, ports, PostgreSQL, Ollama/provider, persistence, backup expectations, and migration risk.
- Return structured stage, live-impact, missing requirement, and next-action summaries.
- Require exact approval before any high-risk migration or declared governance exception.

Constraints:
- Preflight is read-only and must not change a live application.
- Treat unavailable mandatory dependencies as DEPLOYMENT_BLOCKED.
- Never print or persist secret values.

Validation:
- Focused tests cover missing secrets, unavailable Docker/Caddy/database/LLM, disk pressure, route/port conflict, unsafe migration, and valid readiness.
- Every failed case exits before build or mutation and reports DEPLOYMENT_BLOCKED.
- Logs redact configured secret values and private data.

## Task 418: Implement production build and candidate health validation

Type: Feature Task
Status: DONE
Requirement: R122

Goal:
Build repeatable production images and start isolated candidates without replacing last-known-good.

Requirements:
- Implement canonical build packaging and version capture from commit or immutable build ID.
- Create a resource-aware candidate release using the approved Task 415 mechanism.
- Capture bounded build and candidate logs and deterministic failure summaries.
- Validate container/process, HTTP health timeout, and declared database/local-LLM dependencies.

Constraints:
- Development servers are forbidden as production runtime.
- Use immutable version/build/image identity.
- A build failure must leave the current live release unchanged.

Validation:
- Tests prove successful build/candidate health plus controlled build and health failures.
- Failed builds and unhealthy candidates cannot change the active route or last-known-good state.
- Candidate cleanup is idempotent and preserves declared persistent data.

## Task 419: Implement safe route promotion and rollback

Type: Feature Task
Status: DONE
Requirement: R122

Goal:
Promote only healthy candidates through shared Caddy and automatically restore the previous healthy release after immediate failure.

Requirements:
- Allocate stable private routes and conflict-free internal ports through the deployment layer.
- Implement validated Caddy fragment generation, safe reload, route switch, and post-promotion health window.
- Update last-known-good only after success and retain the prior release for rollback.
- Implement failed-candidate cleanup, automatic post-promotion rollback, previous-release recheck, and ROLLBACK_SUCCEEDED/FAILED evidence.

Constraints:
- Validate Caddy configuration before reload and preserve existing routes on failure.
- Never roll back persistent data automatically.
- Promotion and rollback must be serialized per project.

Validation:
- Tests cover invalid Caddy config, route collision, concurrent deploy, successful promotion, failed post-switch health, successful rollback, and rollback failure.
- Existing routes remain healthy after every failed candidate/configuration case.
- Application rollback never triggers database backup restoration.

## Task 420: Prove deployment and rollback with a disposable application

Type: Validation Task
Status: DONE
Requirement: R122

Goal:
Prove the full deployment and recovery lifecycle on a disposable application before onboarding Career Coach.

Requirements:
- Provide a minimal production application with health and persistent-state fixtures that satisfies the manifest contract.
- Exercise preflight failure, build failure, candidate health failure, successful deploy/update, post-promotion rollback, data survival, restart/reboot recovery simulation, and no-development-tool dependency.
- Record current, previous, last-known-good, history, logs, and actionable failure summaries.

Constraints:
- Use only disposable fixtures and synthetic non-sensitive data.
- Do not mutate the Career Coach repository or live Mac mini services.
- Tests must exercise the canonical workflow rather than bespoke Docker commands.

Validation:
- Mandatory Tests A–H pass in an isolated validation environment or machine-dependent cases are explicitly deferred to an exact operator runbook checkpoint.
- The live Mac mini and Career Coach remain untouched.
- Failure evidence confirms the last healthy release and persistent data remain intact.

## Task 421: Implement the standalone deployment console and canonical operator tooling

Type: Feature Task
Status: DONE
Requirement: R122

Goal:
Provide deployment status, versions, history, logs, recovery, and onboarding through a standalone production web application and canonical operator tooling.

Requirements:
- Implement deploy, status, version, history, log, and exceptional manual-rollback operations.
- Build the deployment console at projects/os-control-panel/deployment-console/ as an independently built and run browser application that implements the approved desktop/mobile mockups.
- Connect the web application through narrow controller/API contracts while keeping deployment authority, approval checks, state transitions, redaction, and host mutations outside the client.
- Present stage, health, live impact, rollback availability/result, and next operator action consistently.
- Keep the existing Streamlit application and its navigation behavior unchanged.

Constraints:
- Conform to the approved Task 415 standalone-web route/state map.
- Keep one canonical deployment entry point and avoid project-specific command reconstruction.
- Do not expose secrets or raw unbounded logs.
- Do not add a Deploy tab, route, navigation item, or deployment UI code to the existing Streamlit OS panel.
- Any future Streamlit link or integration is out of scope unless separately approved.

Validation:
- Page/state fidelity checks match the approved mockup at desktop and mobile sizes.
- The standalone web application has an independent production build and runtime and does not import or require Streamlit.
- CLI/controller/API tests prove one project-independent entry point, actionable output, authorization enforcement, and secret redaction.
- Regression checks show the existing Streamlit routes, navigation, and behavior are unchanged.
- The functionality-preservation map remains satisfied in the standalone application.

## Task 422: Inspect Career Coach deployment readiness

Type: Validation Task
Status: DONE
Requirement: R122

Goal:
Determine Career Coach production-readiness gaps and the exact separately governed adaptation/deployment handoff.

Requirements:
- Inspect framework, runtime, persistence, environment variables, health, database/LLM dependencies, and current deployment assumptions.
- Map gaps to the R122 manifest and shared-infrastructure contract.
- Define synthetic/private validation data, parallel-versus-replacement boundary, repository ownership, claims, and external approvals required.

Constraints:
- Inspection is read-only and must not alter Career Coach code, data, deployment, or environment.
- Use canonical project identity and privacy boundaries.
- Do not assume the existing hosted deployment should be replaced.

Validation:
- A reviewable readiness report marks every contract item PASS, FAIL, or NOT_APPLICABLE.
- No Career Coach file or external environment changes occur.
- The report identifies the exact eligible project work and approval sequence.

## Task 423: Adapt Career Coach to the deployment contract

Type: Feature Task
Status: DONE
Requirement: R122

Goal:
Make Career Coach compliant with the reusable deployment contract without bespoke infrastructure.

Requirements:
- Add or adapt production build, manifest, environment documentation, health, persistence, shared dependency, restart, and version metadata as identified in Task 422.
- Use shared PostgreSQL/Ollama/provider facilities where declared and preserve existing data behavior.
- Verify the project through the standard contract and build workflow.

Constraints:
- Proceed only under a separate eligible Career Coach governed claim and approved handoff.
- Change deployment concerns only; preserve product behavior and privacy controls.
- Do not use real data or alter the hosted production environment without exact approval.

Validation:
- Contract preflight passes with secrets absent from Git.
- Production runtime does not depend on Codex, VS Code, Terminal, or development servers.
- Focused Career Coach behavior and privacy regressions pass.

## Task 424: Validate Career Coach on the Mac mini host

Type: Validation Task
Status: DONE
Requirement: R122

Goal:
Deploy and failure-test Career Coach through the standard workflow on the Mac mini.

Requirements:
- Run initial deploy, container restart, Mac reboot recovery, authorised iPhone Tailscale access, harmless visible update, controlled build failure, unhealthy candidate, rollback/blocked promotion, and persistence checks.
- Capture stable route, current/previous/LKG versions, health, history, logs, rollback, and reboot evidence.
- Keep existing hosted production unaffected unless an exact later decision says otherwise.

Constraints:
- Require exact external-action approval before live deployment or host mutation.
- Use a private Tailscale route and synthetic or separately approved non-sensitive data.
- Do not replace the existing hosted deployment unless separately approved.

Validation:
- CC1–CC9 and the final acceptance demonstration pass or unresolved external/operator checks are explicitly recorded as blocking evidence.
- A failed build or unhealthy version cannot displace the previous healthy Career Coach release.
- Closing Codex, VS Code, and Terminal does not stop the deployed application.

## Task 425: Complete operator handoff and R122 acceptance

Type: Validation Task
Status: DONE
Requirement: R122

Goal:
Hand off a maintainable, zero-recurring-cost deployment platform with complete evidence.

Requirements:
- Complete deployment-contract, lifecycle, rollback, state, onboarding, Career Coach, troubleshooting, and operations documentation.
- Provide deploy/status/version/history/log/manual rollback and failure-recovery decision paths.
- Run focused and broad regression, security/privacy checks, documentation checks, and map every R122 acceptance criterion to evidence.

Constraints:
- Document actual commands and delivered behavior only.
- Do not mark R122 DONE while mandatory operator or external validation remains unresolved.
- Keep secrets, private addresses, and sensitive logs out of public documentation.

Validation:
- Documentation contains the required eight operator documents and reflects actual implementation.
- All portable platform and disposable validation suites pass.
- R122 remains IN_PROGRESS or BLOCKED until live Career Coach, reboot, Tailscale, persistence, and no-dev-tool evidence is complete.

## Task 426: Approve R125 recovery-state mockups and preservation map

Type: Validation Task
Status: DONE
Requirement: R125

Goal:
Render and approve the complete operator experience for automatic waiting, inspection, fresh authorization, implementation failure, worker infrastructure failure, retry timing, and recovery evidence before changing the Control Panel UI.

Requirements:
- Cover Delivery/implementation-run states, details, safe diagnostics, retry/recovery actions, supervisor/version drift, and terminal outcomes.
- Provide desktop and mobile renders for normal running, automatic waiting, needs inspection, fresh authorization, failed implementation, worker failure, and resumed/completed states.
- Map every existing run action and every R125 operator capability to its intended location and state.

Constraints:
- Do not implement application UI in this task.
- Do not expose prompts, raw output, account identity, cookies, credentials, lease tokens, private paths, or hidden reasoning.
- Obtain explicit Product Director approval of the rendered mockups before Task 434 UI implementation.

Validation:
- Rendered desktop and mobile mockups cover the core routes and states rather than one overview screen.
- A functionality-preservation map proves existing run inspection, waiting, retry, recovery, and outcome behavior remains reachable.
- The Product Director explicitly approves the rendered mockups.

## Task 427: Define versioned execution attempts and atomic lifecycle transitions

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Establish the controller-owned attempt schema, transition reducer, write-ahead handoff repair, and compare-and-swap primitives that every later R125 slice uses.

Requirements:
- Add versioned attempt identity, stage, authority reference, process identity, classification, retry schedule, and safe timestamps within ImplementationRun continuity.
- Keep request, run, and controller authority boundaries unchanged and make PREPARED/SCHEDULED materialization idempotent with stable identifiers.
- Define terminal precedence, migration-as-read defaults, and one allowed transition table for queue, run, attempt, waiting, inspection, and terminal states.

Constraints:
- Do not introduce a parallel queue, direct worker authority, or competing implementation lease.
- Preserve compatibility with existing run records and immutable canonical evidence.
- Do not implement executor classification or UI behavior in this task.

Validation:
- State-reducer and persistence tests cover valid/invalid transitions, idempotent repair, stale versions, terminal precedence, and legacy reads.
- Concurrent scheduling/launch tests prove only one CAS winner per attempt.
- Existing request/run/claim and completion flows remain compatible.

## Task 428: Implement typed Codex execution observations and deterministic classification

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Preserve structured Codex CLI failure evidence through bounded parsing and evidence-ordered classification so exit code alone never decides terminality.

Requirements:
- Parse supported JSONL and machine signals into typed event, category, safe code, rejection type, retryability, exit, stage, began-work, and substantive-work observations.
- Enforce precedence of structured JSONL, machine signal, supported App Server evidence, versioned bounded signatures, then safe unknown.
- Produce nonblank privacy-safe classifications for usage/rate/capacity, configuration, authentication, policy, unsupported CLI, malformed invocation, infrastructure, implementation, and unknown failures.

Constraints:
- Do not use an LLM classifier or persist raw prompts, output, protocol frames, stderr, account identifiers, or secrets.
- Bound all captured text and strengthen redaction before persistence.
- Pin fixtures and capability expectations to observed CLI versions rather than private endpoint assumptions.

Validation:
- Deterministic cases cover structured exit 2, unfamiliar rate text, ambiguous exits, optimistic preflight followed by rejection, genuine failures, unknown-plus-available, and evidence precedence.
- A read-only installed CLI compatibility probe is documented and executable without manufacturing quota exhaustion.
- Privacy/redaction and nonblank-summary tests pass.

## Task 429: Add supported App Server availability and retry policy

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Use only supported installed Codex/App Server capabilities to distinguish temporary executor unavailability from terminal failure and calculate safe retry timing.

Requirements:
- Implement bounded capability probing and supported loopback/stdio health, start/restart, and account/rate-limit reads where available.
- Represent App Server unavailability as a typed non-terminal infrastructure state with bounded rechecks.
- Calculate retry time from the latest future exhausted-window reset plus buffer and deterministic jitter, falling back to capped backoff.

Constraints:
- Do not expose an App Server listener, reverse-engineer private endpoints, consume reset credits, or create tight polling loops.
- Persist only safe availability, capability, policy, CLI version, and retry metadata.
- Retry-now may refresh early but must not bypass retry-after, availability, gates, or CAS.

Validation:
- Tests cover available, exhausted, stale, unsupported, malformed, and unavailable App Server responses.
- Retry/reset/backoff calculations are deterministic, bounded, and race-safe.
- App Server failure does not create false implementation-terminal evidence.

## Task 430: Harden worker startup identity and orphan reconciliation

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Classify worker startup and process-loss states using stage-aware identity and availability evidence rather than PID or heartbeat alone.

Requirements:
- Track run, attempt, launch state, PID, observable command identity, process-start identity, heartbeat, began-work, and substantive-work signals.
- Distinguish scheduled-unclaimed, launching-unspawned, spawned-unbound, owned-not-running, lost-running, zombie, dead, reused-PID, mismatched identity, and inspection denial.
- Add bounded per-stage startup grace plus clean-subprocess validation for repository root, source paths, registry, runtime root, Codex executable, user-home context, and configured overrides.

Constraints:
- PID alone never authorizes recovery.
- After substantive work, ambiguity must enter authority-free NEEDS_INSPECTION rather than blind replay.
- Use typed WORKER_IMPORT_FAILED, WORKER_STARTUP_FAILED, and WORKER_BIND_FAILED outcomes.

Validation:
- Tests cover every orphan/startup class, PID reuse, denied inspection, grace expiry, missing imports/source paths, quota during worker loss, and available-executor orphan analysis.
- Clean LaunchAgent-like subprocess environment validation passes.
- No retry path duplicates a live or ambiguously substantive worker.

## Task 431: Implement exact-once waiting and fresh-authority resume

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Make retryable Codex unavailability durable across lease expiry, worker death, supervisor restart, and Mac reboot, then resume exactly once after full canonical revalidation.

Requirements:
- Suspend or release active authority before publishing WAITING_FOR_EXECUTOR and write no terminal task, request, or implementation evidence while waiting.
- Under the project lock, revalidate request lineage, repository identity, requirement/task fingerprints, eligibility, approvals/mockup gates, terminal absence, conflicts, and active-worker absence before CAS WAITING to a new scheduled attempt.
- Discard expired credentials and acquire fresh authority; treat revoked or drifted authority as a typed gate failure; make terminal evidence win every race.

Constraints:
- Never reuse an expired lease, bypass approval gates, or reinterpret a terminal attempt as waiting.
- Supervisor and manual wakeups must share the same CAS path.
- Keep waiting outside dead-worker terminal reconciliation.

Validation:
- Concurrency tests prove at most one resumed worker across supervisor/manual races and duplicate cycles.
- Tests cover lease expiry, requirement/task drift, terminal-wins-late-retry, conflicting execution, App Server unavailable, retry not due, and fresh claim failure.
- Durable wait/resume survives simulated supervisor and host restart.

## Task 432: Add governed known-defect recovery and legacy safeguards

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Provide an attributable controller-owned way to inspect and supersede narrowly allowlisted historical misclassifications without editing runtime JSON or reopening genuine failures.

Requirements:
- Inspect an exact historical run against immutable evidence, lineage, fingerprints, product outcome, and a versioned defect policy.
- Seal the proposed recovery, require applicable governed authorization, append supersession history, revoke stale authority, and create a fresh request/run/attempt only through normal paths.
- Retain R4/R122 code-2 records as candidates only after exact inspection; keep R119 reconciliation immutable regression input and R116 unowned records inspectable but non-authoritative.

Constraints:
- Reject completed outcomes, cancellations, policy/auth/config failures, implementation/test/validation failures, missing lineage, drift, and arbitrary historical reopening.
- Do not delete, rewrite, or directly mutate historical/runtime JSON records.
- Do not auto-launch legacy unowned work.

Validation:
- Positive fixtures prove exact allowlisted supersession with preserved history and fresh authority.
- Negative fixtures reject every genuine-failure and insufficient-evidence class.
- Recovery is idempotent, replay-safe, privacy-safe, and auditable.

## Task 433: Version and harden the execution supervisor

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Make supervisor operation inspectable, bounded, reload-safe, and single-instance while it reconciles and resumes durable attempts.

Requirements:
- Expose privacy-safe source commit/hash, process start, configuration, classifier, schema, policy, and CLI versions plus source-after-start drift.
- Add bounded cycle aggregates and typed skip reasons for waiting, due, scheduled, checked, resumed, skipped, rejected, launch, and cycle failures.
- Validate installation/imports before safe launchd reload, enforce single-instance/project locking, and reconcile durable state before launching work.

Constraints:
- Do not emit unbounded idle history or duplicate workers during reload.
- Supervisor triggers controller transitions only and owns no independent work authority.
- Do not mutate host services without separate external-action authorization.

Validation:
- Tests cover duplicate cycles, concurrent supervisors, version drift, failed validation, safe restart, state reconciliation, and each skip reason.
- A local non-destructive supervisor installation/reload proof is documented; live host reload remains a separate approved action.
- Observability contains no sensitive runtime content.

## Task 434: Implement the approved interruption and recovery UI

Type: Feature Task
Status: DONE
Requirement: R125

Goal:
Implement the Task 426 approved Control Panel states and actions as a truthful projection of controller-owned interruption and recovery state.

Requirements:
- Render Waiting automatically, Needs inspection, Needs fresh authorization, Failed implementation, Worker infrastructure failure, resumed, and terminal states with project, requirement, attempt, safe category, last attempt, expected retry, App Server state, gate outcome, and permitted action.
- Implement only controller-backed refresh, retry-now, inspection, recovery-review, and navigation actions allowed by the approved mockup.
- Preserve existing Delivery/implementation-run behavior and accessibility across desktop and mobile.

Constraints:
- Task 426 mockup approval is mandatory before this task starts.
- Do not duplicate classification, gating, CAS, or recovery logic in the UI.
- Never show prompts, traces, raw executor output, credentials, account identities, cookies, lease tokens, private paths, or hidden reasoning.

Validation:
- Every approved desktop/mobile route and state matches the mockup and functionality-preservation map.
- UI/controller tests prove action authorization, typed no-launch reasons, safe summaries, and legacy state handling.
- Existing Streamlit navigation, Delivery inspection, waiting/retry, and terminal outcomes regressions pass.

## Task 435: Prove final compatibility and unattended recovery

Type: Validation Task
Status: DONE
Requirement: R125

Goal:
Close R125 using the approved evidence waiver and existing compatibility, natural-interruption, defect-fix, and deterministic verification evidence while recording the unobserved post-fix unattended cycle as accepted residual uncertainty.

Requirements:
- Preserve the 24–25 September natural interruption attempts as evidence that waiting, reset scheduling, and fresh-attempt claiming occurred and exposed the unrelated pending-proposal resume gate.
- Validate the diagnosed gate removal through the existing focused regression suite, compilation, installed CLI compatibility, and privacy checks.
- Record the Product Director evidence waiver and the absence of a successful post-fix naturally occurring unattended production cycle in terminal implementation evidence.

Constraints:
- Do not claim that a successful post-fix naturally occurring unattended production cycle occurred.
- Do not reload the supervisor, recover runtime state, invoke the OpenAI API, fabricate an outage, deploy, publish, commit, or push under this task.
- Preserve bounded privacy-safe evidence and all existing governance gates.

Validation:
- Canonical evidence identifies the two natural interruption attempts, diagnosed resume-gate defect, implemented fix, and focused passing verification.
- Terminal evidence explicitly states that the successful post-fix unattended production cycle was not observed and is accepted residual uncertainty.
- No unsupported production success, supervisor reload, runtime recovery, API invocation, fabricated outage, deployment, publication, commit, or push is claimed.

## Task 436: Decide R117 context-intervention evidence sufficiency

Type: Validation Task
Status: DONE
Requirement: R117

Goal:
Determine whether retained R116 evidence is sufficient to justify exactly one minimal context intervention, or whether R117 should close with no architecture change.

Requirements:
- Reconstruct the R116 baseline, candidate, run-window, quality, guardrail, attribution, and uncertainty evidence from canonical records.
- Define and apply explicit sufficiency thresholds covering quality non-regression, guardrails, attribution confidence, representative scope, and measurable benefit.
- Return one typed outcome: NO_INTERVENTION, MORE_EVIDENCE_REQUIRED, or one named minimal deterministic intervention; compare all listed component families without pre-authorizing any of them.
- Obtain focused read-only OS Learning and architecture findings where they materially test the evidence or system boundary.

Constraints:
- Read-only evidence work only; do not change context composition, prompts, tools, models, routing, capability markers, or application behavior.
- Do not invoke the OpenAI API or Agents SDK, fabricate measurements, infer unavailable Codex token counts, or treat efficiency alone as sufficient.
- Keep evidence privacy-safe, attributable, bounded, and linked to canonical hashes and run identifiers.

Validation:
- The decision cites exact R116 run/evaluation identifiers, hashes, metrics, unavailable signals, and confidence limits.
- An independent reproduction from the same bounded evidence reaches the same classification.
- A no-change outcome is explicitly accepted when thresholds are not met.

## Task 437: Apply the smallest evidence-backed context decision

Type: Feature Task
Status: DONE
Requirement: R117

Goal:
Implement exactly the minimal deterministic intervention selected by Task 436, or record and enforce the evidence-backed decision to make no context change.

Requirements:
- If Task 436 selects NO_INTERVENTION or MORE_EVIDENCE_REQUIRED, make no context-architecture change and persist only a privacy-safe decision/evidence artifact.
- If Task 436 selects an intervention, bind it to the exact role, mode, target, source hashes, selected canonical context, omissions, bounded expansion references, and capability version.
- Keep canonical requirements, tasks, memory, rules, and source documents authoritative; fail closed on stale hashes, missing required context, or unsupported expansion.
- Add focused deterministic tests for the selected delta and its no-change/fail-closed boundaries.

Constraints:
- Task 436 is a hard prerequisite and may authorize at most one narrow intervention.
- Do not build a general context platform, alter canonical truth, expand model/tool authority, change prompts or routing autonomously, or introduce API dependence.
- Preserve existing context behavior unless an exact evidence-backed delta is selected; all derived artifacts remain disposable and hash-linked.

Validation:
- Repository changes match exactly one Task 436 outcome and contain no unselected context components.
- Legacy/default context behavior remains compatible outside the selected scope.
- The no-intervention path produces no application or context-composition changes.

## Task 438: Validate R117 quality and context-preservation evidence

Type: Validation Task
Status: DONE
Requirement: R117

Goal:
Prove that the selected R117 outcome preserves required context, quality, guardrails, authority, privacy, and bounded expansion behavior.

Requirements:
- Run deterministic and retained-evidence comparisons against the exact Task 436 baseline and selected outcome.
- For an implemented intervention, prove omitted context is unnecessary, required context remains reachable, expansion is bounded, hashes detect drift, and quality/guardrails do not regress.
- For a no-change outcome, prove no context behavior or capability marker changed and document the unmet sufficiency thresholds.
- Report unavailable or inconclusive measures explicitly.

Constraints:
- Do not accept token or latency reduction at the cost of quality, grounding, governance, privacy, or guardrails.
- Do not fabricate host-managed prompt or token measurements and do not use unavailable telemetry as positive evidence.
- Verification must be reproducible without OpenAI API billing.

Validation:
- Focused tests and quality/guardrail checks pass for the exact selected outcome.
- Evidence distinguishes measured facts, assumptions, unavailable signals, and residual uncertainty.
- Privacy and public-content checks report no prompts, transcripts, hidden reasoning, credentials, private paths, or unbounded context artifacts.

## Task 439: Reconcile R117 capability and learning outcome

Type: Validation Task
Status: DONE
Requirement: R117

Goal:
Reconcile the R117 outcome and capability state truthfully so later learning cycles can reuse the evidence without treating derived context as product truth.

Requirements:
- Record the exact selected outcome, evidence identifiers, source hashes, tests, omissions, residual uncertainty, and whether any capability marker changed.
- Increment a capability marker/version only when a measurable implemented intervention passed Task 438; otherwise preserve the current marker and record NO_INTERVENTION or MORE_EVIDENCE_REQUIRED.
- Document the bounded expansion path and operator implications when an intervention exists, or the future evidence needed when it does not.
- Close R117 only from attributable terminal implementation evidence covering Tasks 436–439.

Constraints:
- Do not claim an intervention, capability increment, or optimisation benefit that the evidence does not support.
- Do not deploy, publish, commit, push, invoke API mode, or automatically promote broader context behavior.
- Preserve complete R116/R117 lineage and append-only canonical history.

Validation:
- Canonical requirement/task state matches the actual intervention or no-change outcome.
- History contains no fabricated improvement, hidden context, or unsupported capability claim.
- A later OS-learning cycle can identify exactly what changed, what did not, and why.

## Task 440: Define the legacy Task 0 reconciliation contract

Type: Validation Task
Status: DONE
Requirement: R124

Goal:
Lock the exact deterministic eligibility, evidence, preservation, state, idempotency, and history contract before adding a reconciliation mutation.

Requirements:
- Inspect the existing task parser, writer, next-action selection, proposal validation, implementation-evidence path, and representative legacy Task 0 shape.
- Define a verified legacy predicate limited to task number 0 with unresolved canonical requirement links and attributable evidence that the scaffold validation purpose is completed or superseded.
- Select a backward-compatible controller-owned terminal representation that preserves task number, title, body, requirement links, ordering, and historical evidence.
- Specify exact rejection rules for new arbitrary Task 0 creation, genuine active work, missing evidence, known-requirement tasks, unsupported mutations, and direct ordinary completion.

Constraints:
- Read-only contract work only; do not reconcile or mutate any canonical task in this task.
- Do not create R0, relink, delete, renumber, or broaden ordinary task status semantics.
- Use a repository-local representative fixture; do not edit the Career Coach application or project.

Validation:
- The contract maps every R124 acceptance criterion to a deterministic predicate, transition, preserved field, rejection, history event, or test.
- Focused architecture review confirms one controller authority, an idempotent mutation boundary, and no general task-deletion capability.
- The selected representation remains load-compatible with normal positive-number tasks and historical files.

## Task 441: Implement governed legacy Task 0 reconciliation

Type: Feature Task
Status: DONE
Requirement: R124

Goal:
Add one deterministic controller-owned operation that reconciles only verified legacy Task 0 records and excludes them from executable next-action selection without destroying their canonical content.

Requirements:
- Add the approved terminal legacy representation and compatible parser/writer behavior while preserving the original record fields and order.
- Implement a governed reconciliation operation requiring the exact project, Task 0 identity, explicit reason, attributable validation evidence, current source hashes, and eligible canonical state.
- Append a privacy-safe history event recording actor, stable task identity, reason, evidence references or hashes, before/after state, and idempotency identity.
- Make next-action and executable-task selection ignore only successfully reconciled legacy records while leaving inspection available.
- Expose the operation through the existing deterministic controller/MCP boundary with appropriate validation and risk classification.

Constraints:
- Do not enable general deletion, renumbering, arbitrary zero-number creation, PM task completion, or mutation of normal tasks.
- Do not bypass claims, approvals, source-state checks, append-only history, or one-active-requirement behavior.
- Do not change executor routing, API billing, deployment, publication, or external project state.

Validation:
- A valid request preserves the full original legacy record, appends one attributable history event, and is idempotent on replay.
- Stale hashes, missing or unrecognized evidence, mismatched task identity, genuine active work, known requirement links, and unsupported mutations fail closed without canonical changes.
- Existing positive-number task planning, implementation claims, task completion evidence, PM proposals, and next-action behavior remain compatible.

## Task 442: Validate legacy reconciliation end to end

Type: Validation Task
Status: DONE
Requirement: R124

Goal:
Prove R124 removes the false Engineer recommendation for a Career Coach-shaped completed project while preserving governance and all normal workflow behavior.

Requirements:
- Create a regression fixture matching the relevant legacy Task 0 and missing R0 shape without containing private Career Coach data.
- Exercise detection, evidence validation, reconciliation, idempotent replay, persistence reload, history attribution, inspection, and next-action selection end to end.
- Verify the reconciled fixture returns an idle or decision-ready next action when no genuine work remains.
- Cover negative cases for arbitrary Task 0 creation, unresolved active work, missing evidence, known requirement links, stale source state, direct completion, deletion, relinking, renumbering, and unrelated mutation.
- Run focused controller, parser/writer, MCP, PM proposal, implementation-evidence, privacy, and regression checks.

Constraints:
- Do not edit or deploy the Career Coach application or its canonical project files.
- Do not use the OpenAI API or Agents SDK, publish, commit, push, or perform external actions.
- Do not mark R124 complete unless terminal implementation evidence covers Tasks 440–442 and accurately reports any unavailable checks.

Validation:
- The representative fixture no longer produces a false Engineer recommendation after governed reconciliation.
- Every forbidden path fails closed and leaves the canonical task and history unchanged.
- Focused tests, compilation, public-content, Markdown freshness, and diff checks pass or unrelated pre-existing failures are reported precisely.
- Canonical history and terminal evidence identify exactly what was preserved, what changed, and why.

## Task 443: Resume a waiting managed run after verified reset

Type: Feature Task
Status: DONE
Requirement: R124

Goal:
Provide one exact Product Director-authorized controller operation that verifies post-reset Codex availability and atomically resumes the same eligible waiting managed implementation before its old retry-after, without duplicate logical runs or weakened safeguards.

Requirements:
- Add a describe/seal and execute boundary for one exact waiting run and approved requirement lineage; the executing action requires explicit Product Director approval.
- At execution time perform a fresh supported App Server availability read and require healthy service, available=true, and no blocking usage windows.
- Revalidate WAITING_FOR_EXECUTOR status, project/requirement/request/run identity, authorization lineage, current requirement and task hashes, ownership, task scope, absence of a live worker, and no ambiguous substantive-work terminal state.
- Atomically supersede only the obsolete retry timing for that exact run, then reuse the normal compare-and-swap resume claim and launch path.
- Append privacy-safe attributable events for approval, validation outcome, rescheduling, claim, and launch while preserving the original scheduled retry on every failed validation.
- Make concurrent and repeated exact actions idempotent and return the existing current state after one successful claim or launch.
- Expose the operation through the deterministic controller/MCP risk policy and add focused unit, concurrency, bridge, supervisor, and regression tests.

Constraints:
- Do not edit runtime JSON directly, create a second logical implementation run, change canonical requirement/task content during the action, or reuse stale authorization.
- Do not consume reset credits, bypass fresh App Server evidence, resume genuine failures, replay ambiguous substantive work, or add a generic force-resume flag.
- Preserve Tasks 440–442, existing managed-run history, one-active-run coordination, privacy-safe diagnostics, and normal scheduled retry behavior.
- No Agents SDK/API billing, deployment, publication, commit, push, or unrelated executor-routing changes.

Validation:
- A verified available run launches at most one fresh worker attempt before its former retry-after and retains the same logical run, request, requirement, and task lineage.
- Blocked/unavailable windows, App Server failure, stale hashes or authorization, changed status, live worker, mismatched identity, and ambiguous substantive-work evidence fail closed without changing retry timing or launching work.
- Concurrent and repeated approvals produce no duplicate worker or logical run and return a deterministic idempotent result.
- Focused continuity, control-plane, MCP, approval-policy, supervisor, compilation, diff, and relevant regression checks pass; unrelated failures are reported precisely.

## Task 444: Freeze the v2 task-plan evidence contract and failure matrix

Type: Validation Task
Status: DONE
Requirement: R126

Goal:
Define and prove the exact complete-history, target-lineage, mandatory-anchor, bounded-output, privacy, omission-metadata, versioning, compatibility, and fail-closed contract before changing production evidence selection.

Requirements:
- Map every R126 acceptance criterion to a deterministic selector rule, typed field, source availability outcome, capability version, or regression case.
- Define exact target and multi-hop proposal/request/run/authorization lineage identity, mandatory-anchor precedence, newest-first fill order, stable timestamp tie-breaking, and exact R1-versus-R11 matching.
- Define the behavior when anchors are missing, malformed, ambiguous, or exceed the 12-reference cap, including explicit unavailable or lineage-overflow outcomes.
- Define privacy-safe relationship provenance and distinct total-source, scanned, relevant, relevant-omitted, lineage-omitted, source-truncated, payload-byte, and measurement-provenance fields.
- Define v1/v2 read compatibility, immutable evidence-window separation, rollback boundary, and the rule that implementation completion is not operational adoption.

Constraints:
- Read-only contract work only; do not change production selection or capability markers in this task.
- Do not rewrite R116, R117, canonical history, retained v1 artifacts, or existing baselines.
- Do not add UI, prompt, model-routing, API, experiment, deployment, or publication scope.

Validation:
- A focused architecture check confirms one controller-owned selector authority, complete-history coverage before bounding, and fail-closed mandatory-lineage overflow.
- The fixture matrix explicitly covers older-than-200 target events, more-than-12 newer target events, multi-hop lineage, malformed timestamps, deterministic ties, exact ID matching, privacy leakage, legacy loading, unavailable sources, and v1/v2 separation.
- No acceptance criterion relies on raw history, model judgment, free-text omission claims, or retrospective v1 mutation.

## Task 445: Implement complete-history mandatory-lineage evidence selection

Type: Feature Task
Status: DONE
Requirement: R126

Goal:
Implement target-aware-newest-first.v2 so PM task-plan evidence evaluates complete canonical history, reserves provable mandatory target and authorization anchors, stays bounded and privacy-safe, and fails closed when its lineage contract cannot be satisfied.

Requirements:
- Replace the arbitrary newest-200 preselection for targeted task planning with a deterministic complete-history reverse scan or equivalent controller-owned index that proves full coverage.
- Build exact target and multi-hop lineage closure across reviewed safe proposal, request, run, requirement, and authorization identities.
- Reserve required latest approved authorization and linked request/source anchors before filling remaining reference slots newest-first with deterministic ordering.
- Return at most 12 privacy-filtered references with typed safe relationship provenance and no raw event payload.
- Fail closed with explicit source unavailability or lineage-overflow reasons when mandatory anchors cannot fit or be proven.
- Emit decision-auditable source, scan, relevance, omission, lineage, truncation, payload-byte, and measurement-provenance metadata while preserving top-level source hashes and other source availability states.

Constraints:
- Keep authority in controller evidence code and preserve append-only canonical history.
- Do not expose prompts, transcripts, tool output, leases, secrets, bearer values, email addresses, or private absolute paths.
- Do not change non-task-plan PM selection, effective model/tool routing, UI, or external state.

Validation:
- Synthetic fixtures prove an exact target older than 200 events and an approval older than more than 12 newer target events are retained.
- Mandatory-cap overflow, missing lineage, malformed identity, and ambiguous linkage fail closed without a partially authoritative packet.
- Reference order, relationship provenance, omission metrics, and exact payload bytes are deterministic and reproducible.

## Task 446: Isolate v2 capability measurement and preserve legacy evidence

Type: Feature Task
Status: DONE
Requirement: R126

Goal:
Version the corrected task-plan evidence contract as a distinct comparable capability while preserving legacy packet readers, immutable v1 artifacts, and non-task-plan behavior.

Requirements:
- Publish selection policy target-aware-newest-first.v2 and increment only the PM task_plan capability marker.
- Keep legacy and v1 PM evidence packets loadable through backward-compatible typed defaults without rewriting retained artifacts.
- Prevent baseline, candidate, monitoring, and comparison utilities from pooling v1 and v2 capability windows.
- Preserve all source availability states, top-level source hashes, and non-task-plan evidence behavior.
- Expose enough privacy-safe version and measurement provenance for later five-run evaluation without claiming adoption.

Constraints:
- Do not retroactively relabel or mutate v1 runs, baselines, R116/R117 artifacts, or canonical history.
- Do not start a live experiment, invoke Agents SDK/API billing, change the effective PM model, or automatically promote the candidate.
- Rollback must be controller-owned by explicit policy/capability version, not a UI toggle.

Validation:
- Legacy/v1 fixtures deserialize unchanged and v2 fixtures carry the new policy and task-plan-only capability marker.
- Comparison attempts across incompatible v1/v2 windows fail closed or explicitly rebaseline rather than pooling results.
- Non-task-plan PM evidence and unavailable-source reporting remain unchanged.

## Task 447: Validate R126 end to end without claiming adoption

Type: Validation Task
Status: DONE
Requirement: R126

Goal:
Prove the corrected v2 evidence contract, privacy boundary, compatibility, failure behavior, and measurement isolation end to end while leaving operational adoption explicitly inconclusive.

Requirements:
- Exercise complete-history selection, mandatory-anchor retention, multi-hop lineage, newest-first fill, stable tie order, exact requirement matching, and bounded output through controller and PM evidence surfaces.
- Cover older-than-200 target evidence, authorization eviction pressure, mandatory overflow, missing or malformed lineage, malformed timestamps, relevant-versus-unrelated omission counts, byte reproducibility, unavailable sources, and v1/v2 comparison isolation.
- Verify raw prompts, transcripts, tool outputs, lease material, secrets, bearer strings, email addresses, and private absolute paths never enter references, metadata, history, or retained evidence.
- Run focused PM evidence, PM contract, controller, system-learning, privacy, legacy compatibility, and regression checks, including the stale R117 semantic snapshot/reconstruction tests identified by architecture review.
- Record that five compatible v2 operational runs remain required before any latency or adoption conclusion.

Constraints:
- Do not run a paid or live experiment, invoke API mode, deploy, publish, rewrite history, or change UI/model/tool routing.
- Do not mark R116/R117 reopened or reinterpret v1 evidence.
- Do not claim causal latency improvement, successful adoption, or operational threshold satisfaction from deterministic tests alone.

Validation:
- All focused and relevant regression tests pass, or unrelated pre-existing failures are reported precisely with no false completion claim.
- A generated v2 R126 task-plan evidence packet is bounded, privacy-safe, deterministic, carries mandatory lineage, and exposes complete typed measurement provenance.
- Canonical completion evidence states that implementation is verified but operational adoption remains pending five compatible v2 runs with 1.0 quality/guardrail/success, at least 50% byte reduction, and at least 20% median active-latency improvement with confounders disclosed.

## Task 448: Freeze the project-lock ownership contract and nested-acquisition audit

Type: Validation Task
Status: DONE
Requirement: R127

Goal:
Establish the exact controller-owned lock-composition contract and a complete, reviewable inventory of same-project nested acquisition paths before production behavior changes.

Requirements:
- Reproduce the retirement-approval self-deadlock with a deterministic time-bounded harness that fails clearly instead of hanging the suite.
- Trace controller, workspace, storage, approval, retirement, reconciliation, and implementation-run call paths that may enter project_lock while the same project transaction is already active.
- Classify lock-owning entry points, lock-free internal helpers, safe independent acquisitions, and unsafe nested acquisitions, including exception and cleanup paths.
- Select and document one mechanism that supports same-project composition while retaining per-project cross-process flock exclusion, ownership clarity, atomic file updates, and deterministic release.
- Map every R127 acceptance criterion and every audited unsafe path to an implementation change or validation case.

Constraints:
- Read-only contract and audit work only; do not change production lock behavior in this task.
- Do not weaken, remove, force-release, poll, globalize, or replace the file lock with a process-only or thread-only safeguard.
- Do not expand into distributed locking, database migration, UI, deployment, publication, or Agents SDK/API work.

Validation:
- The confirmed retirement path is reproduced under a bounded watchdog and identified at the exact second acquisition.
- The audit lists every in-scope nested path with file/function ownership and its required remediation or proof of safety.
- Architecture checks demonstrate that the selected mechanism handles nesting, concurrency, exceptions, and resource cleanup without weakening cross-process mutual exclusion.
- The contract defines observable invariants and negative cases used by Tasks 449 and 450.

## Task 449: Implement safe project-lock composition across controller transactions

Type: Feature Task
Status: DONE
Requirement: R127

Goal:
Implement the approved lock-ownership contract so the confirmed retirement flow and every audited in-scope nested path complete safely without self-deadlocking.

Requirements:
- Add the selected controller-owned same-project lock-composition mechanism and make ownership, nesting depth or locked-helper boundaries explicit and auditable.
- Update the retirement approval path so implementation-state validation occurs safely inside the existing project transaction without a second blocking acquisition.
- Remediate every unsafe nested acquisition identified by Task 448 across controller, workspace, storage, reconciliation, and implementation-run paths.
- Preserve cross-process flock exclusion, per-project isolation, atomic mutations, rollback, idempotency, proposal and implementation lineage, and append-only history.
- Ensure outermost success and every exception path release the underlying lock and file descriptor exactly once without leaking ownership to later operations.
- Document safe lock-owning and already-locked entry points close to the implementation boundary.

Constraints:
- Do not disable synchronization, use an unsafe thread-local-only bypass, add a broad global lock, delete lock files, force-unlock another owner, or rely on polling.
- Do not change public workflow semantics, canonical product formats, unrelated executor routing, UI behavior, deployment, publication, or API billing.
- Preserve unrelated worktree changes and keep edits bounded to R127.

Validation:
- Retirement proposal approval returns within the bounded test window and records one atomic retirement transition when valid.
- Every audited same-process nested path completes without deadlock and retains the documented transaction boundary.
- A competing process remains blocked until the outermost project transaction releases, then proceeds exactly once.
- Injected exceptions leave canonical and runtime state consistent and permit a subsequent acquisition with no leaked ownership or descriptor.

## Task 450: Validate deadlock removal, concurrency safety, and workflow compatibility

Type: Validation Task
Status: DONE
Requirement: R127

Goal:
Prove R127 eliminates indefinite nested-lock hangs while preserving cross-process exclusion, failure atomicity, idempotency, resource cleanup, and existing workflow behavior.

Requirements:
- Exercise the confirmed retirement approval end to end with a hard timeout and verify a recurrence becomes a clear failure rather than a stuck test process.
- Cover representative nested compositions, multiple nesting levels if supported, repeated/idempotent calls, exceptions at each acquisition depth, and subsequent reacquisition.
- Run real multiprocess contention tests proving same-project serialization and independent-project concurrency without duplicate mutation or history.
- Verify ordinary PM approvals, requirement and task mutations, implementation reconciliation, external-approval state, append-only history, and source-state checks remain compatible.
- Run focused storage, workspace, controller, retirement, concurrency, resource-leak, compilation, and relevant broad unit checks; confirm broad discovery progresses beyond the formerly hanging retirement test.
- Record the selected mechanism, audited paths, changed files, exact commands and results, unrelated failures, and any residual risk in terminal implementation evidence.

Constraints:
- Tests must use bounded waits and deterministic coordination; do not introduce flaky sleeps or leave child processes, locks, or descriptors behind.
- Do not mark R127 complete if the confirmed path still hangs, cross-process exclusion weakens, rollback tears state, or an audited unsafe nested path remains unresolved.
- Do not deploy, publish, commit, push, invoke API mode, or remediate unrelated pre-existing failures.

Validation:
- All R127-focused tests pass repeatedly within bounded time with no hanging process or leaked resource.
- Concurrent same-project mutations serialize, different-project operations remain independent, and replay produces no duplicate canonical or history effects.
- Broad unit discovery advances past the prior retirement-test stall; unrelated failures are reported precisely with their separation from R127.
- Canonical evidence links Tasks 448-450 to the approved R127 authorization and accurately states what was proven and any remaining limitations.

## Task 451: Validate the R128 context architecture and rendered operator experience

Type: Validation Task
Status: DONE
Requirement: R128

Goal:
Freeze the product journey, trust boundaries and architecture for context packages before application implementation begins.

Requirements:
- Audit existing R112-R117 and R126 telemetry, evidence-selection, context attribution, workflow and UI surfaces to produce a functionality-preservation map.
- Define the ContextPackage trust model, source precedence, privacy classes, mandatory lineage, compatibility, lifecycle, derived-state boundary, context-budget and bounded-expansion invariants at architecture level.
- Render desktop and mobile mockups covering context overview, package detail, provenance, budget, cache reuse, exclusions, conflict/stale state, expansion history, unavailable evidence and failure states.
- Show where the operator can understand savings and quality evidence without exposing unnecessary raw context or implying complete host-prompt visibility.
- Obtain explicit Product Director approval of the rendered mockups and preservation map before any application-surface implementation begins.

Constraints:
- Validation and artifacts only; do not implement the application surface or production context engine in this task.
- Preserve all existing workflow, Operations, requirement, Delivery and approval behavior in the preservation map.
- Do not select a hosted vector database, invoke API mode, download models, expose private content or authorize production routing changes.

Validation:
- Architecture review confirms authority, privacy, invalidation, fail-closed and compatibility boundaries.
- Experience and UI review cover the complete desktop/mobile state set and ensure provenance, exclusions and uncertainty remain understandable.
- Rendered artifacts and the preservation map are inspectable in the repository and explicitly approved by the Product Director.

## Task 452: Implement the versioned ContextPackage contract and deterministic assembly

Type: Feature Task
Status: DONE
Requirement: R128

Goal:
Create the controller-owned package manifest and deterministic assembly boundary that all later retrieval and reuse depend on.

Requirements:
- Define versioned package, source-reference, exclusion, provenance, privacy, freshness, budget, conflict, expansion and compatibility records bound to project, requirement, task, role, mode, capability and source hashes.
- Implement deterministic source precedence, mandatory-lineage reservation, stable ordering, explicit unavailable states and fail-closed budget overflow.
- Keep canonical Markdown and controller evidence authoritative while packages remain derived, reproducible and namespace-isolated.
- Emit attributable size units and named OS contribution measurements without inventing tokens or full-prompt coverage.

Constraints:
- Do not store prompts, hidden reasoning, credentials, lease tokens or unrelated private content.
- Do not change executor selection or make package generation authoritative over canonical sources.
- Maintain backward compatibility with existing R112-R117 observations and evidence packets.

Validation:
- Round-trip and schema tests cover legacy loading, identity, provenance, unavailable fields and compatibility changes.
- Adversarial tests cover missing anchors, precedence conflict, privacy mismatch, stale sources and budget overflow.
- Repeated assembly from identical inputs produces the same identity and ordering.

## Task 453: Build the rebuildable project context index and exact graph-aware retrieval

Type: Feature Task
Status: DONE
Requirement: R128

Goal:
Provide trustworthy local discovery of relevant canonical and repository evidence without making the index a source of truth.

Requirements:
- Index approved canonical product sources, safe implementation evidence, tests, repository symbols and dependency relationships with stable source identity and content hashes.
- Implement exact and relationship-aware retrieval for role, mode and work identities, including mandatory target and authorization lineage.
- Make index construction incremental and rebuildable, with missing, corrupt, stale and incompatible states reported explicitly.
- Enforce project, repository, visibility and privacy namespace isolation at ingestion and query time.

Constraints:
- Derived index records cannot override source content or approvals.
- Do not require semantic embeddings for minimum functionality.
- Do not copy private project material into public project artifacts or cross-project results.

Validation:
- Tests cover rebuild equivalence, incremental updates, deleted/moved sources, symbol/dependency changes, corruption and stale generations.
- Cross-project and privacy-isolation tests prove no unauthorized retrieval.
- Representative PM, Architect, Engineer and QA queries retain required lineage and relevant sources deterministically.

## Task 454: Add content-addressed reuse, invalidation and conflict-safe deduplication

Type: Feature Task
Status: DONE
Requirement: R128

Goal:
Reuse unchanged context safely while invalidating every package affected by source, policy, capability or privacy change.

Requirements:
- Key packages and safe derived summaries by complete source, selection-policy, capability, compatibility and privacy fingerprints.
- Implement incremental invalidation and explainable cache-hit, miss and bypass reasons.
- Deduplicate overlapping instructions and evidence while retaining authoritative precedence, contradictions, supersession and mandatory anchors.
- Prevent cache reuse across incompatible projects, roles, modes, policies, privacy classes or stale approvals.

Constraints:
- Caches are derived and disposable; deletion or corruption cannot damage canonical state.
- Never reuse summaries when the underlying source, policy or authority changed.
- Do not hide contradictory evidence to improve compression.

Validation:
- Tests cover exact reuse, every invalidation dimension, collisions, corrupt entries, concurrent readers/builders and safe rebuild.
- Conflict fixtures preserve both authoritative resolution and visible contrary evidence.
- Measurements distinguish reused bytes, newly assembled bytes and unavailable token/cache telemetry.

## Task 455: Add optional local semantic retrieval and bounded context expansion

Type: Feature Task
Status: DONE
Requirement: R128

Goal:
Improve discovery beyond exact relationships while keeping semantic assistance local, attributable, optional and safely bounded.

Requirements:
- Add a replaceable local semantic retrieval/reranking adapter whose results retain source identity, score semantics, model/profile fingerprint and privacy namespace.
- Combine semantic candidates with deterministic mandatory and graph-aware selection without allowing similarity to outrank active authority or constraints.
- Support typed insufficient-context feedback and bounded expansion rounds that record reason, added evidence, budget effect and lineage.
- Fail back to exact and graph-aware retrieval when the semantic runtime is unavailable, incompatible or below confidence.

Constraints:
- No automatic model download, API execution, public serving or cross-project embedding store.
- Semantic results remain untrusted candidates and cannot establish product truth.
- Prevent unlimited cumulative context and repeated expansion loops.

Validation:
- Real local validation runs only against an already available approved profile; deterministic mocks cover absence and drift.
- Tests cover low-confidence results, adversarial similarity, namespace isolation, bounded rounds and deterministic fallback.
- Expansion improves approved fixtures without losing mandatory evidence or breaking budgets.

## Task 456: Implement the approved context transparency surface

Type: Feature Task
Status: DONE
Requirement: R128

Goal:
Expose package composition, provenance, reuse, budgets, omissions, conflicts and expansion to operators using the approved mockups.

Requirements:
- Implement every approved desktop and mobile route/state from Task 451.
- Show role/mode/work identity, package freshness, source categories, privacy-safe provenance, budget use, cache behavior, exclusions, conflicts, expansion history and evidence availability.
- Explain measured OS contributions separately from unknown host-managed context and distinguish bytes, characters and tokens correctly.
- Keep diagnostics bounded and prevent raw private context, credentials, prompts, hidden reasoning or lease data from rendering.

Constraints:
- Do not begin until Task 451 mockups and preservation map receive explicit Product Director approval.
- Preserve mapped existing navigation, Operations, Delivery, approval and accessibility behavior.
- The UI is a projection of controller-owned state and cannot independently assemble, mutate or approve context.

Validation:
- Page-by-page and state-by-state comparison matches the approved desktop/mobile mockups.
- Accessibility, responsive layout, empty/error/stale/conflict and privacy-redaction checks pass.
- Functionality-preservation mapping proves every retained behavior remains reachable.

## Task 457: Validate context efficiency, quality and safe adoption end to end

Type: Validation Task
Status: DONE
Requirement: R128

Goal:
Prove the context engine is reliable and determine whether it improves successful quality-controlled workflows without overclaiming unavailable evidence.

Requirements:
- Run representative PM, Architect, Engineer, QA and OS Learning package scenarios across exact, graph, cached, semantic-unavailable and expansion paths.
- Compare baseline and candidate success, deterministic quality, guardrails, retries, latency, measured context bytes, available token/cache evidence and downstream rework using compatible capability windows.
- Exercise privacy isolation, stale sources, corrupt index/cache, required-lineage overflow, telemetry loss, process interruption, concurrency and rebuild recovery.
- Document whether the result is adopted, rejected or inconclusive under explicit minimum evidence and falsification rules; reduced bytes alone cannot cause adoption.
- Verify no regression to canonical workflow, approvals, executor authority, R107-R117 learning evidence or R126 lineage behavior.

Constraints:
- Do not invent token, cost, cache or prompt-coverage values and do not pool incompatible observation windows.
- Do not change production routing, prompts, permissions, models, deploy or publish as part of validation.
- Report unrelated broad-suite failures separately.

Validation:
- Focused contract, index, cache, retrieval, privacy, UI and integration suites pass.
- Comparable evidence supports the exact terminal adoption decision, or the requirement records an honest insufficient-evidence boundary.
- Canonical implementation evidence lists changed files, tests, mockup fidelity, measurement limitations and residual risks.

## Task 458: Validate the R129 local-intelligence architecture and rendered operator experience

Type: Validation Task
Status: DONE
Requirement: R129

Goal:
Freeze the trust model, capability taxonomy, available-local-profile boundary and complete operator journey before application implementation.

Requirements:
- Audit R120 executor behavior, R128 context packages and existing Operations surfaces into a functionality-preservation map.
- Define controller authority, model/profile identity, capability evidence, privacy, hardware state, shadow evaluation, eligibility, drift, suspension, fallback and no-ping-pong invariants.
- Inspect only already-available compatible local runtimes and profiles; represent unavailable profiles explicitly and select no download-dependent baseline.
- Render desktop and mobile mockups covering capability matrix, profile detail, task capability evidence, resource pressure, drift/suspension, routing eligibility, fallback reasons, unavailable runtime and insufficient-evidence states.
- Obtain explicit Product Director approval of the rendered mockups, architecture and preservation map before implementing the operator-visible application surface.

Constraints:
- Validation and artifacts only; do not implement the application surface or production routing.
- Do not download models, accept licences, expand storage, invoke API mode, expose services or disclose private prompts.
- Preserve existing executor, approval, lease, routing and Operations behavior in the preservation map.

Validation:
- Architecture review confirms authority, privacy, resource, eligibility and fail-closed boundaries.
- Rendered desktop/mobile artifacts cover all named states and are inspectable in the repository.
- Product Director explicitly approves the rendered artifacts and preservation map.

## Task 459: Implement versioned local model, hardware and capability contracts

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Create controller-owned, machine-aware but non-canonical contracts for local profiles, hardware capacity and bounded task capabilities.

Requirements:
- Define stable provider, model, version, quantisation, context, schema/tool support, privacy and hardware identities.
- Define task capability profiles for the approved task taxonomy with permissions, tools, context ceilings and risk limits.
- Discover local hardware and already-installed runtime availability without making machine-specific observations canonical product truth.
- Represent unavailable, incompatible, unlicensed, stale and changed profiles explicitly.

Constraints:
- Profiles cannot expand their own permissions, tools, context or model scope.
- Do not download or run unapproved models, expose a service, or replace canonical requirements and controller evidence.
- Remain compatible with R120 Executor and ExecutionManager interfaces.

Validation:
- Schema and round-trip tests cover identity, version changes, unavailable fields and legacy compatibility.
- Hardware fixtures cover supported Apple silicon, missing runtime, memory pressure and incompatible profiles.
- Privacy and namespace tests prevent cross-project or public exposure of private model evidence.

## Task 460: Build quality-controlled shadow evaluation and successful-outcome economics

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Measure which local profile can complete each bounded task type without using nominal model size or raw request price as eligibility evidence.

Requirements:
- Build deterministic fixtures and shadow-evaluation records for schema validity, groundedness, tests, quality, guardrails, latency, memory, corrections, escalation, rework and measurable cost per successful outcome.
- Bind results to exact profile, capability, context-policy and evaluator versions with attributable provenance.
- Define sufficient-evidence thresholds, incompatible-window rules and explicit inconclusive outcomes.
- Keep real local execution limited to already-available approved profiles and support a no-runtime evidence path.

Constraints:
- Shadow results cannot authorize production routing on their own.
- Do not invent unavailable token, energy or monetary measurements or pool incompatible capability windows.
- Avoid storing prompts, hidden reasoning, credentials or unrelated private content.

Validation:
- Deterministic success, failure, correction, escalation, drift and telemetry-loss fixtures pass.
- Repeated evaluation is reproducible and version changes invalidate comparability.
- A cheap but low-quality or high-rework profile is not marked eligible.

## Task 461: Add bounded local resource coordination and warm-profile lifecycle

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Coordinate local model loading and concurrency within measured hardware limits without destabilising the host or making runtime state canonical.

Requirements:
- Implement bounded concurrency, admission, warm reuse, idle unload and resource-pressure suspension around approved local profiles.
- Use measured memory and runtime availability with deterministic safety margins and explicit degraded/unavailable states.
- Preserve exact work identity and cleanup across cancellation, failure and process restart.
- Expose privacy-safe resource observations for evidence and operator projection.

Constraints:
- No automatic model downloads, licence acceptance, storage expansion, public/LAN binding or unbounded parallel loading.
- Machine state remains derived and rebuildable.
- Resource coordination cannot weaken executor leases, approvals or task scope.

Validation:
- Tests cover concurrent admission, pressure, unload, crash recovery, stale observations and unavailable runtime.
- No workload starts when declared capacity or profile compatibility is insufficient.
- Warm reuse cannot cross incompatible profile, privacy or capability identities.

## Task 462: Integrate evidence-qualified eligibility, drift suspension and typed fallback

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Expose only sufficiently evidenced local capabilities to ExecutionManager while preserving deterministic and Codex fallback without ping-pong routing.

Requirements:
- Derive eligibility from compatible successful-outcome evidence, guardrails, freshness and current resource availability.
- Automatically suspend or demote eligibility after material quality, safety, reliability, profile or hardware drift.
- Record one typed concrete reason for local selection, bypass, escalation and terminal fallback.
- Prevent repeated tier oscillation and preserve deterministic/Codex paths when local evidence is insufficient.

Constraints:
- Do not change production routing policy or autonomously promote a profile as part of this task.
- Eligibility cannot override risk, permission, tool, privacy, context or approval boundaries.
- Preserve R120 executor contracts and R128 context-package identity.

Validation:
- Routing fixtures cover eligible, insufficient evidence, regression, drift, pressure, unavailable runtime and no-ping-pong fallback.
- Concurrent updates are atomic and idempotent.
- Local failure never removes the authorized deterministic or Codex recovery path.

## Task 463: Implement the approved local-intelligence capability surface

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Implement the Task 458-approved capability matrix and diagnostic states as a privacy-safe read-only controller projection.

Requirements:
- Implement every approved desktop/mobile route and state for profile capability, evidence sufficiency, drift, resource pressure, routing eligibility and fallback reasons.
- Separate measured successful-outcome economics from unavailable or estimated values.
- Keep raw private prompts, credentials, hidden reasoning, lease data and unrestricted runtime controls out of the UI.
- Preserve mapped Operations navigation, accessibility and existing behavior.

Constraints:
- Do not begin until the Product Director approves Task 458 rendered artifacts and preservation map.
- The UI cannot independently download, load, promote, route, approve or mutate model capability.
- Do not imply eligibility or savings when evidence is insufficient.

Validation:
- Page-by-page and state-by-state desktop/mobile comparison matches the approved mockups.
- Accessibility, responsive, empty, unavailable, stale, drift, pressure and privacy-redaction checks pass.
- The preservation map confirms all retained behavior remains reachable.

## Task 464: Validate R129 safety, economics and adoption end to end

Type: Validation Task
Status: DONE
Requirement: R129

Goal:
Prove the local-intelligence fabric is reliable and record an adopt, reject or inconclusive decision without overclaiming economic benefit.

Requirements:
- Exercise approved task types across available local, unavailable local, deterministic and Codex fallback paths.
- Compare compatible windows using success, deterministic quality, guardrails, latency, memory pressure, corrections, escalation, rework and measurable cost per successful outcome.
- Test profile/model change, hardware drift, corrupt evidence, telemetry loss, interruption, concurrency, privacy isolation and rebuild recovery.
- Document the exact adoption decision, minimum evidence, limitations and residual risks.

Constraints:
- No production routing change, model download, licence acceptance, API mode, deployment, publication or autonomous promotion.
- Do not treat latency, bytes or nominal cost alone as successful economics.
- Report unrelated broad-suite failures separately.

Validation:
- Focused contract, evaluation, resource, routing, privacy, UI and integration suites pass.
- Real local validation runs only when an already-installed approved profile is available; otherwise the explicit unavailable path is the valid result.
- Canonical evidence lists changed files, mockup fidelity, tests, measurement limits and the justified terminal decision.

## Task 465: Reconcile verified obsolete continuity before R129 handoff

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Remove the obsolete R124 managed-continuity blocker through a narrow controller-owned reconciliation, then restore a single authorized R129 implementation handoff without changing immutable terminal history.

Requirements:
- Under the project lock, identify a NEEDS_INSPECTION continuity run only through its exact queue_request_id and immutable first codex_work_resolved terminal event.
- Require the first terminal outcome to be COMPLETED and require a matching completed controller implementation/evidence run for the same requirement and recorded terminal implementation_run_id.
- Require no live worker and no substantive unmatched continuity output before transition.
- Move only the verified obsolete continuity record to terminal SUPERSEDED state while preserving its original run and controller lineage; append privacy-safe replacement lineage and the first-terminal event identity.
- Make reconciliation and history repair idempotent, concurrency-safe and recoverable after partial writes.
- After reconciliation, repair the prepared R129 handoff or create one fresh retry using the approved amendment authorization and a new retry identity, with no duplicate logical or controller run.

Constraints:
- Preserve the queue request's immutable first terminal outcome and do not reopen or rewrite R124.
- Do not directly edit runtime JSON or add a general force-close mechanism.
- Fail closed for missing or mismatched request, requirement, controller run, implementation evidence, source state, live-worker state, substantive output or ambiguous lineage.
- Preserve Tasks 458–464, existing approvals, source hashes, privacy boundaries and one-active-implementation invariant.
- Do not invoke the Agents SDK, deploy, publish or change unrelated executor routing.

Validation:
- Reproduce and repair the exact stale R124-to-R129 blocking shape while preserving the completed queue outcome.
- Verify replay, concurrent calls and partial-write recovery are exact-once and append at most one reconciliation event.
- Verify mismatched requirement/run lineage, missing completion evidence, non-COMPLETED terminal states, live workers, substantive output and source drift all remain unchanged and blocked.
- Verify a subsequent R129 handoff obtains one valid implementation authority and cannot create duplicate managed or controller runs.
- Run focused controller, queue, continuity, implementation-worker and relevant regression tests.

## Task 466: Recover unsupported managed-model rejection and resume R129 exactly once

Type: Feature Task
Status: DONE
Requirement: R129

Goal:
Prevent unsupported Codex account/model selections from stranding managed work, terminally preserve the exact rejected R129 attempt, and restore one current authorized R129 retry without weakening the ambiguity gate.

Requirements:
- Preflight explicitly configured managed Codex models against the active account and installed client before spawning; use only a supported configured/default Codex-native model or fail closed.
- Classify the exact account/model incompatibility as pre-execution only when an allowlisted structured diagnostic, zero input/output tokens, no item or command execution events, no completion output and no live worker agree; do not treat thread-start or terminal-error metadata alone as substantive implementation work.
- Under the project lock, terminally reconcile the affected rejected R129 continuity attempt without claiming implementation completion, preserving its attempt, queue, authorization and history lineage with privacy-safe evidence.
- Create at most one fresh retry with current requirement/task hashes, approved amendment authorization and a new retry identity; preserve exact-once queue and controller ownership.
- Keep recovery atomic, idempotent, concurrency-safe and recoverable after partial writes; replay must be a no-op.
- Fail closed for tokens, item or command events, completion output, unrecognised diagnostics, source drift, stale authorization, live workers, mismatched lineage or any ambiguity.

Constraints:
- Preserve Tasks 458–465, the existing conservative inspection behavior for arbitrary failures and all immutable terminal history.
- Do not directly edit runtime JSON or create a general force-close, blind-replay or arbitrary model-fallback mechanism.
- Remain Codex-native; do not invoke or silently fall back to the Agents SDK/API backend.
- Do not download models, change production routing, deploy, publish, modify the Streamlit UI, or implement the R129 application surface before explicit Task 458 artifact approval.

Validation:
- Cover supported explicit model, compatible default model and fail-closed unsupported preflight paths.
- Reproduce the exact zero-token unsupported-model shape with thread-start and terminal failure, and prove it is safely distinguished from item/command work, token use, completion output and unknown diagnostics.
- Verify terminal attempt preservation, current-source retry issuance, exact-once idempotency, concurrency and partial-write recovery.
- Verify stale hashes, stale authorization, live worker, mismatched lineage and ambiguous evidence leave the run unchanged and blocked.
- Run focused executor-continuity, implementation-worker, controller, queue and relevant regression tests, then verify one fresh R129 handoff can proceed without a duplicate logical run.

## Task 467: Validate the R130 architecture and rendered hybrid-graph operator experience

Type: Validation Task
Status: DONE
Requirement: R130

Goal:
Materialise the reviewed controller-owned architecture and obtain Product Director approval of the complete desktop/mobile execution-graph experience before application-surface implementation.

Requirements:
- Document graph compiler, controller authority, node scheduler, checkpoint store, executor adapter, validator, mutation lane, terminal reconciliation and read-only projection boundaries.
- Render desktop and mobile mockups covering graph overview, node detail, critical path, executor use, checkpoint reuse, escalation, waiting approval, partial failure, stale invalidation, cost and terminal outcome states.
- Create a functionality-preservation map from R130 and existing Operations, context-package, local-intelligence, approval, lease and recovery behavior to every route and state.
- Obtain explicit Product Director approval of the rendered mockups, architecture and preservation map before Task 473 begins.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- Artifacts and validation only; do not implement the application surface or enable production graph routing.
- Place the future operator surface in deployment-console, not the legacy Streamlit dashboard.

Validation:
- Architecture review confirms controller ownership, single-authority lineage, privacy, exact-once mutation and fail-closed recovery boundaries.
- Rendered desktop/mobile artifacts cover all named routes and states and are inspectable in the repository.
- Product Director explicitly approves the artifacts and preservation map.

## Task 468: Implement typed execution-graph contracts and deterministic compilation

Type: Feature Task
Status: DONE
Requirement: R130

Goal:
Define a versioned, canonical-lineage-bound graph and compile known approved work patterns without creating new authority or scope.

Requirements:
- Define graph, node, dependency, input, output, risk, tool, schema, executor, validator, retry, escalation, resource budget and checkpoint contracts.
- Bind every graph to exact project, requirement, task, authorization, source hashes, context-package policy and capability fingerprint.
- Reject cycles, dangling dependencies, incomplete outputs, authority widening, unbounded decomposition and unsupported mutation ordering.
- Provide deterministic compilers for approved known patterns and a bounded local-decomposition envelope whose output is accepted only after schema, completeness, lineage and risk validation.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- Compilation cannot create requirements, tasks, approvals, tools or repository scope.
- Bounded local decomposition remains ineligible unless R129 evidence and every compiler guard pass.

Validation:
- Round-trip and compatibility tests cover every contract and version.
- Fixtures reject cycles, incomplete decomposition, stale lineage, scope expansion and invalid mutation ordering.
- Known-pattern compilation is deterministic and idempotent.

## Task 469: Build content-addressed checkpoints and dependency revalidation

Type: Feature Task
Status: DONE
Requirement: R130

Goal:
Reuse validated completed node outputs after restart or allowance recovery without reusing stale, incompatible or privacy-crossing evidence.

Requirements:
- Store privacy-safe content-addressed node outputs with graph, node, input, dependency, policy, validator, executor and source fingerprints.
- Revalidate source state, policy, dependencies, privacy namespace and validator version before reuse.
- Represent hit, miss, stale, invalid, corrupt and quarantined states with typed reasons.
- Keep checkpoint storage rebuildable and separate from canonical product truth.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- Never persist prompts, hidden reasoning, credentials, lease tokens or unrestricted model output.
- Checkpoint reuse cannot bypass a mutation receipt, approval or current implementation authority.

Validation:
- Restart, reset, compatible-reuse, stale-input, policy-change, dependency-change, corruption and cross-project isolation fixtures pass.
- Replay is idempotent and invalid checkpoints remain unused with attributable reasons.

## Task 470: Implement bounded graph scheduling and serialized mutation lanes

Type: Feature Task
Status: DONE
Requirement: R130

Goal:
Run genuinely independent read-only nodes concurrently while serializing mutations and approval-bound work under explicit budgets.

Requirements:
- Schedule ready nodes by dependency state, critical path, resource budget, context budget and executor availability.
- Run only independent read-only nodes concurrently with bounded workers and cancellation propagation.
- Serialize repository, canonical-state, external-action and approval-bound nodes through controller-owned mutation lanes and idempotency identities.
- Expose waiting, blocked, retryable, failed, cancelled and terminal node states without treating wait as failure.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- No simultaneous conflicting writers or implicit external action.
- Scheduler state cannot supersede canonical task, claim, approval or implementation state.

Validation:
- Concurrency tests prove independent reads overlap while conflicting mutations never do.
- Tests cover resource exhaustion, cancellation, approval waits, dependency failure, deadlock prevention and deterministic terminal ordering.

## Task 471: Route and validate nodes through evidence-qualified hybrid executors

Type: Feature Task
Status: DONE
Requirement: R130

Goal:
Select the lowest evidence-qualified executor per node and escalate only the insufficient node with its minimum necessary context.

Requirements:
- Adapt graph nodes to R120 ExecutionManager and R129 capability eligibility without giving executors controller authority.
- Use R128 context packages per node and record bounded context, executor, validation, correction and escalation evidence.
- Require node-specific schema, groundedness, tool, test and safety validators before accepting model output.
- Prevent self-escalation, same-tier loops, tier ping-pong, duplicate side effects and authority widening.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- Production routing remains observation-gated until representative validation supports adoption.
- An executor may return output or failure evidence but cannot mutate graph scope, policy, approvals or permissions.

Validation:
- Fixtures cover deterministic, local, Codex, unavailable, insufficient-evidence, invalid-output, correction and escalation paths.
- Only the failed node and necessary context escalate; validated siblings are not repeated.
- No-ping-pong and bounded-attempt invariants hold under concurrent updates.

## Task 472: Add durable orchestration, interruption recovery and exact-once reconciliation

Type: Feature Task
Status: DONE
Requirement: R130

Goal:
Resume graph execution safely after interruption and reconcile all node outcomes to one authoritative controller-owned workflow result.

Requirements:
- Persist rebuildable graph runtime state with one controller execution identity and exact requirement/task/implementation lineage.
- Recover from process interruption, quota wait, executor loss and partial writes by revalidating checkpoints and current authority.
- Commit mutation receipts and terminal graph reconciliation exactly once under the project lock.
- Fail closed on ambiguous lineage, stale source state, live conflicting workers, unmatched output or terminal-state disagreement.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- Do not rewrite terminal history or infer completion from prose.
- Graph completion cannot bypass record_implementation_evidence or produce a second authoritative outcome.

Validation:
- Crash-boundary, partial-write, replay, concurrent-resume, stale-claim and quota-reset fixtures pass.
- Exactly one terminal outcome and at most one side effect per mutation identity are recorded.
- Ambiguous or stale recovery remains blocked with privacy-safe evidence.

## Task 473: Implement the approved hybrid execution graph web workspace

Type: Feature Task
Status: DONE
Requirement: R130

Goal:
Implement the Task 467-approved read-only operator experience in the deployment web application.

Requirements:
- Implement every approved desktop/mobile route and state for graph progress, dependencies, critical path, executor use, checkpoints, escalation, budgets, failures and terminal reconciliation.
- Expose a privacy-safe controller projection with typed unavailable, stale, waiting, blocked and insufficient-evidence states.
- Preserve existing deployment-console navigation, accessibility, responsive behavior and mapped Operations functionality.
- Keep approvals, routing changes, retries and mutations in their governed controller flows; the graph UI is not an independent authority.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- Do not begin until Task 467 artifacts are explicitly approved.
- Do not implement this surface in Streamlit or expose secrets, prompts, hidden reasoning or lease tokens.

Validation:
- Page-by-page and state-by-state desktop/mobile comparison matches approved mockups.
- Accessibility, responsive, privacy-redaction, empty, stale, partial-failure and unavailable-state tests pass.
- The preservation map confirms every retained behavior remains reachable.

## Task 474: Validate R130 reliability, economics and adoption end to end

Type: Validation Task
Status: DONE
Requirement: R130

Goal:
Prove hybrid graphs reduce Codex work or repeated execution without quality, safety, latency or rework regression, then record an adopt, reject or inconclusive decision.

Requirements:
- Run representative deterministic, local, Codex and mixed graphs across success, partial failure, interruption, retry, escalation and recovery paths.
- Compare compatible baselines using completed nodes reused, repeated work avoided, Codex executor use, latency, corrections, escalation, rework and available cost-per-success evidence.
- Test cycles, incomplete decomposition, stale inputs, concurrent nodes, mutation ordering, corrupt checkpoints, privacy isolation and exact-once terminal reconciliation.
- Document adoption scope, evidence limitations, residual risks, rollback boundary and any follow-up requirement.

Constraints:
- Preserve controller authority, exact approved R130 scope, one active requirement, implementation claims, approval gates, repository boundaries and external-action gates.
- Do not create a second task system, allow executors to authorize graph scope, invoke Agents SDK/API mode, deploy, publish or widen permissions.
- Treat model output as untrusted until node-specific validation succeeds; retain privacy-safe evidence only.
- No deployment, public action, API mode or autonomous production promotion.
- Do not infer unavailable token, price, energy or causal savings evidence.

Validation:
- Focused contract, compiler, checkpoint, scheduler, routing, recovery, privacy, web UI and integration suites pass.
- Representative comparison demonstrates improvement or records an explicit inconclusive/reject result without overclaiming.
- Canonical evidence lists files, tests, mockup fidelity, measurement limits and the justified terminal decision.

## Task 475: Validate the rendered R138 private desktop and phone experience

Type: Validation Task
Status: DONE
Requirement: R138

Goal:
Render and approve the exact production-route experience and preservation envelope before application or host implementation begins.

Requirements:
- Render the complete `/deployments/` experience at desktop and phone sizes, covering Deployment, Local intelligence, Execution graphs, node detail, exceptions, unavailable API, health failure and rollback-safe states.
- Create a functionality-preservation map from the approved R122, R129, R130 and existing private-host behavior to every route and state; presentation may simplify but must not remove behavior.
- Record privacy-safe identities for the source candidate, installed release, LaunchAgent, loopback health and private route without storing private hostnames or secrets.
- Define exact preflight, promotion, rollback and post-switch checks and obtain explicit Product Director approval of the rendered mockups and preservation map before Tasks 476-478 begin.

Constraints:
- Preserve proposal 392d5032-1f26-48f2-a756-7ba74b9b0361 revision 1, controller authority, one active requirement and repository boundaries.
- Keep the service loopback-bound and reachable only through the existing private Caddy/Tailscale boundary; add no public, router-forwarded or unauthenticated LAN exposure.
- Do not change Hearth, Career Coach, Streamlit, unrelated routes, secrets, hosted data, graph routing authority or Agents SDK/API mode.
- Treat installation, Caddy reload and release-pointer promotion as a separately approved exact external action.

Validation:
- Rendered desktop and mobile artifacts cover the core routes, navigation and primary success, unavailable, exception and recovery states.
- Page-by-page and state-by-state comparison preserves the approved R130 interface and existing Operations behavior.
- Product Director explicitly approves the rendered mockups and functionality-preservation map before application implementation.

## Task 476: Prepare the production web-console release for private phone access

Type: Feature Task
Status: DONE
Requirement: R138

Goal:
Create a versioned, self-contained release that serves the approved workspaces behind the existing private path.

Requirements:
- Package the production React build, narrow FastAPI surface and required runtime code from the exact validated source identity.
- Ensure the production execution-graph endpoint returns a privacy-safe controller-read-only projection instead of 404 and fails closed when data is unavailable.
- Keep Deployment, Local intelligence and Execution graphs reachable through explicit responsive navigation and stable private deep links.
- Verify prefix routing, static assets, health, accessibility, mobile layout and absence of development-server dependencies.

Constraints:
- Preserve proposal 392d5032-1f26-48f2-a756-7ba74b9b0361 revision 1, controller authority, one active requirement and repository boundaries.
- Keep the service loopback-bound and reachable only through the existing private Caddy/Tailscale boundary; add no public, router-forwarded or unauthenticated LAN exposure.
- Do not change Hearth, Career Coach, Streamlit, unrelated routes, secrets, hosted data, graph routing authority or Agents SDK/API mode.
- Treat installation, Caddy reload and release-pointer promotion as a separately approved exact external action.

Validation:
- Candidate runs on isolated loopback without replacing the current release.
- Health, API, static asset, navigation, responsive and privacy-redaction checks pass.
- Candidate content hash and rollback target are recorded.

## Task 477: Install and promote the approved release through the private Mac route

Type: Feature Task
Status: DONE
Requirement: R138

Goal:
After exact external-action approval, atomically install and promote the candidate without widening access or losing the previous release.

Requirements:
- Bind Product Director approval to the exact release identity, host action, route, preservation checks and rollback target immediately before mutation.
- Install a new versioned release, validate configuration, update the atomic current pointer and restart the existing LaunchAgent.
- Verify loopback health and the existing Caddy/Tailscale route before accepting promotion.
- Restore the previous release when start, route or post-switch validation fails.

Constraints:
- Preserve proposal 392d5032-1f26-48f2-a756-7ba74b9b0361 revision 1, controller authority, one active requirement and repository boundaries.
- Keep the service loopback-bound and reachable only through the existing private Caddy/Tailscale boundary; add no public, router-forwarded or unauthenticated LAN exposure.
- Do not change Hearth, Career Coach, Streamlit, unrelated routes, secrets, hosted data, graph routing authority or Agents SDK/API mode.
- Treat installation, Caddy reload and release-pointer promotion as a separately approved exact external action.

Validation:
- No host mutation occurs before exact external deployment approval.
- The service reports the candidate identity and execution-graph API returns a bounded controller projection.
- Hearth, Career Coach and other private routes remain healthy; rollback remains available.

## Task 478: Verify authorised-phone, logout and reboot continuity

Type: Validation Task
Status: DONE
Requirement: R138

Goal:
Prove the console is usable like Hearth from an authorised phone and survives normal Mac lifecycle events.

Requirements:
- Verify the private phone URL loads Deployment, Local intelligence and Execution graphs with responsive navigation, detail and exception states.
- Verify availability after logout and reboot without Codex, VS Code, Terminal or a development server.
- Record privacy-safe operator confirmation and attributable release evidence without private hostnames or device identities.
- Confirm the prior release remains the rollback target and unrelated applications stay healthy.

Constraints:
- Preserve proposal 392d5032-1f26-48f2-a756-7ba74b9b0361 revision 1, controller authority, one active requirement and repository boundaries.
- Keep the service loopback-bound and reachable only through the existing private Caddy/Tailscale boundary; add no public, router-forwarded or unauthenticated LAN exposure.
- Do not change Hearth, Career Coach, Streamlit, unrelated routes, secrets, hosted data, graph routing authority or Agents SDK/API mode.
- Treat installation, Caddy reload and release-pointer promotion as a separately approved exact external action.

Validation:
- Authorised-phone acceptance and post-reboot access pass through Tailscale.
- Port 8765 remains loopback-only and temporary preview ports are absent.
- Canonical evidence records release identity, preserved routes, checks and any operator-only reboot boundary.

## Task 479: Validate the terminal-lineage reconciliation contract

Type: Validation Task
Status: DONE
Requirement: R136

Goal:
Define and verify the exact typed rule that marks a diagnosis or specialist-review path satisfied without rewriting append-only history.

Requirements:
- Map diagnosis, originating request, specialist review, proposal, requirement, task and implementation identities across the exact R116/R126 lineage.
- Define explicit consumed, satisfied and superseded outcomes and which immutable terminal evidence is required for each.
- Define truthful next-action precedence when actionable work, eligible backlog, idle state, stale pointers or ambiguous lineage coexist.
- Require reconciliation and duplicate prevention to run under the existing project-lock and idempotency boundaries.

Constraints:
- Preserve proposal 91f5cddf-ff11-4a36-9b5d-df9838413258 revision 1, controller authority, one active requirement and repository boundaries.
- Do not rewrite historical requests, diagnoses, reviews, proposals, requirements, tasks, implementation evidence or append-only history.
- Do not infer satisfaction from prose summaries, timestamps alone or title similarity.
- No Agents SDK/API mode, UI redesign, deployment, publication or unrelated prioritisation changes.

Validation:
- A checked architecture contract covers exact identities, precedence, idempotency, concurrency, replay and crash-recovery behavior.
- The exact R116/R126 lineage has an unambiguous expected terminal result.
- Missing, mismatched and multiply-matching lineage cases are specified to fail closed without creating duplicate work.

## Task 480: Implement typed terminal-state reconciliation in next-action routing

Type: Feature Task
Status: DONE
Requirement: R136

Goal:
Return only genuinely actionable work after reconciling diagnosis, review, proposal, requirement, task and implementation terminal state.

Requirements:
- Add the minimum typed relationship or deterministic projection needed to record or derive that an exact diagnosis and specialist-review path has been consumed, satisfied or superseded.
- Reconcile terminal lineage before selecting a next action and suppress only paths proven non-actionable by exact identities.
- Return truthful eligible-backlog or idle guidance when no actionable workflow path remains.
- Keep reconciliation atomic, idempotent and concurrency-safe under the controller-owned project lock, without duplicate requests, reviews, diagnoses or proposals.

Constraints:
- Preserve proposal 91f5cddf-ff11-4a36-9b5d-df9838413258 revision 1, controller authority, one active requirement and repository boundaries.
- Preserve immutable source records and append-only evidence; add attributable derived evidence only when necessary.
- Fail closed on stale source hashes, missing links, mismatched identities, concurrent changes or ambiguous terminal evidence.
- No Agents SDK/API mode, UI redesign, deployment, publication, broad prioritisation changes or prose-based completion inference.

Validation:
- The exact completed R116/R126 lineage no longer resurfaces and the next action is truthful.
- A genuinely unresolved diagnosis remains routable to its required specialist.
- Repeated and concurrent calls are deterministic and create no duplicate logical work or history noise.

## Task 481: Validate truthful next-action routing end to end

Type: Validation Task
Status: DONE
Requirement: R136

Goal:
Prove terminal reconciliation removes stale completed paths without hiding unresolved work or weakening workflow safety.

Requirements:
- Cover completed, resolved, retired, superseded, partially completed, stale-pointer, missing-link, mismatched-identity and ambiguous-lineage cases.
- Cover exact R116/R126 reproduction, a genuinely unresolved diagnosis, eligible backlog selection, truthful idle state and active-requirement precedence.
- Exercise replay, concurrent calls, project-lock behavior, duplicate prevention, append-only evidence and crash-safe retry boundaries.
- Run focused controller, MCP, PM-workflow and regression suites with API-backed execution disabled.

Constraints:
- Preserve proposal 91f5cddf-ff11-4a36-9b5d-df9838413258 revision 1 and all existing approval, implementation, privacy and external-action gates.
- Do not mutate historical fixtures to manufacture a passing result or suppress unresolved work.
- Do not claim unavailable implementation, QA, release, customer, analytics or experiment evidence.
- No deployment, publication, Agents SDK/API mode or unrelated backlog changes.

Validation:
- Focused reconciliation and next-action suites pass, including exact R116/R126 regression fixtures.
- Compile, canonical workflow, privacy/public-content and relevant existing regression checks pass.
- Canonical evidence records changed files, exact tests, residual limitations and the truthful post-completion next action.

## Task 482: Validate the real managed-worker startup contract

Type: Validation Task
Status: DONE
Requirement: R139

Goal:
Freeze a minimal shared update contract and reproduce producer/consumer drift in a clean process.

Requirements:
- Map real worker updater calls to supported signature and ImplementationRun fields.
- Define versioned contract, process-start fingerprints, safe failure stages, terminal precedence and compatible-source retry boundaries.
- Retain privacy-safe exact R138 unexpected-keyword regression input without rewriting the production run.

Constraints:
- Preserve approved R139 scope and completed R125/R138 evidence.
- No host reload, runtime JSON edits, API mode or substantive Codex execution.

Validation:
- Clean-process checks exercise real worker entrypoint and real updater signature.
- Added/removed fields, incompatible source and safe diagnostic boundaries have explicit expected outcomes.

## Task 483: Make managed-worker startup contract-safe and failure-attributable

Type: Feature Task
Status: DONE
Requirement: R139

Goal:
Prevent startup interface drift and retain the exact safe causal failure for every post-bind startup exception.

Requirements:
- Persist supported model metadata through the real run contract.
- Check immutable supervisor process-start and worker source/contract fingerprints before spawn and fresh authority.
- Cover all post-bind pre-substantive startup stages with bounded typed failure evidence.
- Preserve specific startup cause during reconciliation; reserve generic identity failure for genuinely unknown identity.

Constraints:
- Reuse existing schema, locks, queue, attempt and claim authority.
- No raw exception data, private paths, credentials or lease material in safe evidence.
- No automatic retry of unknown or substantive failure; no host installation/reload.

Validation:
- Real updater and worker tests reproduce and correct unexpected-keyword drift.
- Tests cover crashes before/after binding, stale source, stage attribution, heartbeat loss, process death and terminal precedence.

## Task 484: Bound startup recovery to one compatible-source attempt

Type: Feature Task
Status: DONE
Requirement: R139

Goal:
Resume eligible safe startup failures once after compatible source is observed without tight loops or duplicate authority.

Requirements:
- Differentiate transient infrastructure from deterministic contract/source incompatibility.
- Reuse current compare-and-swap retry path and exact attempt identity.
- Prevent replay against unchanged incompatible source and permit at most one fresh bounded attempt after compatible source/reload.
- Preserve approval, source/task fingerprints, repository, terminal evidence and one-active-run gates.

Constraints:
- No new queue or competing retry authority.
- Never replay completed historical R138, unknown failures or substantive attempts.
- Host supervisor install/reload remains separately approved.

Validation:
- Concurrent wakeups, compatible reload, repeated incompatibility, stale lease/source and partial-write retry tests prove no duplicate substantive execution.

## Task 485: Prove isolated reset-to-startup continuity and prepare release evidence

Type: Validation Task
Status: DONE
Requirement: R139

Goal:
Demonstrate the complete safe resume lifecycle using real local processes and attributable evidence.

Requirements:
- Use a temporary registered project/runtime with controlled availability refresh, real worker startup and fresh authority.
- Reach harmless completion or governed approval stop without manufacturing account exhaustion.
- Verify safe recovery surfaces retain the exact cause and permitted next action.
- Record focused regression, privacy and source compatibility results plus any separate host release boundary.

Constraints:
- No API billing, real account exhaustion, production-run replay, deployment or host supervisor reload.
- Report broad-suite limitations honestly without weakening assertions.

Validation:
- End-to-end process evidence proves wait, refresh, one resume, child binding, fresh authority and one truthful terminal result.
- Focused worker, supervisor, continuity, controller, MCP and project-lock suites pass; compile and public/privacy checks pass.

## Task 486: Validate isolated QA and known-failure evidence contracts

Type: Validation Task
Status: DONE
Requirement: R137

Goal:
Define exact failure attribution, isolation and canonical QA authority before implementation.

Requirements:
- Classify existing failure identities against fresh source and accepted behavior.
- Define typed QA provenance, source identity, results, quarantine owner/reason/evidence/expiry/removal conditions and consumer consistency.
- Document unknown product behavior differences without silently fixing or retiring them.

Constraints:
- Preserve approved R137 scope, assertions, failing outcomes and historical evidence.
- No API mode, deployment or host-service reload.

Validation:
- Architecture-approved contract distinguishes PASS, known failure, new regression, unavailable and blocked environment.
- Failure identity and privacy boundaries are explicit.

## Task 487: Isolate deterministic QA execution and repair governed fixtures

Type: Feature Task
Status: DONE
Requirement: R137

Goal:
Run bounded repeatable suites without registry, runtime, environment or fixture contamination.

Requirements:
- Use isolated subprocesses and temporary project registry/runtime/environment.
- Repair fixture-only registry and requirement/task identity defects without changing accepted product behavior.
- Provide stable and seeded-shuffled execution, bounded suite timeouts and diagnostic failure outcomes.

Constraints:
- No weakened assertions or silent skips.
- Unresolved unrelated product behavior remains visible or explicitly quarantined with evidence.

Validation:
- Relevant fixture suites pass and repeated clean/shuffled runs are attributable.
- Timeout/crash/environment failures cannot report PASS.

## Task 488: Publish one controller-owned QA record across workflow consumers

Type: Feature Task
Status: DONE
Requirement: R137

Goal:
Expose consistent privacy-safe QA evidence through PM, Quality, Delivery and release decisions.

Requirements:
- Persist immutable source-attributed structured QA reports and exact expiring quarantine classifications under project lock.
- Preserve observed failures even when classified known; expired or mismatched quarantine fails closed.
- Reuse existing consumer surfaces and keep legacy reviews inspectable.
- Prevent duplicate publication and isolate project evidence.

Constraints:
- No raw private logs, credentials or machine paths in canonical evidence.
- No UI hierarchy redesign, release approval bypass or unrelated product fixes.

Validation:
- Consumers agree on report identity/status and unavailable/stale states.
- Tests cover source drift, concurrent publication, idempotency, malformed evidence and quarantine expiry.

## Task 489: Verify the canonical baseline end to end

Type: Validation Task
Status: DONE
Requirement: R137

Goal:
Prove repeatable QA outcomes and honest broad-suite evidence.

Requirements:
- Run clean repeated, seeded-shuffled and isolated subprocess validation.
- Publish a real baseline with either green results or explicit unexpired governed known failures.
- Verify privacy, timeout/deadlock diagnostics, quarantine removal/expiry and all consumer projections.
- Record residual limitations without claiming missing product or customer evidence.

Constraints:
- Do not normalize failures as successes or rewrite old delivery evidence.
- No API use, deployment, publication or host-service reload.

Validation:
- Focused runner/evidence/controller/PM tests pass.
- Broad baseline is repeatable and new regression is distinguishable from known failure; compile and privacy checks pass.

## Task 490: Validate laboratory architecture and rendered desktop/mobile mockups

Type: Validation Task
Status: DONE
Requirement: R131

Goal:
Establish sandbox authority and a complete reviewable operator experience before application implementation.

Requirements:
- Perform read-only architecture and experience/UI review of sealed specs, allowlists, project isolation, executor boundaries, lineage, guardrails and rollback.
- Render desktop/mobile experiment list, specification, comparison, rejected/inconclusive, promotion review, monitoring and unavailable/recovery states within the existing web-console navigation.
- Record a functionality-preservation map and present rendered artifacts for explicit Product Director approval.

Constraints:
- Prototype and documentation only until the mockup gate is approved.
- No application implementation, candidate execution, production mutation, paid API, deployment or host reload.

Validation:
- Architecture confirms no arbitrary executable candidates or production writes.
- Core routes/states and responsive behavior are reviewable; rendered mockup approval is explicitly recorded before subsequent application work.

## Task 491: Implement sealed experiment specifications and isolated configuration sandboxes

Type: Feature Task
Status: DONE
Requirement: R131

Goal:
Bind an approved diagnosis to immutable bounded baseline/candidate experiments.

Requirements:
- Typed sealed specs include diagnosis authorization, source/configuration/fixture identities, expected effect, falsification, sample size and hard guardrails.
- Support prompt, context-policy, routing-policy, retry-threshold, existing allowlisted deterministic-step selection and local-model configuration differences.
- Materialise allowlisted configuration-only candidates into project-isolated private sandboxes with bounded execution and no production-write capability.

Constraints:
- Rendered mockup approval and architecture boundaries are prerequisites.
- Reject executable paths, arbitrary commands, permissions expansion and source drift; no API mode or model downloads.

Validation:
- Test tampering, unsupported keys, traversal/symlink escape, concurrency, private-data boundaries, cleanup and immutable identity.

## Task 492: Replay compatible fixtures and enforce quality-controlled experiment outcomes

Type: Feature Task
Status: DONE
Requirement: R131

Goal:
Compare baseline and candidate on identical compatible inputs with honest measurement.

Requirements:
- Replay privacy-safe representative fixtures with fixed inputs, compatible executor/source identities, bounded sample sizes and timeouts.
- Record available quality, safety, latency, retries, context, executor usage, rework and cost measurements with provenance and missing states.
- Reject or quarantine breached guardrails; retain inconclusive and nonreproducible results; reuse canonical QA and preserve its known failures/expiry.

Constraints:
- No simulated result may be presented as live measured improvement.
- No weakening assertions, silent failure masking, provider calls or production changes.

Validation:
- Test comparable inputs, repeated/order-independent replay, insufficient samples, missing metrics, timeout and all hard-guardrail failures.

## Task 493: Retain experiment lineage and prepare exact governed adoption proposals

Type: Feature Task
Status: DONE
Requirement: R131

Goal:
Retain successful and failed learning and make eligible adoption reviewable.

Requirements:
- Persist accepted/rejected/inconclusive experiment records with attribution, supersession and duplicate prevention.
- Bridge existing R107-R116 diagnosis/experiment authority without granting the read-only OS Learning Agent approval power.
- Prepare an exact PM proposal binding candidate difference, compatible evidence, source identity and rollback boundary; preserve Product Director approval and implementation claims.

Constraints:
- No automatic production adoption, merge, deployment or external side effects.
- Stale or insufficient evidence cannot create an adoption-ready recommendation.

Validation:
- Test lineage consistency, duplicate/superseded hypotheses, stale evidence, idempotency and exact adoption/rollback identity.

## Task 494: Build the mockup-approved laboratory operator surface in the web console

Type: Feature Task
Status: DONE
Requirement: R131

Goal:
Let the Product Director inspect experiments and governed decisions through the existing web console.

Requirements:
- Implement the approved experiment list, spec, comparison, rejection/inconclusive, promotion and monitoring states at desktop/mobile sizes.
- Use controller-authoritative project-scoped privacy-safe projections and explicit unavailable/recovery states.
- Preserve existing Deploy, local-intelligence, execution-graph and legacy Streamlit behavior.

Constraints:
- Do not implement the application surface before rendered mockup approval.
- No new release or host changes; retain current access and action authority.

Validation:
- Browser-check covered routes/states against the approved mockup and functionality map.
- Verify mobile layout, keyboard navigation, empty/unavailable states and existing route regressions.

## Task 495: Support separately approved canary observation and rollback recommendations

Type: Feature Task
Status: DONE
Requirement: R131

Goal:
Observe compatible post-adoption evidence within an explicit bounded monitoring contract.

Requirements:
- Bind monitoring to exact separately approved adoption, evidence windows, guardrails and rollback identity.
- Report inactive/unavailable monitoring honestly when adoption or measurements are absent.
- Recommend rollback on compatible evidence regression without executing it.

Constraints:
- No live adoption, production routing, automatic rollback or API campaign is authorized.
- Missing or incompatible evidence cannot imply success.

Validation:
- Test authorization, source/window compatibility, regressions, missing/stale evidence, bounded monitoring and recommendation-only behavior.

## Task 496: Verify laboratory isolation, evidence and workflow preservation end to end

Type: Validation Task
Status: DONE
Requirement: R131

Goal:
Prove the complete approved laboratory flow without production side effects.

Requirements:
- Run deterministic scenario coverage across all six configuration classes and successful, rejected, quarantined and inconclusive results.
- Verify exact candidate-to-PM lineage, inactive monitoring and rollback recommendation boundaries.
- Run focused controller/API/UI checks and a refreshed isolated canonical broad QA baseline; retain existing known failures honestly.

Constraints:
- No paid API, model downloads, production mutation, deployment or publication.
- No unsupported causal or economic claims.

Validation:
- Compile, focused tests, privacy checks, sandbox escape/timeout tests and desktop/mobile browser verification pass.
- Record complete evidence with source identities, limitations and preserved behavior before completing R131.

## Task 505: Repair heading-bounded task parsing and preserve legacy source

Type: Feature Task
Status: DONE
Requirement: R140

Goal:
Parse each task independently and represent terminal legacy metadata without inventing truth or rewriting source.

Requirements:
- Use newline-bounded heading discovery and parse only leading metadata; retain all task identities/body boundaries and reject duplicates.
- Represent absent terminal legacy type/linkage explicitly; keep TODO/IN_PROGRESS metadata strict and preserve the narrow Task 0 contract.
- Preserve unchanged original bytes through raw slices plus semantic snapshots without leaking raw source through inspection or changing existing seals; review reconstruction and rendering consumers.

Constraints:
- Preserve ParentMate and other canonical historical task files unchanged.
- No inferred types/linkage as canonical truth; no executable legacy records or runtime edits.

Validation:
- Regression coverage for mixed legacy/modern, missing/duplicate/invalid metadata, adjacent headings/body Requirements, duplicate IDs, CRLF/LF and absent final newline.
- Assert byte-identical unchanged round trip and unchanged legacy slices when updating one modern task.

## Task 506: Isolate supervisor reconciliation failures by project

Type: Feature Task
Status: DONE
Requirement: R140

Goal:
Continue healthy project reconciliation while reporting precise malformed-project diagnostics.

Requirements:
- Add project attribution to terminal reconciliation failures.
- Audit global implementation reconciliation and isolate malformed task-document failures per project without masking failure or replaying substantive work.
- Keep deterministic source/worker contract and existing lease/approval boundaries.

Constraints:
- No production replay, direct runtime editing, host reload or unrelated scheduler features.
- Preserve completed R136/R139 behavior and tests.

Validation:
- Isolated supervisor cycle with one malformed and one healthy registered project proves continued healthy processing and project/task diagnostic.
- Assert invalid work never launches or retries automatically.

## Task 507: Verify R140 source and prepare controlled supervisor reload

Type: Validation Task
Status: DONE
Requirement: R140

Goal:
Prove compatibility against real read-only documents and prepare exact reload evidence.

Requirements:
- Run focused parser/controller/legacy/supervisor regressions, registered-project read-only parsing and source/worker validation; report known unrelated failures honestly.
- Independent QA reviews source preservation, active-task fail-closed behavior and cross-project isolation.
- Prepare exact validated-source reload action; only after separate approval reload supervisor and verify two live cycles without the ParentMate warning.

Constraints:
- No raw private source in evidence, canonical history rewriting, API mode or automatic R8 deployment replay.
- Keep live reload approval separate; unfinished live verification remains explicit.

Validation:
- Read-only ParentMate parser retains every actual task heading; historical source hashes unchanged.
- Focused checks pass, clean-process contract validates, reload identity and two cycle results recorded after approval.
