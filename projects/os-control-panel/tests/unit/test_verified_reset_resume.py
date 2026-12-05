from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import control_plane.service as service_module
from control_plane import WorkflowController
from executor_continuity import CODEX_USAGE_LIMIT, CodexAvailability, RateLimitWindow, WAITING_FOR_EXECUTOR
import workspace


def waiting_raw() -> dict[str, object]:
    now = datetime.now(timezone.utc)
    return {
        "run_id": "run-1",
        "project_name": "demo",
        "requirement_id": "R124",
        "requirement_title": "Verified reset",
        "status": WAITING_FOR_EXECUTOR,
        "summary": "",
        "error": "",
        "created_at": now.isoformat(),
        "started_at": now.isoformat(),
        "finished_at": "",
        "output_path": "",
        "log_path": "",
        "worker_pid": None,
        "wait_reason": "Codex usage is temporarily unavailable.",
        "wait_reason_code": CODEX_USAGE_LIMIT,
        "retry_after": (now + timedelta(days=2)).isoformat(),
        "retry_strategy": "reported_reset",
        "attempt_id": "attempt-old",
        "attempt_version": 4,
        "launch_state": "OWNED",
        "queue_request_id": "request-1",
        "authorization_id": "proposal-1:1",
        "source_requirements_sha256": "requirements-hash",
        "source_tasks_sha256": "tasks-hash",
        "requirement_fingerprint": "requirement-fingerprint",
        "task_fingerprints": {"440": "task-hash"},
        "safe_category": "executor_unavailable",
        "safe_code": CODEX_USAGE_LIMIT,
        "events": [],
    }


