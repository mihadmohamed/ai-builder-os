# R122 deployment operator mockup

Status: approved by Product Director on 9 September 2026

These rendered concepts define the operator-facing specification for Task 415. They are the approved visual contract for a standalone deployment-console web application, not screens inside the existing Streamlit OS panel.

## Application boundary

- Implementation root: `projects/os-control-panel/deployment-console/`.
- Runtime: independently built production web application; it must not import or require Streamlit.
- Integration: a narrow HTTP API/controller boundary owns validation, approvals, deployment mutations, state transitions, and redaction. The browser client has no direct Docker, Caddy, database, filesystem, or secret authority.
- Existing Streamlit boundary: no Deploy tab, route, navigation item, embedded screen, or deployment UI code is added. A future cross-link requires separate approval.
- The workspace/project rails visible in the desktop concept are the standalone console's own responsive shell. They are not instructions to modify the existing Streamlit navigation.

## Concept set

- `deployment-desktop.png` — complete desktop workspace with readiness, current/LKG state, lifecycle, history, logs, failed-candidate handling, rollback, and migration-risk approval.
- `deployment-mobile.png` — responsive primary deployment workflow and failed-health state.
- `deployment-recovery-mobile.png` — responsive rollback, rollback evidence, migration-risk approval, and critical next-action state.

## Information architecture

The standalone console preserves the approved visual hierarchy in its own application shell. `Deploy` is the selected console destination in the concept; it is not a new Streamlit destination. The default deployment route presents:

1. project and environment identity;
2. one canonical deploy action;
3. current deployment, route, health, live/previous/LKG versions, and rollback availability;
4. deployment-contract readiness;
5. lifecycle progress;
6. failures and live-impact summary;
7. history and bounded logs;
8. rollback confirmation and outcome;
9. migration-risk acknowledgement when required.

Desktop uses a three-column operational canvas and compact table/list sections. Mobile becomes a single ordered rail: identity and action, current state, readiness, lifecycle, failure, history, logs, rollback, then migration risk. No required state is removed on mobile.

## Design system

- Background: true white.
- Text: dark navy with cool-gray secondary text.
- Accent: restrained blue for the selected destination and primary action.
- Semantic states: green healthy/pass, amber approval/risk, red failed/critical, gray pending/not applicable.
- Containers: open sections, list rows, tables, timeline rails, and bounded log viewers; avoid decorative bento grids.
- Typography: Geist-like sans-serif; deliberate compact control text; readable operational labels.
- Geometry: subtle cool-gray borders, small radii, minimal shadow, 44 px minimum mobile tap targets.
- Motion: status/timeline changes only, with reduced-motion support.
- Logs: dark bounded viewer with tabs, redaction, finite retention, and no raw secret values.

## Allowed prominent copy

- Deploy Career Coach Assistant
- Private Mac mini · local-production
- Deploy version
- Deployment readiness
- Current deployment
- Healthy
- Last known good
- Live application unaffected
- Rollback to previous version
- Migration approval required
- Application rollback never restores database backups
- What happens next

## Interaction contract

- `Deploy version` opens a review/preflight action; it does not bypass contract or external-action approval.
- A failed build or candidate health check leaves the current route and LKG untouched.
- Manual rollback always shows target version and route impact before confirmation.
- High-risk migrations disable deploy until the exact governed approval exists; a checkbox alone is not controller authority.
- History rows open privacy-safe deployment detail. Log tabs never expose secrets or unbounded output.
- Route links are private stable names; arbitrary container ports and public addresses are not shown.

## Generated concept prompts

Built-in image generation was used for three `ui-mockup` concepts. The prompts requested a complete AI Builder OS deployment workspace, responsive primary and recovery states, the exact information architecture above, true-white restrained operations styling, and explicit avoidance of public addresses, secrets, Kubernetes, paid-cloud language, decorative dashboards, gradients, and marketing imagery.

## Approval boundary

The Product Director approved this concept set, the linked functionality map, and the standalone-web boundary in chat on 9 September 2026. Approval authorizes implementation of the portable application surface under the governed R122 claim. It does not authorize live deployment, host configuration changes, Career Coach repository edits, data migration, public exposure, publication, commit, or push.
