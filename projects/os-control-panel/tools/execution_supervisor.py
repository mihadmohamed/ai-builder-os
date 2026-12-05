from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import time


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = PROJECT_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from worker_contract import source_fingerprint, verify_source, check_contract, WorkerContractError  # noqa: E402
PROCESS_SOURCE_SHA256 = source_fingerprint()

from executor_continuity import WAITING_FOR_EXECUTOR, eligibility_due, safe_error  # noqa: E402
from control_plane.service import WorkflowController  # noqa: E402
from workspace import (  # noqa: E402
    launch_scheduled_implementation,
    list_implementation_runs,
    reconcile_implementation_runs,
    recover_compatible_worker_startup,
    retry_waiting_implementation,
)


MAX_LOG_BYTES = 65_536
MAX_LOG_EVENTS = 200
SUPERVISOR_POLICY_VERSION = "r125-supervisor-v1"
SUPERVISOR_SCHEMA_VERSION = "r125-attempt-v1"
CLASSIFIER_VERSION = "r125-classifier-v1"
PROCESS_STARTED_AT = datetime.now(timezone.utc).isoformat()


def _source_fingerprint() -> str:
    return PROCESS_SOURCE_SHA256


def _event_log_path() -> Path:
    configured = os.getenv("AI_BUILDER_OS_RUNTIME_ROOT", "").strip()
    root = Path(configured).expanduser() if configured else PROJECT_ROOT.parents[1] / "private" / "ai-builder-os" / "runtime"
    return root / "supervisor" / "events.jsonl"


def _record_event(event: str, *, run_id: str = "", detail: str = "", **fields: object) -> None:
    path = _event_log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text(encoding="utf-8", errors="replace").splitlines() if path.exists() else []
    payload = {
        "event": event,
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "run_id": run_id,
        "detail": safe_error(detail),
        "policy_version": SUPERVISOR_POLICY_VERSION,
        "schema_version": SUPERVISOR_SCHEMA_VERSION,
        "classifier_version": CLASSIFIER_VERSION,
        "process_started_at": PROCESS_STARTED_AT,
        "source_sha256": _source_fingerprint(),
        **{key: safe_error(str(value)) for key, value in fields.items() if value not in (None, "")},
    }
    lines = [*existing[-(MAX_LOG_EVENTS - 1):], json.dumps(payload, separators=(",", ":"))]
    while len("\n".join(lines).encode("utf-8")) > MAX_LOG_BYTES and len(lines) > 1:
        lines.pop(0)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try:
        path.parent.chmod(0o700)
        path.chmod(0o600)
    except OSError:
        pass


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Resume eligible implementation runs after temporary Codex executor limits."
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--once", action="store_true", help="Check eligible runs once and exit (default).")
    mode.add_argument("--loop", action="store_true", help="Keep checking until stopped.")
    parser.add_argument("--interval-seconds", type=int, default=60)
    return parser


