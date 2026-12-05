from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
import json
import os
from pathlib import Path
from threading import RLock
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from execution import ExecutionManager, ExecutionRequest, RiskLevel, TaskType


GRAPH_CONTRACT_VERSION = "r130-execution-graph-v1"
_FORBIDDEN_OUTPUT_KEYS = {
    "api_key", "authorization", "credential", "hidden_reasoning", "lease_token",
    "password", "prompt", "secret", "token",
}


def _stable_hash(value: object) -> str:
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return sha256(encoded).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GraphModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class NodeKind(StrEnum):
    READ_ONLY = "read_only"
    MUTATION = "mutation"
    APPROVAL = "approval"
    TERMINAL = "terminal"


class NodeState(StrEnum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    WAITING = "waiting"
    WAITING_APPROVAL = "waiting_approval"
    BLOCKED = "blocked"
    FAILED = "failed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class CheckpointState(StrEnum):
    HIT = "hit"
    MISS = "miss"
    STALE = "stale"
    INVALID = "invalid"
    CORRUPT = "corrupt"
    QUARANTINED = "quarantined"


class GraphIdentity(GraphModel):
    project_name: str = Field(min_length=1)
    requirement_id: str = Field(pattern=r"^R\d+$")
    task_number: int = Field(gt=0)
    authorization_proposal_id: str = Field(min_length=1)
    authorization_proposal_revision: int = Field(gt=0)
    implementation_run_id: str = Field(min_length=1)
    requirements_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    tasks_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    context_policy_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    capability_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    privacy_namespace: str = Field(min_length=1)

    @property
    def fingerprint(self) -> str:
        return _stable_hash(self.model_dump(mode="json"))


class NodeBudget(GraphModel):
    context_bytes: int = Field(gt=0)
    elapsed_ms: int = Field(gt=0)
    retries: int = Field(default=0, ge=0, le=3)


class ExecutionNode(GraphModel):
    node_id: str = Field(pattern=r"^[a-z][a-z0-9_-]{1,63}$")
    title: str = Field(min_length=1, max_length=160)
    kind: NodeKind
    task_type: TaskType
    risk: RiskLevel
    dependencies: tuple[str, ...] = ()
    required_inputs: tuple[str, ...] = ()
    output_schema: str = Field(min_length=1)
    validator_id: str = Field(min_length=1)
    context_package_id: str = ""
    tools: tuple[str, ...] = ()
    required_capabilities: tuple[str, ...] = ()
    executor_order: tuple[str, ...] = ("deterministic", "local", "luna", "terra", "sol")
    budget: NodeBudget
    escalation_reason_codes: tuple[str, ...] = (
        "EXECUTOR_UNAVAILABLE", "INSUFFICIENT_EVIDENCE", "NODE_OUTPUT_INVALID",
    )

    @model_validator(mode="after")
    def validate_authority_shape(self) -> "ExecutionNode":
        if len(self.dependencies) != len(set(self.dependencies)):
            raise ValueError("Node dependencies must be unique")
        if self.node_id in self.dependencies:
            raise ValueError("A node cannot depend on itself")
        if len(self.tools) != len(set(self.tools)):
            raise ValueError("Node tools must be unique")
        if len(self.executor_order) != len(set(self.executor_order)):
            raise ValueError("Executor escalation cannot repeat a tier")
        if self.kind in {NodeKind.MUTATION, NodeKind.APPROVAL} and self.risk is not RiskLevel.HIGH:
            raise ValueError("Mutation and approval nodes must be high risk")
        if self.kind is NodeKind.APPROVAL and self.tools:
            raise ValueError("Approval nodes cannot grant themselves tools")
        return self


class ExecutionGraph(GraphModel):
    schema_version: str = GRAPH_CONTRACT_VERSION
    graph_id: str = Field(pattern=r"^graph_[a-f0-9]{24}$")
    identity: GraphIdentity
    nodes: tuple[ExecutionNode, ...] = Field(min_length=1, max_length=128)
    compiler_id: str = Field(min_length=1)
    compiled_at: str
    observation_only: bool = True

    @model_validator(mode="after")
    def validate_graph(self) -> "ExecutionGraph":
        node_ids = [node.node_id for node in self.nodes]
        if len(node_ids) != len(set(node_ids)):
            raise ValueError("Graph node IDs must be unique")
        known = set(node_ids)
        for node in self.nodes:
            unknown = set(node.dependencies) - known
            if unknown:
                raise ValueError(f"Unknown node dependencies: {', '.join(sorted(unknown))}")
        visiting: set[str] = set()
        visited: set[str] = set()
        by_id = {node.node_id: node for node in self.nodes}

        def visit(node_id: str) -> None:
            if node_id in visiting:
                raise ValueError("Execution graph contains a cycle")
            if node_id in visited:
                return
            visiting.add(node_id)
            for dependency in by_id[node_id].dependencies:
                visit(dependency)
            visiting.remove(node_id)
            visited.add(node_id)

        for node_id in node_ids:
            visit(node_id)
        terminal_nodes = [node for node in self.nodes if node.kind is NodeKind.TERMINAL]
        if len(terminal_nodes) != 1:
            raise ValueError("Execution graphs require exactly one terminal reconciliation node")
        dependents = {dependency for node in self.nodes for dependency in node.dependencies}
        if terminal_nodes[0].node_id in dependents:
            raise ValueError("The terminal reconciliation node cannot have dependents")
        return self

    @property
    def fingerprint(self) -> str:
        payload = self.model_dump(mode="json", exclude={"compiled_at"})
        return _stable_hash(payload)


class NodeSpec(GraphModel):
    node_id: str
    title: str
    kind: NodeKind
    task_type: TaskType
    risk: RiskLevel
    dependencies: tuple[str, ...] = ()
    output_schema: str
    validator_id: str
    context_package_id: str = ""
    tools: tuple[str, ...] = ()
    required_capabilities: tuple[str, ...] = ()
    budget: NodeBudget


def compile_known_pattern(
    identity: GraphIdentity,
    specs: Sequence[NodeSpec],
    *,
    compiler_id: str = "deterministic-known-pattern-v1",
    compiled_at: str | None = None,
) -> ExecutionGraph:
    """Compile approved node specs deterministically; never invent graph scope."""
    normalized = [spec.model_dump(mode="json") for spec in specs]
    graph_id = f"graph_{_stable_hash({'identity': identity.model_dump(mode='json'), 'nodes': normalized, 'compiler': compiler_id})[:24]}"
    return ExecutionGraph(
        graph_id=graph_id,
        identity=identity,
        nodes=tuple(ExecutionNode(**spec.model_dump()) for spec in specs),
        compiler_id=compiler_id,
        compiled_at=compiled_at or _now(),
    )


class BoundedDecomposition(GraphModel):
    identity_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    nodes: tuple[NodeSpec, ...] = Field(min_length=1, max_length=32)
    schema_validated: bool
    completeness_validated: bool
    risk_validated: bool
    capability_evidence_qualified: bool


def accept_bounded_decomposition(
    identity: GraphIdentity,
    candidate: BoundedDecomposition,
    *,
    compiled_at: str | None = None,
) -> ExecutionGraph:
    if candidate.identity_fingerprint != identity.fingerprint:
        raise ValueError("Decomposition lineage does not match the approved work identity")
    if not all((candidate.schema_validated, candidate.completeness_validated, candidate.risk_validated, candidate.capability_evidence_qualified)):
        raise ValueError("Local decomposition is not evidence-qualified")
    return compile_known_pattern(
        identity,
        candidate.nodes,
        compiler_id="bounded-local-decomposition-v1",
        compiled_at=compiled_at,
    )


class CheckpointRecord(GraphModel):
    checkpoint_id: str = Field(pattern=r"^ckpt_[a-f0-9]{24}$")
    project_namespace: str
    graph_id: str
    graph_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    node_id: str
    input_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    dependency_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    policy_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    validator_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    executor_fingerprint: str = Field(pattern=r"^[a-f0-9]{64}$")
    output_summary: dict[str, Any]
    validation_passed: bool
    created_at: str

    @model_validator(mode="after")
    def reject_sensitive_output(self) -> "CheckpointRecord":
        def walk(value: object) -> None:
            if isinstance(value, Mapping):
                for key, child in value.items():
                    normalized = str(key).strip().lower()
                    if normalized in _FORBIDDEN_OUTPUT_KEYS or any(term in normalized for term in ("password", "secret", "token")):
                        raise ValueError("Checkpoint output contains a forbidden sensitive field")
                    walk(child)
            elif isinstance(value, (list, tuple)):
                for child in value:
                    walk(child)
        walk(self.output_summary)
        if not self.validation_passed:
            raise ValueError("Only validated output may become a checkpoint")
        return self

    @classmethod
    def create(cls, **values: Any) -> "CheckpointRecord":
        identity = {key: values[key] for key in (
            "project_namespace", "graph_id", "graph_fingerprint", "node_id", "input_sha256",
            "dependency_sha256", "source_sha256", "policy_sha256", "validator_sha256",
            "executor_fingerprint", "output_summary",
        )}
        return cls(checkpoint_id=f"ckpt_{_stable_hash(identity)[:24]}", created_at=values.pop("created_at", _now()), **values)


class CheckpointExpectation(GraphModel):
    project_namespace: str
    graph_id: str
    graph_fingerprint: str
    node_id: str
    input_sha256: str
    dependency_sha256: str
    source_sha256: str
    policy_sha256: str
    validator_sha256: str


class CheckpointDecision(GraphModel):
    state: CheckpointState
    reason: str
    checkpoint: CheckpointRecord | None = None


class CheckpointStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = RLock()

    def _records(self) -> list[CheckpointRecord]:
        if not self.path.exists():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return [CheckpointRecord.model_validate(item) for item in raw]
        except json.JSONDecodeError as exc:
            raise ValueError("CORRUPT_CHECKPOINT_STORE") from exc
        except (OSError, ValueError) as exc:
            raise ValueError("INVALID_CHECKPOINT_STORE") from exc

    def put(self, record: CheckpointRecord) -> bool:
        with self._lock:
            records = self._records()
            if any(item.checkpoint_id == record.checkpoint_id for item in records):
                return False
            records.append(record)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(f"{self.path.suffix}.tmp")
            temporary.write_text(json.dumps([item.model_dump(mode="json") for item in records], sort_keys=True, indent=2), encoding="utf-8")
            os.replace(temporary, self.path)
            return True

    def evaluate(self, expected: CheckpointExpectation) -> CheckpointDecision:
        try:
            with self._lock:
                records = self._records()
        except ValueError as exc:
            state = CheckpointState.CORRUPT if str(exc) == "CORRUPT_CHECKPOINT_STORE" else CheckpointState.INVALID
            return CheckpointDecision(state=state, reason=str(exc))
        candidates = [item for item in records if item.graph_id == expected.graph_id and item.node_id == expected.node_id]
        if not candidates:
            return CheckpointDecision(state=CheckpointState.MISS, reason="CHECKPOINT_NOT_FOUND")
        record = candidates[-1]
        if record.project_namespace != expected.project_namespace:
            return CheckpointDecision(state=CheckpointState.QUARANTINED, reason="CHECKPOINT_NAMESPACE_MISMATCH")
        for field in ("graph_fingerprint", "input_sha256", "dependency_sha256", "source_sha256", "policy_sha256", "validator_sha256"):
            if getattr(record, field) != getattr(expected, field):
                return CheckpointDecision(state=CheckpointState.STALE, reason=f"CHECKPOINT_{field.upper()}_CHANGED")
        return CheckpointDecision(state=CheckpointState.HIT, reason="CHECKPOINT_COMPATIBLE", checkpoint=record)


class NodeRuntime(GraphModel):
    node_id: str
    state: NodeState = NodeState.PENDING
    attempt_count: int = Field(default=0, ge=0)
    executor: str = ""
    reason: str = ""
    checkpoint_id: str = ""
    duration_ms: int = Field(default=0, ge=0)
    validation_passed: bool = False


class SchedulingDecision(GraphModel):
    scheduled_node_ids: tuple[str, ...] = ()
    waiting_node_ids: tuple[str, ...] = ()
    blocked_node_ids: tuple[str, ...] = ()
    reason: str = ""


class GraphScheduler:
    def __init__(self, *, max_read_only_concurrency: int = 4, max_batch_context_bytes: int = 65_536):
        if max_read_only_concurrency < 1:
            raise ValueError("Read-only concurrency must be positive")
        if max_batch_context_bytes < 1:
            raise ValueError("Batch context budget must be positive")
        self.max_read_only_concurrency = max_read_only_concurrency
        self.max_batch_context_bytes = max_batch_context_bytes

    def next_batch(
        self,
        graph: ExecutionGraph,
        runtime: Mapping[str, NodeRuntime],
        *,
        available_executors: frozenset[str] | None = None,
    ) -> SchedulingDecision:
        by_id = {node.node_id: node for node in graph.nodes}
        completed = {node_id for node_id, state in runtime.items() if state.state is NodeState.COMPLETED}
        terminal_failures = {node_id for node_id, state in runtime.items() if state.state in {NodeState.FAILED, NodeState.CANCELLED}}
        running_mutation = any(runtime.get(node.node_id, NodeRuntime(node_id=node.node_id)).state is NodeState.RUNNING and node.kind is not NodeKind.READ_ONLY for node in graph.nodes)
        ready: list[ExecutionNode] = []
        blocked: list[str] = []
        waiting: list[str] = []
        for node in graph.nodes:
            state = runtime.get(node.node_id, NodeRuntime(node_id=node.node_id)).state
            if state not in {NodeState.PENDING, NodeState.READY, NodeState.WAITING}:
                continue
            if set(node.dependencies) & terminal_failures:
                blocked.append(node.node_id)
            elif not set(node.dependencies).issubset(completed):
                waiting.append(node.node_id)
            elif node.kind is NodeKind.APPROVAL:
                waiting.append(node.node_id)
            elif available_executors is not None and not set(node.executor_order) & available_executors:
                waiting.append(node.node_id)
            else:
                ready.append(node)
        dependents: dict[str, set[str]] = {node.node_id: set() for node in graph.nodes}
        for node in graph.nodes:
            for dependency in node.dependencies:
                dependents[dependency].add(node.node_id)

        def criticality(node_id: str, seen: frozenset[str] = frozenset()) -> int:
            if node_id in seen:
                return 0
            return 1 + max((criticality(item, seen | {node_id}) for item in dependents[node_id]), default=0)

        priority = lambda item: (-criticality(item.node_id), item.node_id)
        mutation = [node for node in ready if node.kind is not NodeKind.READ_ONLY]
        if running_mutation:
            return SchedulingDecision(waiting_node_ids=tuple(sorted(waiting + [node.node_id for node in ready])), blocked_node_ids=tuple(sorted(blocked)), reason="MUTATION_LANE_BUSY")
        if mutation:
            selected = sorted(mutation, key=priority)[0]
            return SchedulingDecision(scheduled_node_ids=(selected.node_id,), waiting_node_ids=tuple(sorted(waiting + [node.node_id for node in ready if node.node_id != selected.node_id])), blocked_node_ids=tuple(sorted(blocked)), reason="SERIALIZED_MUTATION")
        selected_nodes: list[ExecutionNode] = []
        context_used = 0
        for node in sorted(ready, key=priority):
            if len(selected_nodes) >= self.max_read_only_concurrency:
                break
            if context_used + node.budget.context_bytes > self.max_batch_context_bytes:
                continue
            selected_nodes.append(node)
            context_used += node.budget.context_bytes
        selected = tuple(node.node_id for node in selected_nodes)
        deferred = [node.node_id for node in ready if node.node_id not in selected]
        return SchedulingDecision(scheduled_node_ids=selected, waiting_node_ids=tuple(sorted(waiting + deferred)), blocked_node_ids=tuple(sorted(blocked)), reason="READ_ONLY_BATCH" if selected else "NO_READY_NODES")


class RoutedNodeResult(GraphModel):
    node_id: str
    state: NodeState
    executor: str
    reason: str = ""
    validation_passed: bool = False
    output_summary: dict[str, Any] = Field(default_factory=dict)


class HybridNodeRouter:
    def __init__(self, manager: ExecutionManager, validators: Mapping[str, Callable[[object], bool]]):
        self.manager = manager
        self.validators = dict(validators)

    def route(self, graph: ExecutionGraph, node: ExecutionNode, context: str) -> RoutedNodeResult:
        if node.kind is NodeKind.APPROVAL:
            return RoutedNodeResult(node_id=node.node_id, state=NodeState.WAITING_APPROVAL, executor="controller", reason="APPROVAL_REQUIRED")
        request = ExecutionRequest(
            project_id=graph.identity.project_name,
            requirement_id=graph.identity.requirement_id,
            task_id=f"{graph.identity.task_number}:{node.node_id}",
            task_type=node.task_type,
            risk=node.risk,
            required_capabilities=frozenset(node.required_capabilities),
            context=context,
            schema_required=True,
            tools_requested=frozenset(node.tools),
        )
        result = self.manager.route(request)
        executor = result.executor.identity
        if result.status in {"WAITING_FOR_EXECUTOR", "SHADOW"}:
            return RoutedNodeResult(node_id=node.node_id, state=NodeState.WAITING, executor=executor, reason=result.escalation_reason or result.status)
        if result.status != "SUCCESS":
            return RoutedNodeResult(node_id=node.node_id, state=NodeState.FAILED, executor=executor, reason=result.safe_error or result.escalation_reason or "NODE_EXECUTION_FAILED")
        validator = self.validators.get(node.validator_id)
        if validator is None or not validator(result.output):
            return RoutedNodeResult(node_id=node.node_id, state=NodeState.WAITING, executor=executor, reason="NODE_OUTPUT_INVALID")
        summary = result.output if isinstance(result.output, dict) else {"result_type": type(result.output).__name__}
        CheckpointRecord.model_validate({
            "checkpoint_id": "ckpt_" + "0" * 24, "project_namespace": graph.identity.privacy_namespace,
            "graph_id": graph.graph_id, "graph_fingerprint": graph.fingerprint, "node_id": node.node_id,
            "input_sha256": "0" * 64, "dependency_sha256": "0" * 64, "source_sha256": "0" * 64,
            "policy_sha256": "0" * 64, "validator_sha256": "0" * 64, "executor_fingerprint": "0" * 64,
            "output_summary": summary, "validation_passed": True, "created_at": _now(),
        })
        return RoutedNodeResult(node_id=node.node_id, state=NodeState.COMPLETED, executor=executor, validation_passed=True, output_summary=summary)


class MutationReceipt(GraphModel):
    mutation_id: str
    node_id: str
    result_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    committed_at: str


class GraphRuntime(GraphModel):
    graph_id: str
    graph_fingerprint: str
    nodes: tuple[NodeRuntime, ...]
    mutation_receipts: tuple[MutationReceipt, ...] = ()
    terminal_outcome: Literal["", "completed", "failed", "blocked"] = ""
    terminal_summary: str = ""
    updated_at: str


class GraphRuntimeStore:
    def __init__(self, path: Path):
        self.path = path
        self._lock = RLock()

    def _read(self) -> list[GraphRuntime]:
        if not self.path.exists():
            return []
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            return [GraphRuntime.model_validate(item) for item in raw]
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            raise ValueError("Execution graph runtime is corrupt and cannot be resumed") from exc

    def _write(self, records: Sequence[GraphRuntime]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(f"{self.path.suffix}.tmp")
        temporary.write_text(json.dumps([item.model_dump(mode="json") for item in records], sort_keys=True, indent=2), encoding="utf-8")
        os.replace(temporary, self.path)

    def put(self, runtime: GraphRuntime) -> None:
        with self._lock:
            records = [item for item in self._read() if item.graph_id != runtime.graph_id]
            records.append(runtime)
            self._write(records)

    def get(self, graph_id: str) -> GraphRuntime | None:
        with self._lock:
            return next((item for item in self._read() if item.graph_id == graph_id), None)

    def commit_mutation(self, graph_id: str, node_id: str, mutation_id: str, result: object) -> MutationReceipt:
        with self._lock:
            runtime = self.get(graph_id)
            if runtime is None:
                raise ValueError("Unknown graph runtime")
            previous = next((item for item in runtime.mutation_receipts if item.mutation_id == mutation_id), None)
            digest = _stable_hash(result)
            if previous:
                if previous.node_id != node_id or previous.result_sha256 != digest:
                    raise ValueError("Mutation idempotency identity conflicts with prior receipt")
                return previous
            receipt = MutationReceipt(mutation_id=mutation_id, node_id=node_id, result_sha256=digest, committed_at=_now())
            self.put(runtime.model_copy(update={"mutation_receipts": runtime.mutation_receipts + (receipt,), "updated_at": _now()}))
            return receipt

    def reconcile_terminal(self, graph_id: str, outcome: Literal["completed", "failed", "blocked"], summary: str) -> GraphRuntime:
        with self._lock:
            runtime = self.get(graph_id)
            if runtime is None:
                raise ValueError("Unknown graph runtime")
            if runtime.terminal_outcome:
                if runtime.terminal_outcome != outcome or runtime.terminal_summary != summary:
                    raise ValueError("Terminal graph reconciliation is ambiguous")
                return runtime
            updated = runtime.model_copy(update={"terminal_outcome": outcome, "terminal_summary": summary, "updated_at": _now()})
            self.put(updated)
            return updated


class GraphEconomics(GraphModel):
    sample_count: int = Field(ge=0)
    completed_nodes: int = Field(ge=0)
    checkpoint_reused_nodes: int = Field(ge=0)
    repeated_nodes: int = Field(ge=0)
    codex_nodes: int = Field(ge=0)
    elapsed_ms: int = Field(ge=0)
    quality_passed: bool
    estimated_cost_usd: float | None = Field(default=None, ge=0)


class EconomicsComparison(GraphModel):
    decision: Literal["adopt", "reject", "inconclusive"]
    reason: str
    repeated_nodes_delta: int
    codex_nodes_delta: int
    elapsed_ms_delta: int
    estimated_cost_usd_delta: float | None = None


def compare_graph_economics(baseline: GraphEconomics, candidate: GraphEconomics) -> EconomicsComparison:
    """Compare like-for-like evidence without inventing unavailable cost or quality claims."""
    cost_delta = None
    if baseline.estimated_cost_usd is not None and candidate.estimated_cost_usd is not None:
        cost_delta = round(candidate.estimated_cost_usd - baseline.estimated_cost_usd, 6)
    common = {
        "repeated_nodes_delta": candidate.repeated_nodes - baseline.repeated_nodes,
        "codex_nodes_delta": candidate.codex_nodes - baseline.codex_nodes,
        "elapsed_ms_delta": candidate.elapsed_ms - baseline.elapsed_ms,
        "estimated_cost_usd_delta": cost_delta,
    }
    if not candidate.quality_passed:
        return EconomicsComparison(decision="reject", reason="CANDIDATE_QUALITY_FAILED", **common)
    if not baseline.quality_passed or min(baseline.sample_count, candidate.sample_count) < 3:
        return EconomicsComparison(decision="inconclusive", reason="INSUFFICIENT_COMPARABLE_OUTCOMES", **common)
    if cost_delta is None:
        return EconomicsComparison(decision="inconclusive", reason="COST_EVIDENCE_UNAVAILABLE", **common)
    improved = common["repeated_nodes_delta"] <= 0 and common["codex_nodes_delta"] <= 0 and cost_delta < 0
    return EconomicsComparison(decision="adopt" if improved else "reject", reason="MEASURED_ECONOMICS_IMPROVED" if improved else "MEASURED_ECONOMICS_NOT_IMPROVED", **common)


def critical_path(graph: ExecutionGraph, duration_ms: Mapping[str, int]) -> tuple[str, ...]:
    """Return the deterministic longest dependency path through a validated DAG."""
    by_id = {node.node_id: node for node in graph.nodes}
    memo: dict[str, tuple[int, tuple[str, ...]]] = {}

    def longest(node_id: str) -> tuple[int, tuple[str, ...]]:
        if node_id in memo:
            return memo[node_id]
        node = by_id[node_id]
        predecessors = [longest(item) for item in node.dependencies]
        prefix = max(predecessors, default=(0, ()), key=lambda item: (item[0], item[1]))
        memo[node_id] = (prefix[0] + max(0, duration_ms.get(node_id, 0)), prefix[1] + (node_id,))
        return memo[node_id]

    return max((longest(node.node_id) for node in graph.nodes), key=lambda item: (item[0], item[1]))[1]


def project_execution_graph(graph: ExecutionGraph, runtime: GraphRuntime | None = None) -> dict[str, object]:
    runtime_by_id = {item.node_id: item for item in runtime.nodes} if runtime else {}
    return {
        "graph_id": graph.graph_id,
        "requirement_id": graph.identity.requirement_id,
        "task_number": graph.identity.task_number,
        "authority": "controller-read-only",
        "observation_only": graph.observation_only,
        "fingerprint": graph.fingerprint,
        "nodes": [
            {
                "node_id": node.node_id,
                "title": node.title,
                "kind": node.kind.value,
                "dependencies": list(node.dependencies),
                "risk": node.risk.value,
                "state": runtime_by_id.get(node.node_id, NodeRuntime(node_id=node.node_id)).state.value,
                "executor": runtime_by_id.get(node.node_id, NodeRuntime(node_id=node.node_id)).executor,
                "reason": runtime_by_id.get(node.node_id, NodeRuntime(node_id=node.node_id)).reason,
                "checkpoint_id": runtime_by_id.get(node.node_id, NodeRuntime(node_id=node.node_id)).checkpoint_id,
                "duration_ms": runtime_by_id.get(node.node_id, NodeRuntime(node_id=node.node_id)).duration_ms,
                "validation_passed": runtime_by_id.get(node.node_id, NodeRuntime(node_id=node.node_id)).validation_passed,
            }
            for node in graph.nodes
        ],
        "terminal_outcome": runtime.terminal_outcome if runtime else "",
        "updated_at": runtime.updated_at if runtime else graph.compiled_at,
    }


def empty_execution_graph_projection() -> dict[str, object]:
    return {
        "authority": "controller-read-only",
        "available": False,
        "reason": "NO_EXECUTION_GRAPH_RUNTIME",
        "graphs": [],
    }
