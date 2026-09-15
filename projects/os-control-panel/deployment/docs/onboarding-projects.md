# Onboarding projects

1. Add a production Dockerfile with a non-development command and image `HEALTHCHECK`.
2. Add `/health` or `/healthz`; include required database and local dependency reachability.
3. Copy the example deployment manifest shape and declare identity, source, service, environment names, persistence, dependencies, route, migrations, and version source. For path-hosted frameworks, choose `path_mode: strip` or `path_mode: preserve` explicitly.
4. Document every required variable in `.env.example`, without values.
5. Use shared Caddy, PostgreSQL, Ollama/provider abstraction, Tailscale, backups, and the shared Docker network unless an exception is approved. An approved external provider belongs under `dependencies.external`; declare only variable names and non-secret HTTPS reachability metadata, never values.
6. Run validation and preflight:

```sh
.venv/bin/python projects/os-control-panel/tools/ai_builder_deploy.py --manifest /path/to/deployment.yaml validate
.venv/bin/python projects/os-control-panel/tools/ai_builder_deploy.py --manifest /path/to/deployment.yaml preflight
```

7. Resolve every FAIL. `NOT_APPLICABLE` is acceptable only when the dependency genuinely does not apply.
8. Run the disposable application's build, health-failure, promotion, rollback, persistence, and reboot checklist before onboarding the first real application.

Do not invent per-project proxy, database, remote-access, or monitoring stacks.

Externally owned persistent data is marked with `persistent: true` on its dependency and `persistence.enabled: true` at project level. Do not add a fake local volume, and never couple application rollback to provider-data rollback.
