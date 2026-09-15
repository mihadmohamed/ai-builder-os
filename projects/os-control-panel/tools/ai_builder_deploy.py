from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path


SRC_ROOT = Path(__file__).resolve().parents[1] / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from deployment.host import CommandDeploymentHost, HostSettings  # noqa: E402
from deployment.engine import DeploymentEngine  # noqa: E402
from deployment.manifest import ManifestError, load_manifest  # noqa: E402
from deployment.preflight import LocalHostProbe, run_preflight  # noqa: E402
from deployment.service import default_runtime_root, environment_for  # noqa: E402
from deployment.state import DeploymentStateStore  # noqa: E402


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-builder-deploy", description="Canonical AI Builder OS local deployment workflow")
    parser.add_argument("--manifest", type=Path, default=Path("deployment.yaml"))
    parser.add_argument("--json", action="store_true", dest="json_output")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("validate")
    subparsers.add_parser("preflight")
    subparsers.add_parser("status")
    history = subparsers.add_parser("history")
    history.add_argument("--limit", type=int, default=25)
    logs = subparsers.add_parser("logs")
    logs.add_argument("reference")
    deploy = subparsers.add_parser("deploy")
    deploy.add_argument("--version", required=True)
    deploy.add_argument("--commit-sha", default="")
    deploy.add_argument("--authorization-id", required=True)
    deploy.add_argument("--migration-authorization-id", default="")
    rollback = subparsers.add_parser("rollback")
    rollback.add_argument("--authorization-id", required=True)
    return parser


def _commit(source_root: Path) -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=source_root, capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else ""


def _print(payload: object, json_output: bool) -> None:
    if json_output or not isinstance(payload, dict):
        print(json.dumps(payload, indent=2, default=str))
        return
    for key, value in payload.items():
        print(f"{key}: {value}")


def _authorized(project_id: str, action: str, authorization_id: str) -> bool:
    allowed = {
        item.strip()
        for item in os.getenv("AI_BUILDER_OS_DEPLOYMENT_AUTHORIZATION_IDS", "").split(",")
        if item.strip()
    }
    return bool(authorization_id) and f"{project_id}:{action}:{authorization_id}" in allowed


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        manifest_path = arguments.manifest.expanduser().resolve()
        manifest, contract_checks = load_manifest(manifest_path)
    except ManifestError as exc:
        payload = {"status": "DEPLOYMENT_BLOCKED", "summary": str(exc), "checks": [item.to_dict() for item in exc.checks]}
        _print(payload, arguments.json_output)
        return 2
    source_root = manifest_path.parent
    runtime_root = default_runtime_root()
    store = DeploymentStateStore(runtime_root, manifest.project_id, manifest.environment)

    if arguments.command == "validate":
        _print({"status": "PASS", "project_id": manifest.project_id, "checks": [item.to_dict() for item in contract_checks]}, arguments.json_output)
        return 0
    if arguments.command == "preflight":
        report = run_preflight(manifest, source_root=source_root, environment=environment_for(manifest), probe=LocalHostProbe())
        _print(report.to_dict(), arguments.json_output)
        return 0 if report.ok else 3
    if arguments.command == "status":
        snapshot = store.snapshot()
        _print({key: value.to_dict() if value else None for key, value in snapshot.items()}, arguments.json_output)
        return 0
    if arguments.command == "history":
        _print({"history": store.history(arguments.limit)}, arguments.json_output)
        return 0
    if arguments.command == "logs":
        try:
            payload = {"reference": arguments.reference, "content": store.read_log(arguments.reference)}
        except ValueError as exc:
            _print({"status": "DEPLOYMENT_BLOCKED", "summary": str(exc)}, arguments.json_output)
            return 2
        _print(payload, arguments.json_output)
        return 0

    values = environment_for(manifest)
    host = CommandDeploymentHost(
        HostSettings.from_environment(runtime_root),
        secret_values=tuple(values.values()),
    )
    engine = DeploymentEngine(manifest=manifest, source_root=source_root, store=store, host=host, probe=LocalHostProbe())
    if arguments.command == "deploy":
        if not _authorized(manifest.project_id, "deploy", arguments.authorization_id):
            _print({"status": "DEPLOYMENT_BLOCKED", "summary": "Deployment authorization is missing, stale, or invalid."}, arguments.json_output)
            return 4
        commit_sha = arguments.commit_sha or _commit(source_root)
        result = engine.deploy(
            version=arguments.version,
            commit_sha=commit_sha,
            environment=values,
            authorization_id=arguments.authorization_id,
            migration_authorization_id=arguments.migration_authorization_id,
        )
    else:
        if not _authorized(manifest.project_id, "rollback", arguments.authorization_id):
            _print({"status": "DEPLOYMENT_BLOCKED", "summary": "Rollback authorization is missing, stale, or invalid."}, arguments.json_output)
            return 4
        result = engine.rollback(authorization_id=arguments.authorization_id, environment=values)
    _print(result.to_dict(), arguments.json_output)
    return 0 if result.ok else 4


if __name__ == "__main__":
    raise SystemExit(main())
