from __future__ import annotations

from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import json
import tempfile
import unittest
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import control_plane.storage as storage
import control_plane.service as service_module
import workspace
from control_plane import WorkflowController
from executor_continuity import CodexAvailability, RateLimitWindow, WAITING_FOR_EXECUTOR
from pm_contract import PMDecisionEnvelope, PMRequirementChange, PMTaskChange, PMWorkRequestPayload
from workspace import (
    RequirementDocument,
    RequirementRecord,
    load_requirement_document,
    load_task_document,
    parse_requirement_outcome_profile,
)
from tools.project_registry import ProjectLocation, register_project
from system_learning import (
    CausalHypothesis,
    EfficiencySignal,
    OSLearningDiagnosis,
    ProposedExperiment,
    SystemLearningStore,
)


class ControlPlaneTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        product = self.root / "projects" / "demo" / "product"
        product.mkdir(parents=True)
        for name in ("requirements.md", "tasks.md", "memory.md"):
            (product / name).write_text(f"# {name}\n", encoding="utf-8")
        self.environment_patch = patch.dict(
            os.environ,
            {
                "AI_BUILDER_OS_PROJECT_REGISTRY": str(self.root / "registry.json"),
                "AI_BUILDER_OS_RUNTIME_ROOT": str(self.root / "runtime"),
            },
            clear=False,
        )
        self.environment_patch.start()
        register_project(
            ProjectLocation(
                project_id="control-plane-test-demo",
                name="demo",
                display_name="Demo",
                mode="attached_repository",
                workspace_path=self.root / "projects" / "demo",
                visibility="private",
                ownership="self",
                repository="owner/demo",
            )
        )
        self.repo_patch = patch.object(storage, "REPO_ROOT", self.root)
        self.repo_patch.start()

    def tearDown(self) -> None:
        self.repo_patch.stop()
        self.environment_patch.stop()
        self.temporary.cleanup()

    def write_canonical_project(self, *, requirement_status: str = "IN_PROGRESS", tasks: str = "") -> None:
        product = self.root / "projects" / "demo" / "product"
        (product / "requirements.md").write_text(
            "# Product Requirements\n\n"
            "## Active Requirements\n\n"
            "### R1 — Autonomous delivery\n\n"
            f"Status: {requirement_status}\n"
            "Priority: HIGH\n"
            "Effort: M\n"
            "Description:\n"
            "Problem statement:\nDelivery stops after approval.\n\n"
            "Target user:\nProduct Director.\n\n"
            "Core job-to-be-done:\nApprove once and continue.\n\n"
            "Success criteria:\n- Work continues automatically.\n\n"
            "---\n\n"
            "## Backlog (Not yet prioritised)\n\n"
            "Add backlog requirements here when needed.\n\n"
            "---\n\n"
            "## Rules\n\nOnly one requirement may be IN_PROGRESS.\n",
            encoding="utf-8",
        )
        (product / "tasks.md").write_text("# Tasks\n" + tasks, encoding="utf-8")

    @staticmethod
    def requirement_update_decision(*, tasks: list[PMTaskChange] | None = None) -> PMDecisionEnvelope:
        return PMDecisionEnvelope(
            project_name="demo",
            mode="requirement_draft",
            status="READY_FOR_APPROVAL",
            next_action="draft_requirement",
            assistant_message="Approve autonomous delivery.",
            facts=["R1 is active."],
            assumptions=["Codex chat is the execution host."],
            requirement_changes=[
                PMRequirementChange(
                    action="update",
                    requirement_id="R1",
                    title="Autonomous delivery",
                    status="IN_PROGRESS",
                    priority="HIGH",
                    effort="M",
                    description=(
                        "Problem statement:\nDelivery stops after approval.\n\n"
                        "Target user:\nProduct Director.\n\n"
                        "Core job-to-be-done:\nApprove once and continue.\n\n"
                        "Success criteria:\n- Work continues automatically."
                    ),
                )
            ],
            task_changes=tasks or [],
            approval_summary="Approve R1 once and authorize bounded derived delivery.",
        )

    def test_intent_history_is_idempotent(self) -> None:
        controller = WorkflowController()
        first = controller.record_intent("demo", "Improve approval clarity", actor="test", source="unit", idempotency_key="intent-1")
        second = controller.record_intent("demo", "Improve approval clarity", actor="test", source="unit", idempotency_key="intent-1")

        self.assertEqual(first["event_id"], second["event_id"])
        self.assertEqual(len(controller.history("demo")), 1)

    def test_outcome_profile_is_structured_but_legacy_safe(self) -> None:
        profile = parse_requirement_outcome_profile(
            "Problem statement:\nUsers cannot see progress.\n\n"
            "Target user:\nProduct Directors.\n\n"
            "Core job-to-be-done:\nApprove once.\n\n"
            "Success criteria:\n- Delivery continues.\n\n"
            "Baseline:\nUnknown; collect during rollout.\n\n"
            "Evidence provenance:\nCanonical workflow history."
        )
        legacy = parse_requirement_outcome_profile("A short legacy requirement remains readable.")

        self.assertTrue(profile.is_structured)
        self.assertEqual(profile.success_criteria, ("Delivery continues.",))
        self.assertEqual(profile.baseline, "Unknown; collect during rollout.")
        self.assertFalse(legacy.is_structured)

    def test_claim_and_evidence_require_the_private_lease(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        document = RequirementDocument("", (record,), (), "")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=document):
            packet = controller.claim_implementation("demo", "R1", executor="codex", idempotency_key="claim-1")
            replay = controller.claim_implementation("demo", "R1", executor="codex", idempotency_key="claim-1")

        persisted = next((self.root / "runtime").rglob("interactive_runs.json")).read_text()
        self.assertNotIn(packet.lease_token, persisted)
        self.assertNotIn('"lease_token"', persisted)
        self.assertIn('"lease_verifier"', persisted)
        self.assertEqual(replay.run_id, packet.run_id)
        self.assertEqual(replay.lease_token, "")

        with self.assertRaisesRegex(ValueError, "Invalid run or lease token"):
            controller.record_implementation_evidence(
                "demo", packet.run_id, "wrong", summary="done", files_changed=[], tests=[]
            )

        result = controller.record_implementation_evidence(
            "demo",
            packet.run_id,
            packet.lease_token,
            summary="Implemented shared control plane",
            files_changed=["src/controller.py"],
            tests=["unit: passed"],
        )
        self.assertEqual(result["status"], "COMPLETED")
        self.assertNotIn("lease_token", result)
        persisted = next((self.root / "runtime").rglob("interactive_runs.json")).read_text()
        self.assertNotIn("lease_verifier", persisted)
        self.assertEqual(controller.history("demo")[-1]["event_type"], "implementation_evidence_recorded")

    def test_confirmed_recovery_revokes_the_lost_lease_without_persisting_tokens(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            descriptor = controller.describe_implementation_lease_recovery("demo", original.run_id)
            recovered = controller.recover_implementation_lease(
                "demo", original.run_id, expected_seal=descriptor["sealed_payload_sha256"], actor="product-director"
            )
        self.assertNotEqual(original.run_id, recovered.run_id)
        with self.assertRaisesRegex(ValueError, "Invalid run or lease token"):
            controller.record_implementation_evidence("demo", original.run_id, original.lease_token, summary="stale", files_changed=[], tests=[])
        persisted = next((self.root / "runtime").rglob("interactive_runs.json")).read_text()
        self.assertNotIn(original.lease_token, persisted)
        self.assertNotIn(recovered.lease_token, persisted)
        self.assertEqual(controller.history("demo")[-1]["event_type"], "implementation_lease_recovered")

    def test_recovery_rejects_a_stale_confirmation_seal(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            with self.assertRaisesRegex(ValueError, "confirmation is stale"):
                controller.recover_implementation_lease("demo", original.run_id, expected_seal="wrong", actor="product-director")
        self.assertEqual(controller.record_implementation_evidence("demo", original.run_id, original.lease_token, summary="valid", files_changed=[], tests=[])["status"], "COMPLETED")

    def test_known_defect_inspection_rejects_a_completed_product_outcome(self) -> None:
        controller = WorkflowController()
        storage.append_history("demo", {"event_id": "claim", "event_type": "implementation_claimed", "run_id": "run-code2", "requirement_id": "R1"})
        storage.append_history("demo", {"event_id": "evidence", "event_type": "implementation_evidence_recorded", "run_id": "run-code2", "requirement_id": "R1", "status": "FAILED", "summary": "Codex exited with code 2.", "files_changed": [], "tests": [], "completed_task_numbers": []})
        storage.atomic_write_json(storage.control_data_dir("demo") / "interactive_runs.json", [{"run_id": "run-code2", "requirement": {"id": "R1"}, "tasks": []}])
        document = RequirementDocument("", (RequirementRecord("R1", "Done", "DONE", "HIGH", "S", ""),), (), "")

        with patch("workspace.load_requirement_document", return_value=document):
            inspection = controller.inspect_known_defect_recovery("demo", "run-code2")

        self.assertFalse(inspection["eligible"])
        self.assertEqual(inspection["reason_code"], "COMPLETED_PRODUCT_OUTCOME")

    def test_known_defect_recovery_is_authorized_idempotent_and_uses_normal_queue(self) -> None:
        controller = WorkflowController()
        storage.append_history("demo", {"event_id": "claim", "event_type": "implementation_claimed", "run_id": "run-code2", "requirement_id": "R1"})
        storage.append_history("demo", {"event_id": "evidence", "event_type": "implementation_evidence_recorded", "run_id": "run-code2", "requirement_id": "R1", "status": "FAILED", "summary": "Codex exited with code 2.", "files_changed": [], "tests": [], "completed_task_numbers": []})
        storage.atomic_write_json(storage.control_data_dir("demo") / "interactive_runs.json", [{"run_id": "run-code2", "requirement": {"id": "R1"}, "tasks": [{"number": 1, "requirements": ["R1"]}]}])
        document = RequirementDocument("", (RequirementRecord("R1", "Active", "IN_PROGRESS", "HIGH", "S", ""),), (), "")
        task = SimpleNamespace(number=1, requirements=("R1",), status="TODO")

        with (
            patch("workspace.load_requirement_document", return_value=document),
            patch("workspace.load_task_document", return_value=SimpleNamespace(tasks=(task,))),
        ):
            descriptor = controller.describe_known_defect_recovery("demo", "run-code2")
            storage.append_history("demo", {"event_id": "approval", "event_type": "known_defect_recovery_authorized", "actor": "product-director", "run_id": "run-code2", "policy_version": "r125-code2-v1", "sealed_payload_sha256": descriptor["sealed_payload_sha256"]})
            first = controller.recover_known_defect("demo", "run-code2", authorization_event_id="approval", expected_seal=descriptor["sealed_payload_sha256"], actor="product-director")
            second = controller.recover_known_defect("demo", "run-code2", authorization_event_id="approval", expected_seal=descriptor["sealed_payload_sha256"], actor="product-director")

        self.assertEqual(first.request_id, second.request_id)
        self.assertEqual(first.status, "READY_FOR_CODEX")
        self.assertEqual(controller.history("demo")[-1]["event_type"], "implementation_known_defect_superseded")

    def test_known_defect_recovery_rejects_free_form_or_forged_authority(self) -> None:
        controller = WorkflowController()
        storage.append_history("demo", {"event_id": "claim", "event_type": "implementation_claimed", "run_id": "run-code2", "requirement_id": "R1"})
        storage.append_history("demo", {"event_id": "evidence", "event_type": "implementation_evidence_recorded", "run_id": "run-code2", "requirement_id": "R1", "status": "FAILED", "summary": "Codex exited with code 2.", "files_changed": [], "tests": [], "completed_task_numbers": []})
        storage.atomic_write_json(storage.control_data_dir("demo") / "interactive_runs.json", [{"run_id": "run-code2", "requirement": {"id": "R1"}, "tasks": []}])
        document = RequirementDocument("", (RequirementRecord("R1", "Active", "IN_PROGRESS", "HIGH", "S", ""),), (), "")
        task = SimpleNamespace(number=1, requirements=("R1",), status="TODO")
        with (
            patch("workspace.load_requirement_document", return_value=document),
            patch("workspace.load_task_document", return_value=SimpleNamespace(tasks=(task,))),
        ):
            descriptor = controller.describe_known_defect_recovery("demo", "run-code2")
            storage.append_history("demo", {"event_id": "forged", "event_type": "intent_recorded", "actor": "codex", "intent": "Approve exact recovery of run-code2"})
            with self.assertRaisesRegex(ValueError, "exact Product Director authorization"):
                controller.recover_known_defect("demo", "run-code2", authorization_event_id="forged", expected_seal=descriptor["sealed_payload_sha256"], actor="product-director")
            with self.assertRaisesRegex(ValueError, "stale or mismatched"):
                controller.recover_known_defect("demo", "run-code2", authorization_event_id="forged", expected_seal="wrong", actor="product-director")

    def test_rendered_chat_recovery_is_exact_single_use_and_token_private(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id
            )
            recovered = controller.decide_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id,
                expected_seal=fallback["sealed_payload_sha256"],
                decision="approve", actor="product-director-chat",
            )

        self.assertIn(original.run_id, fallback["markdown"])
        self.assertIn(fallback["sealed_payload_sha256"], fallback["markdown"])
        self.assertNotIn(original.lease_token, fallback["markdown"])
        self.assertNotEqual(original.run_id, recovered.run_id)
        persisted = next((self.root / "runtime").rglob("implementation_recovery_approvals.json")).read_text()
        self.assertNotIn(original.lease_token, persisted)
        self.assertNotIn(recovered.lease_token, persisted)
        self.assertIn('"status": "APPROVED"', persisted)
        event = controller.history("demo")[-1]
        self.assertEqual(event["event_type"], "implementation_lease_recovered")
        self.assertEqual(event["recovery_source"], "sealed_chat_fallback")
        with self.assertRaisesRegex(ValueError, "already APPROVED"):
            controller.decide_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id,
                expected_seal=fallback["sealed_payload_sha256"],
                decision="approve", actor="product-director-chat",
            )

    def test_chat_recovery_fails_closed_without_render_or_after_source_drift(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            descriptor = controller.describe_implementation_lease_recovery("demo", original.run_id)
            with self.assertRaisesRegex(ValueError, "not rendered"):
                controller.decide_implementation_lease_recovery_chat_fallback(
                    "demo", original.run_id,
                    expected_seal=descriptor["sealed_payload_sha256"],
                    decision="approve", actor="product-director-chat",
                )
            fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id
            )
            requirements = self.root / "projects" / "demo" / "product" / "requirements.md"
            requirements.write_text(requirements.read_text() + "\n<!-- source drift -->\n")
            with self.assertRaisesRegex(ValueError, "stale"):
                controller.decide_implementation_lease_recovery_chat_fallback(
                    "demo", original.run_id,
                    expected_seal=fallback["sealed_payload_sha256"],
                    decision="approve", actor="product-director-chat",
                )

        runs = json.loads(next((self.root / "runtime").rglob("interactive_runs.json")).read_text())
        self.assertEqual([item["status"] for item in runs], ["CLAIMED"])

    def test_chat_recovery_rejects_wrong_seal_run_and_expired_lease(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id
            )
            with self.assertRaisesRegex(ValueError, "not rendered"):
                controller.decide_implementation_lease_recovery_chat_fallback(
                    "demo", original.run_id, expected_seal="f" * 64,
                    decision="approve", actor="product-director-chat",
                )
            with self.assertRaisesRegex(ValueError, "not rendered"):
                controller.decide_implementation_lease_recovery_chat_fallback(
                    "demo", "wrong-run", expected_seal=fallback["sealed_payload_sha256"],
                    decision="approve", actor="product-director-chat",
                )
            run_store = next((self.root / "runtime").rglob("interactive_runs.json"))
            runs = json.loads(run_store.read_text())
            runs[0]["expires_at"] = "2000-01-01T00:00:00+00:00"
            storage.atomic_write_json(run_store, runs)
            with self.assertRaisesRegex(ValueError, "Expired"):
                controller.decide_implementation_lease_recovery_chat_fallback(
                    "demo", original.run_id,
                    expected_seal=fallback["sealed_payload_sha256"],
                    decision="approve", actor="product-director-chat",
                )

    def test_chat_recovery_rejection_closes_fallback_without_revoking_lease(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id
            )
            rejected = controller.decide_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id,
                expected_seal=fallback["sealed_payload_sha256"],
                decision="reject", actor="product-director-chat",
            )

        self.assertEqual(rejected["status"], "REJECTED")
        self.assertEqual(
            controller.record_implementation_evidence(
                "demo", original.run_id, original.lease_token,
                summary="Original lease remains valid.", files_changed=[], tests=[],
            )["status"],
            "COMPLETED",
        )

    def test_concurrent_chat_recovery_approvals_mint_only_one_lease(self) -> None:
        record = RequirementRecord("R1", "Shared workflow", "NEW", "HIGH", "S", "Implement it")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=RequirementDocument("", (record,), (), "")):
            original = controller.claim_implementation("demo", "R1", executor="codex")
            fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
                "demo", original.run_id
            )

            def approve() -> str:
                try:
                    result = controller.decide_implementation_lease_recovery_chat_fallback(
                        "demo", original.run_id,
                        expected_seal=fallback["sealed_payload_sha256"],
                        decision="approve", actor="product-director-chat",
                    )
                    return result.run_id
                except ValueError as exc:
                    return str(exc)

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(lambda _: approve(), range(2)))

        runs = json.loads(next((self.root / "runtime").rglob("interactive_runs.json")).read_text())
        self.assertEqual(sum(item["status"] == "REVOKED" for item in runs), 1)
        self.assertEqual(sum(item["status"] == "CLAIMED" for item in runs), 1)
        self.assertEqual(sum("already APPROVED" in item for item in outcomes), 1)

    def test_major_ui_claim_carries_mockup_first_stop_instruction(self) -> None:
        record = RequirementRecord(
            "R1",
            "Build a client workspace",
            "IN_PROGRESS",
            "HIGH",
            "L",
            "Create a user-facing dashboard and navigation workflow.",
            ui_runtime="web_app",
        )
        document = RequirementDocument("", (record,), (), "")
        controller = WorkflowController()
        with patch("workspace.load_requirement_document", return_value=document), patch(
            "workspace.load_task_document", return_value=SimpleNamespace(tasks=())
        ):
            packet = controller.claim_implementation("demo", "R1", executor="codex")

        instructions = " ".join(packet.instructions)
        self.assertIn("mockup-first product gate", instructions)
        self.assertIn("stop before application implementation", instructions)
        self.assertIn("functionality-preservation map", instructions)

    def test_major_ui_task_plan_requires_first_human_approved_mockup_task(self) -> None:
        record = RequirementRecord(
            "R1",
            "Build a client workspace",
            "IN_PROGRESS",
            "HIGH",
            "L",
            "Create a user-facing dashboard and navigation workflow.",
            ui_runtime="web_app",
        )
        document = RequirementDocument("", (record,), (), "")
        controller = WorkflowController()
        missing_gate = PMDecisionEnvelope(
            project_name="demo",
            mode="task_plan",
            status="READY_FOR_APPROVAL",
            next_action="plan_tasks",
            assistant_message="The delivery plan is ready.",
            task_changes=[
                PMTaskChange(
                    task_number=1,
                    title="Implement the dashboard",
                    requirement_ids=["R1"],
                    goal="Build the approved workspace.",
                    requirements=["Preserve the approved scope."],
                    validation=["The application renders."],
                )
            ],
        )
        with patch("workspace.load_requirement_document", return_value=document), patch(
            "workspace.load_task_document", return_value=SimpleNamespace(tasks=())
        ), self.assertRaisesRegex(ValueError, "mockup-first Validation Task"):
            controller.submit_pm_proposal("demo", missing_gate, actor="pm", source="unit")

        valid_plan = missing_gate.model_copy(
            update={
                "task_changes": [
                    PMTaskChange(
                        task_number=1,
                        title="Validate the multi-page workspace mockup",
                        task_type="Validation Task",
                        requirement_ids=["R1"],
                        goal="Render and review the prototype before application implementation.",
                        requirements=[
                            "Cover core routes and states at desktop and mobile sizes.",
                            "Obtain explicit Product Director approval of the rendered mockup.",
                            "Create a functionality-preservation map for existing behavior.",
                        ],
                        constraints=["Do not start application implementation before human approval."],
                        validation=["Product Director approval is recorded against the rendered mockup."],
                    ),
                    PMTaskChange(
                        task_number=2,
                        title="Implement the approved workspace",
                        requirement_ids=["R1"],
                        goal="Build the approved routes without losing behavior.",
                        requirements=["Follow the approved mockup and preservation map."],
                        validation=["Page fidelity and behavior checks pass."],
                    ),
                ]
            }
        )
        with patch("workspace.load_requirement_document", return_value=document), patch(
            "workspace.load_task_document", return_value=SimpleNamespace(tasks=())
        ):
            submitted = controller.submit_pm_proposal("demo", valid_plan, actor="pm", source="unit")

        self.assertEqual(submitted["status"], "PENDING_APPROVAL")

    def test_codex_work_request_has_durable_queue_lifecycle(self) -> None:
        controller = WorkflowController()
        created = controller.create_codex_work_request(
            "demo",
            "Implement the approved workflow",
            requested_by="streamlit-user",
            source="streamlit",
            requested_role="engineer",
            idempotency_key="codex-request-1",
        )
        duplicate = controller.create_codex_work_request(
            "demo",
            "Implement the approved workflow",
            requested_by="streamlit-user",
            source="streamlit",
            requested_role="engineer",
            idempotency_key="codex-request-1",
        )

        self.assertEqual(created.request_id, duplicate.request_id)
        self.assertEqual(created.status, "READY_FOR_CODEX")
        self.assertEqual(
            [item.request_id for item in controller.list_codex_work_requests("demo", statuses=("READY_FOR_CODEX",))],
            [created.request_id],
        )

        claimed = controller.claim_codex_work_request("demo", created.request_id, actor="codex-chat")
        self.assertEqual(claimed.status, "CLAIMED_BY_CODEX")
        resolved = controller.resolve_codex_work_request(
            "demo",
            created.request_id,
            actor="codex-chat",
            status="COMPLETED",
            summary="Implemented and verified",
            implementation_run_id="run-123",
        )
        self.assertEqual(resolved.status, "COMPLETED")
        self.assertEqual(resolved.implementation_run_id, "run-123")
        self.assertEqual(
            [event["event_type"] for event in controller.history("demo")],
            ["codex_work_requested", "codex_work_claimed", "codex_work_resolved"],
        )

    def test_managed_handoff_binds_a_claimed_request_to_one_logical_run(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo",
            "Implement R1 through its managed worker.",
            requested_by="test",
            source="unit",
            requested_role="engineer",
            requirement_id="R1",
            request_kind="implementation",
            payload={"task_numbers": [1]},
            idempotency_key="managed-handoff",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")

        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with (
            patch.object(workspace.subprocess, "Popen", return_value=process) as popen,
            patch.object(workspace, "_worker_process_alive", return_value=True),
            patch.object(workspace, "_worker_process_matches_run", return_value=True),
        ):
            first = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
            second = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )

        self.assertEqual(first["run_id"], second["run_id"])
        self.assertTrue(first["attempt_id"])
        self.assertEqual(first["attempt_version"], 1)
        popen.assert_called_once()
        self.assertEqual(first["queue_request_id"], request.request_id)
        bound = controller.list_codex_work_requests("demo", statuses=("CLAIMED_BY_CODEX",))[0]
        self.assertEqual(bound.implementation_run_id, first["run_id"])

    def test_managed_handoff_repairs_same_identities_after_prepared_crash(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-prepared-crash",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")

        with patch.object(
            workspace, "register_controller_implementation_run",
            side_effect=RuntimeError("controlled crash after PREPARED"),
        ):
            with self.assertRaisesRegex(RuntimeError, "controlled crash"):
                controller.register_managed_implementation_handoff(
                    "demo", request.request_id, actor="codex"
                )
        prepared = json.loads(
            (storage.control_data_dir("demo") / "codex_work_requests.json").read_text()
        )[0]
        self.assertEqual(prepared["handoff_state"], "PREPARED")
        self.assertTrue(prepared["implementation_run_id"])
        self.assertTrue(prepared["managed_attempt_id"])

        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with patch.object(workspace.subprocess, "Popen", return_value=process):
            repaired = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
        self.assertEqual(repaired["run_id"], prepared["implementation_run_id"])
        self.assertEqual(repaired["attempt_id"], prepared["managed_attempt_id"])
        self.assertEqual(len(workspace.list_implementation_runs("demo")), 1)

    def test_concurrent_managed_handoff_creates_one_run_attempt_and_worker(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-concurrent-handoff",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())

        def handoff(_):
            return controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )

        with (
            patch.object(workspace.subprocess, "Popen", return_value=process) as popen,
            patch.object(workspace, "_worker_process_alive", return_value=True),
            patch.object(workspace, "_worker_process_matches_run", return_value=True),
        ):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(handoff, range(2)))

        self.assertEqual({item["run_id"] for item in results}, {results[0]["run_id"]})
        self.assertEqual({item["attempt_id"] for item in results}, {results[0]["attempt_id"]})
        self.assertEqual(len(workspace.list_implementation_runs("demo")), 1)
        popen.assert_called_once()

    def test_managed_handoff_repairs_history_after_run_write_crash(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-run-write-crash",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        writes = 0
        real_write = service_module.atomic_write_json

        def crash_on_managed_write(path, payload):
            nonlocal writes
            writes += 1
            if writes == 2:
                raise RuntimeError("controlled crash before MANAGED")
            return real_write(path, payload)

        with patch.object(service_module, "atomic_write_json", side_effect=crash_on_managed_write):
            with self.assertRaisesRegex(RuntimeError, "controlled crash"):
                controller.register_managed_implementation_handoff(
                    "demo", request.request_id, actor="codex"
                )
        prepared = json.loads(
            (storage.control_data_dir("demo") / "codex_work_requests.json").read_text()
        )[0]
        persisted_run = workspace.list_implementation_runs("demo")[0]
        self.assertEqual(prepared["handoff_state"], "PREPARED")
        self.assertEqual(persisted_run.run_id, prepared["implementation_run_id"])

        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with patch.object(workspace.subprocess, "Popen", return_value=process):
            repaired = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
        self.assertEqual(repaired["run_id"], persisted_run.run_id)
        self.assertEqual(repaired["attempt_id"], persisted_run.attempt_id)
        self.assertEqual(len(workspace.list_implementation_runs("demo")), 1)

    def test_direct_claim_is_excluded_while_exact_managed_child_may_claim(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-claim-exclusion",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with patch.object(workspace.subprocess, "Popen", return_value=process):
            run = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
        workspace.bind_implementation_worker(run["run_id"], run["attempt_id"], 321)

        request_store = storage.control_data_dir("demo") / "codex_work_requests.json"
        stored_requests = json.loads(request_store.read_text())
        stored_requests[0]["claim_expires_at"] = "2020-01-01T00:00:00+00:00"
        request_store.write_text(json.dumps(stored_requests))

        # Pending proposals are review-order signals, not canonical product
        # changes. They must not block an already-authorized managed attempt
        # after the queue claim is renewed following a quota wait.
        controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(),
            actor="pm",
            source="unit",
            idempotency_key="pending-proposal-during-managed-resume",
        )
        prepared = controller.prepare_managed_implementation_attempt(
            "demo", run["run_id"], run["attempt_id"]
        )
        self.assertEqual(prepared["state"], "READY_FOR_FRESH_CLAIM")
        renewed = json.loads(request_store.read_text())[0]
        self.assertGreater(
            datetime.fromisoformat(renewed["claim_expires_at"]),
            datetime.now(timezone.utc),
        )

        with self.assertRaisesRegex(RuntimeError, "owned by an active managed continuity run"):
            controller.claim_implementation("demo", "R1", executor="codex")

        packet = controller.claim_implementation(
            "demo", "R1", executor="managed_codex_exec",
            idempotency_key=f"managed-attempt:{run['run_id']}:{run['attempt_id']}",
            continuity_run_id=run["run_id"], attempt_id=run["attempt_id"],
        )
        self.assertEqual(packet.requirement_id, "R1")

    def test_managed_handoff_rejects_an_active_direct_implementation_lease(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-direct-conflict",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        controller.claim_implementation("demo", "R1", executor="codex")

        with self.assertRaisesRegex(RuntimeError, "active direct implementation lease"):
            controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )

        self.assertEqual(workspace.list_implementation_runs("demo"), [])

    def test_expired_interactive_usage_limit_hands_off_to_managed_waiting(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={
                "task_numbers": [1],
                "authorization_proposal_id": "proposal-1",
                "authorization_proposal_revision": 1,
            },
            idempotency_key="expired-interactive-usage-limit",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        packet = controller.claim_implementation("demo", "R1", executor="codex")
        interactive_store = storage.control_data_dir("demo") / "interactive_runs.json"
        interactive = json.loads(interactive_store.read_text())
        interactive[0]["expires_at"] = "2026-09-16T20:55:00+00:00"
        interactive_store.write_text(json.dumps(interactive))
        availability = CodexAvailability(
            available=False,
            primary=RateLimitWindow(
                "primary", used_percent=100.0, window_minutes=300,
                resets_at="2026-09-16T23:46:44+00:00", exhausted=True,
            ),
            rate_limit_reached=True,
            observed_at="2026-09-16T20:57:04+00:00",
        )

        result = controller.reconcile_expired_interactive_unavailability(
            "demo",
            availability=availability,
            now=datetime(2026, 9, 16, 22, 55, 1, tzinfo=timezone.utc),
        )

        self.assertEqual(result["state"], WAITING_FOR_EXECUTOR)
        direct = json.loads(interactive_store.read_text())[0]
        self.assertEqual(direct["status"], "REVOKED")
        self.assertEqual(direct["revocation_reason"], "EXPIRED_INTERACTIVE_EXECUTOR_UNAVAILABLE")
        self.assertNotIn("lease_verifier", direct)
        managed = workspace.list_implementation_runs("demo")
        self.assertEqual(len(managed), 1)
        self.assertEqual(managed[0].status, WAITING_FOR_EXECUTOR)
        self.assertEqual(managed[0].controller_run_id, packet.run_id)
        self.assertEqual(managed[0].queue_request_id, request.request_id)
        self.assertEqual(managed[0].attempt_id, "")
        self.assertGreater(
            datetime.fromisoformat(managed[0].retry_after),
            datetime(2026, 9, 16, 23, 46, 44, tzinfo=timezone.utc),
        )
        stored_request = controller.list_codex_work_requests("demo")[0]
        self.assertEqual(stored_request.implementation_run_id, managed[0].run_id)
        self.assertEqual(
            controller.reconcile_expired_interactive_unavailability(
                "demo", availability=availability,
                now=datetime(2026, 9, 16, 22, 56, tzinfo=timezone.utc),
            )["state"],
            "NO_EXPIRED_INTERACTIVE_IMPLEMENTATION",
        )
        events = [
            item for item in controller.history("demo")
            if item.get("event_type") == "expired_interactive_implementation_waiting"
        ]
        self.assertEqual(len(events), 1)

    def test_expired_interactive_available_executor_fails_closed(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="expired-interactive-available",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        packet = controller.claim_implementation("demo", "R1", executor="codex")
        interactive_store = storage.control_data_dir("demo") / "interactive_runs.json"
        interactive = json.loads(interactive_store.read_text())
        interactive[0]["expires_at"] = "2026-09-16T20:55:00+00:00"
        interactive_store.write_text(json.dumps(interactive))

        result = controller.reconcile_expired_interactive_unavailability(
            "demo",
            availability=CodexAvailability(
                available=True, observed_at="2026-09-16T22:55:01+00:00"
            ),
            now=datetime(2026, 9, 16, 22, 55, 1, tzinfo=timezone.utc),
        )

        self.assertEqual(result["state"], "EXECUTOR_AVAILABLE_NEEDS_INSPECTION")
        direct = json.loads(interactive_store.read_text())[0]
        self.assertEqual(direct["run_id"], packet.run_id)
        self.assertEqual(direct["status"], "REVOKED")
        self.assertNotIn("lease_verifier", direct)
        managed = workspace.list_implementation_runs("demo")
        self.assertEqual(len(managed), 1)
        self.assertEqual(managed[0].status, workspace.NEEDS_INSPECTION)
        self.assertEqual(managed[0].safe_code, "EXECUTOR_AVAILABLE_AFTER_LEASE_EXPIRY")
        self.assertEqual(managed[0].controller_run_id, packet.run_id)
        self.assertEqual(result["run_id"], managed[0].run_id)

    def test_expired_interactive_wait_repairs_prepared_crash_window(self) -> None:
        self.write_canonical_project(
            tasks=("\n## Task 1: Deliver continuity\n\nType: Feature Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nDeliver it.\n")
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="expired-interactive-crash-repair",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        packet = controller.claim_implementation("demo", "R1", executor="codex")
        interactive_store = storage.control_data_dir("demo") / "interactive_runs.json"
        interactive = json.loads(interactive_store.read_text())
        interactive[0]["expires_at"] = "2026-09-16T20:55:00+00:00"
        interactive_store.write_text(json.dumps(interactive))
        availability = CodexAvailability(
            available=False,
            primary=RateLimitWindow("primary", used_percent=100.0, resets_at="2026-09-16T20:56:00+00:00", exhausted=True),
            rate_limit_reached=True, observed_at="2026-09-16T20:55:01+00:00",
        )
        waiting = controller.reconcile_expired_interactive_unavailability(
            "demo", availability=availability,
            now=datetime(2026, 9, 16, 20, 55, 1, tzinfo=timezone.utc),
        )

        # Recreate the persisted state at the crash boundary: managed waiting
        # exists, while the old authority and request finalization are stale.
        interactive = json.loads(interactive_store.read_text())
        interactive[0].update({"status": "CLAIMED", "lease_verifier": "stale", "lease_verifier_salt": "stale"})
        interactive_store.write_text(json.dumps(interactive))
        request_store = storage.control_data_dir("demo") / "codex_work_requests.json"
        requests = json.loads(request_store.read_text())
        requests[0]["handoff_state"] = "PREPARED_WAITING"
        request_store.write_text(json.dumps(requests))

        repaired = controller.reconcile_expired_interactive_unavailability(
            "demo", availability=availability,
            now=datetime(2026, 9, 16, 20, 55, 2, tzinfo=timezone.utc),
        )

        self.assertEqual(repaired["state"], "ALREADY_WAITING")
        self.assertEqual(repaired["run_id"], waiting["run_id"])
        direct = json.loads(interactive_store.read_text())[0]
        self.assertEqual(direct["status"], "REVOKED")
        self.assertNotIn("lease_verifier", direct)
        self.assertEqual(json.loads(request_store.read_text())[0]["handoff_state"], "MANAGED_WAITING")
        self.assertEqual(len(workspace.list_implementation_runs("demo")), 1)

    def test_expired_interactive_wait_resumes_with_one_fresh_attempt(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="expired-interactive-resume",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        controller.claim_implementation("demo", "R1", executor="codex")
        interactive_store = storage.control_data_dir("demo") / "interactive_runs.json"
        interactive = json.loads(interactive_store.read_text())
        interactive[0]["expires_at"] = "2026-09-16T20:55:00+00:00"
        interactive_store.write_text(json.dumps(interactive))
        availability = CodexAvailability(
            available=False,
            primary=RateLimitWindow(
                "primary", used_percent=100.0,
                resets_at="2026-09-16T20:56:00+00:00", exhausted=True,
            ),
            rate_limit_reached=True,
            observed_at="2026-09-16T20:55:01+00:00",
        )
        waiting = controller.reconcile_expired_interactive_unavailability(
            "demo", availability=availability,
            now=datetime(2026, 9, 16, 20, 55, 1, tzinfo=timezone.utc),
        )

        first = workspace.claim_waiting_implementation_resume(waiting["run_id"])
        second = workspace.claim_waiting_implementation_resume(waiting["run_id"])

        self.assertIsNotNone(first)
        assert first is not None
        self.assertEqual(first.status, "QUEUED")
        self.assertEqual(first.attempt_version, 1)
        self.assertTrue(first.attempt_id)
        self.assertIsNone(second)

    def test_controller_terminal_evidence_repairs_continuity_and_queue(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-terminal-repair",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with patch.object(workspace.subprocess, "Popen", return_value=process):
            run = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
        workspace.bind_implementation_worker(run["run_id"], run["attempt_id"], 321)
        packet = controller.claim_implementation(
            "demo", "R1", executor="managed_codex_exec",
            idempotency_key=f"managed-attempt:{run['run_id']}:{run['attempt_id']}",
            continuity_run_id=run["run_id"], attempt_id=run["attempt_id"],
        )
        workspace.update_implementation_run(
            run["run_id"], controller_run_id=packet.run_id,
            expected_attempt_id=run["attempt_id"], expected_statuses=("QUEUED",),
        )
        controller.record_implementation_evidence(
            "demo", packet.run_id, packet.lease_token,
            summary="Controller evidence committed before the worker exited.",
            files_changed=[], tests=[], status="FAILED",
        )

        self.assertGreater(controller.reconcile_managed_implementation_terminals("demo"), 0)
        repaired_run = workspace.list_implementation_runs("demo")[0]
        repaired_request = controller.list_codex_work_requests("demo")[0]
        self.assertEqual(repaired_run.status, "FAILED")
        self.assertEqual(repaired_request.status, "FAILED")
        self.assertEqual(repaired_request.implementation_run_id, packet.run_id)
        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)

        marker = json.loads(
            (storage.control_data_dir("demo") / "codex_work_requests.json").read_text()
        )[0]["resolution_idempotency_key"]
        history_path = self.root / "projects" / "demo" / "product" / "history.jsonl"
        retained = [
            line for line in history_path.read_text(encoding="utf-8").splitlines()
            if json.loads(line).get("idempotency_key") != marker
        ]
        history_path.write_text("\n".join(retained) + "\n", encoding="utf-8")

        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)
        repaired_events = [
            item for item in controller.history("demo", limit=100)
            if item.get("idempotency_key") == marker
        ]
        self.assertEqual(len(repaired_events), 1)
        controller.reconcile_managed_implementation_terminals("demo")
        self.assertEqual(
            len([
                item for item in controller.history("demo", limit=100)
                if item.get("idempotency_key") == marker
            ]),
            1,
        )

    def test_late_continuity_failure_cannot_overwrite_completed_queue_request(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-terminal-immutable",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with patch.object(workspace.subprocess, "Popen", return_value=process):
            run = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
        controller.resolve_codex_work_request(
            "demo", request.request_id, actor="codex", status="COMPLETED",
            summary="The first terminal result is complete.",
            implementation_run_id="controller-completed-run",
        )
        continuity = workspace._load_implementation_runs("demo")
        continuity[0].update(
            {
                "status": "FAILED",
                "last_safe_error": "A late stale-worker reconciliation failed.",
                "events": [{"event": "worker_reconciled_failed"}],
            }
        )
        workspace._save_implementation_runs(continuity, "demo")

        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)
        resolved = controller.list_codex_work_requests("demo")[0]
        self.assertEqual(resolved.status, "COMPLETED")
        self.assertEqual(resolved.implementation_run_id, "controller-completed-run")

    def _write_verified_obsolete_continuity_fixture(
        self,
        *,
        worker_pid: int | None = None,
        output_text: str = "",
        evidence_requirement_id: str = "R1",
        include_completed_evidence: bool = True,
        terminal_status: str = "COMPLETED",
    ) -> tuple[WorkflowController, str]:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="verified-obsolete-continuity",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        log_root = storage.control_data_dir("demo") / "implementation_logs"
        log_root.mkdir(parents=True, exist_ok=True)
        output_path = log_root / "obsolete-last-message.txt"
        log_path = log_root / "obsolete.log"
        output_path.write_text(output_text, encoding="utf-8")
        log_path.write_text("", encoding="utf-8")
        workspace._save_implementation_runs(
            [
                {
                    "run_id": "obsolete-continuity",
                    "project_name": "demo",
                    "requirement_id": "R1",
                    "requirement_title": "Autonomous delivery",
                    "status": "NEEDS_INSPECTION",
                    "summary": "",
                    "error": "",
                    "created_at": "2026-10-10T09:00:00+00:00",
                    "finished_at": "",
                    "output_path": str(output_path),
                    "log_path": str(log_path),
                    "worker_pid": worker_pid,
                    "queue_request_id": request.request_id,
                    "controller_run_id": "obsolete-controller-run",
                    "executor_attempts": [
                        {"input_tokens": 0, "output_tokens": 0, "substantive_work_began": True}
                    ],
                    "events": [],
                }
            ],
            "demo",
        )
        storage.atomic_write_json(
            storage.control_data_dir("demo") / "interactive_runs.json",
            [
                {
                    "run_id": "replacement-run",
                    "requirement_id": "R1",
                    "status": terminal_status,
                    "completed_at": "2026-10-10T11:00:00+00:00",
                    "evidence": {"summary": "Replacement completed."},
                }
            ],
        )
        if include_completed_evidence:
            storage.append_history(
                "demo",
                {
                    "event_id": "replacement-evidence",
                    "event_type": "implementation_evidence_recorded",
                    "actor": "codex",
                    "run_id": "replacement-run",
                    "requirement_id": evidence_requirement_id,
                    "status": "COMPLETED",
                    "summary": "Replacement completed.",
                },
            )
        controller.resolve_codex_work_request(
            "demo", request.request_id, actor="codex", status=terminal_status,
            summary="Replacement completed.", implementation_run_id="replacement-run",
        )
        return controller, request.request_id

    def test_verified_completed_terminal_supersedes_obsolete_continuity_once(self) -> None:
        controller, request_id = self._write_verified_obsolete_continuity_fixture()

        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 1)
        run = workspace.list_implementation_runs("demo")[0]
        request = controller.list_codex_work_requests("demo")[0]
        self.assertEqual(run.status, "SUPERSEDED")
        self.assertEqual(request.status, "COMPLETED")
        self.assertEqual(request.implementation_run_id, "replacement-run")
        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)
        events = [
            item for item in controller.history("demo", limit=100)
            if item.get("event_type") == "managed_continuity_superseded"
            and item.get("request_id") == request_id
        ]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["replacement_run_id"], "replacement-run")

    def test_verified_supersession_is_concurrent_and_history_repair_safe(self) -> None:
        controller, request_id = self._write_verified_obsolete_continuity_fixture()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(
                pool.map(
                    lambda _: controller.reconcile_managed_implementation_terminals("demo"),
                    range(2),
                )
            )
        self.assertEqual(sorted(results), [0, 1])
        self.assertEqual(workspace.list_implementation_runs("demo")[0].status, "SUPERSEDED")
        events = [
            item for item in controller.history("demo", limit=100)
            if item.get("event_type") == "managed_continuity_superseded"
            and item.get("request_id") == request_id
        ]
        self.assertEqual(len(events), 1)

        history_path = self.root / "projects" / "demo" / "product" / "history.jsonl"
        retained = [
            line for line in history_path.read_text(encoding="utf-8").splitlines()
            if json.loads(line).get("event_type") != "managed_continuity_superseded"
        ]
        history_path.write_text("\n".join(retained) + "\n", encoding="utf-8")

        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)
        repaired = [
            item for item in controller.history("demo", limit=100)
            if item.get("event_type") == "managed_continuity_superseded"
            and item.get("request_id") == request_id
        ]
        self.assertEqual(len(repaired), 1)

    def test_obsolete_continuity_supersession_fails_closed_for_ambiguity(self) -> None:
        cases = (
            {"worker_pid": 321},
            {"output_text": "unmatched substantive output"},
            {"evidence_requirement_id": "R2"},
            {"include_completed_evidence": False},
            {"terminal_status": "FAILED"},
        )
        for index, overrides in enumerate(cases):
            with self.subTest(case=index):
                controller, _ = self._write_verified_obsolete_continuity_fixture(**overrides)
                self.assertEqual(
                    controller.reconcile_managed_implementation_terminals("demo"), 0
                )
                self.assertEqual(
                    workspace.list_implementation_runs("demo")[0].status,
                    "NEEDS_INSPECTION",
                )
                self.tearDown()
                self.setUp()

    def test_later_verified_terminal_delivery_supersedes_infrastructure_failure(self) -> None:
        self.write_canonical_project(
            requirement_status="DONE",
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: DONE\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            ),
        )
        controller = WorkflowController()
        obsolete_request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1",
            idempotency_key="obsolete-cross-request",
        )
        controller.claim_codex_work_request(
            "demo", obsolete_request.request_id, actor="codex"
        )
        controller.resolve_codex_work_request(
            "demo", obsolete_request.request_id, actor="codex", status="BLOCKED",
            summary="The original managed attempt stopped before execution.",
            implementation_run_id="obsolete-continuity",
        )
        log_root = storage.control_data_dir("demo") / "implementation_logs"
        log_root.mkdir(parents=True, exist_ok=True)
        log_path = log_root / "obsolete.log"
        log_path.write_text("pre-execution worker traceback", encoding="utf-8")
        workspace._save_implementation_runs(
            [
                {
                    "run_id": "obsolete-continuity",
                    "project_name": "demo",
                    "requirement_id": "R1",
                    "requirement_title": "Autonomous delivery",
                    "status": workspace.WORKER_INFRASTRUCTURE_FAILURE,
                    "summary": "",
                    "error": "",
                    "created_at": "2026-10-10T09:00:00+00:00",
                    "finished_at": "",
                    "output_path": str(log_root / "missing-last-message.txt"),
                    "log_path": str(log_path),
                    "worker_pid": 999999,
                    "queue_request_id": obsolete_request.request_id,
                    "controller_run_id": "",
                    "executor_attempts": [],
                    "safe_code": "WORKER_IDENTITY_UNVERIFIED",
                    "events": [],
                }
            ],
            "demo",
        )

        replacement_request = controller.create_codex_work_request(
            "demo", "Complete the remaining R1 work.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1",
            idempotency_key="replacement-cross-request",
        )
        controller.claim_codex_work_request(
            "demo", replacement_request.request_id, actor="codex"
        )
        storage.atomic_write_json(
            storage.control_data_dir("demo") / "interactive_runs.json",
            [
                {
                    "run_id": "replacement-run",
                    "requirement_id": "R1",
                    "status": "COMPLETED",
                    "completed_at": "2026-10-10T11:00:00+00:00",
                    "evidence": {"summary": "Replacement completed."},
                }
            ],
        )
        storage.append_history(
            "demo",
            {
                "event_id": "replacement-evidence",
                "event_type": "implementation_evidence_recorded",
                "actor": "codex",
                "run_id": "replacement-run",
                "requirement_id": "R1",
                "status": "COMPLETED",
                "completed_task_numbers": [1],
                "remaining_task_numbers": [],
                "summary": "Replacement completed.",
                "recorded_at": "2026-10-10T11:00:00+00:00",
            },
        )
        controller.resolve_codex_work_request(
            "demo", replacement_request.request_id, actor="codex", status="COMPLETED",
            summary="Replacement completed.", implementation_run_id="replacement-run",
        )

        with patch.object(service_module, "utc_now", return_value="2026-10-10T12:00:00+00:00"):
            self.assertEqual(
                controller.reconcile_managed_implementation_terminals("demo"), 1
            )
        reconciled = workspace.list_implementation_runs("demo")[0]
        requests = {
            item.request_id: item
            for item in controller.list_codex_work_requests("demo")
        }
        self.assertEqual(reconciled.status, "SUPERSEDED")
        self.assertEqual(reconciled.worker_pid, None)
        self.assertEqual(requests[obsolete_request.request_id].status, "BLOCKED")
        self.assertEqual(requests[replacement_request.request_id].status, "COMPLETED")
        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)
        events = [
            item for item in controller.history("demo", limit=100)
            if item.get("event_type") == "managed_continuity_superseded"
        ]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["replacement_run_id"], "replacement-run")
        self.assertEqual(
            events[0]["replacement_request_id"], replacement_request.request_id
        )

    def test_first_terminal_history_repairs_mutable_request_drift_once(self) -> None:
        self.write_canonical_project(requirement_status="DONE")
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Complete general work.", requested_by="test", source="unit",
            idempotency_key="first-terminal-history-repair",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        controller.resolve_codex_work_request(
            "demo", request.request_id, actor="codex", status="COMPLETED",
            summary="Original completion.", implementation_run_id="original-run",
        )
        request_store = storage.control_data_dir("demo") / "codex_work_requests.json"
        requests = json.loads(request_store.read_text(encoding="utf-8"))
        requests[0].update(
            {
                "status": "FAILED",
                "summary": "Later conflicting failure.",
                "implementation_run_id": "later-run",
            }
        )
        storage.atomic_write_json(request_store, requests)

        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 1)
        repaired = controller.list_codex_work_requests("demo")[0]
        self.assertEqual(repaired.status, "COMPLETED")
        self.assertEqual(repaired.summary, "Original completion.")
        self.assertEqual(repaired.implementation_run_id, "original-run")
        self.assertEqual(controller.reconcile_managed_implementation_terminals("demo"), 0)
        repairs = [
            item for item in controller.history("demo", limit=100)
            if item.get("event_type") == "codex_work_terminal_conflict_repaired"
        ]
        self.assertEqual(len(repairs), 1)

    def test_spawn_failure_retains_typed_bounded_recovery_without_controller_lease(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-spawn-failure",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")

        with patch.object(workspace.subprocess, "Popen", side_effect=OSError("spawn denied")):
            run = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )

        resolved = controller.list_codex_work_requests("demo")[0]
        self.assertEqual(run["status"], workspace.WORKER_INFRASTRUCTURE_FAILURE)
        self.assertEqual(run["safe_code"], "WORKER_STARTUP_TRANSIENT")
        self.assertEqual(run["startup_evidence"]["stage"], "binding")
        self.assertEqual(storage.load_json(storage.control_data_dir("demo") / "interactive_runs.json", []), [])
        self.assertEqual(resolved.status, "CLAIMED_BY_CODEX")
        self.assertEqual(resolved.implementation_run_id, run["run_id"])
        self.assertNotIn("lease", resolved.summary.lower())

    def test_claim_remains_managed_only_when_bound_continuity_failed_early(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Deliver continuity\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\n"
                "Goal:\nDeliver the approved continuity path.\n"
            )
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo", "Implement R1.", requested_by="test", source="unit",
            requested_role="engineer", requirement_id="R1", request_kind="implementation",
            payload={"task_numbers": [1]}, idempotency_key="managed-failed-owner",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        process = SimpleNamespace(pid=321, terminate=unittest.mock.Mock())
        with patch.object(workspace.subprocess, "Popen", return_value=process):
            run = controller.register_managed_implementation_handoff(
                "demo", request.request_id, actor="codex"
            )
        workspace.update_implementation_run(
            run["run_id"], status="FAILED", finished_at=datetime.now(timezone.utc).isoformat(),
            expected_attempt_id=run["attempt_id"], expected_statuses=("QUEUED",),
        )

        with self.assertRaisesRegex(RuntimeError, "owned by an active managed continuity run"):
            controller.claim_implementation("demo", "R1", executor="codex")

    def test_requirement_approval_queues_implementation_without_task_approval(self) -> None:
        self.write_canonical_project()
        task = PMTaskChange(
            task_number=1,
            title="Implement automatic delivery",
            requirement_ids=["R1"],
            goal="Continue after requirement approval.",
            requirements=["Create one durable implementation request."],
            constraints=["Do not invoke an API model."],
            validation=["The request is READY_FOR_CODEX."],
        )
        controller = WorkflowController()
        proposal = controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(tasks=[task]),
            actor="pm",
            source="unit",
            idempotency_key="r1-requirement",
        )

        controller.approve_pm_proposal(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
            actor="director",
            source="unit",
        )

        requests = controller.list_codex_work_requests("demo", statuses=("READY_FOR_CODEX",))
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].request_kind, "implementation")
        self.assertEqual(requests[0].payload["task_numbers"], [1])

    def test_one_requirement_approval_can_create_the_sole_active_requirement(self) -> None:
        product = self.root / "projects" / "demo" / "product"
        (product / "requirements.md").write_text(
            "# Product Requirements\n\n## Active Requirements\n\n"
            "Add active requirements here.\n\n---\n\n"
            "## Backlog (Not yet prioritised)\n\nAdd backlog requirements here.\n\n---\n\n"
            "## Rules\n\nOnly one requirement may be IN_PROGRESS.\n",
            encoding="utf-8",
        )
        (product / "tasks.md").write_text("# Tasks\n", encoding="utf-8")
        controller = WorkflowController()
        decision = self.requirement_update_decision().model_copy(
            update={
                "requirement_changes": [
                    PMRequirementChange(
                        action="create",
                        requirement_id="R1",
                        title="Autonomous delivery",
                        status="IN_PROGRESS",
                        priority="HIGH",
                        effort="M",
                        description="Approved requirement starts as the sole active item.",
                    )
                ]
            }
        )
        proposal = controller.submit_pm_proposal(
            "demo", decision, actor="pm", source="unit", idempotency_key="new-active"
        )

        controller.approve_pm_proposal(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
            actor="director",
            source="unit",
        )

        self.assertEqual(load_requirement_document("demo").active_requirements[0].status, "IN_PROGRESS")
        request = controller.list_codex_work_requests("demo", statuses=("READY_FOR_CODEX",))[0]
        self.assertEqual(request.request_kind, "pm_decision")

    def test_one_requirement_approval_can_activate_an_existing_backlog_requirement(self) -> None:
        self.write_canonical_project(requirement_status="BACKLOG")
        controller = WorkflowController()
        proposal = controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(),
            actor="pm",
            source="unit",
            idempotency_key="backlog-active",
        )

        fallback = controller.render_pm_proposal_chat_fallback(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
        )
        self.assertIn("- Action: update", fallback["markdown"])
        self.assertIn("- Status: IN_PROGRESS", fallback["markdown"])

        controller.approve_pm_proposal(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
            actor="director",
            source="unit",
        )

        requirement = load_requirement_document("demo").active_requirements[0]
        self.assertEqual(requirement.id, "R1")
        self.assertEqual(requirement.status, "IN_PROGRESS")
        requests = controller.list_codex_work_requests("demo", statuses=("READY_FOR_CODEX",))
        self.assertEqual(len(requests), 1)
        self.assertEqual(requests[0].request_kind, "pm_decision")
        self.assertEqual(requests[0].payload["authorization_proposal_id"], proposal["proposal_id"])

    def test_backlog_activation_still_rejects_a_second_active_requirement(self) -> None:
        product = self.root / "projects" / "demo" / "product"
        (product / "requirements.md").write_text(
            "# Product Requirements\n\n## Active Requirements\n\n"
            "### R2 — Existing active work\n\nStatus: IN_PROGRESS\nPriority: HIGH\nEffort: M\n"
            "Description:\nExisting active scope.\n\n---\n\n"
            "## Backlog (Not yet prioritised)\n\n"
            "### R1 — Autonomous delivery\n\nStatus: BACKLOG\nPriority: HIGH\nEffort: M\n"
            "Description:\nApproved backlog scope.\n\n---\n\n"
            "## Rules\n\nOnly one requirement may be IN_PROGRESS.\n",
            encoding="utf-8",
        )
        controller = WorkflowController()

        with self.assertRaisesRegex(ValueError, "only one requirement IN_PROGRESS"):
            controller.submit_pm_proposal(
                "demo",
                self.requirement_update_decision(),
                actor="pm",
                source="unit",
                idempotency_key="backlog-conflict",
            )

    def test_authorized_derived_task_plan_auto_applies_and_queues_delivery(self) -> None:
        self.write_canonical_project()
        controller = WorkflowController()
        requirement = controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(),
            actor="pm",
            source="unit",
            idempotency_key="r1-no-tasks",
        )
        controller.approve_pm_proposal(
            "demo",
            requirement["proposal_id"],
            requirement["proposal_revision"],
            actor="director",
            source="unit",
        )
        planning = controller.list_codex_work_requests("demo", statuses=("READY_FOR_CODEX",))[0]
        self.assertEqual(planning.request_kind, "pm_decision")
        controller.claim_codex_work_request("demo", planning.request_id, actor="codex")
        payload = PMWorkRequestPayload.model_validate(planning.payload)
        decision = PMDecisionEnvelope(
            project_name="demo",
            mode="task_plan",
            status="READY_FOR_APPROVAL",
            next_action="plan_tasks",
            assistant_message="The bounded plan is ready.",
            work_request=payload,
            task_changes=[
                PMTaskChange(
                    task_number=1,
                    title="Deliver the approved requirement",
                    requirement_ids=["R1"],
                    goal="Implement R1.",
                    requirements=["Preserve the approved scope."],
                    constraints=["No API billing."],
                    validation=["Tests pass."],
                )
            ],
            approval_summary="Derived Task 1 from approved R1.",
        )

        applied = controller.submit_pm_proposal(
            "demo",
            decision,
            actor="pm",
            source="unit",
            origin_request_id=planning.request_id,
            idempotency_key="r1-derived-plan",
        )

        self.assertEqual(applied["status"], "AUTO_APPLIED")
        self.assertEqual(load_task_document("demo").tasks[0].number, 1)
        implementation = [
            item
            for item in controller.list_codex_work_requests("demo", statuses=("READY_FOR_CODEX",))
            if item.request_kind == "implementation"
        ]
        self.assertEqual(len(implementation), 1)

    def test_chat_fallback_renders_exact_pending_revision(self) -> None:
        self.write_canonical_project()
        controller = WorkflowController()
        proposal = controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(),
            actor="pm",
            source="unit",
            idempotency_key="chat-fallback",
        )

        fallback = controller.render_pm_proposal_chat_fallback(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
        )

        self.assertIn("Autonomous delivery", fallback["markdown"])
        self.assertIn(proposal["proposal_id"], fallback["markdown"])
        self.assertIn("Retained safety gates", fallback["markdown"])
        self.assertEqual(len(fallback["sealed_payload_sha256"]), 64)

    def test_completed_evidence_reconciles_tasks_requirement_and_stale_terminal_tasks(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Implement automatic delivery\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nImplement it.\n"
            )
        )
        controller = WorkflowController()
        proposal = controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(),
            actor="pm",
            source="unit",
            idempotency_key="completion-auth",
        )
        controller.approve_pm_proposal(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
            actor="director",
            source="unit",
        )
        packet = controller.claim_implementation("demo", "R1", executor="codex")

        controller.record_implementation_evidence(
            "demo",
            packet.run_id,
            packet.lease_token,
            summary="Implemented and verified all linked tasks.",
            files_changed=["src/controller.py"],
            tests=["unit: passed"],
        )

        requirement = load_requirement_document("demo").active_requirements[0]
        task = load_task_document("demo").tasks[0]
        self.assertEqual(requirement.status, "DONE")
        self.assertEqual(task.status, "DONE")

    def test_partial_blocked_evidence_reconciles_only_typed_tasks_and_surfaces_blocker(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Local contract\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nImplement it.\n\n"
                "## Task 2: Deterministic manifest\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nImplement it.\n\n"
                "## Task 3: Paid validation\n\n"
                "Type: Validation Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nRun it.\n"
            )
        )
        controller = WorkflowController()
        packet = controller.claim_implementation("demo", "R1", executor="codex")
        product = self.root / "projects" / "demo" / "product"

        result = controller.record_implementation_evidence(
            "demo",
            packet.run_id,
            packet.lease_token,
            summary="Local preparation is complete; paid validation remains.",
            files_changed=["src/controller.py"],
            tests=["unit: passed"],
            status="BLOCKED",
            completed_task_numbers=[1, 2],
            blocking_boundary="api_billing",
            blocking_reason="A new exact paid-batch authorization is required.",
            source_requirements_sha256=storage.sha256_file(product / "requirements.md"),
            source_tasks_sha256=storage.sha256_file(product / "tasks.md"),
        )

        tasks = {item.number: item for item in load_task_document("demo").tasks}
        requirement = load_requirement_document("demo").active_requirements[0]
        self.assertEqual(tasks[1].status, "DONE")
        self.assertEqual(tasks[2].status, "DONE")
        self.assertEqual(tasks[3].status, "TODO")
        self.assertEqual(requirement.status, "IN_PROGRESS")
        self.assertEqual(result["evidence"]["completed_task_numbers"], [1, 2])
        self.assertEqual(result["evidence"]["remaining_task_numbers"], [3])

        decision = controller.next_action("demo")
        self.assertEqual(decision.next_role, "Product Director")
        self.assertIn("api billing blocker", decision.next_action)
        self.assertIn("Remaining tasks: 3", decision.why)

    def test_partial_evidence_rejects_unlinked_tasks_and_stale_source_state(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Linked task\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nImplement it.\n"
            )
        )
        controller = WorkflowController()
        packet = controller.claim_implementation("demo", "R1", executor="codex")
        product = self.root / "projects" / "demo" / "product"
        requirement_hash = storage.sha256_file(product / "requirements.md")
        task_hash = storage.sha256_file(product / "tasks.md")

        with self.assertRaisesRegex(ValueError, "unlinked tasks"):
            controller.record_implementation_evidence(
                "demo",
                packet.run_id,
                packet.lease_token,
                summary="Not valid.",
                files_changed=[],
                tests=[],
                status="BLOCKED",
                completed_task_numbers=[99],
                blocking_boundary="technical",
                blocking_reason="Test.",
                source_requirements_sha256=requirement_hash,
                source_tasks_sha256=task_hash,
            )

        (product / "tasks.md").write_text(
            (product / "tasks.md").read_text(encoding="utf-8") + "\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "Task source state changed"):
            controller.record_implementation_evidence(
                "demo",
                packet.run_id,
                packet.lease_token,
                summary="Stale.",
                files_changed=[],
                tests=[],
                status="BLOCKED",
                completed_task_numbers=[1],
                blocking_boundary="technical",
                blocking_reason="Test.",
                source_requirements_sha256=requirement_hash,
                source_tasks_sha256=task_hash,
            )

    def test_autonomous_progress_reports_blocked_run_and_requires_new_retry_identity(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Paid validation\n\n"
                "Type: Validation Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nRun it.\n"
            )
        )
        controller = WorkflowController()
        proposal = controller.submit_pm_proposal(
            "demo",
            self.requirement_update_decision(),
            actor="pm",
            source="unit",
            idempotency_key="retry-auth",
        )
        controller.approve_pm_proposal(
            "demo",
            proposal["proposal_id"],
            proposal["proposal_revision"],
            actor="director",
            source="unit",
        )
        queued = controller.list_codex_work_requests(
            "demo",
            statuses=("READY_FOR_CODEX",),
        )
        self.assertEqual(len(queued), 1)
        controller.claim_codex_work_request("demo", queued[0].request_id, actor="codex")
        packet = controller.claim_implementation("demo", "R1", executor="codex")
        controller.record_implementation_evidence(
            "demo",
            packet.run_id,
            packet.lease_token,
            summary="Paid validation is waiting.",
            files_changed=[],
            tests=[],
            status="BLOCKED",
            blocking_boundary="api_billing",
            blocking_reason="Approve one exact retry batch.",
        )
        controller.resolve_codex_work_request(
            "demo",
            queued[0].request_id,
            actor="codex",
            status="BLOCKED",
            summary="Approve one exact retry batch.",
            implementation_run_id=packet.run_id,
        )

        blocked = controller.ensure_autonomous_progress("demo", requirement_id="R1")
        self.assertEqual(blocked["state"], "BLOCKED")
        self.assertEqual(blocked["blocking_boundary"], "api_billing")
        with self.assertRaisesRegex(ValueError, "both a new retry identity"):
            controller.ensure_autonomous_progress(
                "demo",
                requirement_id="R1",
                retry_identity="retry-2",
            )
        retried = controller.ensure_autonomous_progress(
            "demo",
            requirement_id="R1",
            retry_identity="retry-2",
            retry_authorization_id="external-approval-2",
        )
        self.assertEqual(retried["state"], "QUEUED_FOR_CODEX")
        self.assertEqual(retried["request"]["payload"]["retry_identity"], "retry-2")
        self.assertEqual(
            retried["request"]["payload"]["retry_authorization_id"],
            "external-approval-2",
        )

    def test_completed_specialist_request_satisfies_structural_gate(self) -> None:
        self.write_canonical_project(
            tasks=(
                "\n## Task 1: Runtime boundary\n\n"
                "Type: Feature Task\nStatus: TODO\nRequirement: R1\n\nGoal:\nImplement it.\n"
            )
        )
        requirements = self.root / "projects" / "demo" / "product" / "requirements.md"
        requirements.write_text(
            requirements.read_text(encoding="utf-8").replace(
                "Delivery stops after approval.",
                "A new background runtime changes the orchestration boundary.",
            ),
            encoding="utf-8",
        )
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo",
            "Review the runtime boundary.",
            requested_by="controller",
            source="unit",
            requested_role="architect",
            requirement_id="R1",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        controller.resolve_codex_work_request(
            "demo",
            request.request_id,
            actor="codex",
            status="COMPLETED",
            summary="Architecture is bounded.",
        )

        decision = controller.next_action("demo")
        self.assertEqual(decision.next_role, "Engineer")
        self.assertIn("already satisfied", decision.why)

    def test_codex_work_request_rejects_unknown_role(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unsupported Codex role"):
            WorkflowController().create_codex_work_request(
                "demo",
                "Do something",
                requested_by="test",
                source="unit",
                requested_role="unbounded_super_agent",
            )

    def test_next_action_surfaces_managed_inspection_before_claimed_queue_item(self) -> None:
        self.write_canonical_project()
        controller = WorkflowController()
        request = controller.create_codex_work_request(
            "demo",
            "Implement R1.",
            requested_by="test",
            source="unit",
            requested_role="engineer",
            requirement_id="R1",
        )
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        inspection = SimpleNamespace(
            run_id="managed-run-1",
            project_name="demo",
            requirement_id="R1",
            status=workspace.NEEDS_INSPECTION,
            created_at="2026-09-24T08:00:00+00:00",
            safe_category="pre_execution_retry_exhausted",
            safe_code="PRE_EXECUTION_RETRY_EXHAUSTED",
        )

        with patch.object(workspace, "list_implementation_runs", return_value=[inspection]):
            decision = controller.next_action("demo")

        self.assertEqual(decision.next_role, "Engineer")
        self.assertIn("managed-run-1", decision.next_action)
        self.assertIn("must not be reported as actively implementing", decision.why)
        self.assertEqual(decision.context["safe_code"], "PRE_EXECUTION_RETRY_EXHAUSTED")

    def test_os_learning_diagnosis_request_is_read_only_typed_and_idempotent(self) -> None:
        controller = WorkflowController()
        payload = {
            "signal_id": "signal-1",
            "capability_id": "pm.task_plan",
            "cadence": "fast",
            "read_only": True,
            "namespace": "operational",
        }
        first = controller.create_codex_work_request(
            "demo",
            "Diagnose signal-1 using bounded system-learning evidence.",
            requested_by="deterministic-system-learning",
            source="unit",
            requested_role="os_learning_agent",
            idempotency_key="diagnosis:signal-1",
            request_kind="os_learning_diagnosis",
            payload=payload,
        )
        second = controller.create_codex_work_request(
            "demo",
            "Diagnose signal-1 using bounded system-learning evidence.",
            requested_by="deterministic-system-learning",
            source="unit",
            requested_role="os_learning_agent",
            idempotency_key="diagnosis:signal-1",
            request_kind="os_learning_diagnosis",
            payload=payload,
        )
        self.assertEqual(first.request_id, second.request_id)
        self.assertEqual(controller.next_action("demo").next_role, "OS Learning Agent")
        with self.assertRaisesRegex(ValueError, "read-only boundary"):
            controller.create_codex_work_request(
                "demo",
                "Unsafe diagnosis.",
                requested_by="test",
                source="unit",
                requested_role="os_learning_agent",
                request_kind="os_learning_diagnosis",
                payload=payload | {"read_only": False},
            )

    @staticmethod
    def learning_signal(signal_id: str, *, priority: float = 4.0) -> EfficiencySignal:
        return EfficiencySignal(
            signal_id=signal_id,
            project="demo",
            role="PM",
            workflow_mode="task_plan",
            capability_id="pm.task_plan",
            cadence="fast",
            metric="input_tokens",
            baseline_window="baseline",
            comparison_window="comparison",
            observed_change="+40%",
            magnitude=0.4,
            confidence="medium",
            potential_impact="Material input growth",
            impact=4,
            frequency=2,
            estimated_effort=1,
            risk=1,
            priority=priority,
            created_at="2026-08-30T12:00:00+00:00",
        )

    @staticmethod
    def learning_diagnosis(signal_id: str, diagnosis_id: str) -> OSLearningDiagnosis:
        hypothesis = CausalHypothesis(
            explanation="Broad context increased input size.",
            supporting_evidence=["Measured context contribution grew."],
            counter_evidence=["Quality remained stable."],
            confidence="medium",
        )
        return OSLearningDiagnosis(
            diagnosis_id=diagnosis_id,
            signal_id=signal_id,
            observation="Input size increased materially.",
            severity="medium",
            hypotheses=[hypothesis],
            primary_hypothesis=hypothesis.explanation,
            proposed_experiment=ProposedExperiment(
                intervention="Use a bounded context packet.",
                baseline="Current context assembly.",
                candidate="Bounded context assembly.",
                expected_effect="Reduce measured context by 20%.",
                success_threshold="At least 20% reduction.",
                quality_guardrails=["No material quality regression."],
                safety_guardrails=["Preserve approval boundaries."],
                minimum_evidence="Five successful runs per window.",
                falsification_condition="Reduction is below 20% or quality regresses.",
            ),
            change_risk="medium",
            recommended_next_role="Engineer",
            related_prior_learning=[],
            observations_are_separate_from_inferences=True,
        )

    def test_diagnosis_priority_completion_routing_and_dismissal_are_governed(self) -> None:
        self.write_canonical_project(requirement_status="DONE")
        controller = WorkflowController()
        store = SystemLearningStore("demo")
        low = store.save_signal(self.learning_signal("signal-low", priority=2))
        high = store.save_signal(self.learning_signal("signal-high", priority=8))
        low_request = store.queue_diagnosis(low)
        high_request = store.queue_diagnosis(high)

        decision = controller.next_action("demo")
        self.assertEqual(decision.next_role, "OS Learning Agent")
        self.assertEqual(decision.context["request_id"], high_request.request_id)
        self.assertEqual(decision.context["signal_id"], "signal-high")
        self.assertEqual(
            controller.next_action("demo").context["request_id"], high_request.request_id
        )

        controller.claim_codex_work_request("demo", high_request.request_id, actor="codex")
        diagnosis = store.save_diagnosis(self.learning_diagnosis("signal-high", "diagnosis-high"))
        with self.assertRaisesRegex(ValueError, "does not belong"):
            wrong = store.save_diagnosis(self.learning_diagnosis("signal-low", "diagnosis-low"))
            controller.resolve_codex_work_request(
                "demo", high_request.request_id, actor="codex", status="COMPLETED",
                summary="Wrong diagnosis.", diagnosis_id=wrong.diagnosis_id,
            )
        resolved = controller.resolve_codex_work_request(
            "demo", high_request.request_id, actor="codex", status="COMPLETED",
            summary="Structured diagnosis completed.", diagnosis_id=diagnosis.diagnosis_id,
        )
        self.assertEqual(resolved.recommended_next_role, "Architect")
        self.assertEqual(resolved.change_risk, "medium")

        with self.assertRaisesRegex(ValueError, "summary must not be empty"):
            controller.resolve_codex_work_request(
                "demo", low_request.request_id, actor="codex", status="DISMISSED", summary=""
            )
        dismissed = controller.resolve_codex_work_request(
            "demo", low_request.request_id, actor="product-director", status="DISMISSED",
            summary="Low impact and superseded by the higher-priority immutable signal.",
        )
        self.assertEqual(dismissed.status, "DISMISSED")
        self.assertEqual(store.signal("signal-low").status, "dismissed")
        dismissed_signal = store.signal("signal-low")
        self.assertEqual(store.queue_diagnosis(dismissed_signal).request_id, low_request.request_id)
        self.assertEqual(store.queue_diagnosis(dismissed_signal).status, "DISMISSED")

        routed = controller.next_action("demo")
        self.assertEqual(routed.next_role, "Architect")
        self.assertEqual(routed.context["diagnosis_id"], "diagnosis-high")
        self.assertNotEqual(routed.next_role, "Engineer")

    def terminal_diagnosis_request(self, *, resolve_signal=True):
        self.write_canonical_project(requirement_status="DONE")
        controller = WorkflowController()
        store = SystemLearningStore("demo")
        signal = store.save_signal(self.learning_signal("signal-terminal"))
        request = store.queue_diagnosis(signal)
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        diagnosis = store.save_diagnosis(self.learning_diagnosis(signal.signal_id, "diagnosis-terminal"))
        controller.resolve_codex_work_request(
            "demo", request.request_id, actor="codex", status="COMPLETED",
            summary="Diagnosis completed.", diagnosis_id=diagnosis.diagnosis_id,
        )
        for status in (("experimenting", "resolved") if resolve_signal else ()):
            signal = store.save_signal(store.signal(signal.signal_id).model_copy(update={"status": status}))
        return controller, store, request

    def test_typed_review_is_unique_under_concurrency_and_not_repeated(self):
        controller, _, origin = self.terminal_diagnosis_request(resolve_signal=False)
        def create(index):
            return controller.create_codex_work_request(
                "demo", "Review exact diagnosis.", requested_by="test", source="unit",
                requested_role="architect", diagnosis_request_id=origin.request_id,
                idempotency_key=f"different-key-{index}",
            )
        with ThreadPoolExecutor(max_workers=5) as pool:
            reviews = list(pool.map(create, range(10)))
        self.assertEqual(len({r.request_id for r in reviews}), 1)
        review = reviews[0]
        self.assertEqual(controller.next_action("demo").next_role, "Architect")
        controller.claim_codex_work_request("demo", review.request_id, actor="codex")
        controller.resolve_codex_work_request(
            "demo", review.request_id, actor="codex", status="COMPLETED", summary="Review completed.",
        )
        self.assertEqual(controller.next_action("demo").next_role, "PM")
        self.assertEqual(create(12).request_id, review.request_id)
        self.assertEqual(len(controller.list_codex_work_requests("demo")), 2)

    def test_queued_review_becomes_non_actionable_when_signal_resolves(self):
        controller, store, origin = self.terminal_diagnosis_request(resolve_signal=False)
        review = controller.create_codex_work_request(
            "demo", "Review", requested_by="test", source="unit", requested_role="architect",
            diagnosis_request_id=origin.request_id,
        )
        for status in ("experimenting", "resolved"):
            store.save_signal(store.signal("signal-terminal").model_copy(update={"status": status}))
        self.assertEqual(controller.next_action("demo").next_role, "None")
        with self.assertRaisesRegex(ValueError, "consumed"):
            controller.claim_codex_work_request("demo", review.request_id, actor="codex")
        self.assertEqual(controller.list_codex_work_requests("demo")[0].status, "READY_FOR_CODEX")

    def test_review_creation_rejects_terminal_origin_and_wrong_role(self):
        controller, _, origin = self.terminal_diagnosis_request()
        with self.assertRaisesRegex(ValueError, "consumed"):
            controller.create_codex_work_request(
                "demo", "Review", requested_by="test", source="unit",
                requested_role="architect", diagnosis_request_id=origin.request_id,
            )
        with self.assertRaisesRegex(ValueError, "role"):
            controller.create_codex_work_request(
                "demo", "Review", requested_by="test", source="unit",
                requested_role="engineer", diagnosis_request_id=origin.request_id,
            )

    def test_terminal_diagnosis_projection_is_concurrent_read_only_and_idle(self):
        controller, store, request = self.terminal_diagnosis_request()
        before = {p: p.read_bytes() for p in self.root.rglob("*.json*")}
        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(lambda _: controller.next_action("demo"), range(12)))
        self.assertTrue(all(x.next_role == "None" for x in results))
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content, str(path))
        self.assertEqual(len(controller.list_codex_work_requests("demo")), 1)
        self.assertEqual(store.signal("signal-terminal").status, "resolved")

    def test_terminal_projection_does_not_hide_active_requirement(self):
        controller, _, _ = self.terminal_diagnosis_request()
        self.write_canonical_project(requirement_status="IN_PROGRESS")
        decision = controller.next_action("demo")
        self.assertIn("R1", decision.next_action)
        self.assertNotIn("diagnosis-terminal", decision.next_action)

    def test_terminal_projection_reports_backlog_without_activation(self):
        controller, _, _ = self.terminal_diagnosis_request()
        self.write_canonical_project(requirement_status="BACKLOG")
        decision = controller.next_action("demo")
        self.assertEqual(decision.next_role, "None")
        self.assertIn("backlog", decision.why)
        self.assertEqual(load_requirement_document("demo").all_requirements[0].status, "BACKLOG")

    def test_terminal_projection_missing_link_requires_inspection_without_replay(self):
        controller, store, request = self.terminal_diagnosis_request()
        # Simulate a lost store, not a fabricated completion record.
        store._path("diagnoses").unlink()
        decision = controller.next_action("demo")
        self.assertEqual(decision.context["lineage_outcome"], "ambiguous")
        self.assertEqual(decision.next_role, "Product Director")
        self.assertEqual(len(controller.list_codex_work_requests("demo")), 1)

    def test_qualified_audit_seed_queues_and_resolves_insufficient_evidence(self) -> None:
        self.write_canonical_project(requirement_status="DONE")
        controller = WorkflowController()
        store = SystemLearningStore("demo")
        store.seed_context_audit_opportunities()
        store.qualify_audit_seed(
            "S7", attributable_evidence_refs=["run-session-1"], frequency=1,
        )
        request = store.queue_audit_seed_diagnosis("S7")
        duplicate = store.queue_audit_seed_diagnosis("S7")
        self.assertEqual(request.request_id, duplicate.request_id)
        self.assertEqual(request.payload["opportunity_provenance"], "audit_seed")
        self.assertEqual(request.payload["evidence_refs"], ["run-session-1"])
        controller.claim_codex_work_request("demo", request.request_id, actor="codex")
        diagnosis = store.save_diagnosis(OSLearningDiagnosis(
            diagnosis_id="diagnosis-seed-s7",
            signal_id="S7",
            opportunity_provenance="audit_seed",
            diagnosis_outcome="insufficient_evidence",
            observation="Session age is not attributable in the selected evidence.",
            severity="low",
            change_risk="medium",
            recommended_next_role="Architect",
            prior_learning_search_performed=True,
            supporting_evidence=["The selected run has no attributable session-age metric."],
            observations_are_separate_from_inferences=True,
        ))
        resolved = controller.resolve_codex_work_request(
            "demo", request.request_id, actor="codex", status="COMPLETED",
            summary="Evidence is insufficient for a falsifiable session-age experiment.",
            diagnosis_id=diagnosis.diagnosis_id,
        )
        self.assertEqual(resolved.recommended_next_role, "Architect")
        self.assertEqual(store.audit_seed("S7").status, "insufficient_evidence")

    def test_legacy_codex_work_requests_load_with_structured_defaults(self) -> None:
        legacy = WorkflowController()._codex_work_request_from_dict(
            {
                "request_id": "legacy-1",
                "project_name": "demo",
                "task": "Legacy task",
                "requested_role": "engineer",
                "status": "READY_FOR_CODEX",
                "requested_by": "test",
                "source": "unit",
                "created_at": "2026-07-18T00:00:00+00:00",
            }
        )
        self.assertEqual(legacy.request_kind, "general")
        self.assertEqual(legacy.payload, {})
        self.assertEqual(legacy.result_proposal_id, "")
        self.assertEqual(legacy.result_proposal_revision, 0)

    def test_pre_project_discovery_is_resumable_exact_and_api_dormant(self) -> None:
        controller = WorkflowController()
        session = controller.start_project_discovery(
            {
                "project_name": "client-intake",
                "display_name": "Client Intake",
                "repository_destination": "standalone",
                "visibility": "private",
                "ownership": "client",
                "organisation_or_client_boundary": "Example Client",
            }
        )
        self.assertEqual(session["execution_backend"], "codex_native")
        self.assertEqual(session["foundation"]["project_objectives"]["provenance"], "missing")

        values = {
            "project_objectives": "Reduce enquiry handling time.",
            "target_audience": "Small professional-services teams.",
            "business_goal": "Increase qualified enquiries.",
            "scope": "Include intake and triage; exclude billing.",
            "constraints": "Private, accessible, and mobile-ready.",
            "priority_journeys": "A prospect submits and an operator triages an enquiry.",
            "success_metrics": "Reduce median handling time by 30% in eight weeks.",
        }
        for field, value in values.items():
            session = controller.update_project_discovery_field(
                session["session_id"],
                field,
                value=value,
            )
        resumed = controller.get_project_discovery(session["session_id"])
        self.assertEqual(resumed["foundation"]["success_metrics"]["provenance"], "user_provided")

        prepared = controller.prepare_pre_project_proposal(session["session_id"])
        proposal = prepared["proposal"]
        with self.assertRaisesRegex(ValueError, "seal"):
            controller.approve_pre_project_proposal(
                session["session_id"], exact_seal="wrong", actor="product-director"
            )
        approved = controller.approve_pre_project_proposal(
            session["session_id"],
            exact_seal=proposal["seal"],
            actor="product-director",
        )
        self.assertEqual(approved["status"], "APPROVED")
        self.assertEqual(approved["proposal"]["resolved_by"], "product-director")


if __name__ == "__main__":
    unittest.main()
