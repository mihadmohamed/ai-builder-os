from __future__ import annotations

import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest import mock

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import ElicitResult

from control_plane import ACTION_RISKS
from control_plane import WorkflowController
from codex_bridge import server as bridge_server
from pm_contract import PMDecisionEnvelope, PMRequirementChange
from tools.project_registry import ProjectLocation, register_project


REPO_ROOT = Path(__file__).resolve().parents[4]


def project_mcp_parameters(
    *,
    env: dict[str, str] | None = None,
) -> StdioServerParameters:
    config = tomllib.loads(
        (REPO_ROOT / ".codex" / "config.toml").read_text(encoding="utf-8")
    )
    server = config["mcp_servers"]["ai_builder_os"]
    return StdioServerParameters(
        command=server["command"],
        args=server["args"],
        cwd=REPO_ROOT,
        env=env,
    )


class CodexBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_verified_reset_resume_cancel_is_unchanged(self) -> None:
        class Context:
            async def elicit(self, **_: object) -> object:
                return mock.Mock(action="cancel", data=None)

        controller = mock.Mock()
        controller.describe_verified_reset_resume.return_value = {
            "risk": "reversible_coordination",
            "project_name": "demo",
            "action_name": "resume_waiting_implementation_after_verified_reset",
            "target_type": "managed_implementation_run",
            "target_id": "run-1",
            "target_revision": 2,
            "summary": "Resume exact waiting run.",
            "actor_boundary": "product-director-human",
            "idempotency_identity": "verified-reset-resume:demo:run-1",
            "source_state": {},
            "sealed_payload_sha256": "c" * 64,
        }
        with mock.patch.object(bridge_server, "_controller", return_value=controller):
            result = await bridge_server.resume_waiting_implementation_after_verified_reset(
                Context(), "demo", "run-1"
            )

        self.assertEqual(result["status"], "UNCHANGED")
        controller.resume_waiting_implementation_after_verified_reset.assert_not_called()

    async def test_verified_reset_resume_passes_exact_native_seal(self) -> None:
        class Context:
            async def elicit(self, **_: object) -> object:
                return mock.Mock(action="accept", data={"decision": "approve"})

        controller = mock.Mock()
        controller.describe_verified_reset_resume.return_value = {
            "risk": "reversible_coordination",
            "project_name": "demo",
            "action_name": "resume_waiting_implementation_after_verified_reset",
            "target_type": "managed_implementation_run",
            "target_id": "run-1",
            "target_revision": 2,
            "summary": "Resume exact waiting run.",
            "actor_boundary": "product-director-human",
            "idempotency_identity": "verified-reset-resume:demo:run-1",
            "source_state": {},
            "sealed_payload_sha256": "d" * 64,
        }
        controller.resume_waiting_implementation_after_verified_reset.return_value = {
            "run_id": "run-1", "status": "RUNNING"
        }
        with mock.patch.object(bridge_server, "_controller", return_value=controller):
            result = await bridge_server.resume_waiting_implementation_after_verified_reset(
                Context(), "demo", "run-1"
            )

        self.assertEqual(result["status"], "RUNNING")
        controller.resume_waiting_implementation_after_verified_reset.assert_called_once_with(
            "demo",
            "run-1",
            expected_seal="d" * 64,
            actor="product-director-via-codex",
        )

    async def test_native_recovery_failure_returns_rendered_chat_fallback(self) -> None:
        class Context:
            async def elicit(self, **_: object) -> object:
                raise RuntimeError("native UI unavailable")

        controller = mock.Mock()
        controller.describe_implementation_lease_recovery.return_value = {
            "risk": "reversible_coordination",
            "project_name": "demo",
            "action_name": "recover_implementation_lease",
            "target_type": "implementation_lease",
            "target_id": "run-1",
            "target_revision": 0,
            "summary": "Recover lease.",
            "actor_boundary": "product-director-human",
            "idempotency_identity": "recover:run-1",
            "source_state": {},
            "sealed_payload_sha256": "a" * 64,
        }
        controller.prepare_implementation_lease_recovery_chat_fallback.return_value = {
            "status": "PENDING_APPROVAL",
            "run_id": "run-1",
            "sealed_payload_sha256": "a" * 64,
            "markdown": "exact recovery action",
        }
        with mock.patch.object(bridge_server, "_controller", return_value=controller):
            result = await bridge_server.recover_implementation_lease(
                Context(), "demo", "run-1"
            )

        self.assertEqual(result["status"], "FALLBACK_REQUIRED")
        self.assertEqual(result["chat_fallback"]["markdown"], "exact recovery action")
        controller.recover_implementation_lease.assert_not_called()

    async def test_native_recovery_cancel_returns_fallback_without_recovery(self) -> None:
        class Context:
            async def elicit(self, **_: object) -> object:
                return mock.Mock(action="cancel", data=None)

        controller = mock.Mock()
        controller.describe_implementation_lease_recovery.return_value = {
            "risk": "reversible_coordination", "project_name": "demo",
            "action_name": "recover_implementation_lease",
            "target_type": "implementation_lease", "target_id": "run-1",
            "target_revision": 0, "summary": "Recover lease.",
            "actor_boundary": "product-director-human",
            "idempotency_identity": "recover:run-1", "source_state": {},
            "sealed_payload_sha256": "a" * 64,
        }
        controller.prepare_implementation_lease_recovery_chat_fallback.return_value = {
            "status": "PENDING_APPROVAL", "run_id": "run-1",
            "sealed_payload_sha256": "a" * 64, "markdown": "exact recovery action",
        }
        with mock.patch.object(bridge_server, "_controller", return_value=controller):
            result = await bridge_server.recover_implementation_lease(
                Context(), "demo", "run-1"
            )

        self.assertEqual(result["status"], "FALLBACK_REQUIRED")
        controller.recover_implementation_lease.assert_not_called()

    async def test_chat_recovery_decision_passes_exact_seal_and_actor(self) -> None:
        controller = mock.Mock()
        controller.decide_implementation_lease_recovery_chat_fallback.return_value = {
            "status": "REJECTED", "run_id": "run-1"
        }
        with mock.patch.object(bridge_server, "_controller", return_value=controller):
            result = bridge_server.decide_implementation_lease_recovery_chat_fallback(
                "demo", "run-1", "b" * 64, "reject", "product-director-chat"
            )

        self.assertEqual(result["status"], "REJECTED")
        controller.decide_implementation_lease_recovery_chat_fallback.assert_called_once_with(
            "demo", "run-1", expected_seal="b" * 64,
            decision="reject", actor="product-director-chat",
        )

    async def test_tool_attribution_is_best_effort_and_preserves_result(self) -> None:
        controller = mock.Mock()
        controller.next_action.return_value.to_dict.return_value = {"action": "WAIT"}
        with (
            mock.patch.object(bridge_server, "_controller", return_value=controller),
            mock.patch(
                "context_attribution.record_mcp_result_contribution"
            ) as record_contribution,
        ):
            result = bridge_server.get_next_action("demo")

        self.assertEqual(result, {"action": "WAIT"})
        record_contribution.assert_called_once_with(
            "demo", "get_next_action", {"action": "WAIT"}, workflow_identity={}
        )

        with (
            mock.patch.object(bridge_server, "_controller", return_value=controller),
            mock.patch(
                "context_attribution.record_mcp_result_contribution",
                side_effect=RuntimeError("telemetry unavailable"),
            ),
        ):
            self.assertEqual(bridge_server.get_next_action("demo"), {"action": "WAIT"})

    async def test_controller_factory_reloads_changed_service_source(self) -> None:
        original_service = bridge_server._controller_service
        original_mtime_ns = bridge_server._controller_service_mtime_ns
        original_dependencies = bridge_server._controller_dependencies
        original_dependency_mtimes = bridge_server._controller_dependency_mtimes
        fake_service = mock.Mock()
        sentinel = object()
        fake_service.WorkflowController.return_value = sentinel
        try:
            bridge_server._controller_service = fake_service
            bridge_server._controller_service_mtime_ns = 10
            bridge_server._controller_dependencies = ()
            bridge_server._controller_dependency_mtimes = {}
            with (
                mock.patch.object(
                    bridge_server,
                    "_source_mtime_ns",
                    side_effect=[20, 20],
                ),
                mock.patch.object(
                    bridge_server.importlib,
                    "reload",
                    return_value=fake_service,
                ) as reload_service,
            ):
                controller = bridge_server._controller()

            self.assertIs(controller, sentinel)
            reload_service.assert_called_once_with(fake_service)
            self.assertEqual(bridge_server._controller_service_mtime_ns, 20)
        finally:
            bridge_server._controller_service = original_service
            bridge_server._controller_service_mtime_ns = original_mtime_ns
            bridge_server._controller_dependencies = original_dependencies
            bridge_server._controller_dependency_mtimes = original_dependency_mtimes

    async def test_controller_factory_fails_closed_when_reload_fails(self) -> None:
        original_service = bridge_server._controller_service
        original_mtime_ns = bridge_server._controller_service_mtime_ns
        original_dependencies = bridge_server._controller_dependencies
        original_dependency_mtimes = bridge_server._controller_dependency_mtimes
        fake_service = mock.Mock()
        try:
            bridge_server._controller_service = fake_service
            bridge_server._controller_service_mtime_ns = 10
            bridge_server._controller_dependencies = ()
            bridge_server._controller_dependency_mtimes = {}
            with (
                mock.patch.object(bridge_server, "_source_mtime_ns", return_value=20),
                mock.patch.object(
                    bridge_server.importlib,
                    "reload",
                    side_effect=ImportError("broken update"),
                ),
            ):
                with self.assertRaisesRegex(
                    RuntimeError,
                    "Restart the ai_builder_os MCP server",
                ):
                    bridge_server._controller()
        finally:
            bridge_server._controller_service = original_service
            bridge_server._controller_service_mtime_ns = original_mtime_ns
            bridge_server._controller_dependencies = original_dependencies
            bridge_server._controller_dependency_mtimes = original_dependency_mtimes

    async def test_controller_factory_reloads_dependencies_before_service(self) -> None:
        original_service = bridge_server._controller_service
        original_mtime_ns = bridge_server._controller_service_mtime_ns
        original_dependencies = bridge_server._controller_dependencies
        original_dependency_mtimes = bridge_server._controller_dependency_mtimes
        dependency = mock.Mock(__name__="workspace", __file__="workspace.py")
        service = mock.Mock(__name__="control_plane.service", __file__="service.py")
        service.WorkflowController.return_value = object()
        try:
            bridge_server._controller_service = service
            bridge_server._controller_service_mtime_ns = 10
            bridge_server._controller_dependencies = (dependency,)
            bridge_server._controller_dependency_mtimes = {"workspace": 10}
            with (
                mock.patch.object(
                    bridge_server,
                    "_source_mtime_ns",
                    side_effect=lambda module: 20 if module is dependency else 10,
                ),
                mock.patch.object(
                    bridge_server.importlib,
                    "reload",
                    side_effect=lambda module: module,
                ) as reload_module,
            ):
                bridge_server._controller()

            self.assertEqual(
                [call.args[0] for call in reload_module.call_args_list],
                [dependency, service],
            )
        finally:
            bridge_server._controller_service = original_service
            bridge_server._controller_service_mtime_ns = original_mtime_ns
            bridge_server._controller_dependencies = original_dependencies
            bridge_server._controller_dependency_mtimes = original_dependency_mtimes

    async def test_stdio_server_negotiates_and_lists_workflow_tools(self) -> None:
        parameters = project_mcp_parameters()
        async with stdio_client(parameters) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                listed = await session.list_tools()
                projects = await session.call_tool("list_projects", {})

        names = {tool.name for tool in listed.tools}
        self.assertEqual(names, set(ACTION_RISKS))
        self.assertTrue(
            {
                "get_next_action",
                "inspect_legacy_task_zero",
                "describe_legacy_task_zero_reconciliation",
                "reconcile_legacy_task_zero",
                "get_execution_backends",
                "get_approval_risk_policy",
                "create_codex_work_request",
                "advance_autonomous_workflow",
                "create_pm_codex_work_request",
                "list_codex_work_requests",
                "claim_codex_work_request",
                "resolve_codex_work_request",
                "list_pm_proposals",
                "get_pm_review_evidence",
                "get_pm_evidence",
                "preflight_pm_proposal",
                "submit_pm_proposal",
                "describe_pm_proposal_action",
                "render_pm_proposal_chat_fallback",
                "render_implementation_lease_recovery_chat_fallback",
                "decide_implementation_lease_recovery_chat_fallback",
                "decide_pm_proposal",
                "approve_pm_proposal",
                "reject_pm_proposal",
                "claim_implementation",
                "record_implementation_evidence",
                "recover_implementation_lease",
                "start_agent_workflow",
                "list_agent_approvals",
                "list_external_approvals",
                "decide_external_approval",
                "resolve_agent_approval",
            }.issubset(names)
        )
        tools = {tool.name: tool for tool in listed.tools}
        self.assertTrue(tools["inspect_project"].annotations.readOnlyHint)
        self.assertFalse(tools["inspect_project"].annotations.openWorldHint)
        self.assertTrue(tools["inspect_legacy_task_zero"].annotations.readOnlyHint)
        self.assertTrue(tools["describe_legacy_task_zero_reconciliation"].annotations.readOnlyHint)
        self.assertTrue(tools["reconcile_legacy_task_zero"].annotations.destructiveHint)
        self.assertTrue(tools["reconcile_legacy_task_zero"].annotations.idempotentHint)
        self.assertFalse(tools["reconcile_legacy_task_zero"].annotations.openWorldHint)
        self.assertFalse(tools["submit_pm_proposal"].annotations.readOnlyHint)
        self.assertFalse(tools["submit_pm_proposal"].annotations.destructiveHint)
        self.assertTrue(tools["decide_pm_proposal"].annotations.destructiveHint)
        self.assertTrue(tools["decide_pm_proposal"].annotations.idempotentHint)
        self.assertFalse(tools["decide_pm_proposal"].annotations.openWorldHint)
        self.assertTrue(tools["decide_external_approval"].annotations.destructiveHint)
        self.assertTrue(tools["decide_external_approval"].annotations.openWorldHint)
        self.assertTrue(
            {
                "completed_task_numbers",
                "blocking_boundary",
                "blocking_reason",
                "source_requirements_sha256",
                "source_tasks_sha256",
            }.issubset(tools["record_implementation_evidence"].inputSchema["properties"])
        )
        self.assertTrue(
            {"retry_identity", "retry_authorization_id"}.issubset(
                tools["advance_autonomous_workflow"].inputSchema["properties"]
            )
        )
        self.assertTrue(
            {
                "authorization_proposal_id",
                "authorization_proposal_revision",
            }.issubset(
                tools["create_pm_codex_work_request"].inputSchema["properties"]
            )
        )
        self.assertFalse(projects.isError)
        self.assertIn("os-control-panel", " ".join(str(item) for item in projects.content))

    async def test_stdio_native_pm_decision_round_trips_form_elicitation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            project = root / "project"
            product = project / "product"
            product.mkdir(parents=True)
            (product / "requirements.md").write_text(
                """# Product: MCP Demo

# Product Requirements

## Active Requirements

### R1 — Existing

Status: NEW
Priority: HIGH
Effort: S
Description:
Existing truth.

---

## Backlog (Not yet prioritised)

Add backlog requirements here when needed.

---

## Rules

* Only approved proposals change product truth.
""",
                encoding="utf-8",
            )
            (product / "tasks.md").write_text("# Tasks\n", encoding="utf-8")
            (product / "memory.md").write_text("# Memory\n", encoding="utf-8")
            (product / "history.jsonl").write_text("", encoding="utf-8")
            registry = root / "registry.json"
            runtime = root / "runtime"
            previous_registry = os.environ.get("AI_BUILDER_OS_PROJECT_REGISTRY")
            previous_runtime = os.environ.get("AI_BUILDER_OS_RUNTIME_ROOT")
            os.environ["AI_BUILDER_OS_PROJECT_REGISTRY"] = str(registry)
            os.environ["AI_BUILDER_OS_RUNTIME_ROOT"] = str(runtime)
            try:
                register_project(
                    ProjectLocation(
                        project_id="mcp-native-demo",
                        name="mcp-native-demo",
                        display_name="MCP Native Demo",
                        mode="attached_repository",
                        workspace_path=project,
                        visibility="private",
                        ownership="self",
                        repository="owner/mcp-native-demo",
                    )
                )
                proposal = WorkflowController().submit_pm_proposal(
                    "mcp-native-demo",
                    PMDecisionEnvelope(
                        project_name="mcp-native-demo",
                        mode="requirement_draft",
                        status="READY_FOR_APPROVAL",
                        next_action="draft_requirement",
                        assistant_message="Ready.",
                        requirement_changes=[
                            PMRequirementChange(
                                title="Native MCP result",
                                status="NEW",
                                priority="HIGH",
                                effort="S",
                                description="Prove protocol elicitation.",
                            )
                        ],
                        approval_summary="Create Native MCP result.",
                    ),
                    actor="pm-test",
                    source="unit",
                )
                messages: list[str] = []

                async def elicit(_context: object, params: object) -> ElicitResult:
                    messages.append(str(getattr(params, "message", "")))
                    return ElicitResult(
                        action="accept",
                        content={"decision": "approve", "rejection_reason": ""},
                    )

                parameters = project_mcp_parameters(
                    env={
                        **os.environ,
                        "AI_BUILDER_OS_PROJECT_REGISTRY": str(registry),
                        "AI_BUILDER_OS_RUNTIME_ROOT": str(runtime),
                    },
                )
                async with stdio_client(parameters) as (reader, writer):
                    async with ClientSession(
                        reader,
                        writer,
                        elicitation_callback=elicit,
                    ) as session:
                        await session.initialize()
                        result = await session.call_tool(
                            "decide_pm_proposal",
                            {
                                "project_name": "mcp-native-demo",
                                "proposal_id": proposal["proposal_id"],
                                "proposal_revision": proposal["proposal_revision"],
                            },
                        )
                self.assertFalse(result.isError)
                self.assertEqual(len(messages), 1, str(result.content))
                self.assertIn("Action: decide_pm_proposal", messages[0])
                self.assertIn(proposal["proposal_id"], messages[0])
                self.assertIn("Native MCP result", product.joinpath("requirements.md").read_text())
            finally:
                if previous_registry is None:
                    os.environ.pop("AI_BUILDER_OS_PROJECT_REGISTRY", None)
                else:
                    os.environ["AI_BUILDER_OS_PROJECT_REGISTRY"] = previous_registry
                if previous_runtime is None:
                    os.environ.pop("AI_BUILDER_OS_RUNTIME_ROOT", None)
                else:
                    os.environ["AI_BUILDER_OS_RUNTIME_ROOT"] = previous_runtime


if __name__ == "__main__":
    unittest.main()
