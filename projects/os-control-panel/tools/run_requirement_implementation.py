from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import socket
import subprocess
import sys
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
SRC_ROOT = PROJECT_ROOT / "src"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from worker_contract import (  # noqa: E402
    CONTRACT_VERSION, WorkerContractError, check_contract, source_fingerprint, verify_source,
)
PROCESS_SOURCE_SHA256 = source_fingerprint()

from workspace import (  # noqa: E402
    bind_implementation_worker,
    record_worker_startup_failure,
    build_requirement_implementation_prompt,
    list_implementation_runs,
    load_project_ui_runtime,
    mark_implementation_waiting,
    mark_implementation_needs_inspection,
    mark_implementation_pre_execution_retry,
    project_runtime_profile,
    reconcile_web_app_requirement_after_verification,
    update_implementation_run,
    _resolve_codex_executable,
)
from executor_continuity import (  # noqa: E402
    RETRY_EXIT_CODE,
    MAX_PRE_EXECUTION_RETRIES,
    CodexAppServerClient,
    CodexAppServerError,
    classify_codex_failure,
    is_unsupported_chatgpt_model_rejection,
    is_zero_work_executor_rejection,
    parse_managed_completion_report,
    parse_codex_exec_jsonl,
    safe_error,
    safe_cli_diagnostic_code,
)
from control_plane.service import WorkflowController  # noqa: E402
from control_plane.storage import sha256_file  # noqa: E402
from tools.project_registry import resolve_project  # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run a background Codex implementation flow for one requirement.")
    parser.add_argument("--check-contract", action="store_true")
    parser.add_argument("--run-id")
    parser.add_argument("--project-name")
    parser.add_argument("--requirement-id")
    parser.add_argument("--attempt-id")
    return parser


