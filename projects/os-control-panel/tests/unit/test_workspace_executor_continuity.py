from __future__ import annotations

from contextlib import nullcontext
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace


import workspace
from executor_continuity import CodexAvailability, RateLimitWindow, WAITING_FOR_EXECUTOR


class WorkspaceExecutorContinuityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        root = Path(self.temporary.name)
        self.store = root / "implementation_runs.json"
        self.logs = root / "logs"
        self.control = root / "control"
        self.patches = (
            patch.object(workspace, "IMPLEMENTATION_FILE", self.store),
            patch.object(workspace, "IMPLEMENTATION_LOG_DIR", self.logs),
            patch.object(workspace, "control_data_dir", lambda _: self.control),
            patch.object(workspace, "project_lock", lambda _: nullcontext()),
        )
        for item in self.patches:
            item.start()

    def tearDown(self) -> None:
        for item in reversed(self.patches):
            item.stop()
        self.temporary.cleanup()

    def _write_run(self, status: str = "RUNNING") -> dict[str, object]:
        raw = {
            "run_id": "run-1",
            "project_name": "demo",
            "requirement_id": "R1",
            "requirement_title": "Continuity",
            "status": status,
            "summary": "",
            "error": "",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "started_at": "",
            "finished_at": "",
            "output_path": str(self.logs / "output.txt"),
            "log_path": str(self.logs / "run.log"),
            "worker_pid": 999,
            "attempt_count": 1,
            "attempt_id": "attempt-1",
            "attempt_version": 1,
            "events": [],
        }
        self.store.parent.mkdir(parents=True, exist_ok=True)
        self.store.write_text(json.dumps([raw]))
        return raw

    def test_wait_state_is_persisted_without_marking_run_finished(self) -> None:
        self._write_run()
        now = datetime.now(timezone.utc)
        availability = CodexAvailability(
            available=False,
            observed_at=now.isoformat(),
            primary=RateLimitWindow(
                identifier="primary",
                used_percent=100,
                resets_at=(now + timedelta(hours=1)).isoformat(),
                exhausted=True,
            ),
        )

        run = workspace.mark_implementation_waiting(
            "run-1",
            reason="Codex usage is temporarily unavailable.",
            availability=availability,
            exit_code=1,
            safe_detail="usage limit reached",
        )

        self.assertEqual(run.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(run.finished_at, "")
        self.assertEqual(run.blocking_window_ids, ("primary",))
        self.assertEqual(run.retry_strategy, "reported_reset")
        self.assertEqual(run.events[-1]["event"], "executor_wait_started")

    def test_resume_claim_is_compare_and_swap(self) -> None:
        self._write_run(WAITING_FOR_EXECUTOR)
        record = workspace.RequirementRecord("R1", "Continuity", "IN_PROGRESS", "P0", "M", "")
        document = workspace.RequirementDocument("", (record,), (), "")

        with patch.object(workspace, "load_requirement_document", return_value=document):
            first = workspace.claim_waiting_implementation_resume("run-1")
            second = workspace.claim_waiting_implementation_resume("run-1")

        self.assertIsNotNone(first)
        self.assertEqual(first.status, "QUEUED")
        self.assertIsNone(second)

    def test_zero_work_retry_counter_survives_resume_and_is_separate_from_availability_checks(self) -> None:
        self._write_run()
        available = CodexAvailability(
            available=True,
            observed_at=datetime.now(timezone.utc).isoformat(),
        )

        waiting = workspace.mark_implementation_pre_execution_retry(
            "run-1",
            availability=available,
            exit_code=2,
            detail="Codex rejected this attempt.",
            expected_attempt_id="attempt-1",
        )
        record = workspace.RequirementRecord("R1", "Continuity", "IN_PROGRESS", "P0", "M", "")
        document = workspace.RequirementDocument("", (record,), (), "")
        with patch.object(workspace, "load_requirement_document", return_value=document):
            resumed = workspace.claim_waiting_implementation_resume("run-1")

        self.assertEqual(waiting.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(waiting.wait_reason_code, "PRE_EXECUTION_RETRYABLE")
        self.assertEqual(waiting.pre_execution_retry_count, 1)
        self.assertEqual(waiting.retry_check_count, 0)
        self.assertEqual(waiting.events[-1]["event"], "pre_execution_retry_scheduled")
        self.assertIsNotNone(resumed)
        self.assertEqual(resumed.pre_execution_retry_count, 1)

    def test_zero_work_retry_limit_fails_closed(self) -> None:
        raw = self._write_run()
        raw["pre_execution_retry_count"] = 2
        self.store.write_text(json.dumps([raw]))
        available = CodexAvailability(
            available=True,
            observed_at=datetime.now(timezone.utc).isoformat(),
        )

        with self.assertRaisesRegex(RuntimeError, "retry limit reached"):
            workspace.mark_implementation_pre_execution_retry(
                "run-1",
                availability=available,
                exit_code=2,
                detail="Codex rejected this attempt.",
                expected_attempt_id="attempt-1",
            )

        self.assertEqual(workspace.list_implementation_runs()[0].status, "RUNNING")

    def test_authorized_zero_work_inspection_recovery_is_exact_and_idempotent(self) -> None:
        raw = self._write_run(workspace.NEEDS_INSPECTION)
        raw.update(
            {
                "safe_code": "CODEX_REJECTION_AMBIGUOUS",
                "executor_attempts": [
                    {
                        "thread_id": "",
                        "terminal_status": "",
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "substantive_work_began": False,
                        "safe_error": "",
                        "error_category": "",
                        "safe_code": "",
                    }
                ],
                "requirement_fingerprint": "",
                "task_fingerprints": {},
            }
        )
        self.logs.mkdir(parents=True, exist_ok=True)
        Path(str(raw["output_path"])).touch()
        Path(str(raw["log_path"])).touch()
        self.store.write_text(json.dumps([raw]))
        authorization = {
            "event_id": "auth-1",
            "event_type": "intent_recorded",
            "actor": "product-director",
            "intent": "Recover exact managed run run-1 only.",
        }
        available = CodexAvailability(
            available=True,
            observed_at=datetime.now(timezone.utc).isoformat(),
        )

        with (
            patch.object(workspace, "read_history", return_value=[authorization]),
            patch.object(workspace, "append_history") as append,
            patch.object(workspace, "_implementation_project_for_run", return_value="demo"),
            patch.object(workspace, "_implementation_log_dir", return_value=self.logs),
            patch.object(workspace, "_resume_state_is_safe", return_value=True),
        ):
            first = workspace.recover_zero_work_implementation_inspection(
                "run-1", authorization_event_id="auth-1", availability=available
            )
            second = workspace.recover_zero_work_implementation_inspection(
                "run-1", authorization_event_id="auth-1", availability=available
            )

        self.assertEqual(first.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(first.pre_execution_retry_count, 1)
        self.assertEqual(first.wait_reason_code, "PRE_EXECUTION_RETRYABLE")
        self.assertEqual(second.status, WAITING_FOR_EXECUTOR)
        append.assert_called_once()

    def test_zero_work_inspection_recovery_rejects_substantive_attempt(self) -> None:
        raw = self._write_run(workspace.NEEDS_INSPECTION)
        raw.update(
            {
                "safe_code": "CODEX_REJECTION_AMBIGUOUS",
                "executor_attempts": [{"thread_id": "thread-1", "input_tokens": 0, "output_tokens": 0}],
            }
        )
        self.logs.mkdir(parents=True, exist_ok=True)
        Path(str(raw["output_path"])).touch()
        Path(str(raw["log_path"])).touch()
        self.store.write_text(json.dumps([raw]))
        authorization = {
            "event_id": "auth-1",
            "event_type": "intent_recorded",
            "actor": "product-director",
            "intent": "Recover exact managed run run-1 only.",
        }

        with (
            patch.object(workspace, "read_history", return_value=[authorization]),
            patch.object(workspace, "_implementation_project_for_run", return_value="demo"),
            patch.object(workspace, "_implementation_log_dir", return_value=self.logs),
        ):
            with self.assertRaisesRegex(ValueError, "substantive or non-empty"):
                workspace.recover_zero_work_implementation_inspection(
                    "run-1",
                    authorization_event_id="auth-1",
                    availability=CodexAvailability(available=True),
                )

    def test_zero_work_inspection_recovery_can_defer_availability_to_host_supervisor(self) -> None:
        raw = self._write_run(workspace.NEEDS_INSPECTION)
        raw.update(
            {
                "safe_code": "CODEX_REJECTION_AMBIGUOUS",
                "executor_attempts": [{"input_tokens": 0, "output_tokens": 0}],
                "requirement_fingerprint": "",
                "task_fingerprints": {},
            }
        )
        self.logs.mkdir(parents=True, exist_ok=True)
        Path(str(raw["output_path"])).touch()
        Path(str(raw["log_path"])).touch()
        self.store.write_text(json.dumps([raw]))
        authorization = {
            "event_id": "auth-1", "event_type": "intent_recorded",
            "actor": "product-director", "intent": "Recover exact managed run run-1 only.",
        }

        with (
            patch.object(workspace, "read_history", return_value=[authorization]),
            patch.object(workspace, "append_history"),
            patch.object(workspace, "_implementation_project_for_run", return_value="demo"),
            patch.object(workspace, "_implementation_log_dir", return_value=self.logs),
            patch.object(workspace, "_resume_state_is_safe", return_value=True),
        ):
            recovered = workspace.recover_zero_work_implementation_inspection(
                "run-1", authorization_event_id="auth-1", availability=None
            )

        self.assertEqual(recovered.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(recovered.retry_strategy, "authorized_host_recheck")
        self.assertEqual(recovered.app_server_status, "unknown")

    def test_authorized_zero_work_recovery_accepts_operator_terminated_stdin_wait(self) -> None:
        raw = self._write_run(workspace.NEEDS_INSPECTION)
        raw.update(
            {
                "safe_code": "UNKNOWN_EXECUTOR_FAILURE",
                "last_safe_error": "Codex exited with code -15.",
                "executor_attempts": [{"input_tokens": 0, "output_tokens": 0}],
                "requirement_fingerprint": "",
                "task_fingerprints": {},
            }
        )
        self.logs.mkdir(parents=True, exist_ok=True)
        Path(str(raw["output_path"])).touch()
        Path(str(raw["log_path"])).touch()
        self.store.write_text(json.dumps([raw]))
        authorization = {
            "event_id": "auth-1", "event_type": "intent_recorded",
            "actor": "product-director", "intent": "Recover exact managed run run-1 only.",
        }

        with (
            patch.object(workspace, "read_history", return_value=[authorization]),
            patch.object(workspace, "append_history"),
            patch.object(workspace, "_implementation_project_for_run", return_value="demo"),
            patch.object(workspace, "_implementation_log_dir", return_value=self.logs),
            patch.object(workspace, "_resume_state_is_safe", return_value=True),
        ):
            recovered = workspace.recover_zero_work_implementation_inspection(
                "run-1", authorization_event_id="auth-1", availability=None
            )

        self.assertEqual(recovered.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(recovered.pre_execution_retry_count, 1)

    def _unsupported_model_reconciliation_fixture(self) -> tuple[dict[str, object], workspace.RequirementRecord]:
        raw = self._write_run(workspace.NEEDS_INSPECTION)
        raw.update(
            {
                "worker_pid": None,
                "queue_request_id": "request-1",
                "executor_policy_version": "r125-zero-work-retry-v1",
                "executor_attempts": [
                    {
                        "thread_id": "thread-1",
                        "terminal_status": "FAILED",
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "safe_error": (
                            "The 'gpt-unsupported' model is not supported when using Codex "
                            "with a ChatGPT account."
                        ),
                    }
                ],
            }
        )
        self.logs.mkdir(parents=True, exist_ok=True)
        Path(str(raw["output_path"])).touch()
        Path(str(raw["log_path"])).touch()
        self.store.write_text(json.dumps([raw]))
        requirement = workspace.RequirementRecord(
            "R1", "Continuity", "IN_PROGRESS", "P0", "M", "Compatibility recovery"
        )
        return raw, requirement

    def test_unsupported_model_reconciliation_is_exact_and_idempotent(self) -> None:
        _, requirement = self._unsupported_model_reconciliation_fixture()
        proposal = {
            "proposal_id": "proposal-1",
            "proposal_revision": 1,
            "status": "APPROVED",
            "proposal": {
                "requirement_changes": [
                    {
                        "requirement_id": "R129",
                        "description": "Recover the exact account/model incompatibility before retry.",
                    }
                ]
            },
        }
        request = {"request_id": "request-1", "requirement_id": "R1", "status": "FAILED"}
        replacement = {
            "run_id": "replacement-1",
            "requirement_id": "R1",
            "status": "CLAIMED",
            "executor": "interactive_codex",
            "requirement": asdict(requirement),
            "tasks": [{"number": 466, "status": "TODO"}],
        }
        document = workspace.RequirementDocument("", (requirement,), (), "")

        def load_runtime(path: Path, default: object) -> object:
            if Path(path) == self.store:
                return json.loads(self.store.read_text())
            name = Path(path).name
            return {
                "pm_proposals.json": [proposal],
                "codex_work_requests.json": [request],
                "interactive_runs.json": [replacement],
            }.get(name, default)

        with (
            patch.object(workspace, "load_json", side_effect=load_runtime),
            patch.object(workspace, "read_history", return_value=[{
                "event_id": "terminal-1",
                "event_type": "codex_work_resolved",
                "request_id": "request-1",
                "status": "FAILED",
            }]),
            patch.object(workspace, "append_history") as append,
            patch.object(workspace, "_implementation_project_for_run", return_value="demo"),
            patch.object(workspace, "_implementation_log_dir", return_value=self.logs),
            patch.object(workspace, "load_requirement_document", return_value=document),
        ):
            first = workspace.reconcile_unsupported_model_inspection(
                "run-1",
                replacement_run_id="replacement-1",
                authorization_proposal_id="proposal-1",
                authorization_proposal_revision=1,
            )
            second = workspace.reconcile_unsupported_model_inspection(
                "run-1",
                replacement_run_id="replacement-1",
                authorization_proposal_id="proposal-1",
                authorization_proposal_revision=1,
            )

        self.assertEqual(first.status, "FAILED")
        self.assertEqual(first.safe_code, "UNSUPPORTED_CHATGPT_MODEL")
        self.assertEqual(second.status, "FAILED")
        append.assert_called_once()

    def test_unsupported_model_reconciliation_rejects_nonzero_tokens(self) -> None:
        raw, _ = self._unsupported_model_reconciliation_fixture()
        raw["executor_attempts"][0]["input_tokens"] = 1
        self.store.write_text(json.dumps([raw]))
        proposal = {
            "proposal_id": "proposal-1",
            "proposal_revision": 1,
            "status": "APPROVED",
            "proposal": {"requirement_changes": [{
                "requirement_id": "R129",
                "description": "Recover the exact account/model incompatibility before retry.",
            }]},
        }

        def load_runtime(path: Path, default: object) -> object:
            if Path(path) == self.store:
                return json.loads(self.store.read_text())
            if Path(path).name == "pm_proposals.json":
                return [proposal]
            return default

        with (
            patch.object(workspace, "_implementation_project_for_run", return_value="demo"),
            patch.object(workspace, "load_json", side_effect=load_runtime),
        ):
            with self.assertRaisesRegex(ValueError, "zero-token model incompatibility"):
                workspace.reconcile_unsupported_model_inspection(
                    "run-1",
                    replacement_run_id="replacement-1",
                    authorization_proposal_id="proposal-1",
                    authorization_proposal_revision=1,
                )

    def test_reconciliation_does_not_fail_a_waiting_run_without_worker(self) -> None:
        raw = self._write_run(WAITING_FOR_EXECUTOR)
        raw["worker_pid"] = None
        raw["created_at"] = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()
        self.store.write_text(json.dumps([raw]))

        runs = workspace.reconcile_implementation_runs("demo")

        self.assertEqual(runs[0].status, WAITING_FOR_EXECUTOR)

    def test_reconciliation_rejects_reused_worker_pid(self) -> None:
        raw = self._write_run("RUNNING")
        raw["heartbeat_at"] = datetime.now(timezone.utc).isoformat()
        self.store.write_text(json.dumps([raw]))

        with (
            patch.object(workspace, "_worker_process_alive", return_value=True),
            patch.object(workspace, "_worker_process_matches_run", return_value=False),
        ):
            runs = workspace.reconcile_implementation_runs("demo")

        self.assertEqual(runs[0].status, workspace.WORKER_INFRASTRUCTURE_FAILURE)
        self.assertEqual(runs[0].safe_code, "WORKER_IDENTITY_UNVERIFIED")

    def test_substantive_worker_loss_requires_inspection_not_replay(self) -> None:
        raw = self._write_run("RUNNING")
        raw["heartbeat_at"] = datetime.now(timezone.utc).isoformat()
        raw["executor_attempts"] = [{"substantive_work_began": True}]
        self.store.write_text(json.dumps([raw]))

        with (
            patch.object(workspace, "_worker_process_alive", return_value=True),
            patch.object(workspace, "_worker_process_matches_run", return_value=False),
        ):
            run = workspace.reconcile_implementation_runs("demo")[0]

        self.assertEqual(run.status, workspace.NEEDS_INSPECTION)
        self.assertEqual(run.gate_outcome, "inspection_required")

    def test_zombie_worker_is_not_considered_alive(self) -> None:
        with patch.object(
            workspace.subprocess,
            "run",
            return_value=SimpleNamespace(returncode=0, stdout="Z\n"),
        ):
            self.assertFalse(workspace._worker_process_alive(123))

    def test_spawned_worker_receives_only_required_import_roots(self) -> None:
        raw = self._write_run("QUEUED")
        raw.update({"launch_state": "LAUNCHING", "worker_pid": None})
        self.store.write_text(json.dumps([raw]))
        run = workspace._implementation_run_from_dict(raw)
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())

        with (
            patch.object(workspace, "_implementation_command", return_value=["worker"]),
            patch.object(workspace.subprocess, "Popen", return_value=process) as popen,
        ):
            workspace._spawn_implementation_worker(run)

        env = popen.call_args.kwargs["env"]
        self.assertEqual(
            env["PYTHONPATH"].split(workspace.os.pathsep),
            [str(workspace._project_path("os-control-panel") / "src"), str(workspace.REPO_ROOT)],
        )

    def test_scheduled_launch_is_compare_and_swap_and_spawns_once(self) -> None:
        raw = self._write_run("QUEUED")
        raw.update({"worker_pid": None, "launch_state": "SCHEDULED"})
        self.store.write_text(json.dumps([raw]))
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())

        with patch.object(workspace.subprocess, "Popen", return_value=process) as popen:
            first = workspace.launch_scheduled_implementation("run-1")
            second = workspace.launch_scheduled_implementation("run-1")

        self.assertEqual(first.worker_pid, 321)
        self.assertEqual(second.worker_pid, 321)
        self.assertEqual(second.launch_state, "SPAWNED")
        popen.assert_called_once()

    def test_reconciliation_preserves_scheduled_launch_and_rejects_blank_legacy_queue(self) -> None:
        raw = self._write_run("QUEUED")
        raw.update({"worker_pid": None, "launch_state": "SCHEDULED"})
        self.store.write_text(json.dumps([raw]))
        self.assertEqual(workspace.reconcile_implementation_runs("demo")[0].status, "QUEUED")

        raw.update({"attempt_id": "", "launch_state": ""})
        self.store.write_text(json.dumps([raw]))
        rejected = workspace.reconcile_implementation_runs("demo")[0]
        self.assertEqual(rejected.status, "FAILED")
        self.assertIn("no attempt identity", rejected.error)

    def test_recent_heartbeat_tolerates_denied_process_inspection(self) -> None:
        raw = self._write_run("RUNNING")
        raw["heartbeat_at"] = datetime.now(timezone.utc).isoformat()
        self.store.write_text(json.dumps([raw]))

        with (
            patch.object(workspace, "_worker_process_alive", return_value=True),
            patch.object(workspace, "_worker_process_matches_run", return_value=None),
        ):
            runs = workspace.reconcile_implementation_runs("demo")

        self.assertEqual(runs[0].status, "RUNNING")

    def test_unsafe_requirement_drift_blocks_resume(self) -> None:
        raw = self._write_run(WAITING_FOR_EXECUTOR)
        raw["requirement_fingerprint"] = "stale-fingerprint"
        self.store.write_text(json.dumps([raw]))
        record = workspace.RequirementRecord("R1", "Continuity", "IN_PROGRESS", "P0", "M", "")
        document = workspace.RequirementDocument("", (record,), (), "")

        with patch.object(workspace, "load_requirement_document", return_value=document):
            claimed = workspace.claim_waiting_implementation_resume("run-1")

        self.assertIsNone(claimed)
        self.assertEqual(workspace.list_implementation_runs()[0].status, "FAILED")

    def test_wait_persistence_never_adds_lease_material(self) -> None:
        self._write_run()
        workspace.mark_implementation_waiting("run-1", reason="App Server unavailable")

        persisted = self.store.read_text()

        self.assertNotIn("lease_token", persisted)
        self.assertNotIn("authorization_header", persisted)

    def test_stale_attempt_cannot_heartbeat_or_finish_newer_attempt(self) -> None:
        self._write_run("RUNNING")

        with self.assertRaisesRegex(RuntimeError, "Stale implementation attempt"):
            workspace.update_implementation_run(
                "run-1",
                heartbeat_at=datetime.now(timezone.utc).isoformat(),
                expected_attempt_id="attempt-old",
                expected_statuses=("RUNNING",),
            )

        current = workspace.list_implementation_runs()[0]
        self.assertEqual(current.attempt_id, "attempt-1")
        self.assertEqual(current.status, "RUNNING")

    def test_unavailable_app_server_persists_escalating_bounded_checks(self) -> None:
        self._write_run()
        first = workspace.mark_implementation_waiting("run-1", reason="App Server unavailable")
        second = workspace.mark_implementation_waiting("run-1", reason="App Server unavailable")

        first_retry = datetime.fromisoformat(first.retry_after)
        second_retry = datetime.fromisoformat(second.retry_after)
        self.assertEqual(first.retry_check_count, 1)
        self.assertEqual(second.retry_check_count, 2)
        self.assertGreater(second_retry - first_retry, timedelta(minutes=14))
        self.assertEqual(second.retry_strategy, "app_server_backoff_with_jitter")

    def test_manual_availability_check_never_bypasses_retry_after(self) -> None:
        raw = self._write_run(WAITING_FOR_EXECUTOR)
        raw["retry_after"] = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        self.store.write_text(json.dumps([raw]))
        available = CodexAvailability(available=True, observed_at=datetime.now(timezone.utc).isoformat())

        with (
            patch.object(workspace.CodexAppServerClient, "availability", return_value=available),
            patch.object(workspace, "claim_waiting_implementation_resume") as claim,
        ):
            run = workspace.retry_waiting_implementation("run-1", force=True)

        self.assertEqual(run.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(run.gate_outcome, "RETRY_NOT_DUE")
        claim.assert_not_called()

    def test_refresh_availability_is_typed_and_never_claims_or_launches(self) -> None:
        raw = self._write_run(WAITING_FOR_EXECUTOR)
        raw["retry_after"] = (datetime.now(timezone.utc) - timedelta(minutes=1)).isoformat()
        self.store.write_text(json.dumps([raw]))
        available = CodexAvailability(available=True, observed_at=datetime.now(timezone.utc).isoformat())

        with (
            patch.object(workspace.CodexAppServerClient, "availability", return_value=available),
            patch.object(workspace, "claim_waiting_implementation_resume") as claim,
            patch.object(workspace, "launch_scheduled_implementation") as launch,
        ):
            run = workspace.refresh_waiting_implementation_availability("run-1")

        self.assertEqual(run.status, WAITING_FOR_EXECUTOR)
        self.assertEqual(run.gate_outcome, "REFRESH_NO_LAUNCH_AVAILABLE")
        self.assertEqual(run.safe_code, "CODEX_AVAILABLE")
        self.assertEqual(run.evidence_source, "app_server_availability")
        self.assertEqual(run.events[-1]["event"], "availability_refreshed_no_launch")
        claim.assert_not_called()
        launch.assert_not_called()

    def test_preview_discovery_fails_closed_when_process_listing_is_denied(self) -> None:
        with patch.object(workspace.subprocess, "run", side_effect=PermissionError("denied")):
            self.assertEqual(workspace._candidate_web_app_preview_pids(), ())

    def test_fresh_resume_prompt_uses_canonical_state_and_no_lease_secret(self) -> None:
        raw = self._write_run(WAITING_FOR_EXECUTOR)
        raw.update(
            {
                "authorization_id": "sealed-auth",
                "queue_request_id": "queue-1",
                "controller_run_id": "controller-1",
            }
        )
        run = workspace._implementation_run_from_dict(raw)

        prompt = workspace.build_requirement_implementation_prompt("os-control-panel", "R118", run)

        self.assertIn("fresh execution context", prompt)
        self.assertIn("Re-read canonical requirements, tasks, history", prompt)
        self.assertIn("fresh bounded controller implementation claim", prompt)
        self.assertIn("sealed-auth", prompt)
        self.assertNotIn("lease_token", prompt)


if __name__ == "__main__":
    unittest.main()
