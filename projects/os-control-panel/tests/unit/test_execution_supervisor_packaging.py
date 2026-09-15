from __future__ import annotations

import importlib.util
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

    def test_install_accepts_bootstrap_eio_only_when_exact_service_is_loaded(self) -> None:
        with (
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
            patch.object(MODULE, "write_plist", return_value=Path("/tmp/supervisor.plist")),
            patch.object(MODULE, "_launchctl", side_effect=[0, 5]),
            patch.object(MODULE, "_service_is_loaded", return_value=False),
            patch.object(MODULE, "build_parser") as parser,
        ):
            parser.return_value.parse_args.return_value = SimpleNamespace(
                action="install", destination=Path("/tmp/supervisor.plist")
            )
            self.assertEqual(MODULE.main(), 5)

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


if __name__ == "__main__":
    unittest.main()
