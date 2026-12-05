from __future__ import annotations

import ast
import json
import re
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any, Iterable, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, model_validator

from control_plane.storage import (
    atomic_write_json,
    control_data_dir,
    load_json,
    project_id,
    project_lock,
    project_path,
    read_history,
)


CONTEXT_PACKAGE_VERSION = "2026-10-11.context-package.v1"
CONTEXT_INDEX_VERSION = "2026-10-11.context-index.v1"
CONTEXT_POLICY_VERSION = "2026-10-11.deterministic-selection.v1"
MAX_EXPANSION_ROUNDS = 2
MAX_EXPANSION_SOURCES = 12

PrivacyClass = Literal["public", "internal", "private", "restricted"]
Freshness = Literal["fresh", "stale", "unavailable"]
SourceCategory = Literal[
    "requirement",
    "task",
    "rules",
    "memory",
    "decision",
    "implementation_evidence",
    "test",
    "repository_symbol",
    "dependency",
    "specialist_result",
    "other",
]

AUTHORITY_ORDER: dict[SourceCategory, int] = {
    "requirement": 10,
    "task": 20,
    "rules": 30,
    "memory": 30,
    "decision": 40,
    "implementation_evidence": 50,
    "test": 60,
    "repository_symbol": 70,
    "dependency": 80,
    "specialist_result": 90,
    "other": 100,
}
PRIVACY_ORDER: dict[PrivacyClass, int] = {
    "public": 0,
    "internal": 1,
    "private": 2,
    "restricted": 3,
}


