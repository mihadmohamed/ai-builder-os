# Deployment contract

Schema: `2026-09-09.deployment.v1`

A project is deployable only when `ai_builder_deploy.py validate` reports PASS for DC1–DC10. The machine-readable shape is documented by `contracts/deployment-manifest.schema.yaml`. Routing may use a private hostname or, for the delivered single-endpoint Mac mini Caddy/Tailscale boundary, a stable path such as `/apps/example-application`.

Required declarations:

1. Stable project id, application name, environment, service name, and repository-relative source path.
2. Docker production build with a production Dockerfile. The image must define a Docker `HEALTHCHECK` that exercises the declared HTTP endpoint; development servers are not valid runtimes.
3. Internal port, external shared Docker network, and restart policy.
4. Names of required environment variables. Values and secrets remain outside Git.
5. A production `GET /health` or `/healthz` endpoint returning HTTP 200 only when the app can serve requests and required dependencies are usable.
6. Explicit persistence declaration and local volume, shared-PostgreSQL, or approved externally owned persistence mapping when persistence is enabled.
7. Shared PostgreSQL usage by default, with per-project database/user/credentials. Approved external HTTPS dependencies declare a stable id, required runtime-variable names, a non-secret health URL or URL-variable name, and whether the provider owns persistent state.
8. Stable private Caddy hostname or path. Path routes declare `path_mode: strip` for applications that serve at `/`, or `path_mode: preserve` for frameworks built to serve from the declared prefix. The generated route covers both the exact declared path and descendant paths so framework slash normalization cannot fall through to another service.
9. `always`, `unless-stopped`, or `on-failure` restart behavior.
10. Git, release, or immutable build identity.

Optional dependencies such as PostgreSQL, backups, the local LLM, and approved external HTTPS providers are explicit and become preflight checks. External checks expose only dependency ids in operator output; URLs, credentials, and response bodies are not persisted. Application rollback never restores externally owned data. A non-backward-compatible migration is high risk and requires an exact migration authorization in addition to deployment authorization.

Manifest paths cannot be absolute or contain `..`. Literal external health URLs must use HTTPS and cannot contain credentials. Routes are private hostnames or paths; public exposure is outside this workflow. Existing manifests default to prefix stripping for backward compatibility.
