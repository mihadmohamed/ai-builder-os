from __future__ import annotations

import importlib.util
import os
import plistlib
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch


MODULE_PATH = Path(__file__).resolve().parents[2] / "tools" / "manage_execution_supervisor.py"
SPEC = importlib.util.spec_from_file_location("manage_execution_supervisor", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class ExecutionSupervisorPackagingTests(unittest.TestCase):
    def test_launch_agent_is_per_user_minimal_and_restartable(self) -> None:
        with patch.dict(os.environ, {"AI_BUILDER_OS_CODEX_PATH": "  "}):
            payload = MODULE.launch_agent_payload()

        self.assertEqual(payload["Label"], "com.openai.ai-builder-os.execution-supervisor")
        self.assertTrue(payload["RunAtLoad"])
        self.assertTrue(payload["KeepAlive"])
        self.assertEqual(payload["ProcessType"], "Background")
        self.assertEqual(payload["StandardOutPath"], "/dev/null")
        self.assertEqual(payload["StandardErrorPath"], "/dev/null")
        self.assertIn("execution_supervisor.py", " ".join(payload["ProgramArguments"]))
        self.assertEqual(
            set(payload["EnvironmentVariables"]),
            {"PYTHONPATH", "AI_BUILDER_OS_RUNTIME_ROOT"},
        )
        rendered = repr(payload).casefold()
        self.assertNotIn("lease_token", rendered)
        self.assertNotIn("api_key", rendered)
        self.assertNotIn("launchdaemon", rendered)

    def test_render_preserves_explicit_codex_path(self) -> None:
        configured_path = "/opt/custom tools/bin/codex"
        result = subprocess.run(
            [sys.executable, str(MODULE_PATH), "render"],
            env={**os.environ, "AI_BUILDER_OS_CODEX_PATH": f"  {configured_path}  "},
            check=True,
            capture_output=True,
        )

        environment = plistlib.loads(result.stdout)["EnvironmentVariables"]
        self.assertEqual(environment["AI_BUILDER_OS_CODEX_PATH"], configured_path)

    def test_install_accepts_bootstrap_eio_only_when_exact_service_is_loaded(self) -> None:
        with (
            patch.object(MODULE, "validate_installation", return_value={"source_sha256": "abc"}),
            patch.object(MODULE, "write_plist", return_value=Path("/tmp/supervisor.plist")),
            patch.object(MODULE, "_launchctl", side_effect=[0, 5]) as launchctl,
            patch.object(MODULE, "_service_is_loaded", return_value=True) as loaded,
            patch.object(MODULE, "build_parser") as parser,
        ):
            parser.return_value.parse_args.return_value = SimpleNamespace(
                action="install", destination=Path("/tmp/supervisor.plist")
            )
            self.assertEqual(MODULE.main(), 0)

        self.assertEqual(launchctl.call_count, 2)
        loaded.assert_called_once()

    def test_install_preserves_real_bootstrap_failure_when_service_is_absent(self) -> None:
        with (
            patch.object(MODULE, "validate_installation", return_value={"source_sha256": "abc"}),
            patch.object(MODULE, "write_plist", return_value=Path("/tmp/supervisor.plist")),
            patch.object(MODULE, "_launchctl", side_effect=[0, 5]),
            patch.object(MODULE, "_service_is_loaded", return_value=False),
            patch.object(MODULE, "build_parser") as parser,
        ):
            parser.return_value.parse_args.return_value = SimpleNamespace(
                action="install", destination=Path("/tmp/supervisor.plist")
            )
            self.assertEqual(MODULE.main(), 5)

    def test_validation_reports_a_stable_source_fingerprint(self) -> None:
        with patch.object(
            MODULE.subprocess,
            "run",
            side_effect=[
                SimpleNamespace(returncode=0, stdout="ok\n", stderr=""),
                SimpleNamespace(returncode=0, stdout=__import__("json").dumps({"compatible": True, "source_sha256": MODULE.source_fingerprint()}), stderr=""),
            ] * 2,
        ):
            first = MODULE.validate_installation()
            second = MODULE.validate_installation()
        self.assertEqual(first["source_sha256"], second["source_sha256"])
        self.assertEqual(len(first["source_sha256"]), 64)

    def test_source_fingerprint_covers_the_managed_worker(self) -> None:
        source = MODULE_PATH.read_text(encoding="utf-8")
        self.assertIn('"run_requirement_implementation.py"', source)
        self.assertIn('"workspace.py"', source)
        self.assertIn('"control_plane" / "service.py"', source)

    def test_supervisor_reconciles_before_scanning_retryable_runs(self) -> None:
        supervisor_path = Path(__file__).resolve().parents[2] / "tools" / "execution_supervisor.py"
        spec = importlib.util.spec_from_file_location("execution_supervisor_for_test", supervisor_path)
        assert spec is not None and spec.loader is not None
        supervisor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(supervisor)

        with (
            patch.object(supervisor.os, "waitpid", side_effect=ChildProcessError),
            patch.object(supervisor, "reconcile_implementation_runs") as reconcile,
            patch.object(supervisor, "list_implementation_runs", return_value=[]),
            patch.object(supervisor.WorkflowController, "list_projects", return_value=[]),
        ):
            self.assertEqual(supervisor.supervise_once(), 0)

        reconcile.assert_called_once_with()

    def test_supervisor_launches_a_scheduled_unowned_initial_attempt(self) -> None:
        supervisor_path = Path(__file__).resolve().parents[2] / "tools" / "execution_supervisor.py"
        spec = importlib.util.spec_from_file_location("execution_supervisor_scheduled_test", supervisor_path)
        assert spec is not None and spec.loader is not None
        supervisor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(supervisor)
        scheduled = SimpleNamespace(
            run_id="run-1", project_name="demo", status="QUEUED", launch_state="SCHEDULED"
        )

        with (
            patch.object(supervisor.os, "waitpid", side_effect=ChildProcessError),
            patch.object(supervisor, "reconcile_implementation_runs"),
            patch.object(supervisor.WorkflowController, "list_projects", return_value=["demo"]),
            patch.object(
                supervisor.WorkflowController,
                "reconcile_expired_interactive_unavailability",
                return_value={"state": "NO_EXPIRED_INTERACTIVE_IMPLEMENTATION"},
            ),
            patch.object(
                supervisor.WorkflowController,
                "reconcile_managed_implementation_terminals",
                return_value=0,
            ),
            patch.object(supervisor, "list_implementation_runs", return_value=[scheduled]),
            patch.object(supervisor, "launch_scheduled_implementation", return_value=scheduled) as launch,
            patch.object(supervisor, "_record_event"),
        ):
            self.assertEqual(supervisor.supervise_once(), 1)

        launch.assert_called_once_with("run-1")

    def test_supervisor_scans_registered_projects_for_expired_interactive_waits(self) -> None:
        supervisor_path = Path(__file__).resolve().parents[2] / "tools" / "execution_supervisor.py"
        spec = importlib.util.spec_from_file_location("execution_supervisor_interactive_test", supervisor_path)
        assert spec is not None and spec.loader is not None
        supervisor = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(supervisor)

        with (
            patch.object(supervisor.os, "waitpid", side_effect=ChildProcessError),
            patch.object(supervisor, "reconcile_implementation_runs"),
            patch.object(supervisor, "list_implementation_runs", return_value=[]),
            patch.object(supervisor.WorkflowController, "list_projects", return_value=["career-coach"]),
            patch.object(
                supervisor.WorkflowController,
                "reconcile_expired_interactive_unavailability",
                return_value={
                    "state": "WAITING_FOR_EXECUTOR",
                    "run_id": "managed-1",
                    "wait_reason_code": "CODEX_USAGE_LIMIT",
                },
            ) as reconcile_interactive,
            patch.object(
                supervisor.WorkflowController,
                "reconcile_managed_implementation_terminals",
                return_value=0,
            ),
            patch.object(supervisor, "_record_event") as record_event,
        ):
            self.assertEqual(supervisor.supervise_once(), 0)

        reconcile_interactive.assert_called_once_with("career-coach")
        self.assertTrue(
            any(
                call.args and call.args[0] == "interactive_run_waiting"
                for call in record_event.call_args_list
            )
        )


if __name__ == "__main__":
    unittest.main()
