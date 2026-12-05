from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import re
from typing import Any

from pm_contract import PMFirstPartyEvidenceSource, PMMode, PMModeEvidencePacket, PMSourceState


OPTIONAL_SOURCE_KINDS = ("customer_feedback", "analytics", "experiment")
ALL_SOURCE_KINDS = (
    "product_history",
    "implementation",
    "qa",
    "release",
    *OPTIONAL_SOURCE_KINDS,
)
SAFE_REFERENCE_FIELDS = (
    "id",
    "title",
    "summary",
    "status",
    "occurred_at",
    "requirement_id",
    "metric",
    "value",
    "unit",
    "variant",
    "confidence",
    "provenance",
    "relationship",
    "lineage_identity",
)
MAX_SOURCE_BYTES = 64_000
MAX_REFERENCES = 50
TASK_PLAN_HISTORY_MAX_REFERENCES = 12
LEGACY_HISTORY_SELECTION_POLICY = "chronological-first-50.v1"
TASK_PLAN_HISTORY_SELECTION_POLICY = "target-aware-newest-first.v2"
LINEAGE_ID_FIELDS = (
    "proposal_id",
    "authorization_proposal_id",
    "authorization_id",
    "parent_proposal_id",
    "retry_authorization_id",
    "request_id",
    "origin_request_id",
    "run_id",
    "implementation_run_id",
    "diagnosis_id",
    "signal_id",
)
TARGET_ID_FIELDS = ("requirement_id", "review_target_id")
TARGET_TEXT_FIELDS = ("summary", "intent", "approval_summary", "task", "blocking_reason")
EMAIL_RE = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.I)
SECRET_RE = re.compile(r"(?i)\b(api[_ -]?key|token|password|secret)\s*[:=]\s*\S+")
BEARER_RE = re.compile(r"(?i)\bbearer\s+\S+")
PRIVATE_PATH_RE = re.compile(r"(?<!\w)/(?:Users|home)/[^\s,;]+")


def _redact(value: Any) -> Any:
    if not isinstance(value, str):
        return value
    value = EMAIL_RE.sub("[REDACTED_EMAIL]", value)
    value = SECRET_RE.sub(r"\1=[REDACTED]", value)
    value = BEARER_RE.sub("Bearer [REDACTED]", value)
    return PRIVATE_PATH_RE.sub("[REDACTED_PRIVATE_PATH]", value)


def _safe_reference(payload: dict[str, Any]) -> dict[str, Any]:
    reference: dict[str, Any] = {}
    for field in SAFE_REFERENCE_FIELDS:
        value = payload.get(field)
        if isinstance(value, (str, int, float, bool)) and str(value).strip():
            reference[field] = _redact(value)
    return reference


def _history_reference(event: dict[str, Any], *, relationship: str = "") -> dict[str, Any]:
    lineage_identity = ",".join(
        f"{field}:{str(event.get(field, '')).strip()}"
        for field in LINEAGE_ID_FIELDS
        if str(event.get(field, "")).strip()
    )
    return _safe_reference(
        {
            "id": event.get("event_id", ""),
            "title": str(event.get("event_type", "workflow_event")).replace("_", " ").title(),
            "summary": event.get("summary") or event.get("intent") or event.get("approval_summary") or "",
            "status": event.get("status", ""),
            "occurred_at": event.get("recorded_at", ""),
            "requirement_id": event.get("requirement_id", ""),
            "relationship": relationship,
            "lineage_identity": lineage_identity,
        }
    )