def _stable_json(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _digest(value: object) -> str:
    return sha256(_stable_json(value).encode("utf-8")).hexdigest()


def _valid_sha(value: str) -> bool:
    return bool(re.fullmatch(r"[0-9a-f]{64}", value))


def _tokens(value: str) -> tuple[str, ...]:
    return tuple(sorted(set(re.findall(r"[a-z0-9][a-z0-9_.-]{1,63}", value.casefold()))))


class ContextEngineModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ContextWorkIdentity(ContextEngineModel):
    project_name: str = Field(min_length=1)
    project_namespace: str = Field(min_length=1)
    repository_namespace: str = Field(min_length=1)
    requirement_id: str = Field(min_length=1)
    task_number: int = Field(gt=0)
    work_request_id: str = ""
    role: str = Field(min_length=1)
    mode: str = Field(min_length=1)
    capability: str = Field(min_length=1)


class ContextSourceReference(ContextEngineModel):
    source_id: str = Field(min_length=1)
    category: SourceCategory
    title: str = Field(min_length=1)
    relationship: str = Field(min_length=1)
    project_namespace: str = Field(min_length=1)
    repository_namespace: str = Field(min_length=1)
    privacy_class: PrivacyClass
    content_sha256: str
    size_bytes: int = Field(ge=0)
    freshness: Freshness = "fresh"
    required: bool = False
    available: bool = True
    relevance_score: float = Field(default=0.0, ge=0.0, le=1.0)
    source_version: str = ""
    conflict_key: str = ""
    supersedes: tuple[str, ...] = ()
    graph_neighbors: tuple[str, ...] = ()
    safe_summary: str = ""

    @model_validator(mode="after")
    def validate_reference(self) -> "ContextSourceReference":
        if not _valid_sha(self.content_sha256):
            raise ValueError("Context sources require a lowercase SHA-256 content hash")
        if not self.available and self.freshness != "unavailable":
            raise ValueError("Unavailable sources must use unavailable freshness")
        if self.required and not self.available:
            raise ValueError("Required context sources cannot be unavailable candidates")
        return self


class ContextExclusion(ContextEngineModel):
    source_id: str
    reason_code: Literal[
        "budget",
        "duplicate",
        "privacy",
        "namespace",
        "stale",
        "unavailable",
        "policy",
        "expansion_limit",
    ]
    explanation: str
    privacy_class: PrivacyClass


class ContextConflict(ContextEngineModel):
    conflict_key: str
    authoritative_source_id: str
    contrary_source_ids: tuple[str, ...]
    resolution: str


class ContextExpansion(ContextEngineModel):
    round_number: int = Field(ge=0)
    reason: str
    added_source_ids: tuple[str, ...] = ()
    added_bytes: int = Field(ge=0)
    outcome: Literal["initial", "expanded", "denied"]


class ContextBudget(ContextEngineModel):
    limit_bytes: int = Field(gt=0)
    selected_bytes: int = Field(ge=0)
    mandatory_bytes: int = Field(ge=0)
    reused_bytes: int = Field(default=0, ge=0)
    new_bytes: int = Field(default=0, ge=0)
    token_evidence: Literal["available", "unavailable"] = "unavailable"
    host_context_evidence: Literal["available", "unavailable"] = "unavailable"

    @model_validator(mode="after")
    def validate_budget(self) -> "ContextBudget":
        if self.selected_bytes > self.limit_bytes:
            raise ValueError("Selected context exceeds its byte budget")
        if self.mandatory_bytes > self.selected_bytes:
            raise ValueError("Mandatory bytes cannot exceed selected bytes")
        if self.reused_bytes + self.new_bytes != self.selected_bytes:
            raise ValueError("Reused and new bytes must equal selected bytes")
        return self


class ContextPackage(ContextEngineModel):
    schema_version: str = CONTEXT_PACKAGE_VERSION
    package_id: str
    identity: ContextWorkIdentity
    compatibility_version: str
    selection_policy: str
    capability_fingerprint: str
    allowed_privacy: PrivacyClass
    source_set_sha256: str
    policy_sha256: str
    capability_sha256: str
    privacy_sha256: str
    selected_sources: tuple[ContextSourceReference, ...]
    exclusions: tuple[ContextExclusion, ...] = ()
    conflicts: tuple[ContextConflict, ...] = ()
    expansion_history: tuple[ContextExpansion, ...] = ()
    budget: ContextBudget
    freshness: Freshness
    semantic_status: Literal["not_requested", "used", "fallback_exact_graph"] = "not_requested"
    semantic_profile_sha256: str = ""
    parent_package_id: str = ""
    cache_status: Literal["new", "reused", "bypassed"] = "new"
    cache_reason: str = "New deterministic assembly"
    measured_unit: Literal["bytes"] = "bytes"
    host_context_limitation: str = "Host-managed context is unavailable at the OS boundary."
    assembled_at: str = ""

    @model_validator(mode="after")
    def validate_package(self) -> "ContextPackage":
        for value in (
            self.package_id,
            self.source_set_sha256,
            self.policy_sha256,
            self.capability_sha256,
            self.privacy_sha256,
        ):
            if not _valid_sha(value):
                raise ValueError("Context package fingerprints must be lowercase SHA-256 values")
        required = [source for source in self.selected_sources if source.required]
        if not required:
            raise ValueError("Context packages require mandatory lineage")
        if any(source.freshness != "fresh" for source in required):
            raise ValueError("Mandatory lineage must be fresh")
        return self


class ContextAssemblyError(ValueError):
    def __init__(self, reason_code: str, message: str) -> None:
        super().__init__(message)
        self.reason_code = reason_code


def _source_order(source: ContextSourceReference) -> tuple[int, int, float, str]:
    return (
        0 if source.required else 1,
        AUTHORITY_ORDER[source.category],
        -source.relevance_score,
        source.source_id,
    )


def _validate_candidate(
    identity: ContextWorkIdentity,
    source: ContextSourceReference,
    allowed_privacy: PrivacyClass,
) -> ContextExclusion | None:
    if (
        source.project_namespace != identity.project_namespace
        or source.repository_namespace != identity.repository_namespace
    ):
        return ContextExclusion(
            source_id=source.source_id,
            reason_code="namespace",
            explanation="Source namespace does not match the package work identity.",
            privacy_class=source.privacy_class,
        )
    if PRIVACY_ORDER[source.privacy_class] > PRIVACY_ORDER[allowed_privacy]:
        return ContextExclusion(
            source_id=source.source_id,
            reason_code="privacy",
            explanation="Source privacy class exceeds the package policy.",
            privacy_class=source.privacy_class,
        )
    if not source.available:
        return ContextExclusion(
            source_id=source.source_id,
            reason_code="unavailable",
            explanation="Source is unavailable.",
            privacy_class=source.privacy_class,
        )
    if source.freshness == "stale":
        return ContextExclusion(
            source_id=source.source_id,
            reason_code="stale",
            explanation="Source hash is stale and must be rebuilt before selection.",
            privacy_class=source.privacy_class,
        )
    return None


def _conflicts(sources: Iterable[ContextSourceReference]) -> tuple[ContextConflict, ...]:
    grouped: dict[str, list[ContextSourceReference]] = {}
    for source in sources:
        if source.conflict_key:
            grouped.setdefault(source.conflict_key, []).append(source)
    conflicts: list[ContextConflict] = []
    for key, values in sorted(grouped.items()):
        unique_hashes = {item.content_sha256 for item in values}
        if len(unique_hashes) < 2:
            continue
        ordered = sorted(values, key=_source_order)
        conflicts.append(
            ContextConflict(
                conflict_key=key,
                authoritative_source_id=ordered[0].source_id,
                contrary_source_ids=tuple(item.source_id for item in ordered[1:]),
                resolution="Canonical precedence retained; contrary evidence remains visible.",
            )
        )
    return tuple(conflicts)


def assemble_context_package(
    identity: ContextWorkIdentity,
    candidates: Iterable[ContextSourceReference],
    *,
    budget_bytes: int,
    allowed_privacy: PrivacyClass = "internal",
    compatibility_version: str = CONTEXT_PACKAGE_VERSION,
    selection_policy: str = CONTEXT_POLICY_VERSION,
    capability_fingerprint: str = "deterministic-exact-graph",
    semantic_profile_fingerprint: str = "",
    semantic_status: Literal["not_requested", "used", "fallback_exact_graph"] = "not_requested",
    parent_package_id: str = "",
    expansion_history: Iterable[ContextExpansion] = (),
    reused_source_ids: Iterable[str] = (),
) -> ContextPackage:
    if budget_bytes <= 0:
        raise ContextAssemblyError("invalid_budget", "Context budget must be positive")
    ordered = sorted(candidates, key=_source_order)
    if not ordered:
        raise ContextAssemblyError("missing_lineage", "No context sources were supplied")

    exclusions: list[ContextExclusion] = []
    eligible: list[ContextSourceReference] = []
    for source in ordered:
        exclusion = _validate_candidate(identity, source, allowed_privacy)
        if exclusion is not None:
            if source.required:
                raise ContextAssemblyError(
                    f"required_{exclusion.reason_code}",
                    f"Required source {source.source_id} cannot be selected: {exclusion.explanation}",
                )
            exclusions.append(exclusion)
        else:
            eligible.append(source)

    mandatory = [source for source in eligible if source.required]
    if not mandatory:
        raise ContextAssemblyError("missing_lineage", "Mandatory context lineage is unavailable")
    mandatory_bytes = sum(source.size_bytes for source in mandatory)
    if mandatory_bytes > budget_bytes:
        raise ContextAssemblyError(
            "mandatory_lineage_overflow",
            f"Mandatory lineage requires {mandatory_bytes} bytes but the budget is {budget_bytes} bytes",
        )

    selected: list[ContextSourceReference] = []
    selected_hashes: set[str] = set()
    used_bytes = 0
    for source in eligible:
        if source.content_sha256 in selected_hashes and not source.required:
            exclusions.append(
                ContextExclusion(
                    source_id=source.source_id,
                    reason_code="duplicate",
                    explanation="Byte-identical content is already represented by the authoritative source.",
                    privacy_class=source.privacy_class,
                )
            )
            continue
        if used_bytes + source.size_bytes > budget_bytes:
            if source.required:
                raise ContextAssemblyError(
                    "mandatory_lineage_overflow", "Mandatory lineage cannot fit the context budget"
                )
            exclusions.append(
                ContextExclusion(
                    source_id=source.source_id,
                    reason_code="budget",
                    explanation="Source did not fit after mandatory lineage and higher-ranked evidence.",
                    privacy_class=source.privacy_class,
                )
            )
            continue
        selected.append(source)
        selected_hashes.add(source.content_sha256)
        used_bytes += source.size_bytes

    source_set_sha256 = _digest([
        (
            source.source_id,
            source.content_sha256,
            source.relationship,
            source.freshness,
            source.required,
            source.relevance_score,
        )
        for source in ordered
    ])
    policy_sha256 = _digest(
        {
            "selection_policy": selection_policy,
            "budget_bytes": budget_bytes,
            "allowed_privacy": allowed_privacy,
            "identity": identity.model_dump(mode="json"),
        }
    )
    capability_sha256 = _digest(
        {
            "capability": capability_fingerprint,
            "semantic_profile": semantic_profile_fingerprint,
            "semantic_status": semantic_status,
        }
    )
    privacy_sha256 = _digest(
        {
            "allowed_privacy": allowed_privacy,
            "source_privacy": [(source.source_id, source.privacy_class) for source in selected],
        }
    )
    package_id = _digest(
        {
            "schema_version": CONTEXT_PACKAGE_VERSION,
            "compatibility_version": compatibility_version,
            "source_set_sha256": source_set_sha256,
            "policy_sha256": policy_sha256,
            "capability_sha256": capability_sha256,
            "privacy_sha256": privacy_sha256,
            "parent_package_id": parent_package_id,
            "expansion_history": [item.model_dump(mode="json") for item in expansion_history],
        }
    )
    reused = set(reused_source_ids)
    reused_bytes = sum(source.size_bytes for source in selected if source.source_id in reused)
    expansion_records = tuple(expansion_history) or (
        ContextExpansion(
            round_number=0,
            reason="Initial deterministic package",
            added_source_ids=tuple(source.source_id for source in selected),
            added_bytes=used_bytes,
            outcome="initial",
        ),
    )
    return ContextPackage(
        package_id=package_id,
        identity=identity,
        compatibility_version=compatibility_version,
        selection_policy=selection_policy,
        capability_fingerprint=capability_fingerprint,
        allowed_privacy=allowed_privacy,
        source_set_sha256=source_set_sha256,
        policy_sha256=policy_sha256,
        capability_sha256=capability_sha256,
        privacy_sha256=privacy_sha256,
        selected_sources=tuple(selected),
        exclusions=tuple(exclusions),
        conflicts=_conflicts(eligible),
        expansion_history=expansion_records,
        budget=ContextBudget(
            limit_bytes=budget_bytes,
            selected_bytes=used_bytes,
            mandatory_bytes=mandatory_bytes,
            reused_bytes=reused_bytes,
            new_bytes=used_bytes - reused_bytes,
        ),
        freshness="fresh",
        semantic_status=semantic_status,
        semantic_profile_sha256=(
            _digest(semantic_profile_fingerprint) if semantic_profile_fingerprint else ""
        ),
        parent_package_id=parent_package_id,
        cache_status="reused" if reused_bytes == used_bytes and used_bytes else "new",
        cache_reason=(
            "All selected source bytes were reused from a compatible package."
            if reused_bytes == used_bytes and used_bytes
            else "Package assembled from current source fingerprints."
        ),
    )


class SemanticResult(ContextEngineModel):
    source_id: str
    score: float = Field(ge=0.0, le=1.0)


class LocalSemanticAdapter(Protocol):
    profile_fingerprint: str

    def query(self, query: str, source_ids: tuple[str, ...]) -> list[SemanticResult]: ...


def rank_semantic_candidates(
    query: str,
    candidates: Iterable[ContextSourceReference],
    adapter: LocalSemanticAdapter | None,
    *,
    minimum_score: float = 0.5,
) -> tuple[list[ContextSourceReference], Literal["used", "fallback_exact_graph"], str]:
    values = list(candidates)
    if adapter is None:
        return values, "fallback_exact_graph", "Local semantic retrieval is unavailable."
    try:
        results = adapter.query(query, tuple(item.source_id for item in values))
    except Exception as exc:  # semantic telemetry and runtime failures cannot break exact retrieval
        return values, "fallback_exact_graph", f"Semantic adapter failed safely: {type(exc).__name__}."
    scores = {item.source_id: item.score for item in results if item.score >= minimum_score}
    ranked = [
        item.model_copy(update={"relevance_score": scores.get(item.source_id, item.relevance_score)})
        for item in values
    ]
    return sorted(ranked, key=_source_order), "used", "Local semantic candidates were bounded and reranked."


def expand_context_package(
    parent: ContextPackage,
    additional_sources: Iterable[ContextSourceReference],
    *,
    reason: str,
    adapter: LocalSemanticAdapter | None = None,
) -> ContextPackage:
    current_round = max(item.round_number for item in parent.expansion_history)
    additions = [
        item for item in additional_sources
        if item.source_id not in {source.source_id for source in parent.selected_sources}
    ]
    if current_round >= MAX_EXPANSION_ROUNDS:
        raise ContextAssemblyError("expansion_limit", "Maximum context expansion rounds reached")
    if not reason.strip():
        raise ContextAssemblyError("missing_expansion_reason", "Expansion requires a typed reason")
    if len(additions) > MAX_EXPANSION_SOURCES:
        raise ContextAssemblyError("expansion_limit", "Expansion source count exceeds the bounded limit")
    ranked, semantic_status, _detail = rank_semantic_candidates(reason, additions, adapter)
    next_round = current_round + 1
    history = (*parent.expansion_history, ContextExpansion(
        round_number=next_round,
        reason=reason.strip(),
        added_source_ids=tuple(item.source_id for item in ranked),
        added_bytes=sum(item.size_bytes for item in ranked),
        outcome="expanded",
    ))
    return assemble_context_package(
        parent.identity,
        (*parent.selected_sources, *ranked),
        budget_bytes=parent.budget.limit_bytes,
        allowed_privacy=parent.allowed_privacy,
        compatibility_version=parent.compatibility_version,
        selection_policy=parent.selection_policy,
        capability_fingerprint=parent.capability_fingerprint,
        semantic_profile_fingerprint=getattr(adapter, "profile_fingerprint", ""),
        semantic_status=semantic_status,
        parent_package_id=parent.package_id,
        expansion_history=history,
        reused_source_ids=(source.source_id for source in parent.selected_sources),
    )


class ContextIndexRecord(ContextEngineModel):
    source_id: str
    project_namespace: str
    repository_namespace: str
    category: SourceCategory
    title: str
    relative_path: str
    content_sha256: str
    size_bytes: int = Field(ge=0)
    privacy_class: PrivacyClass
    search_terms: tuple[str, ...] = ()
    symbols: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    graph_neighbors: tuple[str, ...] = ()


class ContextIndexSnapshot(ContextEngineModel):
    schema_version: str = CONTEXT_INDEX_VERSION
    project_name: str
    project_namespace: str
    repository_namespace: str
    generation_sha256: str
    records: tuple[ContextIndexRecord, ...]
    built_at: str


def _source_category(path: Path, root: Path) -> SourceCategory:
    relative = path.relative_to(root).as_posix()
    if relative == "product/requirements.md":
        return "requirement"
    if relative == "product/tasks.md":
        return "task"
    if relative.endswith("rules.md"):
        return "rules"
    if relative.endswith("memory.md"):
        return "memory"
    if relative == "product/history.jsonl":
        return "decision"
    if "/tests/" in f"/{relative}":
        return "test"
    return "repository_symbol"


def _python_metadata(text: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return (), ()
    symbols = tuple(sorted({
        node.name for node in ast.walk(tree)
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    }))
    dependencies: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            dependencies.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            dependencies.add(node.module)
    return symbols, tuple(sorted(dependencies))


def _safe_document_terms(text: str) -> tuple[str, ...]:
    """Index structural labels without retaining arbitrary document body tokens."""
    headings = " ".join(
        line.lstrip("#").strip()
        for line in text.splitlines()
        if line.lstrip().startswith("#")
    )
    identifiers = " ".join(re.findall(r"\bR\d+\b|\bTask\s+\d+\b", text, re.I))
    return _tokens(f"{headings} {identifiers}")


def rebuild_project_context_index(project_name: str) -> ContextIndexSnapshot:
    root = project_path(project_name).resolve()
    namespace = project_id(project_name)
    repository_namespace = project_name
    paths = [
        root / "product" / "requirements.md",
        root / "product" / "tasks.md",
        root / "product" / "history.jsonl",
        root / "memory.md",
        root / "rules.md",
    ]
    paths.extend(sorted((root / "src").rglob("*.py")) if (root / "src").exists() else [])
    paths.extend(sorted((root / "tests").rglob("*.py")) if (root / "tests").exists() else [])
    records: list[ContextIndexRecord] = []
    for path in sorted({item.resolve() for item in paths if item.is_file()}):
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        relative = path.relative_to(root).as_posix()
        symbols, dependencies = _python_metadata(text) if path.suffix == ".py" else ((), ())
        terms = tuple(sorted(set(_tokens(" ".join((relative, *symbols, *dependencies)))) | set(
            _safe_document_terms(text)
        )))
        source_id = f"file:{relative}"
        records.append(ContextIndexRecord(
            source_id=source_id,
            project_namespace=namespace,
            repository_namespace=repository_namespace,
            category=_source_category(path, root),
            title=path.name,
            relative_path=relative,
            content_sha256=sha256(raw).hexdigest(),
            size_bytes=len(raw),
            privacy_class="public" if root.name == "os-control-panel" else "internal",
            search_terms=terms,
            symbols=symbols,
            dependencies=dependencies,
            graph_neighbors=tuple(f"dependency:{item}" for item in dependencies),
        ))
    generation = _digest([
        (item.source_id, item.content_sha256, item.symbols, item.dependencies) for item in records
    ])
    snapshot = ContextIndexSnapshot(
        project_name=project_name,
        project_namespace=namespace,
        repository_namespace=repository_namespace,
        generation_sha256=generation,
        records=tuple(records),
        built_at=datetime.now(timezone.utc).isoformat(),
    )
    ContextIndexStore(project_name).save(snapshot)
    return snapshot


def retrieve_context_index(
    snapshot: ContextIndexSnapshot,
    query: str,
    *,
    project_namespace: str,
    repository_namespace: str,
    source_ids: Iterable[str] = (),
    limit: int = 20,
) -> list[ContextIndexRecord]:
    if (
        snapshot.project_namespace != project_namespace
        or snapshot.repository_namespace != repository_namespace
    ):
        raise ContextAssemblyError("namespace", "Context index namespace mismatch")
    wanted = set(source_ids)
    query_terms = set(_tokens(query))
    validated: list[ContextIndexRecord] = []
    for record in snapshot.records:
        if (
            record.project_namespace != project_namespace
            or record.repository_namespace != repository_namespace
        ):
            raise ContextAssemblyError("namespace", "Index record escaped its namespace")
        validated.append(record)

    scored: dict[str, tuple[int, ContextIndexRecord]] = {}
    for record in validated:
        exact = 1000 if record.source_id in wanted else 0
        overlap = len(query_terms.intersection(record.search_terms))
        if exact or overlap:
            scored[record.source_id] = (exact + (100 if overlap else 0) + overlap, record)

    # Expand one bounded graph hop from exact/term matches. Python import edges are
    # resolved against indexed module paths and symbols, so retrieval remains
    # deterministic and never escapes the project/repository namespace.
    graph_terms: set[str] = set()
    for _score, record in scored.values():
        graph_terms.update(
            neighbor.removeprefix("dependency:").casefold()
            for neighbor in record.graph_neighbors
            if neighbor.startswith("dependency:")
        )
    for record in validated:
        if record.source_id in scored or not graph_terms:
            continue
        module_path = record.relative_path.removesuffix(".py").replace("/", ".").casefold()
        module_stem = Path(record.relative_path).stem.casefold()
        symbol_terms = {item.casefold() for item in record.symbols}
        matched_edges = sum(
            1
            for dependency in graph_terms
            if dependency == module_path
            or dependency.rsplit(".", 1)[-1] == module_stem
            or dependency in symbol_terms
        )
        if matched_edges:
            scored[record.source_id] = (matched_edges, record)

    ordered = sorted(
        ((score, source_id, record) for source_id, (score, record) in scored.items()),
        key=lambda row: (-row[0], row[1]),
    )
    return [item for _score, _source_id, item in ordered[:limit]]


class ContextIndexStore:
    def __init__(self, project_name: str) -> None:
        self.project_name = project_name
        self.path = control_data_dir(project_name) / "context_engine" / "index.json"

    def load(self) -> ContextIndexSnapshot | None:
        raw = load_json(self.path, None)
        return ContextIndexSnapshot.model_validate(raw) if isinstance(raw, dict) else None

    def save(self, snapshot: ContextIndexSnapshot) -> None:
        with project_lock(self.project_name):
            atomic_write_json(self.path, snapshot.model_dump(mode="json"))


class ContextPackageStore:
    def __init__(self, project_name: str) -> None:
        self.project_name = project_name
        self.path = control_data_dir(project_name) / "context_engine" / "packages.json"

    def records(self) -> list[ContextPackage]:
        raw = load_json(self.path, [])
        if not isinstance(raw, list):
            return []
        values: list[ContextPackage] = []
        for item in raw:
            try:
                values.append(ContextPackage.model_validate(item))
            except Exception:
                continue
        return values

    def invalid_record_count(self) -> int:
        raw = load_json(self.path, [])
        if not isinstance(raw, list):
            return 1 if raw is not None else 0
        invalid = 0
        for item in raw:
            try:
                ContextPackage.model_validate(item)
            except Exception:
                invalid += 1
        return invalid

    def put(self, package: ContextPackage) -> bool:
        with project_lock(self.project_name):
            records = self.records()
            existing = next((item for item in records if item.package_id == package.package_id), None)
            if existing is not None:
                comparable = existing.model_copy(update={"assembled_at": ""})
                candidate = package.model_copy(update={"assembled_at": ""})
                if comparable.model_dump(mode="json") != candidate.model_dump(mode="json"):
                    raise ValueError("Immutable context package identity conflict")
                return False
            stored = package.model_copy(update={
                "assembled_at": package.assembled_at or datetime.now(timezone.utc).isoformat()
            })
            records.append(stored)
            atomic_write_json(
                self.path,
                [item.model_dump(mode="json") for item in sorted(records, key=lambda value: value.package_id)],
            )
            return True

    def get(self, package_id: str) -> ContextPackage | None:
        return next((item for item in self.records() if item.package_id == package_id), None)

    def compatible(self, candidate: ContextPackage) -> ContextPackage | None:
        return next(
            (
                item for item in self.records()
                if item.source_set_sha256 == candidate.source_set_sha256
                and item.policy_sha256 == candidate.policy_sha256
                and item.capability_sha256 == candidate.capability_sha256
                and item.privacy_sha256 == candidate.privacy_sha256
                and item.compatibility_version == candidate.compatibility_version
            ),
            None,
        )

    def miss_reason(self, candidate: ContextPackage) -> str:
        records = self.records()
        if not records:
            return "No cached context package exists."
        same_work = [item for item in records if item.identity == candidate.identity]
        if not same_work:
            return "Work identity changed."
        latest = same_work[-1]
        for label, field in (
            ("source fingerprint changed", "source_set_sha256"),
            ("capability fingerprint changed", "capability_sha256"),
            ("privacy fingerprint changed", "privacy_sha256"),
            ("selection policy changed", "policy_sha256"),
        ):
            if getattr(latest, field) != getattr(candidate, field):
                return label.capitalize() + "."
        if latest.compatibility_version != candidate.compatibility_version:
            return "Compatibility version changed."
        return "Cache entry was corrupt or unavailable."


def _payload_source(
    identity: ContextWorkIdentity,
    *,
    source_id: str,
    category: SourceCategory,
    title: str,
    relationship: str,
    payload: object,
    required: bool,
    privacy_class: PrivacyClass = "internal",
) -> ContextSourceReference:
    serialized = _stable_json(payload)
    return ContextSourceReference(
        source_id=source_id,
        category=category,
        title=title,
        relationship=relationship,
        project_namespace=identity.project_namespace,
        repository_namespace=identity.repository_namespace,
        privacy_class=privacy_class,
        content_sha256=sha256(serialized.encode("utf-8")).hexdigest(),
        size_bytes=len(serialized.encode("utf-8")),
        required=required,
        relevance_score=1.0 if required else 0.5,
        safe_summary=title,
    )


def build_implementation_context_package(
    project_name: str,
    *,
    requirement: dict[str, Any],
    tasks: Iterable[dict[str, Any]],
    run_id: str,
    executor: str,
    work_request_id: str = "",
    budget_bytes: int = 64_000,
) -> ContextPackage:
    """Assemble and persist one privacy-safe package for an implementation claim."""
    task_values = sorted(list(tasks), key=lambda item: int(item.get("number", 0) or 0))
    requirement_id = str(requirement.get("id", "")).strip()
    if not requirement_id or not task_values:
        raise ContextAssemblyError("missing_lineage", "Requirement and task lineage are required")
    identity = ContextWorkIdentity(
        project_name=project_name,
        project_namespace=project_id(project_name),
        repository_namespace=project_name,
        requirement_id=requirement_id,
        task_number=int(task_values[0]["number"]),
        work_request_id=work_request_id,
        role="Engineer",
        mode="implementation",
        capability="context-package",
    )
    history = read_history(project_name, limit=1_000_000)
    approval = next(
        (
            event for event in reversed(history)
            if event.get("event_type") == "pm_proposal_approved"
            and re.search(
                rf"(?<![A-Za-z0-9_-]){re.escape(requirement_id)}(?![A-Za-z0-9_-])",
                _stable_json(event),
            )
        ),
        None,
    )
    if approval is None:
        raise ContextAssemblyError(
            "missing_lineage", f"No approved authorization is attributable to {requirement_id}"
        )
    claim_identity = {
        "run_id": run_id,
        "executor": executor,
        "requirement_id": requirement_id,
        "task_numbers": [int(item["number"]) for item in task_values],
        "work_request_id": work_request_id,
    }
    candidates: list[ContextSourceReference] = [
        _payload_source(
            identity,
            source_id=f"requirement:{requirement_id}",
            category="requirement",
            title=f"Requirement {requirement_id}",
            relationship="mandatory_target",
            payload=requirement,
            required=True,
        ),
        _payload_source(
            identity,
            source_id=f"tasks:{requirement_id}",
            category="task",
            title=f"Approved tasks for {requirement_id}",
            relationship="mandatory_task_scope",
            payload=task_values,
            required=True,
        ),
        _payload_source(
            identity,
            source_id=f"approval:{approval.get('event_id', approval.get('proposal_id', 'unknown'))}",
            category="decision",
            title="Approved product authorization",
            relationship="mandatory_authorization",
            payload=approval,
            required=True,
        ),
        _payload_source(
            identity,
            source_id=f"implementation-claim:{run_id}",
            category="implementation_evidence",
            title="Implementation claim identity",
            relationship="mandatory_work_identity",
            payload=claim_identity,
            required=True,
        ),
    ]
    snapshot = rebuild_project_context_index(project_name)
    retrieved = retrieve_context_index(
        snapshot,
        " ".join([requirement_id, *[f"Task {item['number']}" for item in task_values]]),
        project_namespace=identity.project_namespace,
        repository_namespace=identity.repository_namespace,
        limit=24,
    )
    for record in retrieved:
        candidates.append(ContextSourceReference(
            source_id=record.source_id,
            category=record.category,
            title=record.title,
            relationship="exact_or_graph_retrieval",
            project_namespace=record.project_namespace,
            repository_namespace=record.repository_namespace,
            privacy_class=record.privacy_class,
            content_sha256=record.content_sha256,
            size_bytes=record.size_bytes,
            relevance_score=0.5,
            graph_neighbors=record.graph_neighbors,
            safe_summary=record.relative_path,
        ))
    package = assemble_context_package(
        identity,
        candidates,
        budget_bytes=budget_bytes,
        allowed_privacy="internal",
        capability_fingerprint=f"implementation:{CONTEXT_PACKAGE_VERSION}",
    )
    ContextPackageStore(project_name).put(package)
    return package


def context_package_efficiency_decision(
    *,
    compatible_windows: bool,
    successful_outcomes: int,
    quality_regressions: int,
    guardrail_regressions: int,
    measured_bytes_reduced: bool,
    latency_regression: bool,
    downstream_rework_regression: bool,
) -> tuple[Literal["adopt", "reject", "inconclusive"], str]:
    if not compatible_windows:
        return "inconclusive", "Baseline and candidate capability windows are incompatible."
    if quality_regressions or guardrail_regressions or downstream_rework_regression:
        return "reject", "Quality, guardrail or downstream-rework regression prevents adoption."
    if successful_outcomes < 5:
        return "inconclusive", "At least five successful comparable outcomes are required."
    if not measured_bytes_reduced:
        return "inconclusive", "No attributable context-byte reduction was demonstrated."
    if latency_regression:
        return "reject", "Latency regressed despite lower context volume."
    return "adopt", "Comparable successful outcomes improved context volume without measured regression."