class VerifiedResetResumeTests(unittest.TestCase):
    def test_history_replay_converges_prepared_journal_without_relaunch(self) -> None:
        controller = WorkflowController()
        raw = waiting_raw()
        raw.update(
            {
                "status": "QUEUED",
                "launch_state": "SCHEDULED",
                "retry_after": "",
                "attempt_id": "attempt-new",
                "attempt_version": 5,
            }
        )
        seal = "c" * 64
        transactions = [
            {
                "sealed_payload_sha256": seal,
                "status": "PREPARED",
            }
        ]
        history = [{"idempotency_key": f"verified-reset-resume:demo:run-1:{seal}"}]

        with tempfile.TemporaryDirectory() as temporary:
            with (
                patch.object(service_module, "control_data_dir", return_value=Path(temporary)),
                patch.object(service_module, "read_history", return_value=history),
                patch.object(service_module, "load_json", return_value=transactions),
                patch.object(service_module, "project_lock", return_value=nullcontext()),
                patch.object(service_module, "atomic_write_json") as journal_write,
                patch.object(workspace, "_load_implementation_runs", return_value=[raw]),
                patch.object(workspace.CodexAppServerClient, "availability") as availability,
                patch.object(workspace, "launch_scheduled_implementation") as launch_cas,
            ):
                result = controller.resume_waiting_implementation_after_verified_reset(
                    "demo", "run-1", expected_seal=seal, actor="product-director"
                )

        self.assertEqual(result["verified_reset_result"], "IDEMPOTENT_REPLAY")
        self.assertEqual(transactions[0]["status"], "COMMITTED")
        self.assertIn("committed_at", transactions[0])
        journal_write.assert_called_once()
        availability.assert_not_called()
        launch_cas.assert_not_called()

    def test_execute_rejects_unavailable_before_any_mutation(self) -> None:
        controller = WorkflowController()
        descriptor = {"sealed_payload_sha256": "a" * 64}
        unavailable = CodexAvailability(
            available=False,
            rate_limit_reached=True,
            observed_at=datetime.now(timezone.utc).isoformat(),
            primary=RateLimitWindow(identifier="primary", used_percent=100, exhausted=True),
        )
        with tempfile.TemporaryDirectory() as temporary:
            with (
                patch.object(controller, "describe_verified_reset_resume", return_value=descriptor),
                patch.object(service_module, "control_data_dir", return_value=Path(temporary)),
                patch.object(service_module, "read_history", return_value=[]),
                patch.object(service_module, "load_json", return_value=[]),
                patch.object(workspace.CodexAppServerClient, "availability", return_value=unavailable),
                patch.object(service_module, "atomic_write_json") as write,
                patch.object(service_module, "append_history_locked") as append,
            ):
                with self.assertRaisesRegex(ValueError, "blocking usage window"):
                    controller.resume_waiting_implementation_after_verified_reset(
                        "demo", "run-1", expected_seal="a" * 64, actor="product-director"
                    )

        write.assert_not_called()
        append.assert_not_called()

    def test_execute_transitions_same_run_and_reuses_launch_cas(self) -> None:
        controller = WorkflowController()
        raw = waiting_raw()
        snapshot = {
            "run_id": "run-1",
            "project_name": "demo",
            "requirement_id": "R124",
            "queue_request_id": "request-1",
            "authorization_id": "proposal-1:1",
            "attempt_id": "attempt-old",
            "attempt_version": 4,
            "retry_after": raw["retry_after"],
            "launch_state": "OWNED",
            "task_numbers": [440],
            "requirement_fingerprint": "requirement-fingerprint",
            "task_fingerprints": {"440": "task-hash"},
            "source_state": {"requirements": "requirements-hash", "tasks": "tasks-hash"},
        }
        descriptor = {
            "sealed_payload_sha256": "b" * 64,
            "source_state": snapshot["source_state"],
        }
        request = {
            "request_id": "request-1",
            "status": "CLAIMED_BY_CODEX",
            "implementation_run_id": "run-1",
            "requirement_id": "R124",
        }
        available = CodexAvailability(
            available=True,
            rate_limit_reached=False,
            observed_at=datetime.now(timezone.utc).isoformat(),
        )

        def load(path: Path, default: object) -> object:
            if path.name == "codex_work_requests.json":
                return [request]
            return []

        def from_raw(value: dict[str, object]) -> workspace.ImplementationRun:
            return workspace._implementation_run_from_dict(value)

        launched_holder: list[workspace.ImplementationRun] = []

        def launch(_: str) -> workspace.ImplementationRun:
            run = from_raw(raw)
            launched_holder.append(run)
            return run

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            product = root / "product"
            product.mkdir()
            (product / "requirements.md").write_text("requirements")
            (product / "tasks.md").write_text("tasks")
            with (
                patch.object(controller, "describe_verified_reset_resume", return_value=descriptor),
                patch.object(controller, "_verified_reset_resume_snapshot", return_value=snapshot),
                patch.object(service_module, "read_history", return_value=[]),
                patch.object(service_module, "load_json", side_effect=load),
                patch.object(service_module, "control_data_dir", return_value=root),
                patch.object(service_module, "project_path", return_value=root),
                patch.object(service_module, "sha256_file", side_effect=lambda path: "requirements-hash" if path.name == "requirements.md" else "tasks-hash"),
                patch.object(service_module, "project_lock", return_value=nullcontext()),
                patch.object(service_module, "atomic_write_json") as journal_write,
                patch.object(service_module, "append_history_locked") as append,
                patch.object(workspace.CodexAppServerClient, "availability", return_value=available),
                patch.object(workspace, "_load_implementation_runs", return_value=[raw]),
                patch.object(workspace, "_save_implementation_runs") as save,
                patch.object(workspace, "_resume_state_is_safe", return_value=True),
                patch.object(workspace, "launch_scheduled_implementation", side_effect=launch) as launch_cas,
            ):
                result = controller.resume_waiting_implementation_after_verified_reset(
                    "demo", "run-1", expected_seal="b" * 64, actor="product-director"
                )

        self.assertEqual(result["run_id"], "run-1")
        self.assertEqual(raw["status"], "QUEUED")
        self.assertEqual(raw["launch_state"], "SCHEDULED")
        self.assertEqual(raw["retry_after"], "")
        self.assertEqual(int(raw["attempt_version"]), 5)
        self.assertEqual(raw["availability"], {
            "available": True,
            "blocking_windows": [],
            "observed_at": available.observed_at,
            "source": "codex_app_server",
        })
        save.assert_called_once()
        append.assert_called_once()
        self.assertGreaterEqual(journal_write.call_count, 2)
        launch_cas.assert_called_once_with("run-1")
        self.assertEqual(len(launched_holder), 1)


if __name__ == "__main__":
    unittest.main()
