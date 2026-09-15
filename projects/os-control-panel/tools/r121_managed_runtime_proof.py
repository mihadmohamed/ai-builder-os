from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _worker_command(run_id: str, project_name: str, requirement_id: str, attempt_id: str, phase: str) -> list[str]:
    return [
        sys.executable,
        str(Path(__file__).resolve()),
        "worker",
        "--phase",
        phase,
        "--run-id",
        run_id,
        "--project-name",
        project_name,
        "--requirement-id",
        requirement_id,
        "--attempt-id",
        attempt_id,
    ]


def _wait_for_status(project_name: str, run_id: str, expected: set[str], timeout: float = 15.0):
    from workspace import list_implementation_runs

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        run = next(item for item in list_implementation_runs(project_name) if item.run_id == run_id)
        if run.status in expected:
            return run
        time.sleep(0.05)
    raise RuntimeError(f"Timed out waiting for {run_id} to reach {sorted(expected)}")


def _run_worker(args: argparse.Namespace) -> int:
    from control_plane import WorkflowController
    from control_plane.storage import sha256_file
    from executor_continuity import CodexAvailability, RateLimitWindow
    from workspace import (
        bind_implementation_worker,
        mark_implementation_waiting,
        update_implementation_run,
    )

    run = bind_implementation_worker(args.run_id, args.attempt_id, os.getpid())
    if args.phase == "initial":
        reset_at = (datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat()
        availability = CodexAvailability(
            available=False,
            primary=RateLimitWindow(
                identifier="controlled-proof-window",
                used_percent=100.0,
                resets_at=reset_at,
                exhausted=True,
            ),
            rate_limit_reached=True,
            rate_limit_reached_type="rate_limit_reached",
            observed_at=datetime.now(timezone.utc).isoformat(),
        )
        mark_implementation_waiting(
            args.run_id,
            reason="Controlled R121 proof usage window.",
            availability=availability,
            reason_code="CODEX_USAGE_LIMIT",
            expected_attempt_id=args.attempt_id,
        )
        return 75

    controller = WorkflowController()
    preparation = controller.prepare_managed_implementation_attempt(
        args.project_name, args.run_id, args.attempt_id
    )
    if preparation["state"] != "READY_FOR_FRESH_CLAIM":
        raise RuntimeError(f"Unexpected managed preparation state: {preparation['state']}")
    packet = controller.claim_implementation(
        args.project_name,
        args.requirement_id,
        executor="managed_codex_exec",
        idempotency_key=f"controlled-proof:{args.run_id}:{args.attempt_id}",
        continuity_run_id=args.run_id,
        attempt_id=args.attempt_id,
    )
    now = datetime.now(timezone.utc).isoformat()
    update_implementation_run(
        args.run_id,
        status="RUNNING",
        started_at=run.started_at or now,
        attempt_count=run.attempt_count + 1,
        last_attempt_at=now,
        attempt_started_at=now,
        heartbeat_at=now,
        controller_run_id=packet.run_id,
        authorization_claimed_at=packet.claimed_at,
        authorization_expires_at=packet.expires_at,
        expected_attempt_id=args.attempt_id,
        expected_statuses=("QUEUED",),
    )
    root = Path(packet.product_files["requirements"]).parents[1]
    controller.record_implementation_evidence(
        args.project_name,
        packet.run_id,
        packet.lease_token,
        summary="Controlled R121 managed lifecycle completed.",
        files_changed=[],
        tests=["controlled initial wait and fresh post-reset authority passed"],
        status="COMPLETED",
        completed_task_numbers=[1],
        source_requirements_sha256=sha256_file(root / "product" / "requirements.md"),
        source_tasks_sha256=sha256_file(root / "product" / "tasks.md"),
    )
    controller.reconcile_managed_implementation_terminals(args.project_name)
    return 0


def _run_supervisor_cycle(args: argparse.Namespace) -> int:
    import workspace
    from executor_continuity import CodexAvailability

    class ControlledAvailableClient:
        def availability(self) -> CodexAvailability:
            return CodexAvailability(
                available=True,
                observed_at=datetime.now(timezone.utc).isoformat(),
            )

    def command(run_id: str, project_name: str, requirement_id: str, attempt_id: str) -> list[str]:
        return _worker_command(run_id, project_name, requirement_id, attempt_id, "resume")

    with (
        patch.object(workspace, "CodexAppServerClient", ControlledAvailableClient),
        patch.object(workspace, "_implementation_command", side_effect=command),
    ):
        from execution_supervisor import supervise_once

        return 0 if supervise_once() == 1 else 1


def _write_fixture(root: Path) -> None:
    product = root / "product"
    product.mkdir(parents=True)
    (product / "requirements.md").write_text(
        "# Product Requirements\n\n## Active Requirements\n\n"
        "### R1 — Controlled managed lifecycle\n\n"
        "Status: IN_PROGRESS\nPriority: HIGH\nEffort: S\nDescription:\n"
        "Problem statement:\nManaged continuity needs production-runtime proof.\n\n"
        "Target user:\nOperators.\n\nCore job-to-be-done:\nResume safely.\n\n"
        "Success criteria:\n- The controlled lifecycle completes exactly once.\n\n---\n\n"
        "## Backlog (Not yet prioritised)\n\n---\n\n## Rules\n\nOnly one active requirement.\n",
        encoding="utf-8",
    )
    (product / "tasks.md").write_text(
        "# Tasks\n\n## Task 1: Prove managed lifecycle\n\n"
        "Type: Validation Task\nStatus: TODO\nRequirement: R1\n\n"
        "Goal:\nComplete the controlled runtime proof.\n",
        encoding="utf-8",
    )
    (root / "memory.md").write_text("# Memory\n", encoding="utf-8")


def _orchestrate() -> int:
    with tempfile.TemporaryDirectory(prefix="r121-runtime-proof-") as temporary:
        proof_root = Path(temporary)
        project_root = proof_root / "controlled-project"
        _write_fixture(project_root)
        os.environ["AI_BUILDER_OS_PROJECT_REGISTRY"] = str(proof_root / "registry.json")
        os.environ["AI_BUILDER_OS_RUNTIME_ROOT"] = str(proof_root / "runtime")

        from control_plane import WorkflowController
        from control_plane.storage import control_data_dir
        from tools.project_registry import ProjectLocation, register_project
        import workspace

        register_project(
            ProjectLocation(
                project_id="r121-controlled-runtime-proof",
                name="r121-controlled-proof",
                display_name="R121 Controlled Proof",
                mode="attached_repository",
                workspace_path=project_root,
                visibility="private",
                ownership="self",
                repository="local/r121-controlled-proof",
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "r121-controlled-proof",
            "Run the controlled managed lifecycle proof.",
            requested_by="r121-proof",
            source="controlled-runtime",
            requested_role="engineer",
            requirement_id="R1",
            request_kind="implementation",
            payload={"task_numbers": [1]},
            idempotency_key="r121-controlled-proof-request",
        )
        controller.claim_codex_work_request(
            "r121-controlled-proof", request.request_id, actor="r121-proof", lease_minutes=30
        )

        def initial_command(run_id: str, project_name: str, requirement_id: str, attempt_id: str) -> list[str]:
            return _worker_command(run_id, project_name, requirement_id, attempt_id, "initial")

        with patch.object(workspace, "_implementation_command", side_effect=initial_command):
            run = controller.register_managed_implementation_handoff(
                "r121-controlled-proof", request.request_id, actor="r121-proof"
            )
        waiting = _wait_for_status(
            "r121-controlled-proof", run["run_id"], {"WAITING_FOR_EXECUTOR"}
        )
        if not waiting.attempt_id or waiting.worker_pid is not None:
            raise RuntimeError("Initial waiting state retained invalid worker ownership")
        try:
            controller.claim_implementation(
                "r121-controlled-proof", "R1", executor="coordinating-proof-process"
            )
        except RuntimeError:
            direct_claim_blocked = True
        else:
            direct_claim_blocked = False
        if not direct_claim_blocked:
            raise RuntimeError("Coordinating process acquired competing implementation authority")

        workspace.update_implementation_run(
            run["run_id"],
            retry_after=(datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat(),
            expected_statuses=("WAITING_FOR_EXECUTOR",),
        )
        supervisor = subprocess.run(
            [
                sys.executable,
                str(Path(__file__).resolve()),
                "supervisor-cycle",
            ],
            cwd=REPO_ROOT,
            env=os.environ.copy(),
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if supervisor.returncode != 0:
            raise RuntimeError(f"Controlled supervisor restart failed: {supervisor.stderr.strip()}")
        completed = _wait_for_status(
            "r121-controlled-proof", run["run_id"], {"COMPLETED"}
        )
        resolved = controller.list_codex_work_requests("r121-controlled-proof")[0]
        interactive = json.loads(
            (control_data_dir("r121-controlled-proof") / "interactive_runs.json").read_text(
                encoding="utf-8"
            )
        )
        terminal = [item for item in interactive if item.get("status") == "COMPLETED"]
        if resolved.status != "COMPLETED" or len(terminal) != 1:
            raise RuntimeError("Controlled terminal state did not converge exactly once")
        history = controller.history("r121-controlled-proof", limit=100)
        resolved_events = [
            item for item in history
            if item.get("event_type") == "codex_work_resolved"
            and item.get("request_id") == request.request_id
        ]
        if len(resolved_events) != 1:
            raise RuntimeError("Controlled queue resolution was not recorded exactly once")
        if any("lease_token" in json.dumps(item) for item in history):
            raise RuntimeError("Controlled history retained forbidden lease material")
        print(json.dumps({
            "status": "PASSED",
            "initial_attempt_id": run["attempt_id"],
            "resumed_attempt_id": completed.attempt_id,
            "direct_claim_blocked": direct_claim_blocked,
            "controller_terminal_count": len(terminal),
            "queue_resolution_event_count": len(resolved_events),
            "final_continuity_status": completed.status,
            "final_queue_status": resolved.status,
        }, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the isolated R121 managed continuity proof.")
    subparsers = parser.add_subparsers(dest="command")
    worker = subparsers.add_parser("worker")
    worker.add_argument("--phase", choices=("initial", "resume"), required=True)
    worker.add_argument("--run-id", required=True)
    worker.add_argument("--project-name", required=True)
    worker.add_argument("--requirement-id", required=True)
    worker.add_argument("--attempt-id", required=True)
    subparsers.add_parser("supervisor-cycle")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "worker":
        return _run_worker(args)
    if args.command == "supervisor-cycle":
        return _run_supervisor_cycle(args)
    return _orchestrate()


if __name__ == "__main__":
    raise SystemExit(main())
