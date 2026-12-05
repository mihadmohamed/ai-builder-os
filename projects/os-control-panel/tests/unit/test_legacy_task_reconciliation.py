from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import control_plane.service as service_module
import control_plane.storage as storage
from codex_bridge import server as bridge_server
from control_plane import WorkflowController
from control_plane.storage import append_history
from tools.project_registry import ProjectLocation, register_project
from workspace import (
    TERMINAL_TASK_STATUSES,
    load_task_document,
    parse_tasks,
    save_task_document,
)


LEGACY_TASKS = """# Tasks — Synthetic legacy project

## Task 0: Run validation suite

Status: TODO
Requirement: R0

Goal:
Verify the current project state using the available validation mechanism.

Requirements:
- Run the project validation suite
- Report pass/fail clearly
- Highlight missing fixtures or tooling gaps if validation is not yet ready

Validation:
- Use the project-local deterministic validation runner
- Report whether the validation path itself is missing or incomplete

Output:
- Summary of results
- Any gaps that block reliable validation

## Task 1: Deliver the real product

Type: Feature Task
Status: DONE
Requirement: R1

Goal:
Deliver the product without relying on Task 0.
"""


def requirements_text(status: str = "DONE", *, include_r0: bool = False) -> str:
    r0 = (
        "### R0 — Known zero requirement\n\n"
        "Status: DONE\nPriority: LOW\nEffort: S\nDescription:\nKnown link.\n\n"
        if include_r0
        else ""
    )
    return (
        "# Product Requirements\n\n"
        "## Active Requirements\n\n"
        f"{r0}"
        "### R1 — Delivered product\n\n"
        f"Status: {status}\n"
        "Priority: HIGH\nEffort: S\nDescription:\nDelivered.\n\n"
        "---\n\n## Backlog (Not yet prioritised)\n\nNone.\n\n"
        "---\n\n## Rules\n\nOnly governed changes are allowed.\n"
    )


class LegacyTaskZeroReconciliationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.project = self.root / "projects" / "demo"
        product = self.project / "product"
        product.mkdir(parents=True)
        (product / "requirements.md").write_text(requirements_text(), encoding="utf-8")
        (product / "tasks.md").write_text(LEGACY_TASKS, encoding="utf-8")
        (self.project / "memory.md").write_text("# Memory\n", encoding="utf-8")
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
                project_id="legacy-task-zero-demo",
                name="demo",
                display_name="Demo",
                mode="attached_repository",
                workspace_path=self.project,
                visibility="private",
                ownership="self",
                repository="owner/demo",
            )
        )
        self.repo_patch = patch.object(storage, "REPO_ROOT", self.root)
        self.repo_patch.start()
        append_history(
            "demo",
            {
                "event_id": "completed-r1-evidence",
                "event_type": "implementation_evidence_recorded",
                "actor": "codex",
                "requirement_id": "R1",
                "status": "COMPLETED",
                "summary": "R1 delivery and validation completed.",
                "tests": ["synthetic validation passed"],
            },
        )

    def tearDown(self) -> None:
        self.repo_patch.stop()
        self.environment_patch.stop()
        self.temporary.cleanup()

    def _reconcile(self, **overrides: object) -> dict[str, object]:
        controller = WorkflowController()
        inspection = controller.inspect_legacy_task_zero("demo")
        values: dict[str, object] = {
            "task_identity_sha256": inspection["task_identity_sha256"],
            "reason": "The completed R1 delivery supersedes the obsolete scaffold validation task.",
            "evidence_event_ids": ["completed-r1-evidence"],
            "source_requirements_sha256": inspection["requirements_sha256"],
            "source_tasks_sha256": inspection["tasks_sha256"],
            "idempotency_key": "legacy-task-zero-demo-v1",
        }
        values.update(overrides)
        descriptor = controller.describe_legacy_task_zero_reconciliation(
            "demo",
            **values,  # type: ignore[arg-type]
        )
        values["expected_authorization_seal"] = descriptor["sealed_payload_sha256"]
        return controller.reconcile_legacy_task_zero("demo", **values)  # type: ignore[arg-type]

    def test_legacy_missing_type_round_trips_without_inserting_type(self) -> None:
        path = self.project / "product" / "tasks.md"
        document = load_task_document("demo")
        task = document.tasks[0]
        self.assertEqual(task.number, 0)
        self.assertEqual(task.task_type, "Validation Task")
        self.assertFalse(task.task_type_explicit)

        save_task_document("demo", document)
        rendered = path.read_text(encoding="utf-8")
        task_zero_section = rendered.split("## Task 1:", 1)[0]
        self.assertNotIn("Type:", task_zero_section)
        self.assertIn("## Task 0: Run validation suite", rendered)
        self.assertIn("## Task 1: Deliver the real product", rendered)

    def test_reconciliation_preserves_record_routes_idle_and_replays_idempotently(self) -> None:
        controller = WorkflowController()
        tasks_path = self.project / "product" / "tasks.md"
        before_text = tasks_path.read_text(encoding="utf-8")
        before = load_task_document("demo").tasks[0]
        inspection = controller.inspect_legacy_task_zero("demo")
        self.assertEqual(inspection["state"], "ELIGIBLE")
        self.assertEqual(
            [item["event_id"] for item in inspection["evidence_candidates"]],
            ["completed-r1-evidence"],
        )
        self.assertEqual(controller.next_action("demo").next_role, "Engineer")
        before_projection = [
            task
            for task in parse_tasks(tasks_path)
            if task["status"].strip().upper() not in TERMINAL_TASK_STATUSES
        ]
        self.assertEqual([task["id"] for task in before_projection], ["Task 0"])

        inputs = {
            "task_identity_sha256": inspection["task_identity_sha256"],
            "reason": "The completed R1 delivery supersedes the obsolete scaffold validation task.",
            "evidence_event_ids": ["completed-r1-evidence"],
            "source_requirements_sha256": inspection["requirements_sha256"],
            "source_tasks_sha256": inspection["tasks_sha256"],
            "idempotency_key": "legacy-task-zero-demo-v1",
        }
        descriptor = controller.describe_legacy_task_zero_reconciliation(
            "demo",
            **inputs,  # type: ignore[arg-type]
        )
        inputs["expected_authorization_seal"] = descriptor["sealed_payload_sha256"]
        result = controller.reconcile_legacy_task_zero("demo", **inputs)
        after = load_task_document("demo").tasks[0]
        replay = controller.reconcile_legacy_task_zero("demo", **inputs)

        self.assertEqual(result["state"], "RECONCILED")
        self.assertEqual(after.status, "RETIRED")
        self.assertEqual(
            (after.number, after.title, after.task_type, after.requirements, after.body, after.task_type_explicit),
            (before.number, before.title, before.task_type, before.requirements, before.body, before.task_type_explicit),
        )
        self.assertEqual(replay["state"], "IDEMPOTENT_REPLAY")
        self.assertEqual(replay["history_event_id"], result["history_event_id"])
        self.assertEqual(
            tasks_path.read_text(encoding="utf-8").replace(
                "Status: RETIRED", "Status: TODO", 1
            ),
            before_text,
        )
        self.assertEqual(controller.next_action("demo").next_role, "None")
        after_projection = parse_tasks(tasks_path)
        self.assertEqual(
            [
                task
                for task in after_projection
                if task["status"].strip().upper() not in TERMINAL_TASK_STATUSES
            ],
            [],
        )
        self.assertEqual(
            sum(task["status"] == "RETIRED" for task in after_projection),
            1,
        )
        events = [
            event for event in controller.history("demo", limit=20)
            if event.get("event_type") == "legacy_task_zero_reconciled"
        ]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["before_status"], "TODO")
        self.assertEqual(events[0]["after_status"], "RETIRED")
        self.assertEqual(events[0]["evidence_event_ids"], ["completed-r1-evidence"])

    def test_stale_hash_and_unrecognized_evidence_fail_without_changes(self) -> None:
        tasks_path = self.project / "product" / "tasks.md"
        history_path = self.project / "product" / "history.jsonl"
        before_tasks = tasks_path.read_bytes()
        before_history = history_path.read_bytes()

        with self.assertRaisesRegex(ValueError, "source state changed"):
            self._reconcile(source_tasks_sha256="0" * 64)
        with self.assertRaisesRegex(ValueError, "missing or unrecognized"):
            self._reconcile(evidence_event_ids=["unknown-evidence"])

        self.assertEqual(tasks_path.read_bytes(), before_tasks)
        self.assertEqual(history_path.read_bytes(), before_history)

    def test_ineligible_known_link_active_work_and_arbitrary_zero_fail_closed(self) -> None:
        tasks_path = self.project / "product" / "tasks.md"
        requirements_path = self.project / "product" / "requirements.md"
        controller = WorkflowController()

        requirements_path.write_text(requirements_text(include_r0=True), encoding="utf-8")
        self.assertIn("known canonical requirement", " ".join(controller.inspect_legacy_task_zero("demo")["blockers"]))

        requirements_path.write_text(requirements_text(status="IN_PROGRESS"), encoding="utf-8")
        self.assertIn("genuine active work", " ".join(controller.inspect_legacy_task_zero("demo")["blockers"]))

        requirements_path.write_text(requirements_text(), encoding="utf-8")
        tasks_path.write_text(LEGACY_TASKS.replace("Run validation suite", "Invent arbitrary zero work", 1), encoding="utf-8")
        self.assertIn("legacy scaffold title", " ".join(controller.inspect_legacy_task_zero("demo")["blockers"]))

        tasks_path.write_text(LEGACY_TASKS.replace("Status: TODO", "Status: IN_PROGRESS", 1), encoding="utf-8")
        self.assertIn("not unresolved legacy work", " ".join(controller.inspect_legacy_task_zero("demo")["blockers"]))

    def test_ordinary_completion_still_rejects_task_zero(self) -> None:
        with self.assertRaisesRegex(ValueError, "positive task numbers"):
            WorkflowController().record_implementation_evidence(
                "demo",
                "run",
                "lease",
                summary="invalid direct completion",
                files_changed=[],
                tests=[],
                completed_task_numbers=[0],
            )

    def test_exact_predicate_rejects_near_match_and_incomplete_evidence(self) -> None:
        tasks_path = self.project / "product" / "tasks.md"
        tasks_path.write_text(
            LEGACY_TASKS.replace(
                "Output:\n- Summary of results",
                "Constraints:\n- This arbitrary section must not be accepted\n\nOutput:\n- Summary of results",
                1,
            ),
            encoding="utf-8",
        )
        controller = WorkflowController()
        self.assertIn(
            "verified legacy scaffold validation body",
            " ".join(controller.inspect_legacy_task_zero("demo")["blockers"]),
        )

        tasks_path.write_text(LEGACY_TASKS, encoding="utf-8")
        append_history(
            "demo",
            {
                "event_id": "partial-with-work-remaining",
                "event_type": "partial_delivery_reconciled",
                "actor": "deterministic-controller",
                "requirement_id": "R1",
                "completed_task_numbers": [1],
                "remaining_task_numbers": [2],
            },
        )
        inspection = controller.inspect_legacy_task_zero("demo")
        self.assertNotIn(
            "partial-with-work-remaining",
            [item["event_id"] for item in inspection["evidence_candidates"]],
        )

    def test_foreign_idempotency_collision_and_history_failure_leave_task_unchanged(self) -> None:
        tasks_path = self.project / "product" / "tasks.md"
        history_path = self.project / "product" / "history.jsonl"
        before_tasks = tasks_path.read_bytes()
        append_history(
            "demo",
            {
                "event_id": "foreign-idempotency-event",
                "event_type": "intent_recorded",
                "actor": "product-director-test",
                "idempotency_key": "legacy-task-zero-demo-v1",
                "intent": "Unrelated durable intent.",
            },
        )
        before_history = history_path.read_bytes()
        with self.assertRaisesRegex(ValueError, "already used by another event"):
            self._reconcile()
        self.assertEqual(tasks_path.read_bytes(), before_tasks)
        self.assertEqual(history_path.read_bytes(), before_history)

        # Use a fresh key so failure injection reaches the atomic mutation boundary.
        with patch.object(
            service_module,
            "append_history_locked",
            side_effect=OSError("synthetic history failure"),
        ):
            with self.assertRaisesRegex(OSError, "synthetic history failure"):
                self._reconcile(idempotency_key="legacy-task-zero-demo-v2")
        self.assertEqual(tasks_path.read_bytes(), before_tasks)
        self.assertEqual(history_path.read_bytes(), before_history)

    def test_authorization_seal_and_concurrent_exact_replay_fail_closed(self) -> None:
        controller = WorkflowController()
        inspection = controller.inspect_legacy_task_zero("demo")
        values: dict[str, object] = {
            "task_identity_sha256": inspection["task_identity_sha256"],
            "reason": "The completed R1 delivery supersedes the obsolete scaffold validation task.",
            "evidence_event_ids": ["completed-r1-evidence"],
            "source_requirements_sha256": inspection["requirements_sha256"],
            "source_tasks_sha256": inspection["tasks_sha256"],
            "idempotency_key": "legacy-task-zero-concurrent-v1",
        }
        with self.assertRaisesRegex(ValueError, "authorization seal"):
            controller.reconcile_legacy_task_zero(
                "demo",
                **values,
                expected_authorization_seal="0" * 64,
            )  # type: ignore[arg-type]
        self.assertEqual(load_task_document("demo").tasks[0].status, "TODO")

        descriptor = controller.describe_legacy_task_zero_reconciliation(
            "demo",
            **values,
        )  # type: ignore[arg-type]
        values["expected_authorization_seal"] = descriptor["sealed_payload_sha256"]
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(
                executor.map(
                    lambda _: WorkflowController().reconcile_legacy_task_zero(
                        "demo", **values
                    ),
                    range(2),
                )
            )
        self.assertEqual(
            {result["state"] for result in results},
            {"RECONCILED", "IDEMPOTENT_REPLAY"},
        )
        events = [
            event for event in WorkflowController().history("demo", limit=20)
            if event.get("event_type") == "legacy_task_zero_reconciled"
        ]
        self.assertEqual(len(events), 1)

    def test_post_append_error_converges_task_and_history(self) -> None:
        real_append = service_module.append_history_locked

        def append_then_raise(project_name: str, event: dict[str, object]) -> dict[str, object]:
            real_append(project_name, event)
            raise OSError("synthetic post-append fsync outcome")

        with patch.object(service_module, "append_history_locked", side_effect=append_then_raise):
            result = self._reconcile(idempotency_key="legacy-task-zero-post-append-v1")

        self.assertEqual(result["state"], "RECONCILED")
        self.assertEqual(load_task_document("demo").tasks[0].status, "RETIRED")
        events = [
            event for event in WorkflowController().history("demo", limit=20)
            if event.get("idempotency_key") == "legacy-task-zero-post-append-v1"
        ]
        self.assertEqual(len(events), 1)

    def test_corrupt_prepared_transaction_fails_before_recovery_write(self) -> None:
        real_atomic_write_json = service_module.atomic_write_json

        def fail_commit(path: Path, payload: object) -> None:
            if isinstance(payload, dict) and payload.get("status") == "COMMITTED":
                raise OSError("synthetic commit-marker failure")
            real_atomic_write_json(path, payload)

        with patch.object(service_module, "atomic_write_json", side_effect=fail_commit):
            with self.assertRaisesRegex(OSError, "commit-marker"):
                self._reconcile(idempotency_key="legacy-task-zero-corrupt-v1")

        transaction_path = (
            self.root
            / "runtime"
            / "projects"
            / "legacy-task-zero-demo"
            / "data"
            / "control_plane"
            / "legacy_task_zero_transaction.json"
        )
        transaction = service_module.load_json(transaction_path, {})
        transaction["tasks_after_text"] = str(transaction["tasks_after_text"]) + "tampered"
        real_atomic_write_json(transaction_path, transaction)
        before = (self.project / "product" / "tasks.md").read_bytes()
        with self.assertRaisesRegex(ValueError, "task integrity"):
            WorkflowController().reconcile_legacy_task_zero(
                "demo",
                **{
                    key: value
                    for key, value in transaction["payload"].items()
                    if key != "project_name"
                },
                expected_authorization_seal=transaction["authorization_seal"],
            )
        self.assertEqual((self.project / "product" / "tasks.md").read_bytes(), before)

    def test_prepared_recovery_revalidates_requirements_and_evidence_projection(self) -> None:
        real_atomic_write_json = service_module.atomic_write_json

        def fail_commit(path: Path, payload: object) -> None:
            if isinstance(payload, dict) and payload.get("status") == "COMMITTED":
                raise OSError("synthetic commit-marker failure")
            real_atomic_write_json(path, payload)

        with patch.object(service_module, "atomic_write_json", side_effect=fail_commit):
            with self.assertRaisesRegex(OSError, "commit-marker"):
                self._reconcile(idempotency_key="legacy-task-zero-drift-v1")

        transaction_path = (
            self.root
            / "runtime"
            / "projects"
            / "legacy-task-zero-demo"
            / "data"
            / "control_plane"
            / "legacy_task_zero_transaction.json"
        )
        transaction = service_module.load_json(transaction_path, {})
        call = {
            key: value
            for key, value in transaction["payload"].items()
            if key != "project_name"
        }
        requirements_path = self.project / "product" / "requirements.md"
        original_requirements = requirements_path.read_text(encoding="utf-8")
        requirements_path.write_text(original_requirements + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "requirement source drift"):
            WorkflowController().reconcile_legacy_task_zero(
                "demo",
                **call,
                expected_authorization_seal=transaction["authorization_seal"],
            )

        requirements_path.write_text(original_requirements, encoding="utf-8")
        append_history(
            "demo",
            {
                "event_id": "completed-r1-evidence",
                "event_type": "implementation_evidence_recorded",
                "actor": "different-attributable-actor",
                "requirement_id": "R1",
                "status": "COMPLETED",
                "summary": "A later duplicate identity must not alter the sealed projection.",
                "tests": ["synthetic validation passed"],
            },
        )
        with self.assertRaisesRegex(ValueError, "attributable evidence drift"):
            WorkflowController().reconcile_legacy_task_zero(
                "demo",
                **call,
                expected_authorization_seal=transaction["authorization_seal"],
            )

    def test_mcp_native_rejection_changes_nothing_and_approval_reconciles(self) -> None:
        controller = WorkflowController()
        inspection = controller.inspect_legacy_task_zero("demo")
        values = {
            "project_name": "demo",
            "task_identity_sha256": inspection["task_identity_sha256"],
            "reason": "The completed R1 delivery supersedes the obsolete scaffold validation task.",
            "evidence_event_ids": ["completed-r1-evidence"],
            "source_requirements_sha256": inspection["requirements_sha256"],
            "source_tasks_sha256": inspection["tasks_sha256"],
            "idempotency_key": "legacy-task-zero-native-v1",
        }
        tasks_path = self.project / "product" / "tasks.md"
        history_path = self.project / "product" / "history.jsonl"
        before = (tasks_path.read_bytes(), history_path.read_bytes())

        class NativeContext:
            def __init__(self, decision: str) -> None:
                self.decision = decision
                self.message = ""

            async def elicit(self, **kwargs: object) -> object:
                self.message = str(kwargs.get("message", ""))
                return SimpleNamespace(
                    action="accept",
                    data={"decision": self.decision, "rejection_reason": ""},
                )

        rejected_context = NativeContext("reject")
        rejected = asyncio.run(
            bridge_server.reconcile_legacy_task_zero(rejected_context, **values)
        )
        self.assertEqual(rejected["status"], "REJECTED")
        self.assertEqual((tasks_path.read_bytes(), history_path.read_bytes()), before)
        self.assertIn(values["reason"], rejected_context.message)
        self.assertIn("completed-r1-evidence", rejected_context.message)
        self.assertIn("TODO → RETIRED", rejected_context.message)
        self.assertIn("do not delete, complete, relink, renumber, or create R0", rejected_context.message)
        self.assertIn("No API billing, deployment, or publication", rejected_context.message)

        approved = asyncio.run(
            bridge_server.reconcile_legacy_task_zero(NativeContext("approve"), **values)
        )
        self.assertEqual(approved["state"], "RECONCILED")
        self.assertEqual(load_task_document("demo").tasks[0].status, "RETIRED")
        replay = asyncio.run(
            bridge_server.reconcile_legacy_task_zero(NativeContext("approve"), **values)
        )
        self.assertEqual(replay["state"], "IDEMPOTENT_REPLAY")


if __name__ == "__main__":
    unittest.main()
