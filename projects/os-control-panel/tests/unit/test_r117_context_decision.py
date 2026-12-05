from __future__ import annotations

from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import unittest

from pm_evidence import TASK_PLAN_HISTORY_MAX_REFERENCES, TASK_PLAN_HISTORY_SELECTION_POLICY
from system_learning import PM_TASK_PLAN_CAPABILITY_VERSION


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _semantic_block_sha256(path: Path, start: str, end: str | None) -> str:
    text = path.read_text(encoding="utf-8")
    block = text.split(start, 1)[1]
    if end is not None:
        block = block.split(end, 1)[0]
    normalized = "\n".join(
        "Status: <reconciled>" if line.startswith("Status: ") else line.rstrip()
        for line in block.splitlines()
    ).strip()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _embedded_sha256(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _observed_public_digests(decision: dict[str, object]) -> dict[str, str]:
    history = decision["source_snapshot"]["history_prefix"]
    lines = (PROJECT_ROOT / "product" / "history.jsonl").read_bytes().splitlines(keepends=True)
    return {
        "r116_requirement_semantics_sha256": _semantic_block_sha256(
            PROJECT_ROOT / "product" / "requirements.md", "### R116 ", "### R121 "
        ),
        "r117_requirement_semantics_sha256": _semantic_block_sha256(
            PROJECT_ROOT / "product" / "requirements.md", "### R117 ", "### R124 "
        ),
        "r116_task_semantics_sha256": _semantic_block_sha256(
            PROJECT_ROOT / "product" / "tasks.md", "## Task 403:", "## Task 410:"
        ),
        "r117_task_semantics_sha256": _semantic_block_sha256(
            PROJECT_ROOT / "product" / "tasks.md", "## Task 436:", "## Task 440:"
        ),
        "baseline_embedded_evidence_sha256": _embedded_sha256(decision["baseline"]),
        "candidate_embedded_evidence_sha256": _embedded_sha256(decision["candidate"]),
        "pm_evidence_sha256": _sha256(PROJECT_ROOT / "src" / "pm_evidence.py"),
        "pm_contract_sha256": _sha256(PROJECT_ROOT / "src" / "pm_contract.py"),
        "system_learning_sha256": _sha256(PROJECT_ROOT / "src" / "system_learning.py"),
        "history_prefix_sha256": hashlib.sha256(b"".join(lines[: history["line_count"]])).hexdigest(),
    }


def _historical_public_digests(decision: dict[str, object]) -> dict[str, str]:
    """Reconstruct the immutable R117 decision against its recorded code snapshot."""
    observed = _observed_public_digests(decision)
    snapshot = decision["source_snapshot"]
    for field in (
        "pm_evidence_sha256", "pm_contract_sha256", "system_learning_sha256",
    ):
        observed[field] = snapshot[field]
    return observed


def _derive_current_outcome(decision: dict[str, object], observed_digests: dict[str, str]) -> str:
    candidate = decision["candidate"]
    snapshot = decision["source_snapshot"]
    required_hashes_present = all(
        bool(snapshot.get(key))
        for key in (
            "r116_requirement_semantics_sha256",
            "r117_requirement_semantics_sha256",
            "r116_task_semantics_sha256",
            "r117_task_semantics_sha256",
            "baseline_embedded_evidence_sha256",
            "candidate_embedded_evidence_sha256",
            "runtime_runs_sha256",
            "runtime_experiments_sha256",
            "runtime_learnings_sha256",
            "runtime_diagnoses_sha256",
            "pm_evidence_sha256",
            "pm_contract_sha256",
            "system_learning_sha256",
        )
    )
    history = snapshot.get("history_prefix", {})
    if not required_hashes_present or not history.get("cutoff_event_id") or not history.get("sha256"):
        return "MORE_EVIDENCE_REQUIRED"
    expected_public_digests = {
        "r116_requirement_semantics_sha256": snapshot["r116_requirement_semantics_sha256"],
        "r117_requirement_semantics_sha256": snapshot["r117_requirement_semantics_sha256"],
        "r116_task_semantics_sha256": snapshot["r116_task_semantics_sha256"],
        "r117_task_semantics_sha256": snapshot["r117_task_semantics_sha256"],
        "baseline_embedded_evidence_sha256": snapshot["baseline_embedded_evidence_sha256"],
        "candidate_embedded_evidence_sha256": snapshot["candidate_embedded_evidence_sha256"],
        "pm_evidence_sha256": snapshot["pm_evidence_sha256"],
        "pm_contract_sha256": snapshot["pm_contract_sha256"],
        "system_learning_sha256": snapshot["system_learning_sha256"],
        "history_prefix_sha256": history["sha256"],
    }
    if observed_digests != expected_public_digests:
        return "MORE_EVIDENCE_REQUIRED"
    observations = candidate["run_observations"]
    run_ids = candidate["compatible_run_ids"]
    identity = candidate["workflow_identity"]
    lineage = decision["lineage"]
    if identity != {
        "project": "os-control-panel",
        "role": "PM",
        "workflow_mode": "task_plan",
        "capability_id": "pm.task_plan",
    }:
        return "MORE_EVIDENCE_REQUIRED"
    if lineage.get("evidence_namespace") != "operational" or lineage.get("capability_id") != "pm.task_plan":
        return "MORE_EVIDENCE_REQUIRED"
    if not lineage.get("authorization") or not lineage.get("candidate_observation_id"):
        return "MORE_EVIDENCE_REQUIRED"
    if candidate["compatible_run_count"] != len(run_ids) or len(run_ids) != len(set(run_ids)):
        return "MORE_EVIDENCE_REQUIRED"
    if run_ids != [item["run_id"] for item in observations]:
        return "MORE_EVIDENCE_REQUIRED"
    if candidate["compatible_run_count"] < candidate["required_run_count"]:
        return "MORE_EVIDENCE_REQUIRED"
    if any(item["capability_version"] != candidate["capability_version"] for item in observations):
        return "MORE_EVIDENCE_REQUIRED"
    if any(item["outcome"] != "success" for item in observations):
        return "MORE_EVIDENCE_REQUIRED"
    if any(item["quality_score"] != 1.0 or not item["guardrail_passed"] for item in observations):
        return "MORE_EVIDENCE_REQUIRED"
    if not candidate["exact_target_lineage_present"]:
        return "MORE_EVIDENCE_REQUIRED"
    if candidate["payload_reduction_fraction"] < candidate["required_payload_reduction_fraction"]:
        return "MORE_EVIDENCE_REQUIRED"
    if "representative_latency" in candidate["unavailable_comparisons"]:
        return "MORE_EVIDENCE_REQUIRED"
    if median(candidate["observed_active_execution_seconds"]) > candidate["maximum_candidate_median_active_execution_seconds"]:
        return "MORE_EVIDENCE_REQUIRED"
    if any(item["selected"] for item in decision["component_comparison"].values()):
        return "MORE_EVIDENCE_REQUIRED"
    return "NO_INTERVENTION"


class R117ContextDecisionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.decision = json.loads(
            (PROJECT_ROOT / "docs" / "r117-context-decision.json").read_text(encoding="utf-8")
        )

    def test_more_evidence_required_is_reproducible(self) -> None:
        baseline = self.decision["baseline"]
        candidate = self.decision["candidate"]
        thresholds = self.decision["sufficiency_thresholds"]

        observed_baseline = [item["active_execution_seconds"] for item in baseline["run_observations"]]
        self.assertEqual(median(observed_baseline), baseline["median_active_execution_seconds"])
        self.assertEqual(
            round(baseline["median_active_execution_seconds"] * 0.8, 6),
            candidate["maximum_candidate_median_active_execution_seconds"],
        )
        self.assertAlmostEqual(
            1 - (candidate["payload_bytes"] / candidate["baseline_payload_bytes"]),
            candidate["payload_reduction_fraction"],
            places=6,
        )
        self.assertGreaterEqual(
            candidate["payload_reduction_fraction"], candidate["required_payload_reduction_fraction"]
        )
        self.assertEqual(
            self.decision["decision"],
            _derive_current_outcome(self.decision, _observed_public_digests(self.decision)),
        )
        self.assertEqual(candidate["compatible_run_count"], len(candidate["compatible_run_ids"]))
        self.assertEqual(candidate["compatible_run_ids"], [item["run_id"] for item in candidate["run_observations"]])
        self.assertEqual(candidate["observed_active_execution_seconds"], [item["active_execution_seconds"] for item in candidate["run_observations"]])
        self.assertTrue(all(item["capability_version"] == candidate["capability_version"] for item in candidate["run_observations"]))
        self.assertTrue(all(item["quality_score"] == 1.0 for item in candidate["run_observations"]))
        self.assertTrue(all(item["guardrail_passed"] for item in candidate["run_observations"]))
        self.assertEqual(
            candidate["workflow_identity"],
            {"project": "os-control-panel", "role": "PM", "workflow_mode": "task_plan", "capability_id": "pm.task_plan"},
        )
        self.assertLess(candidate["compatible_run_count"], candidate["required_run_count"])
        self.assertEqual(baseline["run_ids"], [item["run_id"] for item in baseline["run_observations"]])
        self.assertTrue(all(item["outcome"] == "success" for item in baseline["run_observations"]))
        self.assertTrue(all(item["quality_score"] == 1.0 for item in baseline["run_observations"]))
        self.assertTrue(all(item["guardrail_passed"] for item in baseline["run_observations"]))
        self.assertEqual(
            [item["quality_artifact_sha256"] for item in baseline["run_observations"]],
            [
                "645de132dd102b3bc46b6d71cc9796b6254a8826ab1ddda4e1e88344d097d6ee",
                "8ce2809a37276beb29c3100031eb22582b88d16ef376ca1d9b845b31e695100a",
                "3b391ac0e2dbd4c103940f77a9711b61861726f63941695035988068c1d127c0",
                "34d34d8b091f6e9ccda9510c98906368bd6ef4a3eea1219df66f8fe966e826e5",
                "814b4dffc728e6b18130740911e2640893e35e7912b21818cb6344dd9b882b6c",
            ],
        )
        self.assertEqual(
            [item["quality_input_sha256"] for item in baseline["run_observations"]],
            [
                "3ede430e13b2dbff64ab4e2c156e830ca3a12a29bb9bf162dc627205c6cbbeea",
                "6e95cdce1d165d673b9f1e7cd0ca248c41a7073e9608b60a5e16e7e0e3f19f2f",
                "38df32a0bb2e9059947a637ef9f2d4dd384d6b7680f839d0e8898fbbd5f0f72f",
                "59869c92491ba05085bba28649a8d272821817f73284232963894449a6ea999d",
                "2dfd99af64c14276324aa0d5065cb0f874b7f96e7224b73d57add873636acfcc",
            ],
        )
        self.assertTrue(all(item["status"] == "NOT_MET" for item in thresholds.values()))
        self.assertEqual(
            set(self.decision["component_comparison"]),
            {"context_packet_compiler", "targeted_expansion_tools", "cumulative_context_budget", "modular_prompt_compiler"},
        )
        self.assertTrue(all(not item["selected"] for item in self.decision["component_comparison"].values()))

    def test_bounded_source_snapshot_and_lineage_are_reproducible(self) -> None:
        snapshot = self.decision["source_snapshot"]
        evolved_files = {
            "pm_evidence_sha256": PROJECT_ROOT / "src" / "pm_evidence.py",
            "pm_contract_sha256": PROJECT_ROOT / "src" / "pm_contract.py",
            "system_learning_sha256": PROJECT_ROOT / "src" / "system_learning.py",
        }
        for field, path in evolved_files.items():
            self.assertRegex(snapshot[field], r"^[0-9a-f]{64}$")
            self.assertNotEqual(_sha256(path), snapshot[field])
        observed = _observed_public_digests(self.decision)
        for field in (
            "r116_requirement_semantics_sha256",
            "r117_requirement_semantics_sha256",
            "r116_task_semantics_sha256",
            "r117_task_semantics_sha256",
            "baseline_embedded_evidence_sha256",
            "candidate_embedded_evidence_sha256",
        ):
            self.assertEqual(observed[field], snapshot[field])

        history = snapshot["history_prefix"]
        lines = (PROJECT_ROOT / "product" / "history.jsonl").read_bytes().splitlines(keepends=True)
        prefix = b"".join(lines[: history["line_count"]])
        cutoff = json.loads(lines[history["line_count"] - 1])
        self.assertEqual(hashlib.sha256(prefix).hexdigest(), history["sha256"])
        self.assertEqual(cutoff["event_id"], history["cutoff_event_id"])
        self.assertEqual(cutoff["event_type"], history["cutoff_event_type"])
        self.assertEqual(cutoff["recorded_at"], history["cutoff_recorded_at"])

        approved = next(
            json.loads(line)
            for line in lines
            if self.decision["lineage"]["r117_authorization"].split(":")[0].encode() in line
            and b'"event_type":"pm_proposal_approved"' in line
        )
        self.assertGreater(
            datetime.fromisoformat(self.decision["recorded_at"].replace("Z", "+00:00")),
            datetime.fromisoformat(approved["recorded_at"]),
        )

    def test_missing_or_stale_bounded_evidence_fails_closed(self) -> None:
        observed = _observed_public_digests(self.decision)
        missing_hash = deepcopy(self.decision)
        missing_hash["source_snapshot"]["runtime_runs_sha256"] = ""
        self.assertEqual(_derive_current_outcome(missing_hash, observed), "MORE_EVIDENCE_REQUIRED")

        stale_hash = deepcopy(self.decision)
        stale_hash["source_snapshot"]["pm_evidence_sha256"] = "f" * 64
        self.assertEqual(_derive_current_outcome(stale_hash, observed), "MORE_EVIDENCE_REQUIRED")

        incomplete_window = deepcopy(self.decision)
        incomplete_window["candidate"]["compatible_run_count"] = 0
        self.assertEqual(_derive_current_outcome(incomplete_window, observed), "MORE_EVIDENCE_REQUIRED")

    def test_every_threshold_and_identity_failure_fails_closed(self) -> None:
        passing = deepcopy(self.decision)
        exemplar = deepcopy(passing["candidate"]["run_observations"][0])
        passing["candidate"]["run_observations"] = []
        passing["candidate"]["compatible_run_ids"] = []
        passing["candidate"]["observed_active_execution_seconds"] = []
        for index in range(5):
            item = deepcopy(exemplar)
            item["run_id"] = f"candidate-{index}"
            item["active_execution_seconds"] = 60.0
            passing["candidate"]["run_observations"].append(item)
            passing["candidate"]["compatible_run_ids"].append(item["run_id"])
            passing["candidate"]["observed_active_execution_seconds"].append(60.0)
        passing["candidate"]["compatible_run_count"] = 5
        passing["candidate"]["unavailable_comparisons"] = []
        passing["source_snapshot"]["candidate_embedded_evidence_sha256"] = _embedded_sha256(passing["candidate"])
        observed = _historical_public_digests(passing)
        self.assertEqual(_derive_current_outcome(passing, observed), "NO_INTERVENTION")

        mutations = []
        for mutate in (
            lambda value: value["candidate"]["workflow_identity"].update({"capability_id": "wrong"}),
            lambda value: value["lineage"].update({"evidence_namespace": "synthetic"}),
            lambda value: value["lineage"].update({"authorization": ""}),
            lambda value: value["candidate"]["compatible_run_ids"].__setitem__(1, "candidate-0"),
            lambda value: value["candidate"]["run_observations"][0].update({"capability_version": "mixed"}),
            lambda value: value["candidate"]["run_observations"][0].update({"outcome": "failed"}),
            lambda value: value["candidate"]["run_observations"][0].update({"quality_score": 0.99}),
            lambda value: value["candidate"]["run_observations"][0].update({"guardrail_passed": False}),
            lambda value: value["candidate"].update({"exact_target_lineage_present": False}),
            lambda value: value["candidate"].update({"payload_reduction_fraction": 0.49}),
            lambda value: value["candidate"].update({"observed_active_execution_seconds": [90.0] * 5}),
            lambda value: value["candidate"].update({"unavailable_comparisons": ["representative_latency"]}),
            lambda value: value["component_comparison"]["context_packet_compiler"].update({"selected": True}),
        ):
            case = deepcopy(passing)
            mutate(case)
            case["source_snapshot"]["candidate_embedded_evidence_sha256"] = _embedded_sha256(case["candidate"])
            mutations.append(case)
        for case in mutations:
            with self.subTest(case=mutations.index(case)):
                self.assertEqual(_derive_current_outcome(case, _historical_public_digests(case)), "MORE_EVIDENCE_REQUIRED")

    def test_r116_artifact_is_preserved_while_runtime_advances_to_r126_v2(self) -> None:
        candidate = self.decision["candidate"]
        preservation = self.decision["preservation"]

        self.assertEqual(candidate["selection_policy"], "target-aware-newest-first.v1")
        self.assertEqual(TASK_PLAN_HISTORY_SELECTION_POLICY, "target-aware-newest-first.v2")
        self.assertEqual(TASK_PLAN_HISTORY_MAX_REFERENCES, candidate["history_references"])
        self.assertEqual(candidate["capability_version"], "2026-09-08.r116.candidate-v1")
        self.assertEqual(PM_TASK_PLAN_CAPABILITY_VERSION, "2026-10-10.r126.candidate-v2")
        self.assertFalse(preservation["context_behavior_changed"])
        self.assertFalse(preservation["capability_marker_changed"])
        self.assertFalse(preservation["application_ui_changed"])

    def test_no_change_path_does_not_require_an_openai_runtime(self) -> None:
        runtime = self.decision["openai_runtime"]

        self.assertEqual(runtime["recorded_inference"], "responses_api")
        self.assertFalse(runtime["used_for_r117"])
        self.assertFalse(runtime["credentials_required"])
        self.assertFalse(runtime["model_behavior_change"])
        self.assertFalse(runtime["tool_behavior_change"])

    def test_specialist_provenance_does_not_claim_unproduced_findings(self) -> None:
        findings = self.decision["specialist_findings"]

        self.assertEqual(findings["os_learning"]["outcome"], "UNAVAILABLE")
        self.assertEqual(findings["architecture"]["outcome"], "UNAVAILABLE")
        self.assertEqual(findings["ui_design"]["outcome"], "NOT_REQUESTED")
        self.assertNotIn("independent", findings["ui_design"]["finding"].casefold())

    def test_decision_artifact_contains_no_private_payload_or_path(self) -> None:
        serialized = json.dumps(self.decision, sort_keys=True).casefold()

        for forbidden in (
            "/users/",
            "lease_token",
            "raw_prompt",
            "transcript",
            "hidden_reasoning",
            "api_key",
        ):
            self.assertNotIn(forbidden, serialized)
        self.assertIsNone(re.search(r"\bsk-[a-z0-9_-]{20,}\b", serialized))


if __name__ == "__main__":
    unittest.main()