def supervise_once() -> int:
    try:
        verify_source(PROCESS_SOURCE_SHA256)
        check_contract()
    except WorkerContractError:
        _record_event("supervisor_reload_required", detail="Worker source or contract changed; validate and reload before launching.")
        return 0
    # Reap detached workers started by this process, then reconcile their
    # durable state before considering waiting retries.  This prevents a dead
    # process (including a zombie) from leaving a run indefinitely queued.
    while True:
        try:
            child_pid, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            break
        if child_pid <= 0:
            break
    controller = WorkflowController()
    project_names = set(controller.list_projects()) | {
        run.project_name for run in list_implementation_runs()
    }
    interactive_reconciled = interactive_inspection = 0
    for project_name in project_names:
        try:
            result = controller.reconcile_expired_interactive_unavailability(project_name)
        except Exception as exc:
            _record_event(
                "interactive_reconciliation_failed", detail=str(exc), project_name=project_name
            )
            continue
        state = str(result.get("state", ""))
        if state in {WAITING_FOR_EXECUTOR, "ALREADY_WAITING"}:
            interactive_reconciled += 1
            _record_event(
                "interactive_run_waiting",
                run_id=str(result.get("run_id", "")),
                project_name=project_name,
                reason=str(result.get("wait_reason_code", "")),
            )
        elif state in {"EXECUTOR_AVAILABLE_NEEDS_INSPECTION", "CANONICAL_STATE_CHANGED"}:
            interactive_inspection += 1
            _record_event(
                "interactive_run_not_replayed",
                run_id=str(result.get("run_id") or result.get("controller_run_id", "")),
                project_name=project_name,
                reason=state,
            )
    blocked_projects: set[str] = set()
    for project_name in sorted(project_names):
        try:
            controller.reconcile_managed_implementation_terminals(project_name)
        except Exception as exc:
            blocked_projects.add(project_name)
            _record_event("terminal_reconciliation_failed", detail=str(exc), project_name=project_name)
            continue
        try:
            reconcile_implementation_runs(project_name)
        except Exception as exc:
            blocked_projects.add(project_name)
            _record_event("implementation_reconciliation_failed", detail=str(exc), project_name=project_name)
    if not project_names:
        reconcile_implementation_runs()
    now = datetime.now(timezone.utc)
    resumed = 0
    checked = skipped = launches = failures = 0
    for run in list_implementation_runs():
        if run.project_name in blocked_projects:
            _record_event("supervisor_skipped", run_id=run.run_id, project_name=run.project_name, reason="PROJECT_RECONCILIATION_FAILED")
            continue
        if run.status == "WORKER_INFRASTRUCTURE_FAILURE":
            try:
                recovered = recover_compatible_worker_startup(run.run_id)
            except Exception:
                _record_event("startup_recovery_rejected", run_id=run.run_id, detail="Startup recovery requires inspection.")
                continue
            if recovered is not None:
                _record_event("startup_retry_scheduled", run_id=run.run_id)
            continue
        if run.status == "QUEUED" and run.launch_state == "SCHEDULED":
            try:
                updated = launch_scheduled_implementation(run.run_id)
            except Exception as exc:
                failures += 1
                _record_event("supervisor_launch_failed", run_id=run.run_id, detail=str(exc))
                continue
            if updated.status in {"QUEUED", "RUNNING"}:
                resumed += 1
                launches += 1
                _record_event("initial_worker_launched", run_id=run.run_id)
            continue
        if run.status != WAITING_FOR_EXECUTOR:
            continue
        if not eligibility_due(run.retry_after, now=now):
            skipped += 1
            _record_event("supervisor_skipped", run_id=run.run_id, reason="RETRY_NOT_DUE")
            continue
        checked += 1
        try:
            updated = retry_waiting_implementation(run.run_id)
        except Exception as exc:
            failures += 1
            _record_event("supervisor_check_failed", run_id=run.run_id, detail=str(exc))
            continue
        if updated.status in {"QUEUED", "RUNNING"}:
            resumed += 1
            launches += 1
            _record_event("executor_resumed", run_id=run.run_id)
        elif updated.status == WAITING_FOR_EXECUTOR:
            skipped += 1
            _record_event("supervisor_skipped", run_id=run.run_id, reason=updated.gate_outcome or "CODEX_STILL_UNAVAILABLE")
    _record_event(
        "supervisor_cycle",
        projects=len(project_names), checked=checked, resumed=resumed,
        skipped=skipped, launches=launches, failures=failures,
        interactive_reconciled=interactive_reconciled,
        interactive_inspection=interactive_inspection,
    )
    return resumed


def main() -> int:
    args = build_parser().parse_args()
    interval = max(15, min(args.interval_seconds, 3600))
    if not args.loop:
        supervise_once()
        return 0
    while True:
        try:
            supervise_once()
        except Exception as exc:
            _record_event("supervisor_cycle_failed", detail=str(exc))
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())
