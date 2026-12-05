# R138 functionality-preservation map

| Existing or approved behavior | Desktop private route | Authorised phone | Unavailable / failure state | Preservation rule |
| --- | --- | --- | --- | --- |
| Stable private entry | `/deployments/` shell | Same Tailnet URL | Existing release remains live | Never expose a development port or public/LAN listener. |
| Deployment workspace | Deploy navigation remains available | Mobile menu entry | Existing deployed behavior unchanged | R138 cannot remove preflight, history, logs, recovery or rollback boundaries. |
| R129 Local intelligence | Operations → Local intelligence | Mobile Operations menu | Bounded unavailable evidence | Preserve controller-read-only eligibility, drift and resource evidence. |
| R130 Execution graphs | Operations → Execution graphs | Mobile Operations menu | Bounded `NO_EXECUTION_GRAPH_RUNTIME` state | Preserve topology, node detail, checkpoints, executor use, exceptions and observation-only authority. |
| Approval authority | Existing controller workflow | Read-only labels only | Approval wait remains visible | No ordinary web control may approve, retry, route or mutate graph work. |
| Prefix routing | Assets and APIs resolve behind `/deployments/` | Same path on phone | Prefix failure blocks promotion | Do not require root-host routing or a separate hostname. |
| Privacy boundary | No private hostnames, paths, prompts or tokens | No device identity stored | Safe reason codes only | Canonical and release evidence stays privacy-safe. |
| Current installed release | Recorded as rollback target | No visible disruption during preparation | Remains or is atomically restored on failure | Never overwrite or delete the prior release during candidate validation. |
| Hearth, Career Coach and other routes | Unchanged Caddy routes | Remain reachable | Health regression blocks or rolls back | R138 owns only the deployment-console release. |
| Logout/reboot continuity | LaunchAgent returns service | Phone reconnects through Tailnet | Failure is explicit, not smoothed over | Final acceptance requires no Codex, Terminal, VS Code or preview server. |

## Route/state coverage

1. Private desktop entry with explicit Deploy, Local intelligence and Execution graphs destinations.
2. Phone entry with the same destinations and a direct Execution graphs deep link.
3. Controller-projection unavailable state that explains the bounded condition without suggesting unsafe actions.
4. Candidate health failure state that names the preserved installed release and confirms unrelated routes are untouched.
5. Approved R130 overview, node-detail and exception screens embedded as the visual source of truth.
