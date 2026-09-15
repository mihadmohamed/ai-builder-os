# R122 functionality-preservation map

Every approved R122 capability remains reachable in the mockup. Presentation may simplify detail, but implementation must not remove the mapped behavior.

| Required or existing behavior | Desktop location | Mobile location | Preservation rule |
| --- | --- | --- | --- |
| Standalone console shell | Top console rail | Compact header/menu | Treat the visible shell as deployment-console navigation; do not copy it into Streamlit. |
| Existing Streamlit OS panel | Separate unchanged application | Separate unchanged application | Add no Deploy tab, route, navigation item, or deployment UI code; verify existing behavior by regression test. |
| Stable project/environment identity | Page title and subtitle | Page title and subtitle | Always name project and `local-production`; never expose private paths or credentials. |
| One canonical deployment entry point | `Deploy version` primary action | Full-width `Deploy version` action | Route through controller preflight and approvals; never run project-specific commands directly from UI. |
| Contract validation | Deployment readiness table | Readiness list and details | Show PASS, FAIL, and NOT APPLICABLE with actionable details. |
| Preflight blocked state | Readiness failure plus disabled deploy | Failed row plus disabled action | No build or live mutation occurs. |
| Deployment progress | Vertical lifecycle timeline | Single-column lifecycle rail | Cover PREFLIGHT, BUILDING, CANDIDATE, HEALTH CHECKING, PROMOTING, DEPLOYED. |
| Current live state | Current deployment section | Current deployment section | Show health, private route, live, previous, LKG, and rollback availability. |
| Build/candidate failure | Red failed-candidate panel | Inline failure panel | Explicitly state whether live is affected; preserve route/LKG on pre-promotion failure. |
| Deployment history | Compact history table | History list with detail rows | Retain version, time, result, rollback, and previous-deployment lineage. |
| Bounded logs | Build/Deployment/Health/Rollback tabs | Logs/Health/Build/Migration tabs | Redact secrets and bound output; application runtime logs remain host-owned. |
| Manual rollback | Confirmation section | Recovery confirmation screen | Name target and route impact; require confirmation; recheck previous health. |
| Automatic rollback evidence | Timeline and rollback logs | ROLLING BACK / ROLLBACK SUCCEEDED rail | Record ROLLBACK_SUCCEEDED or ROLLBACK_FAILED and the next operator action. |
| Migration safety | Amber approval strip | Amber migration block | State that application rollback never restores database backups; high-risk changes require controller approval. |
| Private routing | Stable route field | Private/stable route summary | Use Tailnet/loopback boundary; no router forwarding or arbitrary public port. |
| Shared infrastructure dependencies | Readiness details | Readiness details | Represent Caddy, PostgreSQL, Ollama/provider, backup, and host checks without duplicating services. |
| Persistence declaration | Readiness and migration detail | Detail view | Normal redeploy must preserve declared volumes/data. |
| Version identity | Current state and history | Current state and history | Distinguish build/commit, current, previous, and LKG. |
| Actionable failure summaries | Failure panels | Failure/recovery panels | Answer stage, failure, live impact, rollback, outcome, and next step. |
| Delivery evidence | Deployment history/detail route | History/detail view | Deployment evidence complements rather than rewrites existing implementation-run history. |
| Quality boundary | Readiness and health evidence | Readiness and health evidence | Deployment health does not replace project QA or manual verification, and the Streamlit Quality surface stays unchanged. |
| Accessibility and responsiveness | Readable tables, focusable controls | Single-column flow, 44 px targets | Preserve semantics, focus order, contrast, keyboard access, and reduced motion. |

## Fidelity checks for implementation

For desktop and mobile, verify page/state hierarchy, exact prominent copy, true-white palette, open section/table/rail container model, semantic state colors, bounded dark log viewer, responsive ordering, and every mapped behavior above. Also verify independent production build/runtime, no Streamlit dependency, and an unchanged Streamlit route/navigation baseline. Any deliberate deviation requires Product Director review before implementation continues.
