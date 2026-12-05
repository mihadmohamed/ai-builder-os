from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from agents_runtime.support import AgentHandBackError, execute_context_tool, pm_mode_tool_names
from control_plane import WorkflowController
import control_plane.storage as storage
from pm_contract import PMDecisionEnvelope, PMModeEvidencePacket, PMRequirementChange
from tools.project_registry import ProjectLocation, register_project


class PMEvidenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.project = self.root / "project"
        product = self.project / "product"
        product.mkdir(parents=True)
        (product / "requirements.md").write_text(
            "# Product Requirements\n\n## Active Requirements\n\n"
            "### R1 — Evidence\n\nStatus: NEW\nPriority: HIGH\nEffort: S\n"
            "Description:\nUse first-party evidence.\n\n---\n\n"
            "## Backlog (Not yet prioritised)\n\nAdd backlog requirements here.\n\n---\n\n"
            "## Rules\n\nOnly one requirement may be active.\n",
            encoding="utf-8",
        )
        (product / "tasks.md").write_text("# Tasks\n", encoding="utf-8")
        (product / "memory.md").write_text("# Memory\n", encoding="utf-8")
        (product / "history.jsonl").write_text(
            json.dumps({"event_id":"e1","event_type":"intent_recorded","intent":"Use evidence","recorded_at":"2026-07-21T00:00:00+00:00"}) + "\n",
            encoding="utf-8",
        )
        self.environment_patch = patch.dict(
            os.environ,
            {
                "AI_BUILDER_OS_PROJECT_REGISTRY": str(self.root / "registry.json"),
                "AI_BUILDER_OS_RUNTIME_ROOT": str(self.root / "runtime"),
            },
            clear=False,
        )
        self.environment_patch.start()
        register_project(ProjectLocation(
            project_id="pm-evidence-demo", name="pm-evidence-demo", display_name="PM Evidence Demo",
            mode="attached_repository", workspace_path=self.project, visibility="private", ownership="self", repository="owner/demo",
        ))
        self.repo_patch = patch.object(storage, "REPO_ROOT", self.root)
        self.repo_patch.start()

    def tearDown(self) -> None:
        self.repo_patch.stop()
        self.environment_patch.stop()
        self.temporary.cleanup()

    def test_packet_reports_unconfigured_sources_without_inference(self) -> None:
        packet = PMModeEvidencePacket.model_validate(
            WorkflowController().build_pm_evidence_packet("pm-evidence-demo", "prioritisation", ["R1"])
        )
        self.assertTrue(next(item for item in packet.sources if item.kind == "product_history").available)
        for kind in ("customer_feedback", "analytics", "experiment"):
            source = next(item for item in packet.sources if item.kind == kind)
            self.assertFalse(source.configured)
            self.assertFalse(source.available)
            self.assertIn(kind, packet.missing_sources)

    def test_task_plan_history_is_target_aware_newest_first_and_measured(self) -> None:
        history = []
        for index in range(18):
            history.append({
                "event_id": f"target-{index}",
                "event_type": "workflow_event",
                "summary": f"R1 target event {index}",
                "requirement_id": "R1",
                "recorded_at": f"2026-07-21T00:{index:02d}:00+00:00",
                "proposal_id": "proposal-r1" if index in {4, 5} else "",
            })
        history.extend({
            "event_id": f"other-{index}",
            "event_type": "workflow_event",
            "summary": f"R11 unrelated event {index}",
            "requirement_id": "R11",
            "recorded_at": f"2026-07-21T01:{index:02d}:00+00:00",
        } for index in range(8))
        history.append({
            "event_id": "lineage",
            "event_type": "pm_proposal_approved",
            "proposal_id": "proposal-r1",
            "summary": "Approved candidate.",
            "recorded_at": "2026-07-21T02:00:00+00:00",
        })
        history.append({
            "event_id": "proposal-source", "event_type": "pm_proposal_submitted",
            "proposal_id": "proposal-r1", "summary": "Plan R1.",
            "recorded_at": "2026-07-21T00:03:30+00:00",
        })
        history.append({
            "event_id": "work-request", "event_type": "codex_work_requested",
            "request_id": "request-r1", "requirement_id": "R1", "summary": "Plan R1.",
            "recorded_at": "2026-07-21T02:01:00+00:00",
        })
        (self.project / "product" / "history.jsonl").write_text(
            "\n".join(json.dumps(item) for item in history) + "\n", encoding="utf-8"
        )

        packet = PMModeEvidencePacket.model_validate(
            WorkflowController().build_pm_evidence_packet("pm-evidence-demo", "task_plan", ["R1"])
        )
        source = next(item for item in packet.sources if item.kind == "product_history")
        self.assertEqual(source.selection_policy, "target-aware-newest-first.v2")
        self.assertEqual(len(source.references), 12)
        self.assertIn("lineage", {item["id"] for item in source.references})
        self.assertIn("proposal-source", {item["id"] for item in source.references})
        self.assertIn("work-request", {item["id"] for item in source.references})
        self.assertEqual(source.omitted_count, len(history) - 12)
        self.assertEqual(source.source_total_count, len(history))
        self.assertEqual(source.scanned_count, len(history))
        self.assertEqual(source.relevant_count, 21)
        self.assertEqual(source.relevant_omitted_count, 9)
        self.assertEqual(source.lineage_omitted_count, 0)
        self.assertEqual(source.source_truncated_count, 0)
        self.assertGreater(source.reference_payload_size, 0)
        self.assertEqual(source.reference_payload_unit, "bytes")
        self.assertTrue(all(not item["id"].startswith("other-") for item in source.references))

    def test_legacy_evidence_source_contract_remains_loadable(self) -> None:
        source = PMModeEvidencePacket.model_validate({
            "project_name": "pm-evidence-demo",
            "mode": "task_plan",
            "sources": [{
                "kind": "product_history", "configured": True, "available": True,
                "source_id": "canonical:product_history", "references": [{"id": "old"}],
            }],
            "missing_sources": [],
        }).sources[0]
        self.assertEqual(source.selection_policy, "")
        self.assertEqual(source.omitted_count, 0)
        self.assertEqual(source.reference_payload_size, 0)
        self.assertEqual(source.source_total_count, 0)
        self.assertEqual(source.relevant_omitted_count, 0)

    def test_task_plan_scans_complete_history_and_reserves_old_multihop_authorization(self) -> None:
        history = [{
            "event_id": "proposal-source", "event_type": "pm_proposal_submitted",
            "proposal_id": "proposal-r1", "summary": "Authorise R1.",
            "recorded_at": "2026-01-01T00:00:00+00:00",
        }, {
            "event_id": "approval", "event_type": "pm_proposal_approved",
            "proposal_id": "proposal-r1", "recorded_at": "2026-01-01T00:01:00+00:00",
        }, {
            "event_id": "bridge", "event_type": "workflow_event",
            "proposal_id": "proposal-r1", "origin_request_id": "request-r1",
            "run_id": "run-r1", "recorded_at": "2026-01-01T00:02:00+00:00",
        }, {
            "event_id": "work-request", "event_type": "codex_work_requested",
            "request_id": "request-r1", "requirement_id": "R1",
            "recorded_at": "2026-01-01T00:03:00+00:00",
        }]
        history.extend({
            "event_id": f"noise-{index}", "event_type": "workflow_event",
            "requirement_id": "R11", "summary": f"R11 only {index}",
            "recorded_at": f"2026-02-{(index % 27) + 1:02d}T12:00:{index % 60:02d}+00:00",
        } for index in range(225))
        history.extend({
            "event_id": f"newer-target-{index}", "event_type": "workflow_event",
            "requirement_id": "R1", "summary": "R1 bounded context",
            "recorded_at": f"2026-03-01T00:{index:02d}:00+00:00",
            "run_id": "run-r1",
        } for index in range(15))
        (self.project / "product" / "history.jsonl").write_text(
            "\n".join(json.dumps(item) for item in history) + "\n", encoding="utf-8"
        )

        source = next(item for item in PMModeEvidencePacket.model_validate(
            WorkflowController().build_pm_evidence_packet("pm-evidence-demo", "task_plan", ["R1"])
        ).sources if item.kind == "product_history")
        ids = {item["id"] for item in source.references}
        self.assertTrue(source.available)
        self.assertEqual(source.scanned_count, len(history))
        self.assertEqual(source.source_truncated_count, 0)
        self.assertTrue({"proposal-source", "approval", "work-request"}.issubset(ids))
        self.assertFalse(any(item.startswith("noise-") for item in ids))
        self.assertTrue(all(reference.get("relationship") for reference in source.references))
        self.assertEqual(source.relevant_count, 19)
        self.assertEqual(source.relevant_omitted_count, 7)

    def test_task_plan_missing_malformed_and_overflow_lineage_fail_closed(self) -> None:
        def chain(target: str, index: int, *, malformed: bool = False) -> list[dict[str, object]]:
            proposal = f"proposal-{target}"
            timestamp = "not-a-timestamp" if malformed else f"2026-01-{index + 1:02d}T00:00:00+00:00"
            return [{
                "event_id": f"source-{target}", "event_type": "pm_proposal_submitted",
                "proposal_id": proposal, "summary": f"Approve {target}.", "recorded_at": timestamp,
            }, {
                "event_id": f"approval-{target}", "event_type": "pm_proposal_approved",
                "proposal_id": proposal, "recorded_at": timestamp,
            }, {
                "event_id": f"request-{target}", "event_type": "codex_work_requested",
                "request_id": f"request-{target}", "requirement_id": target,
                "recorded_at": timestamp,
            }]

        for history, targets, expected in (
            ([{"event_id": "request", "event_type": "codex_work_requested", "request_id": "q", "requirement_id": "R1", "recorded_at": "2026-01-01T00:00:00+00:00"}], ["R1"], "no exact approved authorization"),
            (chain("R1", 0, malformed=True), ["R1"], "malformed anchor timestamp"),
            ([
                {**item, "event_id": "duplicate-anchor"}
                if item["event_type"] in {"pm_proposal_approved", "codex_work_requested"} else item
                for item in chain("R1", 0)
            ], ["R1"], "anchor identity is ambiguous"),
            (sum((chain(f"R{index}", index) for index in range(1, 6)), []), [f"R{index}" for index in range(1, 6)], "Mandatory lineage overflow"),
        ):
            with self.subTest(expected=expected):
                (self.project / "product" / "history.jsonl").write_text(
                    "\n".join(json.dumps(item) for item in history) + "\n", encoding="utf-8"
                )
                source = next(item for item in PMModeEvidencePacket.model_validate(
                    WorkflowController().build_pm_evidence_packet("pm-evidence-demo", "task_plan", targets)
                ).sources if item.kind == "product_history")
                self.assertFalse(source.available)
                self.assertEqual(source.references, [])
                self.assertIn(expected, source.unavailable_reason)
                self.assertGreater(source.relevant_omitted_count, 0)

    def test_task_plan_order_bytes_exact_ids_and_privacy_are_deterministic(self) -> None:
        history = [{
            "event_id": "source", "event_type": "pm_proposal_submitted", "proposal_id": "p1",
            "summary": "R1 source", "recorded_at": "2026-01-01T00:00:00+00:00",
        }, {
            "event_id": "approval", "event_type": "pm_proposal_approved", "proposal_id": "p1",
            "recorded_at": "2026-01-01T00:01:00+00:00",
        }, {
            "event_id": "request", "event_type": "codex_work_requested", "request_id": "q1",
            "requirement_id": "R1", "recorded_at": "2026-01-01T00:02:00+00:00",
        }, {
            "event_id": "tie-b", "event_type": "workflow_event", "requirement_id": "R1",
            "summary": "email me@example.com token=abc Bearer xyz /Users/private/file transcript hidden",
            "recorded_at": "2026-01-01T00:03:00+00:00",
        }, {
            "event_id": "tie-a", "event_type": "workflow_event", "requirement_id": "R1",
            "summary": "safe", "recorded_at": "2026-01-01T00:03:00+00:00",
        }, {
            "event_id": "r11", "event_type": "workflow_event", "requirement_id": "R11",
            "summary": "R11", "recorded_at": "2026-01-01T00:04:00+00:00",
        }]
        path = self.project / "product" / "history.jsonl"
        path.write_text("\n".join(json.dumps(item) for item in history) + "\n", encoding="utf-8")
        controller = WorkflowController()
        first = next(item for item in PMModeEvidencePacket.model_validate(
            controller.build_pm_evidence_packet("pm-evidence-demo", "task_plan", ["R1"])
        ).sources if item.kind == "product_history")
        second = next(item for item in PMModeEvidencePacket.model_validate(
            controller.build_pm_evidence_packet("pm-evidence-demo", "task_plan", ["R1"])
        ).sources if item.kind == "product_history")
        self.assertEqual(first.references, second.references)
        self.assertEqual(first.reference_payload_size, second.reference_payload_size)
        ids = [item["id"] for item in first.references]
        self.assertLess(ids.index("tie-b"), ids.index("tie-a"))
        self.assertNotIn("r11", ids)
        serialized = json.dumps(first.references)
        for forbidden in ("me@example.com", "token=abc", "Bearer xyz", "/Users/private"):
            self.assertNotIn(forbidden, serialized)

    def test_configured_source_is_bounded_and_filters_private_fields(self) -> None:
        evidence = self.project / "product" / "evidence"
        evidence.mkdir()
        (evidence / "feedback.jsonl").write_text(
            "\n".join(
                json.dumps({
                    "id": f"f{index}", "title": "Observed friction",
                    "summary": "private@example.com reported approval was unclear; token=never",
                    "email": "private@example.com", "secret": "never",
                })
                for index in range(60)
            ) + "\n",
            encoding="utf-8",
        )
        (evidence / "sources.json").write_text(json.dumps({
            "schema_version":"2026-07-21.pm-evidence-sources.v1",
            "sources":[{"kind":"customer_feedback","source_id":"feedback-v1","owner":"Product","privacy_boundary":"Anonymised summaries","path":"feedback.jsonl"}],
        }), encoding="utf-8")

        packet = PMModeEvidencePacket.model_validate(
            WorkflowController().build_pm_evidence_packet("pm-evidence-demo", "discovery", ["R1"])
        )
        source = next(item for item in packet.sources if item.kind == "customer_feedback")
        self.assertTrue(source.available)
        self.assertEqual(source.owner, "Product")
        self.assertEqual(len(source.references), 50)
        self.assertNotIn("email", source.references[0])
        self.assertNotIn("secret", source.references[0])
        self.assertNotIn("private@example.com", source.references[0]["summary"])
        self.assertNotIn("token=never", source.references[0]["summary"])

    def test_configured_path_escape_fails_closed(self) -> None:
        evidence = self.project / "product" / "evidence"
        evidence.mkdir()
        (evidence / "sources.json").write_text(json.dumps({
            "schema_version":"2026-07-21.pm-evidence-sources.v1",
            "sources":[{"kind":"analytics","source_id":"a1","owner":"Product","privacy_boundary":"Aggregate","path":"../../requirements.md"}],
        }), encoding="utf-8")
        packet = PMModeEvidencePacket.model_validate(
            WorkflowController().build_pm_evidence_packet("pm-evidence-demo", "discovery", [])
        )
        source = next(item for item in packet.sources if item.kind == "analytics")
        self.assertFalse(source.available)
        self.assertIn("escapes", source.unavailable_reason)

    def test_role_and_pm_mode_tool_policies_are_enforced(self) -> None:
        self.assertNotIn("web_search", pm_mode_tool_names("task_plan"))
        self.assertIn("web_search", pm_mode_tool_names("discovery"))
        with self.assertRaisesRegex(AgentHandBackError, "task_plan is not allowed"):
            execute_context_tool("PM", "pm-evidence-demo", "web_search", pm_mode="task_plan")
        with self.assertRaisesRegex(AgentHandBackError, "Engineer is not allowed"):
            execute_context_tool("Engineer", "pm-evidence-demo", "read_project_summary")
        self.assertIn(
            "R1",
            execute_context_tool("Engineer", "pm-evidence-demo", "read_requirements"),
        )

    def test_preflight_is_read_only_and_enforces_external_citations(self) -> None:
        controller = WorkflowController()
        decision = PMDecisionEnvelope(
            project_name="pm-evidence-demo", mode="requirement_draft", status="READY_FOR_APPROVAL",
            next_action="draft_requirement", assistant_message="Ready.",
            requirement_changes=[PMRequirementChange(
                action="update", requirement_id="R1", title="Evidence", status="IN_PROGRESS",
                priority="HIGH", effort="S", description="Use first-party evidence.",
            )], approval_summary="Approve R1.",
        )
        before = controller.list_pm_proposals("pm-evidence-demo")
        valid = controller.preflight_pm_proposal("pm-evidence-demo", decision)
        self.assertTrue(valid["valid"])
        self.assertFalse(valid["persisted"])
        self.assertEqual(controller.list_pm_proposals("pm-evidence-demo"), before)

        invalid = decision.model_copy(update={"evidence":["External research: current market claim"]})
        result = controller.preflight_pm_proposal("pm-evidence-demo", invalid)
        self.assertFalse(result["valid"])
        self.assertIn("source URL citation", result["errors"][0])
