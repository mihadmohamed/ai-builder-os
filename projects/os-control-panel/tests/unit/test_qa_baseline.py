from __future__ import annotations
import copy
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "projects/os-control-panel/src")]
from control_plane import qa
from control_plane.storage import control_data_dir
from qa_fixture_support import registered_projects


class QABaselineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.fixture = registered_projects(self.root, implementation=True)
        self.fixture.__enter__()
        self.addCleanup(self.fixture.__exit__, None, None, None)
        self.report = {"version": 1, "scope": "full", "source_sha256": "a" * 64,
            "observed_at": "2026-10-19T21:00:00+00:00", "order": "stable", "seed": 0,
            "completed": True, "outcomes": [{"test_id": "module.Case.test_behavior", "outcome": "FAIL", "fingerprint": "b" * 64}], "diagnostic": ""}
        self.entry = {"test_id": "module.Case.test_behavior", "fingerprint": "b" * 64,
            "source_sha256": "a" * 64, "owner": "QA", "reason": "Accepted behavior requires Product Director decision",
            "evidence": "R139 baseline and R137 classification", "expires_at": "2026-10-26T00:00:00+00:00",
            "removal_condition": "Approve behavior then restore passing assertion"}

    def view(self, **kwargs):
        return qa.project_view("os-control-panel", source_sha256="a" * 64,
            now=datetime(2026, 10, 20, tzinfo=timezone.utc), **kwargs)

    def test_immutable_idempotent_concurrent_publication(self):
        with ThreadPoolExecutor(max_workers=3) as pool:
            identities = list(pool.map(lambda _: qa.publish("os-control-panel", self.report), range(6)))
        self.assertEqual(len(set(identities)), 1)
        reports = control_data_dir("os-control-panel") / "qa/reports"
        self.assertEqual(len(list(reports.glob("*.json"))), 1)
        altered = copy.deepcopy(self.report)
        altered["outcomes"][0]["fingerprint"] = "c" * 64
        self.assertNotEqual(qa.publish("os-control-panel", altered), identities[0])

    def test_quarantine_never_turns_failure_into_pass_and_expires(self):
        qa.publish("os-control-panel", self.report)
        self.assertEqual(self.view()["status"], "REGRESSION")
        qa.set_quarantine("os-control-panel", [self.entry])
        self.assertEqual(self.view()["status"], "KNOWN_FAILURES")
        self.assertEqual(len(self.view()["failures"]), 1)
        expired = qa.project_view("os-control-panel", source_sha256="a" * 64,
            now=datetime(2026, 10, 27, tzinfo=timezone.utc))
        self.assertEqual(expired["status"], "REGRESSION")

    def test_new_failure_signature_and_source_drift_fail_closed(self):
        qa.set_quarantine("os-control-panel", [self.entry])
        self.report["outcomes"][0]["fingerprint"] = "c" * 64
        qa.publish("os-control-panel", self.report)
        self.assertEqual(self.view()["status"], "REGRESSION")
        self.assertEqual(qa.project_view("os-control-panel", source_sha256="d" * 64)["status"], "STALE")

    def test_unavailable_blocked_and_green_are_distinct(self):
        self.assertIsNone(self.view())
        self.report["outcomes"] = []
        qa.publish("os-control-panel", self.report)
        self.assertEqual(self.view()["status"], "UNAVAILABLE")
        self.report["completed"] = False
        self.report["diagnostic"] = "TIMEOUT"
        qa.publish("os-control-panel", self.report)
        self.assertEqual(self.view()["status"], "BLOCKED_ENVIRONMENT")
        self.report.update(completed=True, diagnostic="", outcomes=[{"test_id": "module.Case.test_behavior", "outcome": "PASS", "fingerprint": ""}])
        qa.publish("os-control-panel", self.report)
        self.assertEqual(self.view()["status"], "PASS")

    def test_raw_output_and_malformed_or_duplicate_evidence_rejected(self):
        for field in ("raw_output", "traceback", "credentials"):
            report = dict(self.report, **{field: "private material"})
            with self.assertRaises(ValueError):
                qa.publish("os-control-panel", report)
        self.report["outcomes"] *= 2
        with self.assertRaises(ValueError):
            qa.publish("os-control-panel", self.report)
        entry = dict(self.entry, expires_at="2026-10-26")
        with self.assertRaises(ValueError):
            qa.set_quarantine("os-control-panel", [entry])

    def test_projection_has_no_exception_text_and_detects_corruption(self):
        identity = qa.publish("os-control-panel", self.report)
        text = json.dumps(self.view())
        self.assertNotIn("fingerprint", text)
        self.assertNotIn(str(self.root), text)
        path = control_data_dir("os-control-panel") / "qa/reports" / (identity + ".json")
        report = json.loads(path.read_text()); report["seed"] = 7
        path.write_text(json.dumps(report))
        with self.assertRaisesRegex(ValueError, "integrity"):
            self.view()

    def test_quality_and_pm_consume_same_canonical_review(self):
        import workspace
        from control_plane import WorkflowController
        # Current-source evidence, including a failure, must remain a failure in
        # every projection even if the legacy store contains a newer PASS.
        self.report["source_sha256"] = qa.source_digest(self.root / "projects/os-control-panel")
        identity = qa.publish("os-control-panel", self.report)
        review = workspace.latest_quality_review("os-control-panel")
        self.assertEqual(review.review_id, identity)
        self.assertEqual(review.status, "REGRESSION")
        self.assertEqual(review.raw_output, "")
        payload = WorkflowController().build_pm_evidence_packet("os-control-panel", "task_plan", ["R15"])
        self.assertIn(identity, json.dumps(payload))
        self.assertIn("REGRESSION", json.dumps(payload))

    def test_legacy_timeout_and_nonzero_exit_never_claim_high_confidence(self):
        import tools.qa_report as report
        path = self.root / "runner.py"
        path.write_text("import time; time.sleep(20)")
        result = report.run_runner(path, timeout=0.05)
        self.assertEqual(result.returncode, 124)
        self.assertIn("Low confidence", report.reliability_statement((3, 3), 1))

    def test_focused_suite_cannot_replace_full_baseline(self):
        self.report["scope"] = "focused"
        with self.assertRaisesRegex(ValueError, "full suite"):
            qa.publish("os-control-panel", self.report)
        self.assertIsNone(self.view())

    def test_replayed_older_observation_cannot_replace_latest(self):
        newer = qa.publish("os-control-panel", self.report)
        self.report["observed_at"] = "2026-10-18T21:00:00+00:00"
        qa.publish("os-control-panel", self.report)
        self.assertEqual(self.view()["id"], newer)

    def test_record_quality_action_uses_baseline_without_raw_output(self):
        import workspace
        self.report["source_sha256"] = qa.source_digest(self.root / "projects/os-control-panel")
        def execute(project):
            return qa.publish(project, self.report)
        with patch("control_plane.qa.execute_baseline", side_effect=execute) as runner:
            record = workspace.record_project_qa_review("os-control-panel")
        runner.assert_called_once_with("os-control-panel")
        self.assertEqual(record.status, "REGRESSION")
        self.assertEqual(record.raw_output, "")

    def test_runner_timeout_and_shuffle_use_bounded_owned_subprocess(self):
        path = REPO / "projects/os-control-panel/tools/qa_baseline_runner.py"
        spec = importlib.util.spec_from_file_location("qa_runner_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        # Exercise the actual subprocess lifecycle against an intentionally hung
        # synthetic copied suite; avoid recursively running this unit suite.
        fake_repo = self.root / "source"
        project = fake_repo / "projects/os-control-panel"
        (project / "tools").mkdir(parents=True)
        (project / "src").mkdir()
        (project / "tests").mkdir()
        runner = project / "tools/qa_baseline_runner.py"
        runner.write_text("import time; time.sleep(20)")
        with patch.object(module, "PROJECT", project), patch.object(module, "REPO", fake_repo):
            report, output = module.run(timeout=0.1, seed=19)
        self.assertFalse(report["completed"])
        self.assertEqual(report["diagnostic"], "TIMEOUT")
        self.assertEqual(report["order"], "shuffled")
        self.assertEqual(report["seed"], 19)

    def test_canonical_authority_preserves_inspectable_legacy_reviews(self):
        import workspace
        self.report["source_sha256"] = qa.source_digest(self.root / "projects/os-control-panel")
        identity = qa.publish("os-control-panel", self.report)
        legacy = self.root / "legacy.json"
        legacy.write_text(json.dumps([{"review_id": "legacy", "project_name": "os-control-panel",
            "mode": "deterministic", "status": "PASS", "reviewed_at": "2099-01-01T00:00:00+00:00"}]))
        with patch.object(workspace, "QUALITY_FILE", legacy):
            reviews = workspace.list_quality_reviews("os-control-panel")
            self.assertEqual([review.review_id for review in reviews], [identity, "legacy"])
            self.assertEqual(workspace.latest_quality_review("os-control-panel").status, "REGRESSION")

    def test_project_evidence_cannot_leak_to_other_project(self):
        qa.publish("os-control-panel", self.report)
        self.assertIsNone(qa.project_view("parentmate", source_sha256="a" * 64))

    def test_partial_or_empty_eval_with_zero_exit_is_still_failure(self):
        import workspace
        from types import SimpleNamespace
        for output in ("SUMMARY: 0/0 passing", "SUMMARY: 2/3 passing", "CASE unexpected: FAIL\nSUMMARY: 3/3 passing"):
            with patch("workspace.resolve_qa_runner", return_value=self.root / "runner.py"), patch(
                "workspace.run_qa_runner", return_value=SimpleNamespace(returncode=0, stdout=output, stderr="")):
                result = workspace.run_project_qa_review("parentmate")
            self.assertTrue(result.summary.startswith("FAIL:"))