def _serialized_size(value: object) -> int:
    return len(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def _event_lineage_ids(event: dict[str, Any]) -> set[str]:
    return {
        str(event.get(field, "")).strip()
        for field in LINEAGE_ID_FIELDS
        if str(event.get(field, "")).strip()
    }


def _mentions_exact_target(event: dict[str, Any], target_ids: set[str]) -> bool:
    for field in TARGET_ID_FIELDS:
        if str(event.get(field, "")).strip() in target_ids:
            return True
    listed = event.get("target_requirement_ids", [])
    if isinstance(listed, list) and target_ids.intersection(str(item).strip() for item in listed):
        return True
    text = " ".join(str(event.get(field, "")) for field in TARGET_TEXT_FIELDS)
    return any(
        re.search(rf"(?<![A-Za-z0-9_-]){re.escape(target_id)}(?![A-Za-z0-9_-])", text)
        for target_id in target_ids
    )


@dataclass(frozen=True)
class _TaskPlanHistorySelection:
    references: list[dict[str, Any]]
    available: bool
    unavailable_reason: str
    source_total_count: int
    scanned_count: int
    relevant_count: int
    relevant_omitted_count: int
    lineage_omitted_count: int
    source_truncated_count: int = 0


def _event_order(history: list[dict[str, Any]], index: int) -> tuple[str, str, int]:
    event = history[index]
    raw = str(event.get("recorded_at", "")).strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        timestamp = parsed.astimezone(timezone.utc).isoformat()
    except ValueError:
        timestamp = ""
    return timestamp, str(event.get("event_id", "")), index


def _target_aware_history(
    history: list[dict[str, Any]], target_ids: set[str]
) -> _TaskPlanHistorySelection:
    """Select complete-history exact lineage, reserving governance anchors before bounding."""
    safe_total = sum(bool(_history_reference(event)) for event in history)
    relevant_indexes: set[int] = set()
    mandatory_relationships: dict[int, str] = {}
    failure = ""

    for target_id in sorted(target_ids):
        direct = {
            index for index, event in enumerate(history)
            if _mentions_exact_target(event, {target_id})
        }
        if not direct:
            failure = f"Mandatory lineage unavailable: no exact target anchor exists for {target_id}."
            break
        closure = set(direct)
        lineage_ids = set().union(*(_event_lineage_ids(history[index]) for index in direct))
        changed = True
        while changed and lineage_ids:
            changed = False
            for index, event in enumerate(history):
                if index in closure or not lineage_ids.intersection(_event_lineage_ids(event)):
                    continue
                closure.add(index)
                lineage_ids.update(_event_lineage_ids(event))
                changed = True
        relevant_indexes.update(closure)

        approval_candidates = [
            index for index in closure
            if history[index].get("event_type") == "pm_proposal_approved"
        ]
        if not approval_candidates:
            failure = f"Mandatory lineage unavailable: no exact approved authorization is provable for {target_id}."
            break
        approval = max(approval_candidates, key=lambda index: _event_order(history, index))
        proposal_id = str(history[approval].get("proposal_id", "")).strip()
        if not proposal_id:
            failure = f"Mandatory lineage unavailable: approved authorization identity is malformed for {target_id}."
            break
        source_candidates = [
            index for index in closure
            if history[index].get("event_type") == "pm_proposal_submitted"
            and str(history[index].get("proposal_id", "")).strip() == proposal_id
        ]
        request_candidates = [
            index for index in direct
            if history[index].get("event_type") == "codex_work_requested"
            and str(history[index].get("request_id", "")).strip()
        ]
        if not source_candidates or not request_candidates:
            failure = f"Mandatory lineage unavailable: linked proposal source or work request is missing for {target_id}."
            break
        target_anchor = max(direct, key=lambda index: _event_order(history, index))
        source_anchor = max(source_candidates, key=lambda index: _event_order(history, index))
        request_anchor = max(request_candidates, key=lambda index: _event_order(history, index))
        for index, relationship in (
            (target_anchor, "mandatory_target"),
            (approval, "mandatory_authorization"),
            (source_anchor, "mandatory_proposal_source"),
            (request_anchor, "mandatory_work_request"),
        ):
            raw_timestamp = str(history[index].get("recorded_at", "")).strip()
            try:
                datetime.fromisoformat(raw_timestamp.replace("Z", "+00:00"))
            except ValueError:
                failure = f"Mandatory lineage unavailable: malformed anchor timestamp for {target_id}."
                break
            if not str(history[index].get("event_id", "")).strip():
                failure = f"Mandatory lineage unavailable: malformed anchor identity for {target_id}."
                break
            mandatory_relationships[index] = relationship
        if failure:
            break

    mandatory_indexes = set(mandatory_relationships)
    mandatory_event_ids = [str(history[index].get("event_id", "")).strip() for index in mandatory_indexes]
    if not failure and len(mandatory_event_ids) != len(set(mandatory_event_ids)):
        failure = "Mandatory lineage unavailable: anchor identity is ambiguous."
    if not failure and len(mandatory_indexes) > TASK_PLAN_HISTORY_MAX_REFERENCES:
        failure = (
            "Mandatory lineage overflow: governance anchors exceed the 12-reference task-plan cap."
        )
    if failure:
        return _TaskPlanHistorySelection(
            references=[], available=False, unavailable_reason=failure,
            source_total_count=len(history), scanned_count=len(history),
            relevant_count=len(relevant_indexes),
            relevant_omitted_count=len(relevant_indexes),
            lineage_omitted_count=len(mandatory_indexes),
        )

    ordered_mandatory = sorted(mandatory_indexes, key=lambda index: _event_order(history, index), reverse=True)
    fill = sorted(relevant_indexes - mandatory_indexes, key=lambda index: _event_order(history, index), reverse=True)
    selected = ordered_mandatory + fill[: TASK_PLAN_HISTORY_MAX_REFERENCES - len(ordered_mandatory)]
    references = [
        _history_reference(
            history[index],
            relationship=mandatory_relationships.get(index, "lineage_context"),
        )
        for index in selected
    ]
    references = [reference for reference in references if reference]
    lineage_omitted = len(mandatory_indexes) - sum(
        index in mandatory_indexes for index in selected
    )
    if lineage_omitted:
        return _TaskPlanHistorySelection(
            references=[], available=False,
            unavailable_reason="Mandatory lineage overflow: a required anchor was omitted.",
            source_total_count=len(history), scanned_count=len(history),
            relevant_count=len(relevant_indexes), relevant_omitted_count=len(relevant_indexes),
            lineage_omitted_count=lineage_omitted,
        )
    return _TaskPlanHistorySelection(
        references=references, available=True, unavailable_reason="",
        source_total_count=len(history), scanned_count=len(history),
        relevant_count=len(relevant_indexes),
        relevant_omitted_count=max(0, len(relevant_indexes) - len(references)),
        lineage_omitted_count=0,
    )


def _load_optional_records(evidence_root: Path, relative_path: str) -> list[dict[str, Any]]:
    candidate = (evidence_root / relative_path).resolve()
    root = evidence_root.resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("Configured PM evidence path escapes product/evidence")
    if not candidate.is_file():
        raise FileNotFoundError(relative_path)
    if candidate.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError("Configured PM evidence source exceeds the 64KB bound")
    text = candidate.read_text(encoding="utf-8")
    if candidate.suffix == ".jsonl":
        values = [json.loads(line) for line in text.splitlines() if line.strip()]
    elif candidate.suffix == ".json":
        decoded = json.loads(text)
        values = decoded if isinstance(decoded, list) else [decoded]
    else:
        raise ValueError("Configured PM evidence sources must be JSON or JSONL")
    if not all(isinstance(item, dict) for item in values):
        raise ValueError("Configured PM evidence records must be objects")
    return [item for item in (_safe_reference(value) for value in values[:MAX_REFERENCES]) if item]


def _optional_sources(project_root: Path) -> dict[str, PMFirstPartyEvidenceSource]:
    evidence_root = project_root / "product" / "evidence"
    manifest_path = evidence_root / "sources.json"
    configured: dict[str, dict[str, Any]] = {}
    manifest_error = ""
    if manifest_path.is_file():
        try:
            if manifest_path.stat().st_size > MAX_SOURCE_BYTES:
                raise ValueError("Evidence manifest exceeds the 64KB bound")
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            if payload.get("schema_version") != "2026-07-21.pm-evidence-sources.v1":
                raise ValueError("Unsupported evidence manifest schema_version")
            entries = payload.get("sources", [])
            if not isinstance(entries, list):
                raise ValueError("Evidence manifest sources must be a list")
            for entry in entries:
                if not isinstance(entry, dict) or entry.get("kind") not in OPTIONAL_SOURCE_KINDS:
                    raise ValueError("Evidence manifest contains an unsupported source kind")
                kind = str(entry["kind"])
                if kind in configured:
                    raise ValueError(f"Duplicate configured evidence source: {kind}")
                configured[kind] = entry
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            manifest_error = str(exc)

    sources: dict[str, PMFirstPartyEvidenceSource] = {}
    for kind in OPTIONAL_SOURCE_KINDS:
        entry = configured.get(kind)
        if manifest_error:
            sources[kind] = PMFirstPartyEvidenceSource(
                kind=kind,
                configured=True,
                available=False,
                source_id=f"manifest:{kind}",
                unavailable_reason=f"Evidence manifest is invalid: {manifest_error}",
            )
            continue
        if entry is None:
            sources[kind] = PMFirstPartyEvidenceSource(
                kind=kind,
                configured=False,
                available=False,
                source_id=f"unconfigured:{kind}",
                unavailable_reason="No privacy-bounded first-party source is configured.",
            )
            continue
        owner = str(entry.get("owner", "")).strip()
        boundary = str(entry.get("privacy_boundary", "")).strip()
        relative_path = str(entry.get("path", "")).strip()
        source_id = str(entry.get("source_id", kind)).strip()
        if not owner or not boundary or not relative_path or not source_id:
            sources[kind] = PMFirstPartyEvidenceSource(
                kind=kind,
                configured=True,
                available=False,
                source_id=source_id or f"invalid:{kind}",
                owner=owner,
                privacy_boundary=boundary,
                unavailable_reason="Configured evidence requires source_id, owner, privacy_boundary, and path.",
            )
            continue
        try:
            references = _load_optional_records(evidence_root, relative_path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            sources[kind] = PMFirstPartyEvidenceSource(
                kind=kind,
                configured=True,
                available=False,
                source_id=source_id,
                owner=owner,
                privacy_boundary=boundary,
                unavailable_reason=f"Configured evidence is unavailable: {exc}",
            )
        else:
            sources[kind] = PMFirstPartyEvidenceSource(
                kind=kind,
                configured=True,
                available=bool(references),
                source_id=source_id,
                owner=owner,
                privacy_boundary=boundary,
                references=references,
                unavailable_reason="" if references else "Configured evidence contains no safe records.",
            )
    return sources


def build_pm_mode_evidence(
    project_name: str,
    mode: PMMode,
    target_requirement_ids: list[str],
    source_state: PMSourceState,
) -> PMModeEvidencePacket:
    """Build a deterministic, bounded first-party evidence availability packet."""
    from control_plane.storage import project_path, read_history
    from workspace import list_approvals, list_implementation_runs

    target_ids = {item.strip() for item in target_requirement_ids if item.strip()}
    complete_task_plan_history = mode == "task_plan" and bool(target_ids)
    history = read_history(project_name, limit=None if complete_task_plan_history else 200)
    filtered_history = []
    for event in history:
        if mode == "outcome_review" and event.get("event_type") in {
            "pm_proposal_submitted",
            "pm_proposal_rejected",
        }:
            continue
        if target_ids and mode == "outcome_review":
            if (
                event.get("requirement_id") not in target_ids
                and event.get("review_target_id") not in target_ids
            ):
                continue
        elif target_ids and event.get("requirement_id") not in {None, "", *target_ids}:
            continue
        filtered_history.append(event)
    history_selection_policy = LEGACY_HISTORY_SELECTION_POLICY
    history_omitted_count = max(0, len(filtered_history) - MAX_REFERENCES)
    selected_history = filtered_history
    task_plan_selection: _TaskPlanHistorySelection | None = None
    if mode == "task_plan" and target_ids:
        task_plan_selection = _target_aware_history(history, target_ids)
        selected_history = []
        history_omitted_count = max(
            0, task_plan_selection.source_total_count - len(task_plan_selection.references)
        )
        history_selection_policy = TASK_PLAN_HISTORY_SELECTION_POLICY
    history_refs = (
        task_plan_selection.references
        if task_plan_selection is not None
        else [item for item in (_history_reference(event) for event in selected_history) if item]
    )

    implementation_refs = []
    for run in list_implementation_runs(project_name):
        if target_ids and run.requirement_id not in target_ids:
            continue
        implementation_refs.append(
            _safe_reference(
                {
                    "id": run.run_id,
                    "title": f"{run.requirement_id} implementation",
                    "summary": run.summary or run.error,
                    "status": run.status,
                    "occurred_at": run.finished_at or run.started_at or run.created_at,
                    "requirement_id": run.requirement_id,
                }
            )
        )
    implementation_refs = [item for item in implementation_refs if item][:MAX_REFERENCES]

    qa_refs: list[dict[str, Any]] = []
    from workspace import latest_quality_review
    qa_review = latest_quality_review(project_name)
    if qa_review is not None:
        qa_refs.append(_safe_reference({"id": qa_review.review_id,
            "title": "Project QA baseline", "summary": qa_review.summary,
            "status": qa_review.status, "occurred_at": qa_review.reviewed_at}))

    release_refs: list[dict[str, Any]] = []
    for approval in list_approvals(project_name):
        requirement_id = str(approval.payload.get("requirement_id", "")).strip()
        if target_ids and requirement_id not in target_ids:
            continue
        target = (
            release_refs
            if approval.approval_type == "release_delivery"
            else qa_refs
            if "qa" in approval.approval_type or "quality" in approval.approval_type
            else None
        )
        if target is not None:
            target.append(
                _safe_reference(
                    {
                        "id": approval.approval_id,
                        "title": approval.title,
                        "summary": approval.summary,
                        "status": approval.status,
                        "occurred_at": approval.resolved_at or approval.created_at,
                        "requirement_id": requirement_id,
                    }
                )
            )
    for event in filtered_history:
        event_type = str(event.get("event_type", "")).casefold()
        target = qa_refs if "qa" in event_type or "quality" in event_type else release_refs if "release" in event_type or "publication" in event_type else None
        if target is not None:
            reference = _history_reference(event)
            if reference:
                target.append(reference)

    def canonical(
        kind: str,
        refs: list[dict[str, Any]],
        empty: str,
        *,
        selection_policy: str = "bounded-first-50.v1",
        omitted_count: int | None = None,
        available: bool | None = None,
        unavailable_reason: str | None = None,
        measurement: dict[str, int] | None = None,
    ) -> PMFirstPartyEvidenceSource:
        bounded = refs[:MAX_REFERENCES]
        measured = measurement or {}
        resolved_available = bool(bounded) if available is None else available
        return PMFirstPartyEvidenceSource(
            kind=kind,
            configured=True,
            available=resolved_available,
            source_id=f"canonical:{kind}",
            owner="AI Builder OS canonical product state",
            privacy_boundary="Safe canonical fields only",
            references=bounded,
            selection_policy=selection_policy,
            omitted_count=max(0, len(refs) - len(bounded)) if omitted_count is None else omitted_count,
            source_total_count=measured.get("source_total_count", 0),
            scanned_count=measured.get("scanned_count", 0),
            relevant_count=measured.get("relevant_count", 0),
            relevant_omitted_count=measured.get("relevant_omitted_count", 0),
            lineage_omitted_count=measured.get("lineage_omitted_count", 0),
            source_truncated_count=measured.get("source_truncated_count", 0),
            reference_payload_size=_serialized_size(bounded),
            measurement_provenance="Exact UTF-8 bytes of canonical JSON serialization of privacy-filtered references.",
            unavailable_reason=(
                unavailable_reason
                if unavailable_reason is not None
                else "" if resolved_available else empty
            ),
        )

    optional_sources = _optional_sources(project_path(project_name))
    if target_ids and mode == "outcome_review":
        for kind, source in optional_sources.items():
            matching = [
                reference
                for reference in source.references
                if str(reference.get("requirement_id", "")).strip() in target_ids
            ]
            optional_sources[kind] = source.model_copy(
                update={
                    "available": bool(matching),
                    "references": matching,
                    "unavailable_reason": (
                        ""
                        if matching
                        else "Configured evidence contains no safe records for the requested requirement."
                    ),
                }
            )

    sources = {
        "product_history": canonical(
            "product_history",
            history_refs,
            "No matching canonical history is available.",
            selection_policy=history_selection_policy,
            omitted_count=history_omitted_count,
            available=task_plan_selection.available if task_plan_selection is not None else None,
            unavailable_reason=(
                task_plan_selection.unavailable_reason
                if task_plan_selection is not None else None
            ),
            measurement=(
                {
                    "source_total_count": task_plan_selection.source_total_count,
                    "scanned_count": task_plan_selection.scanned_count,
                    "relevant_count": task_plan_selection.relevant_count,
                    "relevant_omitted_count": task_plan_selection.relevant_omitted_count,
                    "lineage_omitted_count": task_plan_selection.lineage_omitted_count,
                    "source_truncated_count": task_plan_selection.source_truncated_count,
                }
                if task_plan_selection is not None else None
            ),
        ),
        "implementation": canonical("implementation", implementation_refs, "Implementation evidence is unavailable."),
        "qa": canonical("qa", qa_refs, "QA evidence is unavailable."),
        "release": canonical("release", release_refs, "Release evidence is unavailable."),
        **optional_sources,
    }
    ordered = [sources[kind] for kind in ALL_SOURCE_KINDS]
    return PMModeEvidencePacket(
        project_name=project_name,
        mode=mode,
        target_requirement_ids=sorted(target_ids),
        sources=ordered,
        missing_sources=[item.kind for item in ordered if not item.available],
        source_state=source_state,
    )
