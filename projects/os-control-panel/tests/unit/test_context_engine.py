from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import context_engine
from context_engine import (
    ContextAssemblyError,
    ContextPackageStore,
    ContextSourceReference,
    ContextWorkIdentity,
    SemanticResult,
    assemble_context_package,
    build_implementation_context_package,
    context_package_efficiency_decision,
    expand_context_package,
    rank_semantic_candidates,
    rebuild_project_context_index,
    retrieve_context_index,
)


def digest(value: str) -> str:
    return sha256(value.encode("utf-8")).hexdigest()


class SemanticAdapter:
    profile_fingerprint = "local-test-profile-v1"

    def query(self, query: str, source_ids: tuple[str, ...]) -> list[SemanticResult]:
        return [SemanticResult(source_id=item, score=0.9 - index * 0.1) for index, item in enumerate(source_ids)]


class FailingSemanticAdapter:
    profile_fingerprint = "local-failing-profile-v1"

    def query(self, query: str, source_ids: tuple[str, ...]) -> list[SemanticResult]:
        raise RuntimeError("offline")


class ContextEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.data_root = self.root / "runtime"
        self.project_root = self.root / "project"
        (self.project_root / "product").mkdir(parents=True)
        (self.project_root / "src").mkdir()
        (self.project_root / "tests").mkdir()
        self.patches = [
            patch.object(context_engine, "control_data_dir", lambda _project: self.data_root),
            patch.object(context_engine, "project_path", lambda _project: self.project_root),
            patch.object(context_engine, "project_id", lambda _project: "project-namespace"),
            patch.object(
                context_engine,
                "read_history",
                lambda _project, limit=None: [
                    {
                        "event_id": "approval-event",
                        "event_type": "pm_proposal_approved",
                        "proposal_id": "proposal-1",
                        "requirement_id": "R128",
                    }
                ],
            ),
            patch.object(context_engine, "project_lock"),
        ]
        for item in self.patches:
            item.start()
        context_engine.project_lock.return_value.__enter__.return_value = None
        context_engine.project_lock.return_value.__exit__.return_value = False
        self.identity = ContextWorkIdentity(
            project_name="demo",
            project_namespace="project-namespace",
            repository_namespace="demo",
            requirement_id="R128",
            task_number=452,
            work_request_id="request-1",
            role="Engineer",
            mode="implementation",
            capability="context-package",
        )

    def tearDown(self) -> None:
        for item in reversed(self.patches):
            item.stop()
        self.temporary.cleanup()

    def source(
        self,
        source_id: str,
        *,
        content: str | None = None,
        category: str = "other",
        required: bool = False,
        size_bytes: int = 100,
        privacy: str = "internal",
        project_namespace: str = "project-namespace",
        repository_namespace: str = "demo",
        conflict_key: str = "",
    ) -> ContextSourceReference:
        payload = content if content is not None else source_id
        return ContextSourceReference(
            source_id=source_id,
            category=category,
            title=source_id,
            relationship="mandatory_lineage" if required else "supporting_context",
            project_namespace=project_namespace,
            repository_namespace=repository_namespace,
            privacy_class=privacy,
            content_sha256=digest(payload),
            size_bytes=size_bytes,
            required=required,
            relevance_score=0.5,
            conflict_key=conflict_key,
        )

    def test_deterministic_assembly_reserves_lineage_and_orders_sources(self) -> None:
        sources = [
            self.source("test", category="test"),
            self.source("task", category="task", required=True),
            self.source("requirement", category="requirement", required=True),
        ]
        first = assemble_context_package(self.identity, sources, budget_bytes=1000)
        second = assemble_context_package(self.identity, reversed(sources), budget_bytes=1000)

        self.assertEqual(first.package_id, second.package_id)
        self.assertEqual(
            [item.source_id for item in first.selected_sources],
            ["requirement", "task", "test"],
        )
        self.assertEqual(first.budget.mandatory_bytes, 200)
        self.assertEqual(first.measured_unit, "bytes")
        self.assertEqual(first.budget.token_evidence, "unavailable")

    def test_required_lineage_fails_closed_for_budget_namespace_and_privacy(self) -> None:
        with self.assertRaisesRegex(ContextAssemblyError, "Mandatory lineage requires") as overflow:
            assemble_context_package(
                self.identity,
                [self.source("required", required=True, size_bytes=101)],
                budget_bytes=100,
            )
        self.assertEqual(overflow.exception.reason_code, "mandatory_lineage_overflow")

        with self.assertRaises(ContextAssemblyError) as namespace:
            assemble_context_package(
                self.identity,
                [self.source("required", required=True, project_namespace="another")],
                budget_bytes=1000,
            )
        self.assertEqual(namespace.exception.reason_code, "required_namespace")

        with self.assertRaises(ContextAssemblyError) as privacy:
            assemble_context_package(
                self.identity,
                [self.source("required", required=True, privacy="restricted")],
                budget_bytes=1000,
                allowed_privacy="internal",
            )
        self.assertEqual(privacy.exception.reason_code, "required_privacy")

    def test_deduplication_keeps_authority_and_conflicts_visible(self) -> None:
        sources = [
            self.source("requirement", content="same", category="requirement", required=True),
            self.source("duplicate", content="same", category="other"),
            self.source("new-policy", content="new", category="rules", conflict_key="retry"),
            self.source("old-policy", content="old", category="other", conflict_key="retry"),
        ]
        package = assemble_context_package(self.identity, sources, budget_bytes=1000)

        self.assertNotIn("duplicate", [item.source_id for item in package.selected_sources])
        self.assertEqual(package.exclusions[0].reason_code, "duplicate")
        self.assertEqual(package.conflicts[0].authoritative_source_id, "new-policy")
        self.assertEqual(package.conflicts[0].contrary_source_ids, ("old-policy",))

    def test_byte_identical_mandatory_anchors_are_never_deduplicated(self) -> None:
        package = assemble_context_package(
            self.identity,
            [
                self.source("requirement-anchor", content="same", category="requirement", required=True),
                self.source("approval-anchor", content="same", category="decision", required=True),
            ],
            budget_bytes=1000,
        )
        self.assertEqual(
            [item.source_id for item in package.selected_sources],
            ["requirement-anchor", "approval-anchor"],
        )
        self.assertFalse(package.exclusions)

    def test_optional_source_exclusions_are_explicit_and_stable(self) -> None:
        package = assemble_context_package(
            self.identity,
            [
                self.source("required", required=True, size_bytes=80),
                self.source("too-large", size_bytes=30),
                self.source("private", size_bytes=10, privacy="private"),
            ],
            budget_bytes=100,
            allowed_privacy="internal",
        )
        by_source = {item.source_id: item.reason_code for item in package.exclusions}
        self.assertEqual(by_source, {"private": "privacy", "too-large": "budget"})

    def test_cache_is_immutable_content_addressed_and_explains_invalidation(self) -> None:
        original = assemble_context_package(
            self.identity,
            [self.source("required", required=True)],
            budget_bytes=1000,
        )
        store = ContextPackageStore("demo")
        self.assertTrue(store.put(original))
        self.assertFalse(store.put(original))
        self.assertIsNotNone(store.compatible(original))

        changed = assemble_context_package(
            self.identity,
            [self.source("required", content="changed", required=True)],
            budget_bytes=1000,
        )
        self.assertIsNone(store.compatible(changed))
        self.assertEqual(store.miss_reason(changed), "Source fingerprint changed.")

    def test_cache_invalidation_covers_policy_capability_privacy_and_version(self) -> None:
        base = assemble_context_package(
            self.identity,
            [self.source("required", required=True)],
            budget_bytes=1000,
            allowed_privacy="internal",
            capability_fingerprint="capability-v1",
            compatibility_version="1",
        )
        store = ContextPackageStore("demo")
        store.put(base)

        cases = (
            ({"budget_bytes": 1200}, "Selection policy changed."),
            ({"capability_fingerprint": "capability-v2"}, "Capability fingerprint changed."),
            ({"allowed_privacy": "private"}, "Privacy fingerprint changed."),
            ({"compatibility_version": "2"}, "Compatibility version changed."),
        )
        for overrides, expected in cases:
            options = {
                "budget_bytes": 1000,
                "allowed_privacy": "internal",
                "capability_fingerprint": "capability-v1",
                "compatibility_version": "1",
            }
            options.update(overrides)
            candidate = assemble_context_package(
                self.identity,
                [self.source("required", required=True)],
                **options,
            )
            self.assertIsNone(store.compatible(candidate))
            self.assertEqual(store.miss_reason(candidate), expected)

    def test_corrupt_cached_record_is_isolated_from_valid_packages(self) -> None:
        package = assemble_context_package(
            self.identity,
            [self.source("required", required=True)],
            budget_bytes=1000,
        )
        store = ContextPackageStore("demo")
        store.path.parent.mkdir(parents=True, exist_ok=True)
        context_engine.atomic_write_json(
            store.path,
            [{"not": "a package"}, package.model_dump(mode="json")],
        )

        self.assertEqual([item.package_id for item in store.records()], [package.package_id])
        self.assertEqual(store.invalid_record_count(), 1)

    def test_semantic_adapter_is_optional_bounded_and_fails_back(self) -> None:
        values = [self.source("required", required=True), self.source("support")]
        ranked, status, detail = rank_semantic_candidates("query", values, None)
        self.assertEqual(status, "fallback_exact_graph")
        self.assertIn("unavailable", detail)
        self.assertEqual(len(ranked), 2)

        ranked, status, detail = rank_semantic_candidates(
            "query", values, FailingSemanticAdapter()
        )
        self.assertEqual(status, "fallback_exact_graph")
        self.assertIn("RuntimeError", detail)

        ranked, status, _detail = rank_semantic_candidates("query", values, SemanticAdapter())
        self.assertEqual(status, "used")
        self.assertEqual(ranked[0].source_id, "required")

    def test_expansion_records_lineage_and_stops_after_two_rounds(self) -> None:
        package = assemble_context_package(
            self.identity,
            [self.source("required", required=True)],
            budget_bytes=1000,
        )
        expanded = expand_context_package(
            package,
            [self.source("extra-1")],
            reason="Need test evidence",
            adapter=SemanticAdapter(),
        )
        expanded_again = expand_context_package(
            expanded,
            [self.source("extra-2")],
            reason="Need dependency evidence",
        )
        self.assertEqual(expanded.parent_package_id, package.package_id)
        self.assertEqual(expanded.expansion_history[-1].round_number, 1)
        self.assertEqual(expanded_again.expansion_history[-1].round_number, 2)
        with self.assertRaises(ContextAssemblyError) as denied:
            expand_context_package(
                expanded_again, [self.source("extra-3")], reason="More"
            )
        self.assertEqual(denied.exception.reason_code, "expansion_limit")

    def test_rebuildable_index_tracks_symbols_dependencies_and_namespace(self) -> None:
        (self.project_root / "product" / "requirements.md").write_text(
            "### R128 — Context engine\n", encoding="utf-8"
        )
        (self.project_root / "product" / "tasks.md").write_text(
            "## Task 452\n", encoding="utf-8"
        )
        (self.project_root / "memory.md").write_text("Decision context\n", encoding="utf-8")
        (self.project_root / "rules.md").write_text("Privacy rule\n", encoding="utf-8")
        (self.project_root / "src" / "sample.py").write_text(
            "import helper\n\ndef assemble_context():\n    return helper.value()\n",
            encoding="utf-8",
        )
        (self.project_root / "src" / "helper.py").write_text(
            "def value():\n    return {}\n",
            encoding="utf-8",
        )
        snapshot = rebuild_project_context_index("demo")
        again = rebuild_project_context_index("demo")

        self.assertEqual(snapshot.generation_sha256, again.generation_sha256)
        symbol = next(item for item in snapshot.records if item.relative_path == "src/sample.py")
        self.assertIn("assemble_context", symbol.symbols)
        self.assertIn("helper", symbol.dependencies)
        results = retrieve_context_index(
            snapshot,
            "R128 context",
            project_namespace="project-namespace",
            repository_namespace="demo",
        )
        self.assertTrue(any(item.category == "requirement" for item in results))
        graph_results = retrieve_context_index(
            snapshot,
            "assemble_context",
            project_namespace="project-namespace",
            repository_namespace="demo",
        )
        self.assertEqual(graph_results[0].relative_path, "src/sample.py")
        self.assertIn("src/helper.py", [item.relative_path for item in graph_results])
        with self.assertRaises(ContextAssemblyError):
            retrieve_context_index(
                snapshot,
                "R128",
                project_namespace="another",
                repository_namespace="demo",
            )

    def test_implementation_claim_builds_and_persists_attributable_package(self) -> None:
        (self.project_root / "product" / "requirements.md").write_text(
            "### R128 — Context engine\n", encoding="utf-8"
        )
        (self.project_root / "product" / "tasks.md").write_text(
            "## Task 452\n", encoding="utf-8"
        )
        (self.project_root / "memory.md").write_text("Decision context\n", encoding="utf-8")
        (self.project_root / "rules.md").write_text("Privacy rule\n", encoding="utf-8")
        package = build_implementation_context_package(
            "demo",
            requirement={"id": "R128", "title": "Context engine", "status": "IN_PROGRESS"},
            tasks=[{"number": 452, "title": "Contract", "status": "TODO"}],
            run_id="run-1",
            executor="codex",
            work_request_id="request-1",
        )

        self.assertEqual(package.identity.work_request_id, "request-1")
        self.assertEqual(len([item for item in package.selected_sources if item.required]), 4)
        stored = ContextPackageStore("demo").get(package.package_id)
        self.assertIsNotNone(stored)
        self.assertEqual(stored.package_id, package.package_id)
        self.assertTrue(stored.assembled_at)

    def test_adoption_requires_compatible_quality_controlled_outcomes(self) -> None:
        self.assertEqual(
            context_package_efficiency_decision(
                compatible_windows=True,
                successful_outcomes=1,
                quality_regressions=0,
                guardrail_regressions=0,
                measured_bytes_reduced=True,
                latency_regression=False,
                downstream_rework_regression=False,
            )[0],
            "inconclusive",
        )
        self.assertEqual(
            context_package_efficiency_decision(
                compatible_windows=True,
                successful_outcomes=5,
                quality_regressions=0,
                guardrail_regressions=0,
                measured_bytes_reduced=True,
                latency_regression=False,
                downstream_rework_regression=False,
            )[0],
            "adopt",
        )
        self.assertEqual(
            context_package_efficiency_decision(
                compatible_windows=True,
                successful_outcomes=5,
                quality_regressions=1,
                guardrail_regressions=0,
                measured_bytes_reduced=True,
                latency_regression=False,
                downstream_rework_regression=False,
            )[0],
            "reject",
        )


if __name__ == "__main__":
    unittest.main()
