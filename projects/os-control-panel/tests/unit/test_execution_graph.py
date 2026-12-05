from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from pydantic import ValidationError


REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_ROOT = REPO_ROOT / "projects" / "os-control-panel" / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from execution import RiskLevel, TaskType  # noqa: E402
from execution_graph import (  # noqa: E402
    BoundedDecomposition, CheckpointExpectation, CheckpointRecord, CheckpointState,
    CheckpointStore, ExecutionGraph, GraphEconomics, GraphIdentity, GraphRuntime,
    GraphRuntimeStore, GraphScheduler, NodeBudget, NodeKind, NodeRuntime, NodeSpec,
    NodeState, accept_bounded_decomposition, compare_graph_economics,
    compile_known_pattern, critical_path, project_execution_graph,
)


HASH = "a" * 64


def identity() -> GraphIdentity:
    return GraphIdentity(
        project_name="os-control-panel", requirement_id="R130", task_number=468,
        authorization_proposal_id="proposal", authorization_proposal_revision=1,
        implementation_run_id="run", requirements_sha256=HASH, tasks_sha256="b" * 64,
        context_policy_sha256="c" * 64, capability_sha256="d" * 64,
        privacy_namespace="project:os-control-panel",
    )


def specs() -> tuple[NodeSpec, ...]:
    budget = NodeBudget(context_bytes=4096, elapsed_ms=30_000)
    return (
        NodeSpec(node_id="inspect", title="Inspect", kind=NodeKind.READ_ONLY, task_type=TaskType.REVIEW, risk=RiskLevel.LOW, output_schema="inspection-v1", validator_id="inspection", budget=budget),
        NodeSpec(node_id="change", title="Change", kind=NodeKind.MUTATION, task_type=TaskType.IMPLEMENTATION, risk=RiskLevel.HIGH, dependencies=("inspect",), output_schema="change-v1", validator_id="change", budget=budget),
        NodeSpec(node_id="finish", title="Finish", kind=NodeKind.TERMINAL, task_type=TaskType.CANONICAL_STATE, risk=RiskLevel.HIGH, dependencies=("change",), output_schema="terminal-v1", validator_id="terminal", budget=budget),
    )


def graph() -> ExecutionGraph:
    return compile_known_pattern(identity(), specs(), compiled_at="2026-10-12T00:00:00+00:00")


def checkpoint(**updates: object) -> CheckpointRecord:
    values: dict[str, object] = {
        "project_namespace": "project:os-control-panel", "graph_id": graph().graph_id,
        "graph_fingerprint": graph().fingerprint, "node_id": "inspect", "input_sha256": HASH,
        "dependency_sha256": "b" * 64, "source_sha256": "c" * 64,
        "policy_sha256": "d" * 64, "validator_sha256": "e" * 64,
        "executor_fingerprint": "f" * 64, "output_summary": {"count": 3},
        "validation_passed": True, "created_at": "2026-10-12T00:00:00+00:00",
    }
    values.update(updates)
    return CheckpointRecord.create(**values)


