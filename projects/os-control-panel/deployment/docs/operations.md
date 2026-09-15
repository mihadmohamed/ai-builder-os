# Deployment operations

Set a manifest path once per command:

```sh
DEPLOY='.venv/bin/python projects/os-control-panel/tools/ai_builder_deploy.py --manifest /absolute/path/to/deployment.yaml'
```

Read-only operations:

```sh
$DEPLOY validate
$DEPLOY preflight
$DEPLOY status
$DEPLOY history --limit 25
$DEPLOY logs '<reference returned by status/history>'
```

An authorized deployment uses an immutable version and commit:

```sh
$DEPLOY deploy --version '<version>' --commit-sha '<full-sha>' --authorization-id '<exact-authorization-id>'
```

For a high-risk migration, also pass `--migration-authorization-id '<exact-migration-authorization-id>'`. Application rollback never reverses that migration.

Manual rollback:

```sh
$DEPLOY rollback --authorization-id '<exact-rollback-authorization-id>'
```

Build and run the standalone web console:

```sh
cd projects/os-control-panel/deployment-console
npm ci
npm run build
cd ../../..
PYTHONPATH="$PWD/projects/os-control-panel/src:$PWD" \
  .venv/bin/python projects/os-control-panel/tools/run_deployment_console.py \
  --host 127.0.0.1 --port 8765
```

This serves the production React build and the narrow deployment API from one independent web process; it does not start or embed Streamlit. Install that exact command as a private host service only under a separately approved Mac mini action so it survives logout and reboot. Keep the bind address private and route it through the existing Caddy/Tailscale boundary.

For the delivered Mac mini host, the approved installer copies a versioned release under the private server-data root, creates a dedicated Python environment, installs a per-user LaunchAgent, validates the replacement Caddy configuration before applying a Compose override, attaches Caddy to the shared `app-host` network, and restores the original Caddy service if route verification fails:

```sh
projects/os-control-panel/deployment/host-runtime/install.sh \
  /absolute/path/to/server-data \
  /absolute/path/to/mac-mini-application-host/infrastructure \
  /absolute/path/to/Library/LaunchAgents
```

The installation exposes the console only through `/deployments/` on the existing private Caddy/Tailscale endpoint. Versioned release directories are retained for recovery; the `current` symlink is the only release pointer changed during an update.

Run the approved disposable host validation with the exact authorization identity recorded for that action:

```sh
projects/os-control-panel/deployment/host-runtime/validate-disposable.sh \
  /absolute/path/to/server-data \
  '<exact-authorization-id>'
```

The script uses only the canonical deployment CLI. It proves healthy v1/v2 promotion, persistent data, container restart recovery, a build failure with live preserved, an unhealthy candidate with live preserved, and a post-promotion route failure with automatic rollback to v2. It ends with `R122_DISPOSABLE_VALIDATION_OK` only when state, last-known-good, route health, data, and history all agree.

The API reads manifests from the path-separated `AI_BUILDER_OS_DEPLOYMENT_MANIFESTS` and state from `AI_BUILDER_OS_DEPLOYMENT_RUNTIME_ROOT`. `AI_BUILDER_OS_DEPLOYMENT_AUTHORIZATION_IDS` contains action-bound entries in the exact form `<project-id>:deploy:<authorization-id>` or `<project-id>:rollback:<authorization-id>`; a raw id cannot authorize another action or project. Controller-issued values remain outside Git. Caddy snippet location, container name, and the loopback endpoint used for path-route verification are configured with `AI_BUILDER_OS_CADDY_SNIPPETS_DIR`, `AI_BUILDER_OS_CADDY_CONTAINER`, and `AI_BUILDER_OS_CADDY_BASE_URL`. When a manifest declares `backup_required: true`, set `AI_BUILDER_OS_BACKUP_STATUS_PATH` to the private, host-generated backup status evidence; preflight fails closed if it is absent.

Host reboot acceptance remains an operator test: reboot without manually starting project services, confirm Docker starts, confirm the app and Caddy route return, then check `status` and the private route from an authorized Tailscale device. Close Codex, VS Code, and Terminal and confirm availability again.
