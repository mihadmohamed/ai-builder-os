# R122 Task 415 architecture and host inspection

## Inspection boundary

Repository inspection was read-only. No Docker, Caddy, Tailscale, PostgreSQL, Ollama, launchd, host network, or deployed application state was changed.

The delivered Mac mini host repository shows:

- one Docker Compose stack;
- Caddy as the only HTTP entry point, currently bound to `127.0.0.1:8081` with a static reverse proxy;
- an application container and PostgreSQL without host-published ports;
- PostgreSQL 16 data under the private `server-data` root;
- timestamped SQL dumps with 14-day retention and a per-user launchd schedule;
- bounded Docker local logs;
- `restart: unless-stopped` and container health checks;
- loopback Ollama/Qwen validation;
- operator-managed private Tailscale Serve access and no router forwarding.

Live Docker inspection was unavailable because this Codex sandbox cannot read the user's Docker socket. The design therefore relies on the repository interfaces and previously recorded operator verification, and does not claim fresh live health.

## Selected smallest coherent shape

1. Keep schema, validation, orchestration, summaries, and templates portable in AI Builder OS.
2. Keep credentials, generated Caddy snippets, locks, deployment state, history, logs, volumes, backups, and machine paths in the private host runtime root.
3. Add one explicit external Docker network shared by host Caddy and deployable project services when that host change receives its own approval.
4. Give each application a stable project Compose namespace and two versioned slots. Run both only during candidate validation and the short post-switch window.
5. Build an immutable image before starting the candidate. The candidate has no host-published port and is reachable only over the private Docker network.
6. Validate declared process, HTTP health, PostgreSQL, and local-LLM dependencies before promotion.
7. Generate one private Caddy route snippet. Acquire a global Caddy lock, validate the complete candidate configuration, atomically replace the active snippet, reload Caddy, and verify the stable route.
8. Update current and LKG only after post-switch route health succeeds. Stop the old slot after the window but retain its immutable image and metadata as the rollback candidate.
9. On post-switch failure, restore the previous snippet, reload, start/reuse the previous slot, verify health, and record the outcome.

## Standalone web and controller boundary

- The approved browser UI lives at `projects/os-control-panel/deployment-console/` and has its own production build and runtime.
- The existing Streamlit OS panel remains a separate application and is not a host, router, or embedding surface for the deployment console.
- The console reads privacy-safe deployment views and submits typed operator intents through a narrow HTTP API.
- The API/controller validates project identity, current state, authorization, locks, and request shape before invoking the portable deployment engine.
- Docker, Compose, Caddy, PostgreSQL, Ollama, private runtime files, and secret values are never directly reachable from browser code.
- Read operations may be served without mutation authority. Deploy, promotion, rollback, migration-risk acknowledgement, and host changes remain controller-owned operations with their existing approval boundaries.

## Frontend implementation inventory

- Shell: desktop two-rail header and mobile compact header, owned by the standalone console.
- Routes/states: deployment overview, readiness detail, history/detail, bounded logs, deployment progress/failure, rollback confirmation/progress/result, and migration-risk block.
- Tokens: true white background; dark navy primary text; cool-gray secondary text and borders; blue primary/selected state; green healthy/pass; amber risk/approval; red failure/critical; dark navy log surface.
- Components: app shell, project/environment heading, primary deploy action, definition rows, readiness table/list, lifecycle rail, failure notice, history table/list, bounded tabbed logs, rollback panel, migration-risk panel, and next-action notice.
- Responsive rule: desktop three-column operational canvas collapses to one ordered mobile rail without dropping state or actions; interactive targets are at least 44 px.
- Accessibility: semantic headings/tables/lists, keyboard-visible focus, status text in addition to colour, reduced-motion support, and no secret-bearing accessible labels.

This is local blue/green with bounded overlap, not a long-running duplicate fleet. If measured application memory makes two slots unsafe, deployment must stop before promotion and require an explicitly reviewed alternative; it must not silently sacrifice LKG protection.

## State and concurrency

- One per-project deployment lock serializes preflight through terminal state.
- One global Caddy lock serializes configuration validation and reload.
- Atomic state records hold current, previous, and LKG deployment identity; append-only history holds transitions and privacy-safe evidence references.
- State writes use source/version compare-and-set semantics so stale attempts fail closed.
- A candidate never becomes LKG before candidate and post-route health pass.

## Persistent data and migrations

- Application slots are replaceable; declared volumes and the shared PostgreSQL service are not.
- Both slots may see the same data only when migrations are backward-compatible with both versions.
- Routine automation permits no blind database restore or schema rollback.
- Non-backward-compatible, destructive, or rollback-reducing migrations stop at a separate exact approval boundary with a backup and recovery plan.
- Each PostgreSQL consumer receives its own database/user credentials through the private host boundary; no additional PostgreSQL server is created by default.

## Security and ownership

- Caddy remains the sole HTTP entry point; application and data services publish no host ports.
- Tailscale/loopback remains the access boundary; public exposure requires a separate decision.
- No Docker API service, Kubernetes, service mesh, paid platform, or always-on build worker is introduced.
- Secrets, private routes, absolute paths, bearer tokens, and sensitive logs remain outside public artifacts.
- AI Builder OS owns the portable deployment contract and controller path. The Mac mini host owns runtime infrastructure. Each consumer project owns its manifest and production runtime changes.
- Career Coach inspection is read-only until its canonical project is eligible. Adaptation and deployment need separate claims and external-action approval.

## Required verification

- Invalid manifest, missing configuration, dependency outage, disk pressure, or migration risk blocks before mutation.
- Build failure and candidate-health failure leave route, live slot, LKG, and data unchanged.
- Invalid Caddy configuration cannot replace the active configuration.
- Concurrent same-project deployments and concurrent Caddy reloads are rejected or serialized.
- Successful promotion records current/previous/LKG only after route health.
- Immediate post-promotion failure restores the prior route/release and records rollback outcome.
- Normal redeploy preserves volumes and database state.
- Logs and state contain no secret values.
- Resource overlap is bounded and observable.
- Restart/reboot and no-development-tool recovery are proven first with the disposable application, then with Career Coach under separate approval.
