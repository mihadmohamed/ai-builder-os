# Deployment state

State is stored under `private/ai-builder-os/runtime/deployments/<project>/<environment>/` unless `AI_BUILDER_OS_DEPLOYMENT_RUNTIME_ROOT` overrides it.

The store uses atomic replacement and file locks for current state and append-only JSON Lines history. It retains current, previous, last-known-good, and latest deployment identities. Each record includes version, commit, build and image ids, timestamps, route, health, predecessor, rollback result, failure stage, live impact, next action, and bounded log references.

Lifecycle states are:

`NOT_DEPLOYED → PREFLIGHT → BUILDING → DEPLOYING → HEALTH_CHECKING → DEPLOYED`

Failure terminals are `DEPLOYMENT_BLOCKED`, `BUILD_FAILED`, `DEPLOYMENT_FAILED`, `ROLLBACK_SUCCEEDED`, and `ROLLBACK_FAILED`. Illegal transitions are rejected. A candidate is not written as last known good until candidate and post-promotion route health both pass.

Secrets are neither deployment fields nor persisted log content. Runtime `.env` files are private mode `0600`; known secret values are redacted from captured command output.
