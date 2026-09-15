# Troubleshooting

## Preflight blocked

Read the failed check and `next_action`. Start Docker Desktop when Docker/Compose is unavailable; verify shared Caddy/PostgreSQL/Ollama only when declared; restore required environment variables outside Git; free disk space; or correct the manifest. Live is unchanged.

## Build failed

Inspect the build log reference from the deployment record. Reproduce the production Docker build, correct the source, and create a new deployment version. Do not promote the failed image.

## Candidate unhealthy

Inspect container logs and the image-defined `HEALTHCHECK`. Confirm the declared port and endpoint, required variables, database, and local dependencies. The candidate is removed and live remains unchanged.

## Route failed

Run Caddy validation, inspect the project snippet, confirm both Caddy and the candidate share the declared network, and verify the hostname is private. Existing routes must remain loaded.

## Rollback failed

Treat as critical. Confirm the previous image and slot exist, inspect rollback logs, validate Caddy, and request an exact recovery action. Never restore a database automatically.

## State or logs unreadable

Do not hand-edit live state. Preserve the runtime directory, verify ownership and free space, then recover from history under an approved maintenance action. Log references are relative and cannot escape the project runtime root.
