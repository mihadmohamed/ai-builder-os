# Deployment lifecycle

1. Validate the manifest and run read-only host/project preflight. Failure returns `DEPLOYMENT_BLOCKED` and leaves live unchanged.
2. Build an immutable image tagged by build id. Failure returns `BUILD_FAILED`; live remains unchanged.
3. Start the image in the inactive candidate slot on the shared application network.
4. Wait for the image-defined Docker health check. Failure removes the candidate and records `DEPLOYMENT_FAILED` with live unaffected.
5. Generate and validate an isolated Caddy snippet before touching the active route.
6. Under the global Caddy lock, atomically replace the project snippet and reload Caddy. A failed reload restores the old snippet.
7. Validate the stable route. Immediate failure restores the previous route, verifies the previous release, and records the rollback result.
8. Only after route health succeeds, mark the candidate `DEPLOYED` and update last known good. The former live slot is retained as the rollback target.

The CLI and API call the same engine. Read operations require no mutation authority. Deploy and rollback require an exact authorization id; migration risk has a separate authorization field.
