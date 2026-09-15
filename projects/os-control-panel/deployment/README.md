# AI Builder OS deployment platform

This directory contains portable R122 deployment contracts, examples, and operator documentation. Runtime deployment state, generated Caddy routes, environment values, credentials, logs, locks, and backups belong under the configured private runtime root and are not committed here.

The canonical command is:

```bash
PYTHONPATH=projects/os-control-panel/src \
  .venv/bin/python projects/os-control-panel/tools/ai_builder_deploy.py \
  --manifest /path/to/project/deployment.yaml validate
```

The command supports `validate`, `preflight`, `deploy`, `status`, `history`, `logs`, and `rollback`. Mutating operations require an exact governed authorization identity. The portable code never makes a deployment or rollback decision merely because a browser button was clicked.

The standalone operator UI is a separate React application under `deployment-console/`; it is not part of the Streamlit panel. Its production build is served by `tools/run_deployment_console.py` alongside the narrow FastAPI controller surface. See `docs/operations.md` for the private runtime command and environment contract.