class ExecutionGraphTests(unittest.TestCase):
    def test_compilation_is_deterministic_and_rejects_cycles(self) -> None:
        first = graph()
        second = compile_known_pattern(identity(), specs(), compiled_at="2026-10-13T00:00:00+00:00")
        self.assertEqual(first.graph_id, second.graph_id)
        self.assertEqual(first.fingerprint, second.fingerprint)
        cyclic = list(specs())
        cyclic[0] = cyclic[0].model_copy(update={"dependencies": ("finish",)})
        with self.assertRaises(ValidationError):
            compile_known_pattern(identity(), cyclic)

    def test_bounded_decomposition_requires_lineage_and_evidence(self) -> None:
        candidate = BoundedDecomposition(identity_fingerprint=identity().fingerprint, nodes=specs(), schema_validated=True, completeness_validated=True, risk_validated=True, capability_evidence_qualified=False)
        with self.assertRaisesRegex(ValueError, "evidence-qualified"):
            accept_bounded_decomposition(identity(), candidate)
        accepted = accept_bounded_decomposition(identity(), candidate.model_copy(update={"capability_evidence_qualified": True}))
        self.assertEqual(accepted.compiler_id, "bounded-local-decomposition-v1")

    def test_checkpoint_reuse_is_exact_and_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            store = CheckpointStore(Path(directory) / "checkpoints.json")
            item = checkpoint()
            self.assertTrue(store.put(item))
            self.assertFalse(store.put(item))
            expected = CheckpointExpectation(**{key: getattr(item, key) for key in (
                "project_namespace", "graph_id", "graph_fingerprint", "node_id", "input_sha256",
                "dependency_sha256", "source_sha256", "policy_sha256", "validator_sha256",
            )})
            self.assertEqual(store.evaluate(expected).state, CheckpointState.HIT)
            stale = expected.model_copy(update={"source_sha256": "0" * 64})
            self.assertEqual(store.evaluate(stale).state, CheckpointState.STALE)
            foreign = expected.model_copy(update={"project_namespace": "project:other"})
            self.assertEqual(store.evaluate(foreign).state, CheckpointState.QUARANTINED)

    def test_checkpoint_rejects_sensitive_output(self) -> None:
        with self.assertRaises(ValidationError):
            checkpoint(output_summary={"api_token": "forbidden"})

    def test_corrupt_checkpoint_is_typed_and_never_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "checkpoints.json"
            path.write_text("not-json", encoding="utf-8")
            store = CheckpointStore(path)
            item = checkpoint()
            expected = CheckpointExpectation(**{key: getattr(item, key) for key in (
                "project_namespace", "graph_id", "graph_fingerprint", "node_id", "input_sha256",
                "dependency_sha256", "source_sha256", "policy_sha256", "validator_sha256",
            )})
            self.assertEqual(store.evaluate(expected).state, CheckpointState.CORRUPT)
            with self.assertRaisesRegex(ValueError, "CORRUPT"):
                store.put(item)
            self.assertEqual(path.read_text(encoding="utf-8"), "not-json")

    def test_scheduler_bounds_reads_and_serializes_mutations(self) -> None:
        g = graph()
        scheduler = GraphScheduler(max_read_only_concurrency=1)
        self.assertEqual(scheduler.next_batch(g, {}).scheduled_node_ids, ("inspect",))
        after_inspect = {"inspect": NodeRuntime(node_id="inspect", state=NodeState.COMPLETED)}
        decision = scheduler.next_batch(g, after_inspect)
        self.assertEqual(decision.scheduled_node_ids, ("change",))
        self.assertEqual(decision.reason, "SERIALIZED_MUTATION")
        failed = {"inspect": NodeRuntime(node_id="inspect", state=NodeState.FAILED)}
        self.assertIn("change", scheduler.next_batch(g, failed).blocked_node_ids)
        self.assertEqual(scheduler.next_batch(g, {}, available_executors=frozenset()).scheduled_node_ids, ())
        constrained = GraphScheduler(max_read_only_concurrency=2, max_batch_context_bytes=100)
        self.assertEqual(constrained.next_batch(g, {}).scheduled_node_ids, ())

    def test_runtime_recovery_and_exact_once_reconciliation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runtime.json"
            store = GraphRuntimeStore(path)
            initial = GraphRuntime(graph_id=graph().graph_id, graph_fingerprint=graph().fingerprint, nodes=(), updated_at="now")
            store.put(initial)
            first = store.commit_mutation(graph().graph_id, "change", "mutation-1", {"ok": True})
            self.assertEqual(first, store.commit_mutation(graph().graph_id, "change", "mutation-1", {"ok": True}))
            with self.assertRaisesRegex(ValueError, "conflicts"):
                store.commit_mutation(graph().graph_id, "change", "mutation-1", {"ok": False})
            completed = store.reconcile_terminal(graph().graph_id, "completed", "done")
            self.assertEqual(completed, GraphRuntimeStore(path).reconcile_terminal(graph().graph_id, "completed", "done"))
            with self.assertRaisesRegex(ValueError, "ambiguous"):
                store.reconcile_terminal(graph().graph_id, "failed", "different")

    def test_corrupt_runtime_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "runtime.json"
            path.write_text("not-json", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "corrupt"):
                GraphRuntimeStore(path).get("anything")

    def test_projection_is_bounded_and_critical_path_is_deterministic(self) -> None:
        projection = project_execution_graph(graph())
        self.assertEqual(projection["authority"], "controller-read-only")
        self.assertNotIn("output", str(projection).lower())
        self.assertEqual(critical_path(graph(), {"inspect": 10, "change": 20, "finish": 5}), ("inspect", "change", "finish"))

    def test_economics_requires_quality_and_comparable_evidence(self) -> None:
        baseline = GraphEconomics(sample_count=2, completed_nodes=12, checkpoint_reused_nodes=0, repeated_nodes=3, codex_nodes=5, elapsed_ms=1000, quality_passed=True, estimated_cost_usd=1.0)
        candidate = GraphEconomics(sample_count=2, completed_nodes=12, checkpoint_reused_nodes=3, repeated_nodes=0, codex_nodes=3, elapsed_ms=700, quality_passed=True, estimated_cost_usd=.6)
        self.assertEqual(compare_graph_economics(baseline, candidate).decision, "inconclusive")
        measured = compare_graph_economics(baseline.model_copy(update={"sample_count": 3}), candidate.model_copy(update={"sample_count": 3}))
        self.assertEqual(measured.decision, "adopt")
        self.assertLess(measured.estimated_cost_usd_delta or 0, 0)


if __name__ == "__main__":
    unittest.main()