def _read_output(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text().strip()


def _available_local_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _run_web_app_verification(project_name: str, requirement_id: str) -> tuple[bool, str]:
    port = _available_local_port()
    command = [
        sys.executable,
        str(REPO_ROOT / "tools" / "verify_web_app.py"),
        project_name,
        "--port",
        str(port),
    ]
    result = subprocess.run(
        command,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
    )
    output = (result.stdout or result.stderr or "").strip()
    if result.returncode != 0:
        return False, output or "Web app browser verification failed."
    updated_tasks = reconcile_web_app_requirement_after_verification(project_name, requirement_id)
    note = "Web app browser verification passed."
    if updated_tasks:
        note += f" Marked {updated_tasks} validation task"
        if updated_tasks != 1:
            note += "s"
        note += " DONE."
    return True, "\n".join(part for part in (note, output) if part).strip()


def _run_codex_with_heartbeat(
    command: list[str], *, cwd: Path, run_id: str, attempt_id: str
) -> subprocess.CompletedProcess[str]:
    process = subprocess.Popen(
        command,
        cwd=cwd,
        # LaunchAgents and other supervisors may give the worker a pipe for
        # stdin that remains open indefinitely.  `codex exec` reads piped
        # stdin even when the prompt is supplied as an argument, so inheriting
        # that descriptor can block before thread creation forever.
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    while True:
        try:
            stdout, stderr = process.communicate(timeout=30)
            return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)
        except subprocess.TimeoutExpired:
            update_implementation_run(
                run_id,
                heartbeat_at=datetime.now(timezone.utc).isoformat(),
                expected_attempt_id=attempt_id,
                expected_statuses=("RUNNING",),
            )


def main() -> int:
    args = build_parser().parse_args()
    if args.check_contract:
        import json
        verify_source(PROCESS_SOURCE_SHA256)
        report = check_contract()
        verify_source(PROCESS_SOURCE_SHA256)
        print(json.dumps({**report, "source_sha256": PROCESS_SOURCE_SHA256}, sort_keys=True))
        return 0
    if not all((args.run_id, args.project_name, args.requirement_id, args.attempt_id)):
        raise ValueError("Managed worker requires complete attempt arguments")
    run = next((item for item in list_implementation_runs(args.project_name) if item.run_id == args.run_id), None)
    if run is None:
        raise ValueError(f"Implementation run not found: {args.run_id}")
    if (
        run.project_name != args.project_name
        or run.requirement_id != args.requirement_id
        or run.attempt_id != args.attempt_id
        or run.status != "QUEUED"
    ):
        raise ValueError("Managed worker arguments do not match the current queued attempt")

    context = {"stage": "source_check", "packet": None}
    try:
        verify_source(PROCESS_SOURCE_SHA256)
        expected_source = os.environ.get("AI_BUILDER_OS_WORKER_SOURCE_SHA256", "")
        context["failure_source"] = expected_source
        verify_source(expected_source)
        context["failure_source"] = PROCESS_SOURCE_SHA256
        check_contract()
        context["stage"] = "binding"
        run = bind_implementation_worker(args.run_id, args.attempt_id, os.getpid())
        return _run_bound_worker(args, run, context)
    except Exception as exc:
        packet = context.get("packet")
        if packet is not None:
            try:
                WorkflowController().suspend_implementation_claim(
                    args.project_name, packet.run_id, packet.lease_token,
                    reason="Managed worker interrupted before a verified terminal outcome.",
                )
            except Exception:
                # Outstanding authority must never be auto-recovered.
                context["stage"] = "dispatch"
        code = ("WORKER_SOURCE_INCOMPATIBLE" if isinstance(exc, WorkerContractError)
                and "source" in str(exc).lower()
                else "WORKER_UPDATE_CONTRACT_INCOMPATIBLE" if isinstance(exc, WorkerContractError)
                else "WORKER_STARTUP_TRANSIENT" if isinstance(exc, OSError)
                else "WORKER_STARTUP_UNKNOWN")
        try:
            record_worker_startup_failure(
                args.run_id, args.attempt_id, stage=context["stage"], code=code,
                source_sha256=context.get("failure_source", PROCESS_SOURCE_SHA256), worker_pid=os.getpid(),
            )
        except Exception:
            # A stale attempt cannot overwrite newer authority. Emit no raw data.
            return 1
        return 1


def _run_bound_worker(args, run, context) -> int:
    controller = WorkflowController()

    context["stage"] = "availability"
    try:
        app_server = CodexAppServerClient()
        availability = app_server.availability()
        model_selection = app_server.managed_model_selection()
    except (CodexAppServerError, FileNotFoundError, OSError, subprocess.SubprocessError) as exc:
        # App Server availability is infrastructure evidence, not proof that
        # implementation failed. Keep the logical run resumable and release
        # the child identity before the supervisor rechecks it.
        mark_implementation_waiting(
            args.run_id,
            reason="Codex App Server is temporarily unavailable before launch.",
            safe_detail="App Server availability could not be established.",
            app_server_status="unavailable",
            reason_code="CODEX_APP_SERVER_UNAVAILABLE",
            expected_attempt_id=args.attempt_id,
        )
        return RETRY_EXIT_CODE
    if not availability.available:
        mark_implementation_waiting(
            args.run_id,
            reason="Codex usage is temporarily unavailable.",
            availability=availability,
            expected_attempt_id=args.attempt_id,
        )
        return RETRY_EXIT_CODE

    context["stage"] = "model_metadata"
    run = update_implementation_run(
        args.run_id,
        startup_evidence={
            **(getattr(run, "startup_evidence", None) or {}),
            "contract_version": CONTRACT_VERSION, "stage": "model_metadata", "code": "WORKER_STARTUP_VALIDATED",
            "source_sha256": PROCESS_SOURCE_SHA256, "attempt_id": args.attempt_id,
        },
        safe_category="worker_startup", safe_code="WORKER_STARTUP_VALIDATED",
        evidence_source="managed_worker_startup_v1", gate_outcome="startup_preflight_passed",
        managed_model=model_selection.selected_model,
        managed_model_selection_reason=model_selection.selection_reason,
        event=(
            "managed_model_preflight_passed",
            {
                "selected_model": model_selection.selected_model,
                "selection_reason": model_selection.selection_reason,
            },
        ),
        expected_attempt_id=args.attempt_id,
        expected_statuses=("QUEUED",),
    )

    started_at = datetime.now(timezone.utc).isoformat()
    attempt_id = args.attempt_id
    context["stage"] = "authority"
    verify_source(PROCESS_SOURCE_SHA256)
    try:
        preparation = controller.prepare_managed_implementation_attempt(
            args.project_name, args.run_id, attempt_id
        )
    except Exception as exc:
        detail = "Managed startup authority gate rejected the attempt; inspect the governed requirement and approval state."
        update_implementation_run(
            args.run_id,
            status="FAILED",
            error=detail,
            last_safe_error=detail,
            finished_at=started_at,
            safe_category="worker_startup_authority", safe_code="WORKER_AUTHORITY_GATE_REJECTED",
            evidence_source="managed_worker_startup_v1",
            startup_evidence={"contract_version": CONTRACT_VERSION, "stage": "authority",
                              "code": "WORKER_AUTHORITY_GATE_REJECTED", "attempt_id": attempt_id,
                              "source_sha256": PROCESS_SOURCE_SHA256},
            event=("managed_attempt_gate_failed", {}),
            expected_attempt_id=attempt_id,
            expected_statuses=("QUEUED",),
            clear_worker_pid=True,
        )
        controller.reconcile_managed_implementation_terminals(args.project_name)
        return 1
    if preparation["state"] == "TERMINAL_EVIDENCE":
        terminal_status = str(preparation["status"])
        terminal_summary = str(preparation.get("summary", ""))
        update_implementation_run(
            args.run_id,
            status=terminal_status,
            summary=terminal_summary,
            error=terminal_summary if terminal_status != "COMPLETED" else "",
            finished_at=started_at,
            event=("controller_terminal_evidence_reconciled", {}),
            expected_attempt_id=attempt_id,
            expected_statuses=("QUEUED",),
            clear_worker_pid=True,
        )
        if run.queue_request_id:
            controller.resolve_codex_work_request(
                args.project_name,
                run.queue_request_id,
                actor="managed_codex_exec",
                status=terminal_status,
                summary=terminal_summary,
                implementation_run_id=str(preparation.get("controller_run_id", "")),
            )
        return 0 if terminal_status == "COMPLETED" else 1
    context["stage"] = "claim"
    verify_source(PROCESS_SOURCE_SHA256)
    try:
        packet = controller.claim_implementation(
            args.project_name,
            args.requirement_id,
            executor="managed_codex_exec",
            idempotency_key=f"managed-attempt:{run.run_id}:{attempt_id}",
            continuity_run_id=run.run_id,
            attempt_id=attempt_id,
        )
    except Exception as exc:
        detail = "Managed startup authority gate rejected the attempt; inspect the governed requirement and approval state."
        update_implementation_run(
            args.run_id,
            status="FAILED",
            error=detail,
            last_safe_error=detail,
            finished_at=datetime.now(timezone.utc).isoformat(),
            safe_category="worker_startup_authority", safe_code="WORKER_AUTHORITY_GATE_REJECTED",
            evidence_source="managed_worker_startup_v1",
            startup_evidence={"contract_version": CONTRACT_VERSION, "stage": "claim",
                              "code": "WORKER_AUTHORITY_GATE_REJECTED", "attempt_id": attempt_id,
                              "source_sha256": PROCESS_SOURCE_SHA256},
            event=("fresh_authority_failed", {}),
            expected_attempt_id=attempt_id,
            expected_statuses=("QUEUED",),
        )
        controller.reconcile_managed_implementation_terminals(args.project_name)
        return 1
    context["packet"] = packet
    context["stage"] = "running_state"
    run = update_implementation_run(
        args.run_id,
        status="RUNNING",
        started_at=run.started_at or started_at,
        attempt_count=run.attempt_count + 1,
        last_attempt_at=started_at,
        attempt_id=attempt_id,
        attempt_started_at=started_at,
        heartbeat_at=started_at,
        app_server_status="healthy",
        availability=availability.to_dict(),
        observed_at=availability.observed_at,
        event=("executor_attempt_started", {"attempt_id": attempt_id}),
        controller_run_id=packet.run_id,
        authorization_claimed_at=packet.claimed_at,
        authorization_expires_at=packet.expires_at,
        expected_attempt_id=attempt_id,
        expected_statuses=("QUEUED",),
    )

    context["stage"] = "output_setup"
    output_path = Path(run.output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.touch(exist_ok=True)
    try:
        output_path.parent.chmod(0o700)
        output_path.chmod(0o600)
    except OSError:
        pass
    context["stage"] = "prompt_setup"
    prompt = build_requirement_implementation_prompt(args.project_name, args.requirement_id, run) + (
        "\nThe managed wrapper already acquired the fresh bounded controller claim for this attempt; "
        "do not claim or close controller state yourself. End with only one JSON object containing exactly "
        "summary, files_changed (project-relative paths), tests (bounded result strings), and "
        "completed_task_numbers (only task numbers from the claimed packet)."
    )
    target_root = resolve_project(args.project_name).workspace_path

    verify_source(PROCESS_SOURCE_SHA256)
    context["stage"] = "dispatch"
    update_implementation_run(
        args.run_id, event=("worker_dispatch_started", {"attempt_id": attempt_id}),
        expected_attempt_id=attempt_id, expected_statuses=("RUNNING",),
    )
    try:
        codex_executable = _resolve_codex_executable()
        result = _run_codex_with_heartbeat(
            [
                str(codex_executable),
                "exec",
                "--json",
                "--model",
                model_selection.selected_model,
                # Current Codex CLI versions make --approve-for-me mutually
                # exclusive with an explicit --sandbox value.  The flag
                # already routes approvals through workspace-write, so adding
                # both rejects the invocation before a thread is created.
                "--approve-for-me",
                "--skip-git-repo-check",
                "--color",
                "never",
                "-C",
                str(target_root),
                "-o",
                str(output_path),
                prompt,
            ],
            cwd=target_root,
            run_id=args.run_id,
            attempt_id=attempt_id,
        )
    except Exception as exc:
        detail = safe_error(str(exc))
        try:
            controller.record_implementation_evidence(
                args.project_name,
                packet.run_id,
                packet.lease_token,
                summary=detail,
                files_changed=[],
                tests=[],
                status="FAILED",
            )
        except Exception as evidence_exc:
            evidence_detail = safe_error(str(evidence_exc))
            update_implementation_run(
                args.run_id,
                error=evidence_detail,
                last_safe_error=evidence_detail,
                heartbeat_at=datetime.now(timezone.utc).isoformat(),
                event=("controller_terminal_evidence_failed", {}),
                expected_attempt_id=attempt_id,
                expected_statuses=("RUNNING",),
            )
            return 1
        controller.reconcile_managed_implementation_terminals(args.project_name)
        return 1

    summary = _read_output(output_path)
    stderr = result.stderr.strip()
    stdout = result.stdout.strip()
    finished_at = datetime.now(timezone.utc).isoformat()
    try:
        observation = parse_codex_exec_jsonl(stdout)
    except ValueError:
        observation = None
    if observation is not None:
        attempt = {
            "executor": "codex",
            **observation.to_dict(),
            "diagnostic_code": safe_cli_diagnostic_code(stderr),
        }
        run = update_implementation_run(
            args.run_id,
            executor_policy_version="r125-zero-work-retry-v1",
            executor_attempts=(*getattr(run, "executor_attempts", ()), attempt),
            event=("codex_exec_jsonl_observed", {"terminal_status": observation.terminal_status}),
            expected_attempt_id=attempt_id,
            expected_statuses=("RUNNING",),
        )

    if result.returncode != 0:
        error_parts = [part for part in [stderr, observation.safe_error if observation else "", stdout] if part]
        classification = classify_codex_failure(
            exit_code=result.returncode,
            stdout=stdout,
            stderr=stderr,
            structured_category=observation.error_category if observation else "",
            structured_code=observation.safe_code if observation else "",
            structured_retryable=observation.retryable if observation else None,
            evidence_source="structured_jsonl" if observation and observation.terminal_status else "machine_signal",
        )
        if classification.retryable:
            try:
                refreshed = CodexAppServerClient().availability()
            except (CodexAppServerError, FileNotFoundError, OSError, subprocess.SubprocessError):
                refreshed = None
            # Release bounded authority before publishing reusable waiting state.
            controller.suspend_implementation_claim(
                args.project_name,
                packet.run_id,
                packet.lease_token,
                reason=classification.safe_error,
            )
            mark_implementation_waiting(
                args.run_id,
                reason="Codex usage became temporarily unavailable during execution.",
                availability=refreshed,
                exit_code=result.returncode,
                safe_detail=classification.safe_error,
                app_server_status="healthy" if refreshed is not None else "unavailable",
                expected_attempt_id=attempt_id,
            )
            return RETRY_EXIT_CODE
        if classification.requires_inspection:
            try:
                refreshed = CodexAppServerClient().availability()
            except (CodexAppServerError, FileNotFoundError, OSError, subprocess.SubprocessError) as exc:
                controller.suspend_implementation_claim(
                    args.project_name, packet.run_id, packet.lease_token, reason=classification.safe_error,
                )
                mark_implementation_waiting(
                    args.run_id,
                    reason="Codex App Server could not classify an ambiguous executor rejection.",
                    safe_detail=str(exc),
                    app_server_status="unavailable",
                    reason_code="CODEX_APP_SERVER_UNAVAILABLE",
                    expected_attempt_id=attempt_id,
                )
                return RETRY_EXIT_CODE
            if not refreshed.available:
                controller.suspend_implementation_claim(
                    args.project_name, packet.run_id, packet.lease_token, reason=classification.safe_error,
                )
                mark_implementation_waiting(
                    args.run_id,
                    reason="Codex became temporarily unavailable during an ambiguous executor rejection.",
                    availability=refreshed,
                    exit_code=result.returncode,
                    safe_detail=classification.safe_error,
                    expected_attempt_id=attempt_id,
                )
                return RETRY_EXIT_CODE
            unsupported_model_rejection = is_unsupported_chatgpt_model_rejection(
                observation,
                protocol_output=stdout,
                completion_output=summary,
            )
            zero_work_rejection = is_zero_work_executor_rejection(
                observation,
                protocol_output=stdout,
                diagnostic_output=stderr,
                completion_output=summary,
            )
            if unsupported_model_rejection or zero_work_rejection:
                # A new direct lease is safe only because the executor created
                # no thread, used no tokens, emitted no completion output, and
                # reported no work events. Bound the replay count separately
                # from ordinary availability probes so it cannot loop.
                controller.suspend_implementation_claim(
                    args.project_name,
                    packet.run_id,
                    packet.lease_token,
                    reason=(
                        "Codex rejected an unsupported account model before implementation work began."
                        if unsupported_model_rejection
                        else "Codex rejected the attempt before implementation work began."
                    ),
                )
                if run.pre_execution_retry_count < MAX_PRE_EXECUTION_RETRIES:
                    mark_implementation_pre_execution_retry(
                        args.run_id,
                        availability=refreshed,
                        exit_code=result.returncode,
                        detail=(
                            "Codex rejected an unsupported account model before implementation work began."
                            if unsupported_model_rejection
                            else classification.safe_error
                        ),
                        expected_attempt_id=attempt_id,
                    )
                    return RETRY_EXIT_CODE
                mark_implementation_needs_inspection(
                    args.run_id,
                    category="pre_execution_retry_exhausted",
                    safe_code="PRE_EXECUTION_RETRY_EXHAUSTED",
                    detail="Codex repeatedly rejected the attempt before any implementation work began.",
                    app_server_status="healthy",
                    expected_attempt_id=attempt_id,
                )
                return result.returncode
            mark_implementation_needs_inspection(
                args.run_id,
                category=classification.category,
                safe_code=classification.safe_code,
                detail=classification.safe_error,
                app_server_status="healthy",
                expected_attempt_id=attempt_id,
            )
            return result.returncode
        try:
            controller.record_implementation_evidence(
                args.project_name,
                packet.run_id,
                packet.lease_token,
                summary=classification.safe_error,
                files_changed=[],
                tests=[],
                status="FAILED",
            )
        except Exception as evidence_exc:
            evidence_detail = safe_error(str(evidence_exc))
            update_implementation_run(
                args.run_id,
                error=evidence_detail,
                last_exit_code=result.returncode,
                last_safe_error=evidence_detail,
                heartbeat_at=finished_at,
                event=("controller_terminal_evidence_failed", {}),
                expected_attempt_id=attempt_id,
                expected_statuses=("RUNNING",),
            )
            return result.returncode
        controller.reconcile_managed_implementation_terminals(args.project_name)
        return result.returncode

    try:
        report = parse_managed_completion_report(
            summary,
            workspace_root=target_root,
            allowed_task_numbers=(int(item["number"]) for item in packet.tasks),
        )
    except (ValueError, TypeError, KeyError) as exc:
        detail = safe_error(str(exc))
        controller.record_implementation_evidence(
            args.project_name,
            packet.run_id,
            packet.lease_token,
            summary=detail,
            files_changed=[],
            tests=[],
            status="FAILED",
        )
        controller.reconcile_managed_implementation_terminals(args.project_name)
        return 1

    runtime = project_runtime_profile(load_project_ui_runtime(args.project_name))
    # A mockup-first worker may return a valid report with no completed tasks
    # because explicit Product Director approval is still required.  Preserve
    # that successful governed handoff instead of running completion-only
    # browser reconciliation and misclassifying a missing verifier dependency
    # as an implementation failure.
    if runtime.runtime == "web_app" and report.completed_task_numbers:
        verification_ok, verification_detail = _run_web_app_verification(args.project_name, args.requirement_id)
        if not verification_ok:
            combined_summary = "\n\n".join(part for part in (report.summary, verification_detail) if part).strip()
            controller.record_implementation_evidence(
                args.project_name,
                packet.run_id,
                packet.lease_token,
                summary=combined_summary,
                files_changed=list(report.files_changed),
                tests=[*report.tests, verification_detail],
                status="FAILED",
            )
            controller.reconcile_managed_implementation_terminals(args.project_name)
            return 1
        report = type(report)(
            summary="\n\n".join((report.summary, verification_detail)).strip(),
            files_changed=report.files_changed,
            tests=(*report.tests, verification_detail),
            completed_task_numbers=report.completed_task_numbers,
        )

    controller.record_implementation_evidence(
        args.project_name,
        packet.run_id,
        packet.lease_token,
        summary=report.summary,
        files_changed=list(report.files_changed),
        tests=list(report.tests),
        status="COMPLETED",
        completed_task_numbers=list(report.completed_task_numbers),
        source_requirements_sha256=sha256_file(target_root / "product" / "requirements.md"),
        source_tasks_sha256=sha256_file(target_root / "product" / "tasks.md"),
    )
    controller.reconcile_managed_implementation_terminals(args.project_name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
