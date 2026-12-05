from __future__ import annotations

import importlib
import hashlib
import json
import secrets
import re
import subprocess
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from pm_contract import PMDecisionEnvelope, PMSourceState, PMWorkRequestPayload
from project_foundation import (
    FOUNDATION_FIELD_ORDER,
    ProjectDiscoverySession,
    ProjectFoundation,
    ProjectIdentity,
    ResearchOption,
)
from tools.project_registry import list_project_locations, resolve_project

from .approval_policy import ACTION_RISKS, EXTERNAL_APPROVAL_RISKS, build_action_descriptor
from .models import CodexWorkRequest, PMProposalRecord, WorkflowDecision, WorkPacket
from .storage import (
    append_history,
    append_history_locked,
    atomic_write_json,
    atomic_write_text,
    control_data_dir,
    load_json,
    project_lock,
    project_path,
    pre_project_data_dir,
    read_history,
    sha256_file,
    utc_now,
)


_LEASE_VERIFIER_VERSION = 1
_KNOWN_DEFECT_POLICY_VERSION = "r125-code2-v1"


def _lease_verifier(token: str, salt: str) -> str:
    """Return a one-way, per-claim verifier without retaining lease material."""
    return hashlib.sha256(f"{_LEASE_VERIFIER_VERSION}:{salt}:{token}".encode("utf-8")).hexdigest()


def _verify_lease(run: dict[str, Any], token: str) -> bool:
    salt = str(run.get("lease_verifier_salt", ""))
    expected = str(run.get("lease_verifier", ""))
    if not salt or not expected or not token:
        return False
    return secrets.compare_digest(expected, _lease_verifier(token, salt))


def _discard_lease_verifier(run: dict[str, Any]) -> None:
    run.pop("lease_token", None)  # remove legacy plaintext records on first transition
    run.pop("lease_verifier", None)
    run.pop("lease_verifier_salt", None)
    run.pop("lease_verifier_version", None)


def _stable_json_sha256(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    ).hexdigest()


def _refresh_codex_native_learning_observations(project_name: str, trigger_id: str) -> None:
    """Best-effort telemetry refresh; canonical workflow outcomes remain authoritative."""
    try:
        from system_learning import SystemLearningStore, import_codex_native_history

        SystemLearningStore(project_name).seed_context_audit_opportunities()
        import_codex_native_history(project_name)
    except Exception as exc:
        try:
            from system_learning import SystemLearningStore

            SystemLearningStore(project_name)._record_detection_failure(
                "codex-native-history", trigger_id, exc
            )
        except Exception:
            pass


def _requires_mockup_first(requirement: Any) -> bool:
    """Return whether a user-facing requirement must pass the mockup gate."""
    ui_runtime = str(getattr(requirement, "ui_runtime", "") or "").strip()
    if ui_runtime not in {"web_app", "streamlit"}:
        return False
    requirement_id = str(getattr(requirement, "id", "") or "").strip()
    effort = str(getattr(requirement, "effort", "") or "").strip().upper()
    text = " ".join(
        [
            str(getattr(requirement, "title", "") or ""),
            str(getattr(requirement, "description", "") or ""),
        ]
    ).casefold()
    major_ui_markers = (
        "navigation",
        "workflow",
        "information architecture",
        "user journey",
        "layout",
        "dashboard",
        "page",
        "screen",
        "interface",
        "visual hierarchy",
    )
    return requirement_id == "R1" or effort in {"L", "XL"} or any(marker in text for marker in major_ui_markers)


def _is_mockup_approval_task(task: Any) -> bool:
    task_text = " ".join(
        [
            str(getattr(task, "title", "") or ""),
            str(getattr(task, "goal", "") or ""),
            *[str(item) for item in getattr(task, "requirements", ())],
            *[str(item) for item in getattr(task, "constraints", ())],
            *[str(item) for item in getattr(task, "validation", ())],
        ]
    ).casefold()
    has_mockup = any(marker in task_text for marker in ("mockup", "prototype", "wireframe"))
    has_human_approval = (
        any(marker in task_text for marker in ("product director", "human review", "human approval"))
        and any(marker in task_text for marker in ("approve", "approval", "accepted"))
    )
    preserves_functionality = any(
        marker in task_text
        for marker in ("functionality-preservation", "preserve functionality", "existing behavior", "existing behaviour")
    )
    return (
        str(getattr(task, "task_type", "") or "") == "Validation Task"
        and has_mockup
        and has_human_approval
        and preserves_functionality
    )


class WorkflowController:
    """Single control plane used by Streamlit, MCP, workers, and SDK agents."""

    def __init__(self) -> None:
        # Bridge a live MCP process across the R105 document-schema upgrade.
        # New bridge processes track dependencies directly; this compatibility
        # guard upgrades an older cached workspace module after imports settle.
        import workspace as workspace_module

        if not hasattr(workspace_module.RequirementDocument, "all_requirements"):
            importlib.reload(workspace_module)

    PM_RELEVANT_HISTORY_EVENTS = {
        "intent_recorded",
        "pm_proposal_approved",
        "pm_proposal_rejected",
        "pm_derived_task_plan_auto_applied",
        "implementation_evidence_recorded",
    }
    BLOCKING_BOUNDARIES = {
        "",
        "missing_input",
        "external",
        "api_billing",
        "destructive",
        "privacy",
        "secret",
        "technical",
    }
    LEGACY_TASK_ZERO_STATUS = "RETIRED"
    LEGACY_TASK_ZERO_TITLE = "Run validation suite"
    LEGACY_TASK_ZERO_REQUIRED_PREFIX = (
        "Goal:\n"
        "Verify the current project state using the available validation mechanism.\n\n"
        "Requirements:\n"
        "- Run the project validation suite\n"
        "- Report pass/fail clearly\n"
        "- Highlight missing fixtures or tooling gaps if validation is not yet ready\n\n"
        "Validation:\n"
        "- Use the project-local deterministic validation runner\n"
        "- Report whether the validation path itself is missing or incomplete\n\n"
        "Output:\n"
    )
    LEGACY_TASK_ZERO_EVIDENCE_EVENTS = {
        "implementation_evidence_recorded",
        "automatic_delivery_reconciled",
        "partial_delivery_reconciled",
        "requirement_retired",
    }

    @staticmethod
    def _legacy_task_zero_body_matches(body: str) -> bool:
        normalized = body.replace("\r\n", "\n").strip()
        if not normalized.startswith(WorkflowController.LEGACY_TASK_ZERO_REQUIRED_PREFIX):
            return False
        output_and_rules = normalized[len(WorkflowController.LEGACY_TASK_ZERO_REQUIRED_PREFIX):]
        output, separator, task_rules = output_and_rules.partition("\n\n## Task Rules\n\n")
        output_lines = [line for line in output.splitlines() if line.strip()]
        if not output_lines or any(not line.startswith("- ") for line in output_lines):
            return False
        if separator:
            rule_lines = [line for line in task_rules.splitlines() if line.strip()]
            if not rule_lines or any(not line.startswith("- ") for line in rule_lines):
                return False
        return True

    @staticmethod
    def _legacy_task_zero_evidence_is_valid(event: dict[str, Any]) -> bool:
        event_type = str(event.get("event_type", ""))
        completed = event.get("completed_task_numbers")
        if event_type == "implementation_evidence_recorded":
            return (
                str(event.get("status", "")).upper() == "COMPLETED"
                and isinstance(event.get("tests"), list)
                and bool(event.get("tests"))
            )
        if event_type == "automatic_delivery_reconciled":
            return isinstance(completed, list) and bool(completed)
        if event_type == "partial_delivery_reconciled":
            return (
                isinstance(completed, list)
                and bool(completed)
                and event.get("remaining_task_numbers") == []
            )
        if event_type == "requirement_retired":
            return bool(str(event.get("authorization", "")).strip()) and bool(
                str(event.get("reason", "")).strip()
            )
        return False

    def list_projects(self) -> list[str]:
        return [item.name for item in list_project_locations()]

    @staticmethod
    def _pre_project_session_path(session_id: str):
        clean_session_id = session_id.strip()
        if not re.fullmatch(r"[0-9a-f-]{36}", clean_session_id):
            raise ValueError("Invalid pre-project discovery session ID")
        return pre_project_data_dir() / f"{clean_session_id}.json"

    def start_project_discovery(
        self,
        identity: dict[str, Any],
        *,
        execution_backend: str = "codex_native",
    ) -> dict[str, Any]:
        session = ProjectDiscoverySession(
            execution_backend=execution_backend,
            foundation=ProjectFoundation(identity=ProjectIdentity.model_validate(identity)),
        )
        atomic_write_json(
            self._pre_project_session_path(session.session_id),
            session.model_dump(mode="json"),
        )
        return session.model_dump(mode="json")

    def get_project_discovery(self, session_id: str) -> dict[str, Any]:
        payload = load_json(self._pre_project_session_path(session_id), None)
        if payload is None:
            raise ValueError(f"Unknown pre-project discovery session: {session_id}")
        return ProjectDiscoverySession.model_validate(payload).model_dump(mode="json")

    def update_project_discovery_field(
        self,
        session_id: str,
        field: str,
        *,
        value: str = "",
        provenance: str = "user_provided",
        rationale: str = "",
    ) -> dict[str, Any]:
        path = self._pre_project_session_path(session_id)
        session = ProjectDiscoverySession.model_validate(self.get_project_discovery(session_id))
        if field not in FOUNDATION_FIELD_ORDER:
            raise ValueError(f"Unknown project-foundation field: {field}")
        if provenance == "user_provided":
            foundation = session.foundation.accept_user_answer(field, value)  # type: ignore[arg-type]
        elif provenance == "assumption_accepted":
            foundation = session.foundation.accept_assumption(field, value, rationale)  # type: ignore[arg-type]
        elif provenance == "not_applicable":
            foundation = session.foundation.mark_not_applicable(field, rationale)  # type: ignore[arg-type]
        else:
            raise ValueError("Use explicit research-option selection for research-backed values")
        updated = session.with_foundation(foundation)
        atomic_write_json(path, updated.model_dump(mode="json"))
        return updated.model_dump(mode="json")

    def offer_project_discovery_research(
        self,
        session_id: str,
        field: str,
        options: list[dict[str, Any]],
    ) -> dict[str, Any]:
        path = self._pre_project_session_path(session_id)
        session = ProjectDiscoverySession.model_validate(self.get_project_discovery(session_id))
        offered = session.offer_research(  # type: ignore[arg-type]
            field,
            [ResearchOption.model_validate(option) for option in options],
        )
        atomic_write_json(path, offered.model_dump(mode="json"))
        return offered.model_dump(mode="json")

    def select_project_discovery_research(
        self,
        session_id: str,
        field: str,
        option_id: str,
    ) -> dict[str, Any]:
        path = self._pre_project_session_path(session_id)
        session = ProjectDiscoverySession.model_validate(self.get_project_discovery(session_id))
        selected = session.select_research(field, option_id)  # type: ignore[arg-type]
        atomic_write_json(path, selected.model_dump(mode="json"))
        return selected.model_dump(mode="json")

    def prepare_pre_project_proposal(self, session_id: str) -> dict[str, Any]:
        path = self._pre_project_session_path(session_id)
        session = ProjectDiscoverySession.model_validate(self.get_project_discovery(session_id))
        revision = session.proposal.revision + 1 if session.proposal is not None else 1
        prepared = session.prepare_proposal(revision=revision)
        atomic_write_json(path, prepared.model_dump(mode="json"))
        return prepared.model_dump(mode="json")

    def approve_pre_project_proposal(
        self,
        session_id: str,
        *,
        exact_seal: str,
        actor: str,
    ) -> dict[str, Any]:
        path = self._pre_project_session_path(session_id)
        session = ProjectDiscoverySession.model_validate(self.get_project_discovery(session_id))
        approved = session.approve(exact_seal=exact_seal, actor=actor)
        atomic_write_json(path, approved.model_dump(mode="json"))
        return approved.model_dump(mode="json")

    def snapshot(self, project_name: str) -> dict[str, Any]:
        from workspace import active_approvals, list_implementation_runs, load_requirement_document, load_task_document

        location = resolve_project(project_name)
        root = location.workspace_path
        memory_path = root / "memory.md"
        if not memory_path.exists():
            memory_path = root / "product" / "memory.md"
        pending_sdk_runs = load_json(control_data_dir(project_name) / "pending_agent_runs.json", [])
        requirements = load_requirement_document(project_name)
        tasks = load_task_document(project_name)
        return {
            "project_name": project_name,
            "project_id": location.project_id,
            "project_location": {
                "name": location.name,
                "display_name": location.display_name,
                "mode": location.mode,
                "visibility": location.visibility,
                "ownership": location.ownership,
                "repository": location.repository if location.visibility == "public" else "",
                "default_branch": location.default_branch,
                "external": location.is_external,
            },
            "requirements": [asdict(item) for item in requirements.all_requirements],
            "tasks": [asdict(item) for item in tasks.tasks],
            "approvals": [asdict(item) for item in active_approvals(project_name)],
            "sdk_approvals": [
                {
                    "run_id": item.get("run_id", ""),
                    "trace_id": item.get("trace_id", ""),
                    "source": item.get("source", ""),
                    "created_at": item.get("created_at", ""),
                    "approvals": item.get("approvals", []),
                }
                for item in pending_sdk_runs
                if item.get("status") == "AWAITING_APPROVAL"
            ],
            "implementation_runs": [asdict(item) for item in list_implementation_runs(project_name)[:10]],
            "codex_work_requests": [item.to_dict() for item in self.list_codex_work_requests(project_name)[:20]],
            "pm_proposals": self.list_pm_proposals(
                project_name,
                statuses=("PENDING_APPROVAL", "NEEDS_INPUT"),
            )[:20],
            "canonical_hashes": {
                "requirements": sha256_file(root / "product" / "requirements.md"),
                "tasks": sha256_file(root / "product" / "tasks.md"),
                "memory": sha256_file(memory_path),
            },
        }

    @staticmethod
    def _legacy_task_zero_identity(task: Any, position: int) -> str:
        return _stable_json_sha256(
            {
                "number": task.number,
                "title": task.title,
                "task_type": task.task_type,
                "status": task.status,
                "requirements": list(task.requirements),
                "body": task.body,
                "position": position,
                "task_type_explicit": task.task_type_explicit,
            }
        )

    @staticmethod
    def _replace_legacy_task_zero_status(source: str) -> str:
        """Replace only the Task 0 status token, preserving every other byte."""
        start = re.search(r"(?m)^## Task 0:[^\r\n]*(?:\r?\n)", source)
        if start is None:
            raise ValueError("Legacy Task 0 source block is missing")
        following = re.search(r"(?m)^## Task \d+:", source[start.end():])
        end = start.end() + following.start() if following is not None else len(source)
        block = source[start.start():end]
        status_pattern = re.compile(r"(?m)^(Status:[ \t]*)TODO([ \t]*)(\r?\n|$)")
        matches = list(status_pattern.finditer(block))
        if len(matches) != 1:
            raise ValueError("Legacy Task 0 must contain exactly one TODO status line")
        updated = status_pattern.sub(r"\1RETIRED\2\3", block, count=1)
        return source[:start.start()] + updated + source[end:]

    @staticmethod
    def _validate_legacy_prepared_transaction(
        transaction: dict[str, Any],
        *,
        payload: dict[str, Any],
        payload_sha256: str,
        authorization_seal: str,
    ) -> tuple[str, str, dict[str, Any]]:
        """Validate private recovery state before it can affect canonical files."""
        if (
            transaction.get("status") != "PREPARED"
            or transaction.get("idempotency_key") != payload["idempotency_key"]
            or transaction.get("payload") != payload
            or transaction.get("payload_sha256") != payload_sha256
            or transaction.get("authorization_seal") != authorization_seal
        ):
            raise ValueError("Another legacy Task 0 reconciliation transaction requires recovery")
        before_text = transaction.get("tasks_before_text")
        after_text = transaction.get("tasks_after_text")
        event = transaction.get("history_event")
        evidence_projection = transaction.get("evidence_projection")
        if not isinstance(before_text, str) or not isinstance(after_text, str) or not isinstance(event, dict):
            raise ValueError("Legacy reconciliation recovery record is malformed")
        if not isinstance(evidence_projection, list) or any(
            not isinstance(item, dict) for item in evidence_projection
        ):
            raise ValueError("Legacy reconciliation recovery evidence is malformed")
        before_sha256 = hashlib.sha256(before_text.encode("utf-8")).hexdigest()
        after_sha256 = hashlib.sha256(after_text.encode("utf-8")).hexdigest()
        if (
            transaction.get("tasks_before_sha256") != before_sha256
            or transaction.get("tasks_after_sha256") != after_sha256
            or payload["source_tasks_sha256"] != before_sha256
            or WorkflowController._replace_legacy_task_zero_status(before_text) != after_text
        ):
            raise ValueError("Legacy reconciliation recovery record failed task integrity checks")
        expected_event_fields = {
            "event_type": "legacy_task_zero_reconciled",
            "source": "deterministic-controller",
            "authorization_seal": authorization_seal,
            "task_number": 0,
            "before_status": "TODO",
            "after_status": WorkflowController.LEGACY_TASK_ZERO_STATUS,
            "source_requirements_sha256": payload["source_requirements_sha256"],
            "source_tasks_before_sha256": before_sha256,
            "source_tasks_after_sha256": after_sha256,
            "approval_payload_sha256": _stable_json_sha256(payload),
            "payload_sha256": payload_sha256,
            "idempotency_key": payload["idempotency_key"],
            "evidence_event_ids": payload["evidence_event_ids"],
        }
        if any(event.get(key) != value for key, value in expected_event_fields.items()):
            raise ValueError("Legacy reconciliation recovery record failed history integrity checks")
        if transaction.get("history_event_sha256") != _stable_json_sha256(event):
            raise ValueError("Legacy reconciliation recovery event hash is invalid")
        if (
            [item.get("event_id") for item in evidence_projection]
            != payload["evidence_event_ids"]
            or event.get("evidence_sha256") != _stable_json_sha256(evidence_projection)
            or transaction.get("evidence_projection_sha256")
            != _stable_json_sha256(evidence_projection)
        ):
            raise ValueError("Legacy reconciliation recovery evidence integrity is invalid")
        return before_text, after_text, event

    def _legacy_task_zero_context(self, project_name: str) -> dict[str, Any]:
        from workspace import (
            IMPLEMENTATION_ACTIVE_STATES,
            list_implementation_runs,
            load_requirement_document,
            load_task_document,
        )

        root = project_path(project_name)
        requirements = load_requirement_document(project_name)
        tasks = load_task_document(project_name)
        zero_tasks = [
            (position, task)
            for position, task in enumerate(tasks.tasks)
            if task.number == 0
        ]
        blockers: list[str] = []
        if len(zero_tasks) != 1:
            blockers.append("Exactly one Task 0 record is required.")
            position, task = -1, None
        else:
            position, task = zero_tasks[0]
        known_statuses = {
            record.id: record.status.strip().upper()
            for record in requirements.all_requirements
        }
        terminal_requirement_statuses = {"DONE", "RETIRED"}
        if task is not None:
            if position != 0:
                blockers.append("The legacy scaffold Task 0 must remain the first task record.")
            if task.status.strip().upper() != "TODO":
                blockers.append("Task 0 is not unresolved legacy work.")
            if task.title.strip() != self.LEGACY_TASK_ZERO_TITLE:
                blockers.append("Task 0 does not match the legacy scaffold title.")
            if task.task_type.strip() != "Validation Task":
                blockers.append("Task 0 does not match the legacy validation-task type.")
            if tuple(task.requirements) != ("R0",):
                blockers.append("Task 0 does not carry the exact unresolved legacy R0 link.")
            if any(requirement_id in known_statuses for requirement_id in task.requirements):
                blockers.append("Task 0 links to a known canonical requirement.")
            if not self._legacy_task_zero_body_matches(task.body):
                blockers.append("Task 0 does not match the verified legacy scaffold validation body.")
        if not any(item.number > 0 for item in tasks.tasks):
            blockers.append("A legacy scaffold record requires preserved positive-number delivery tasks.")
        active_requirements = sorted(
            requirement_id
            for requirement_id, status in known_statuses.items()
            if status not in terminal_requirement_statuses
        )
        if active_requirements:
            blockers.append(
                "Canonical requirements still contain genuine active work: "
                + ", ".join(active_requirements)
                + "."
            )
        active_tasks = sorted(
            item.number
            for item in tasks.tasks
            if item.number != 0 and item.status.strip().upper() in {"TODO", "IN_PROGRESS"}
        )
        if active_tasks:
            blockers.append(
                "Positive-number tasks still contain genuine active work: "
                + ", ".join(str(item) for item in active_tasks)
                + "."
            )
        active_requests = [
            item.request_id
            for item in self.list_codex_work_requests(
                project_name,
                statuses=("READY_FOR_CODEX", "CLAIMED_BY_CODEX"),
            )
            if item.request_kind == "implementation"
        ]
        active_runs = [
            item.run_id
            for item in list_implementation_runs(project_name)
            if item.status in IMPLEMENTATION_ACTIVE_STATES
        ]
        claimed_runs = [
            str(item.get("run_id", ""))
            for item in load_json(
                control_data_dir(project_name) / "interactive_runs.json", []
            )
            if str(item.get("status", "")).upper() == "CLAIMED"
        ]
        if active_requests or active_runs or claimed_runs:
            blockers.append(
                "Active implementation authority still represents genuine work."
            )

        candidates: list[dict[str, str]] = []
        for event in read_history(project_name, limit=1_000_000):
            event_type = str(event.get("event_type", ""))
            requirement_id = str(event.get("requirement_id", ""))
            event_id = str(event.get("event_id", ""))
            actor = str(event.get("actor", ""))
            if (
                event_type not in self.LEGACY_TASK_ZERO_EVIDENCE_EVENTS
                or not event_id
                or not actor
                or requirement_id not in known_statuses
                or known_statuses[requirement_id] not in terminal_requirement_statuses
            ):
                continue
            if not self._legacy_task_zero_evidence_is_valid(event):
                continue
            candidates.append(
                {
                    "event_id": event_id,
                    "event_type": event_type,
                    "requirement_id": requirement_id,
                    "actor_sha256": hashlib.sha256(actor.encode("utf-8")).hexdigest(),
                    "recorded_at": str(event.get("recorded_at", "")),
                }
            )
        if not candidates:
            blockers.append(
                "No attributable completed or superseding canonical delivery evidence is available."
            )
        identity = self._legacy_task_zero_identity(task, position) if task is not None else ""
        return {
            "task": task,
            "task_position": position,
            "task_identity_sha256": identity,
            "requirements_sha256": sha256_file(root / "product" / "requirements.md"),
            "tasks_sha256": sha256_file(root / "product" / "tasks.md"),
            "eligible": not blockers,
            "blockers": blockers,
            "evidence_candidates": candidates,
        }

    def inspect_legacy_task_zero(self, project_name: str) -> dict[str, Any]:
        """Inspect one exact legacy scaffold Task 0 without changing canonical state."""
        context = self._legacy_task_zero_context(project_name)
        task = context.pop("task")
        return {
            "project_name": project_name,
            "state": "ELIGIBLE" if context["eligible"] else "INELIGIBLE",
            "task_number": 0,
            "task_title": task.title if task is not None else "",
            "task_status": task.status if task is not None else "",
            "task_requirements": list(task.requirements) if task is not None else [],
            **context,
        }

    @staticmethod
    def _legacy_task_zero_reconciliation_payload(
        project_name: str,
        *,
        task_identity_sha256: str,
        reason: str,
        evidence_event_ids: list[str],
        source_requirements_sha256: str,
        source_tasks_sha256: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        clean_reason = " ".join(reason.split())
        clean_key = idempotency_key.strip()
        evidence_ids = [item.strip() for item in evidence_event_ids]
        if len(clean_reason) < 12 or len(clean_reason) > 480:
            raise ValueError("Legacy reconciliation requires a bounded explicit reason")
        if re.search(
            r"(?:/Users/|[A-Za-z]:\\\\Users\\\\|sk-[A-Za-z0-9_-]{10,}|"
            r"gh[pousr]_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{12,}|"
            r"(?:password|token|authorization)\s*[:=]|https?://[^\s/@]+:[^\s/@]+@)",
            clean_reason,
            re.IGNORECASE,
        ):
            raise ValueError("Legacy reconciliation reason must be privacy-safe")
        if not re.fullmatch(r"[A-Za-z0-9._:-]{8,240}", clean_key):
            raise ValueError("Legacy reconciliation requires a stable idempotency key")
        if not re.fullmatch(r"[0-9a-f]{64}", task_identity_sha256):
            raise ValueError("Legacy reconciliation requires the exact Task 0 identity hash")
        if not re.fullmatch(r"[0-9a-f]{64}", source_requirements_sha256) or not re.fullmatch(
            r"[0-9a-f]{64}", source_tasks_sha256
        ):
            raise ValueError("Legacy reconciliation requires exact canonical source hashes")
        if (
            not evidence_ids
            or len(evidence_ids) != len(set(evidence_ids))
            or len(evidence_ids) > 20
            or any(not re.fullmatch(r"[A-Za-z0-9._:-]{8,160}", item) for item in evidence_ids)
        ):
            raise ValueError("Legacy reconciliation requires unique attributable evidence event IDs")
        return {
            "project_name": project_name,
            "task_identity_sha256": task_identity_sha256,
            "reason": clean_reason,
            "evidence_event_ids": sorted(evidence_ids),
            "source_requirements_sha256": source_requirements_sha256,
            "source_tasks_sha256": source_tasks_sha256,
            "idempotency_key": clean_key,
        }

    def describe_legacy_task_zero_reconciliation(
        self,
        project_name: str,
        *,
        task_identity_sha256: str,
        reason: str,
        evidence_event_ids: list[str],
        source_requirements_sha256: str,
        source_tasks_sha256: str,
        idempotency_key: str,
    ) -> dict[str, Any]:
        """Describe and seal one exact reconciliation without changing state."""
        payload = self._legacy_task_zero_reconciliation_payload(
            project_name,
            task_identity_sha256=task_identity_sha256,
            reason=reason,
            evidence_event_ids=evidence_event_ids,
            source_requirements_sha256=source_requirements_sha256,
            source_tasks_sha256=source_tasks_sha256,
            idempotency_key=idempotency_key,
        )
        inspection = self.inspect_legacy_task_zero(project_name)
        candidates = {
            item["event_id"]: item for item in inspection["evidence_candidates"]
        }
        rejected = [item for item in payload["evidence_event_ids"] if item not in candidates]
        if rejected:
            raise ValueError(
                "Legacy reconciliation evidence is missing or unrecognized: "
                + ", ".join(rejected)
            )
        evidence_projection = [candidates[item] for item in payload["evidence_event_ids"]]
        descriptor = build_action_descriptor(
            project_name=project_name,
            action_name="reconcile_legacy_task_zero",
            target_type="legacy_task",
            target_id=f"Task 0:{task_identity_sha256[:16]}",
            target_revision=0,
            summary=(
                "Retire one verified legacy Task 0 while preserving its number, title, "
                "body, requirement link, order, and history."
            ),
            source_state={
                "requirements_sha256": source_requirements_sha256,
                "tasks_sha256": source_tasks_sha256,
                "evidence_sha256": _stable_json_sha256(evidence_projection),
            },
            actor_boundary="product-director-human",
            idempotency_identity=idempotency_key,
            sealed_payload=payload,
        )
        matching = [
            item for item in read_history(project_name, limit=1_000_000)
            if str(item.get("idempotency_key", "")) == payload["idempotency_key"]
        ]
        if matching:
            replay = matching[-1]
            if replay.get("event_type") != "legacy_task_zero_reconciled":
                raise ValueError(
                    "Legacy reconciliation idempotency key is already used by another event"
                )
            if not secrets.compare_digest(
                str(replay.get("approval_payload_sha256", "")),
                _stable_json_sha256(payload),
            ):
                raise ValueError(
                    "Legacy reconciliation idempotency key was reused with different input"
                )
            if not secrets.compare_digest(
                str(replay.get("authorization_seal", "")),
                descriptor.sealed_payload_sha256,
            ):
                raise ValueError("Legacy reconciliation replay authorization seal is mismatched")
        else:
            if inspection["state"] != "ELIGIBLE":
                raise ValueError(
                    "Legacy Task 0 is ineligible: " + " ".join(inspection["blockers"])
                )
            if inspection["task_identity_sha256"] != task_identity_sha256:
                raise ValueError("Legacy Task 0 identity changed before approval review")
            if inspection["requirements_sha256"] != source_requirements_sha256:
                raise ValueError("Requirement source state changed before approval review")
            if inspection["tasks_sha256"] != source_tasks_sha256:
                raise ValueError("Task source state changed before approval review")
        result = descriptor.model_dump(mode="json")
        result["review_details"] = {
            "task_identity_sha256": task_identity_sha256,
            "task_title": inspection["task_title"] or self.LEGACY_TASK_ZERO_TITLE,
            "before_status": "TODO",
            "after_status": self.LEGACY_TASK_ZERO_STATUS,
            "reason": payload["reason"],
            "evidence_event_ids": payload["evidence_event_ids"],
            "preservation": (
                "Status-only: preserve number, title, body, requirement link, order, and history; "
                "do not delete, complete, relink, renumber, or create R0."
            ),
            "external_boundary": "No API billing, deployment, or publication.",
        }
        result["chat_fallback"] = "\n".join(
            [
                "## Exact legacy Task 0 reconciliation",
                "",
                f"- Project: `{project_name}`",
                f"- Task identity: `{task_identity_sha256}`",
                f"- Reason: {payload['reason']}",
                f"- Evidence events: {', '.join(payload['evidence_event_ids'])}",
                f"- Requirements source: `{source_requirements_sha256}`",
                f"- Tasks source: `{source_tasks_sha256}`",
                f"- Idempotency key: `{idempotency_key}`",
                f"- Seal: `{descriptor.sealed_payload_sha256}`",
                "",
                "Approve only this exact canonical status-only reconciliation. "
                "Reject or cancel to leave product files unchanged.",
            ]
        )
        return result

    def reconcile_legacy_task_zero(
        self,
        project_name: str,
        *,
        task_identity_sha256: str,
        reason: str,
        evidence_event_ids: list[str],
        source_requirements_sha256: str,
        source_tasks_sha256: str,
        idempotency_key: str,
        expected_authorization_seal: str,
    ) -> dict[str, Any]:
        """Reconcile only a verified legacy scaffold Task 0 and preserve its content."""
        clean_actor = "product-director-via-codex"
        payload = self._legacy_task_zero_reconciliation_payload(
            project_name,
            task_identity_sha256=task_identity_sha256,
            reason=reason,
            evidence_event_ids=evidence_event_ids,
            source_requirements_sha256=source_requirements_sha256,
            source_tasks_sha256=source_tasks_sha256,
            idempotency_key=idempotency_key,
        )
        clean_reason = payload["reason"]
        clean_key = payload["idempotency_key"]
        evidence_ids = payload["evidence_event_ids"]
        payload_sha256 = _stable_json_sha256({**payload, "actor": clean_actor})

        with project_lock(project_name):
            tasks_path = project_path(project_name) / "product" / "tasks.md"
            transaction_path = (
                control_data_dir(project_name) / "legacy_task_zero_transaction.json"
            )
            history = read_history(project_name, limit=1_000_000)
            same_key = [
                item for item in history
                if str(item.get("idempotency_key", "")) == clean_key
            ]
            transaction = load_json(transaction_path, {})
            if transaction.get("status") == "PREPARED":
                before_text, after_text, prepared_event = self._validate_legacy_prepared_transaction(
                    transaction,
                    payload=payload,
                    payload_sha256=payload_sha256,
                    authorization_seal=expected_authorization_seal,
                )
                current_tasks_sha256 = sha256_file(tasks_path)
                requirements_path = project_path(project_name) / "product" / "requirements.md"
                if sha256_file(requirements_path) != payload["source_requirements_sha256"]:
                    raise ValueError(
                        "Legacy reconciliation recovery found requirement source drift"
                    )
                current_inspection = self.inspect_legacy_task_zero(project_name)
                current_candidates = {
                    item["event_id"]: item
                    for item in current_inspection["evidence_candidates"]
                }
                current_evidence_projection = [
                    current_candidates.get(item)
                    for item in payload["evidence_event_ids"]
                ]
                if (
                    any(item is None for item in current_evidence_projection)
                    or current_evidence_projection != transaction["evidence_projection"]
                ):
                    raise ValueError(
                        "Legacy reconciliation recovery found attributable evidence drift"
                    )
                before_sha256 = hashlib.sha256(before_text.encode("utf-8")).hexdigest()
                after_sha256 = hashlib.sha256(after_text.encode("utf-8")).hexdigest()
                if current_tasks_sha256 not in {before_sha256, after_sha256}:
                    raise ValueError(
                        "Legacy reconciliation recovery found unexpected task source drift"
                    )
                existing = same_key[-1] if same_key else None
                if existing is not None and current_tasks_sha256 == before_sha256:
                    atomic_write_text(tasks_path, after_text)
                    current_tasks_sha256 = after_sha256
                if existing is None and current_tasks_sha256 == after_sha256:
                    existing = append_history_locked(project_name, prepared_event)
                if existing is not None:
                    atomic_write_json(
                        transaction_path,
                        {
                            "status": "COMMITTED",
                            "idempotency_key": clean_key,
                            "payload_sha256": payload_sha256,
                            "authorization_seal": expected_authorization_seal,
                            "history_event_id": str(existing.get("event_id", "")),
                        },
                    )
                    same_key = [existing]

            if same_key:
                replay = same_key[-1]
                if replay.get("event_type") != "legacy_task_zero_reconciled":
                    raise ValueError(
                        "Legacy reconciliation idempotency key is already used by another event"
                    )
                if not secrets.compare_digest(
                    str(replay.get("payload_sha256", "")), payload_sha256
                ):
                    raise ValueError(
                        "Legacy reconciliation idempotency key was reused with different input"
                    )
                if not secrets.compare_digest(
                    str(replay.get("authorization_seal", "")),
                    expected_authorization_seal,
                ):
                    raise ValueError(
                        "Legacy reconciliation replay authorization seal is mismatched"
                    )
                return {
                    "project_name": project_name,
                    "state": "IDEMPOTENT_REPLAY",
                    "task_number": 0,
                    "task_status": self.LEGACY_TASK_ZERO_STATUS,
                    "history_event_id": str(replay.get("event_id", "")),
                    "tasks_sha256": str(replay.get("source_tasks_after_sha256", "")),
                }

            descriptor = self.describe_legacy_task_zero_reconciliation(
                project_name,
                task_identity_sha256=task_identity_sha256,
                reason=reason,
                evidence_event_ids=evidence_event_ids,
                source_requirements_sha256=source_requirements_sha256,
                source_tasks_sha256=source_tasks_sha256,
                idempotency_key=idempotency_key,
            )
            if not secrets.compare_digest(
                descriptor["sealed_payload_sha256"], expected_authorization_seal
            ):
                raise ValueError(
                    "Legacy reconciliation authorization seal is stale or mismatched"
                )
            context = self._legacy_task_zero_context(project_name)
            task = context["task"]
            if context["requirements_sha256"] != source_requirements_sha256:
                raise ValueError("Requirement source state changed before legacy reconciliation")
            if context["tasks_sha256"] != source_tasks_sha256:
                raise ValueError("Task source state changed before legacy reconciliation")
            if context["task_identity_sha256"] != task_identity_sha256:
                raise ValueError("Legacy Task 0 identity changed before reconciliation")
            if not context["eligible"] or task is None:
                raise ValueError("Legacy Task 0 is ineligible: " + " ".join(context["blockers"]))
            candidates = {
                item["event_id"]: item for item in context["evidence_candidates"]
            }
            rejected = [item for item in evidence_ids if item not in candidates]
            if rejected:
                raise ValueError(
                    "Legacy reconciliation evidence is missing or unrecognized: "
                    + ", ".join(rejected)
                )
            tasks_before_text = tasks_path.read_text(encoding="utf-8")
            tasks_after_text = self._replace_legacy_task_zero_status(tasks_before_text)
            tasks_after_sha256 = hashlib.sha256(
                tasks_after_text.encode("utf-8")
            ).hexdigest()
            history_event = {
                "event_id": str(uuid4()),
                "event_type": "legacy_task_zero_reconciled",
                "actor": clean_actor,
                "source": "deterministic-controller",
                "authorization_seal": expected_authorization_seal,
                "task_number": 0,
                "task_title": task.title,
                "task_identity_sha256": task_identity_sha256,
                "reason": clean_reason,
                "evidence_event_ids": sorted(evidence_ids),
                "evidence_sha256": _stable_json_sha256(
                    [candidates[item] for item in sorted(evidence_ids)]
                ),
                "before_status": task.status,
                "after_status": self.LEGACY_TASK_ZERO_STATUS,
                "preserved_requirements": list(task.requirements),
                "source_requirements_sha256": source_requirements_sha256,
                "source_tasks_before_sha256": source_tasks_sha256,
                "source_tasks_after_sha256": tasks_after_sha256,
                "approval_payload_sha256": _stable_json_sha256(payload),
                "payload_sha256": payload_sha256,
                "idempotency_key": clean_key,
            }
            atomic_write_json(
                transaction_path,
                {
                    "status": "PREPARED",
                    "idempotency_key": clean_key,
                    "payload": payload,
                    "payload_sha256": payload_sha256,
                    "authorization_seal": expected_authorization_seal,
                    "tasks_before_sha256": source_tasks_sha256,
                    "tasks_after_sha256": tasks_after_sha256,
                    "tasks_before_text": tasks_before_text,
                    "tasks_after_text": tasks_after_text,
                    "history_event": history_event,
                    "history_event_sha256": _stable_json_sha256(history_event),
                    "evidence_projection": [
                        candidates[item] for item in sorted(evidence_ids)
                    ],
                    "evidence_projection_sha256": _stable_json_sha256(
                        [candidates[item] for item in sorted(evidence_ids)]
                    ),
                },
            )
            try:
                atomic_write_text(tasks_path, tasks_after_text)
                event = append_history_locked(project_name, history_event)
            except BaseException:
                observed = next(
                    (
                        item for item in reversed(read_history(project_name, limit=1_000_000))
                        if str(item.get("idempotency_key", "")) == clean_key
                    ),
                    None,
                )
                if (
                    observed is not None
                    and observed.get("event_type") == "legacy_task_zero_reconciled"
                    and observed.get("payload_sha256") == payload_sha256
                    and observed.get("authorization_seal") == expected_authorization_seal
                ):
                    event = observed
                    if sha256_file(tasks_path) != tasks_after_sha256:
                        atomic_write_text(tasks_path, tasks_after_text)
                else:
                    atomic_write_text(tasks_path, tasks_before_text)
                    atomic_write_json(
                        transaction_path,
                        {
                            "status": "ROLLED_BACK",
                            "idempotency_key": clean_key,
                            "payload_sha256": payload_sha256,
                            "authorization_seal": expected_authorization_seal,
                        },
                    )
                    raise
            atomic_write_json(
                transaction_path,
                {
                    "status": "COMMITTED",
                    "idempotency_key": clean_key,
                    "payload_sha256": payload_sha256,
                    "authorization_seal": expected_authorization_seal,
                    "history_event_id": str(event.get("event_id", "")),
                },
            )
        return {
            "project_name": project_name,
            "state": "RECONCILED",
            "task_number": 0,
            "task_status": self.LEGACY_TASK_ZERO_STATUS,
            "original_record_preserved": True,
            "history_event_id": str(event.get("event_id", "")),
            "tasks_sha256": tasks_after_sha256,
        }

    def create_codex_work_request(
        self,
        project_name: str,
        task: str,
        *,
        requested_by: str,
        source: str,
        requested_role: str = "engineer",
        requirement_id: str = "",
        idempotency_key: str = "",
        request_kind: str = "general",
        payload: dict[str, Any] | None = None,
        diagnosis_request_id: str = "",
    ) -> CodexWorkRequest:
        with project_lock(project_name):
            return self._create_codex_work_request_locked(
                project_name, task, requested_by=requested_by, source=source,
                requested_role=requested_role, requirement_id=requirement_id,
                idempotency_key=idempotency_key, request_kind=request_kind,
                payload=payload, diagnosis_request_id=diagnosis_request_id,
            )

    def _create_codex_work_request_locked(
        self,
        project_name: str,
        task: str,
        *,
        requested_by: str,
        source: str,
        requested_role: str = "engineer",
        requirement_id: str = "",
        idempotency_key: str = "",
        request_kind: str = "general",
        payload: dict[str, Any] | None = None,
        diagnosis_request_id: str = "",
    ) -> CodexWorkRequest:
        clean_task = " ".join(task.split()).strip()
        if not clean_task:
            raise ValueError("task must not be empty")
        if len(clean_task) > 12_000:
            raise ValueError("task must be 12000 characters or fewer")
        role = requested_role.strip().lower().replace(" ", "_") or "engineer"
        allowed_roles = {
            "orchestrator",
            "pm",
            "experience_designer",
            "ui_designer",
            "architect",
            "engineer",
            "qa",
            "learning_agent",
            "os_learning_agent",
        }
        if role not in allowed_roles:
            raise ValueError(f"Unsupported Codex role: {requested_role}")
        requirement_id = requirement_id.strip()
        request_kind = request_kind.strip() or "general"
        if request_kind not in {"general", "pm_decision", "implementation", "os_learning_diagnosis"}:
            raise ValueError(f"Unsupported Codex work-request kind: {request_kind}")
        structured_payload = dict(payload or {})
        if request_kind == "general" and structured_payload:
            raise ValueError("General Codex work requests cannot contain a structured payload")
        if request_kind == "implementation":
            task_numbers = structured_payload.get("task_numbers", [])
            if not requirement_id or role != "engineer":
                raise ValueError("Implementation requests require an Engineer and requirement ID")
            if (
                not isinstance(task_numbers, list)
                or not task_numbers
                or any(not isinstance(item, int) or item <= 0 for item in task_numbers)
            ):
                raise ValueError("Implementation requests require positive task numbers")
        if request_kind == "os_learning_diagnosis":
            legacy_keys = {"signal_id", "capability_id", "cadence", "read_only", "namespace"}
            if role != "os_learning_agent" or requirement_id:
                raise ValueError("OS-learning diagnosis requests require the read-only OS Learning Agent")
            if set(structured_payload) == legacy_keys:
                if not str(structured_payload.get("signal_id", "")).strip():
                    raise ValueError("OS-learning diagnosis requires a signal ID")
                if not str(structured_payload.get("capability_id", "")).strip():
                    raise ValueError("OS-learning diagnosis requires a capability ID")
                if structured_payload.get("cadence") not in {"fast", "slow"}:
                    raise ValueError("OS-learning diagnosis requires a supported cadence")
                if structured_payload.get("read_only") is not True:
                    raise ValueError("OS-learning diagnosis must retain the read-only boundary")
                namespace = str(structured_payload.get("namespace", "")).strip()
                if not namespace or not re.fullmatch(r"[a-z0-9]+(?:[._-][a-z0-9]+)*", namespace):
                    raise ValueError("OS-learning diagnosis requires a safe evidence namespace")
            else:
                from system_learning import OSLearningDiagnosisWork

                structured_payload = OSLearningDiagnosisWork.model_validate(
                    structured_payload
                ).model_dump(mode="json")
        if requirement_id:
            from workspace import load_requirement_document

            document = load_requirement_document(project_name)
            known_ids = {item.id for item in document.all_requirements}
            if requirement_id not in known_ids:
                raise ValueError(f"Unknown requirement: {requirement_id}")

        if diagnosis_request_id:
            if request_kind != "general" or structured_payload:
                raise ValueError("Diagnosis review must be a general request with controller-derived lineage")
            sources = [x for x in self.list_codex_work_requests(project_name)
                       if x.request_id == diagnosis_request_id]
            if len(sources) != 1 or sources[0].request_kind != "os_learning_diagnosis" or sources[0].status != "COMPLETED":
                raise ValueError("Diagnosis review requires one completed diagnosis request")
            origin = sources[0]
            expected_role = origin.recommended_next_role.lower().replace(" ", "_")
            if role != expected_role:
                raise ValueError("Diagnosis review role does not match governed recommendation")
            projection = self._diagnosis_route(project_name, origin)
            if projection.outcome != "actionable":
                raise ValueError(f"Diagnosis review is {projection.outcome}; do not replay it")
            structured_payload = {
                "diagnosis_request_id": origin.request_id,
                "diagnosis_id": origin.diagnosis_id,
                "signal_id": origin.payload.get("signal_id", ""),
                "namespace": origin.payload.get("namespace", "operational"),
                "capability_id": origin.payload.get("capability_id", ""),
            }
        store_path = control_data_dir(project_name) / "codex_work_requests.json"
        with project_lock(project_name):
            requests = load_json(store_path, [])
            if diagnosis_request_id:
                # One logical review per exact origin, independent of caller keys.
                reviews = [x for x in requests
                           if x.get("payload", {}).get("diagnosis_request_id") == diagnosis_request_id]
                if len(reviews) > 1:
                    raise ValueError("Ambiguous diagnosis review lineage")
                if reviews:
                    return self._codex_work_request_from_dict(reviews[0])
            if idempotency_key:
                previous = next(
                    (item for item in requests if item.get("idempotency_key") == idempotency_key),
                    None,
                )
                if previous:
                    if diagnosis_request_id and previous.get("payload", {}).get("diagnosis_request_id") != diagnosis_request_id:
                        raise ValueError("Idempotency key belongs to a different diagnosis review")
                    return self._codex_work_request_from_dict(previous)
            request = CodexWorkRequest(
                request_id=str(uuid4()),
                project_name=project_name,
                task=clean_task,
                requested_role=role,
                requirement_id=requirement_id,
                status="READY_FOR_CODEX",
                requested_by=requested_by.strip() or "unknown",
                source=source.strip() or "unknown",
                created_at=utc_now(),
                request_kind=request_kind,
                payload=structured_payload,
            )
            requests.append(request.to_dict() | {"idempotency_key": idempotency_key})
            atomic_write_json(store_path, requests)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "codex_work_requested",
                "actor": request.requested_by,
                "source": request.source,
                "request_id": request.request_id,
                "requirement_id": requirement_id,
                "requested_role": role,
                "task": clean_task,
                "request_kind": request_kind,
                "idempotency_key": f"codex-work:{idempotency_key}" if idempotency_key else "",
            },
        )
        return request

    def create_pm_codex_work_request(
        self,
        project_name: str,
        payload: PMWorkRequestPayload | dict[str, Any],
        *,
        requested_by: str,
        source: str,
        idempotency_key: str = "",
    ) -> CodexWorkRequest:
        request_payload = (
            PMWorkRequestPayload.model_validate(payload.model_dump(mode="json"))
            if isinstance(payload, PMWorkRequestPayload)
            else PMWorkRequestPayload.model_validate(payload)
        )
        self._validate_pm_work_request(project_name, request_payload)
        targets = ", ".join(request_payload.target_requirement_ids)
        action = {
            "prioritisation": "prioritise",
            "task_plan": "plan tasks for",
            "artifact_review": "review artifact",
            "outcome_review": "review delivered outcome for",
        }[request_payload.mode]
        task = (
            f"Run the canonical PM {request_payload.mode} mode to {action} {targets}. "
            "Read fresh project state, return one PMDecisionEnvelope, submit it with this work request as its origin, "
            "and resolve this queue item with the resulting proposal ID and revision."
        )
        return self.create_codex_work_request(
            project_name,
            task,
            requested_by=requested_by,
            source=source,
            requested_role="pm",
            requirement_id=(
                request_payload.target_requirement_ids[0]
                if request_payload.mode in {"task_plan", "outcome_review"}
                else ""
            ),
            idempotency_key=idempotency_key,
            request_kind="pm_decision",
            payload=request_payload.model_dump(mode="json"),
        )

    def list_codex_work_requests(
        self,
        project_name: str,
        *,
        statuses: tuple[str, ...] = (),
    ) -> list[CodexWorkRequest]:
        values = load_json(control_data_dir(project_name) / "codex_work_requests.json", [])
        allowed = {status.upper() for status in statuses}
        requests = [self._codex_work_request_from_dict(item) for item in values]
        if allowed:
            requests = [item for item in requests if item.status in allowed]
        return sorted(requests, key=lambda item: item.created_at, reverse=True)

    def claim_codex_work_request(
        self,
        project_name: str,
        request_id: str,
        *,
        actor: str,
        lease_minutes: int = 240,
    ) -> CodexWorkRequest:
        if lease_minutes < 5 or lease_minutes > 480:
            raise ValueError("lease_minutes must be between 5 and 480")
        store_path = control_data_dir(project_name) / "codex_work_requests.json"
        with project_lock(project_name):
            requests = load_json(store_path, [])
            matching = next((item for item in requests if item.get("request_id") == request_id), None)
            if matching is None:
                raise ValueError(f"Unknown Codex work request: {request_id}")
            if matching.get("payload", {}).get("diagnosis_request_id"):
                projection = self._review_origin_route(
                    project_name, self._codex_work_request_from_dict(matching)
                )
                if projection.outcome != "actionable":
                    raise ValueError(f"Diagnosis review is {projection.outcome}; do not replay it")
            now = datetime.now(timezone.utc)
            claim_expires_at = str(matching.get("claim_expires_at", ""))
            stale_claim = False
            if matching.get("status") == "CLAIMED_BY_CODEX" and claim_expires_at:
                try:
                    stale_claim = datetime.fromisoformat(claim_expires_at) <= now
                except ValueError:
                    stale_claim = False
            if matching.get("status") != "READY_FOR_CODEX" and not stale_claim:
                raise ValueError(f"Codex work request is already {matching.get('status')}")
            if matching.get("request_kind") == "os_learning_diagnosis":
                from system_learning import OSLearningDiagnosisWork, SystemLearningStore

                payload = dict(matching.get("payload", {}))
                provenance = str(payload.get("opportunity_provenance", "production_detected"))
                namespace = str(payload.get("namespace", "operational"))
                learning_store = SystemLearningStore(project_name, namespace=namespace)
                if provenance == "audit_seed":
                    work = OSLearningDiagnosisWork.model_validate(payload)
                    seed = learning_store.audit_seed(work.signal_id)
                    if seed.capability_id != work.capability_id:
                        raise ValueError("Diagnosis request capability does not match its audit seed")
                    if not seed.eligible_for_diagnosis or seed.attributable_evidence_refs != work.evidence_refs:
                        raise ValueError("Diagnosis request evidence does not match its qualified audit seed")
                else:
                    signal = learning_store.signal(str(payload.get("signal_id", "")))
                    if signal.project != project_name:
                        raise ValueError("Diagnosis signal belongs to a different project")
                    if signal.capability_id != str(payload.get("capability_id", "")):
                        raise ValueError("Diagnosis request capability does not match its signal")
                    if signal.cadence != payload.get("cadence"):
                        raise ValueError("Diagnosis request cadence does not match its signal")
            matching["status"] = "CLAIMED_BY_CODEX"
            matching["claimed_by"] = actor.strip() or "codex-chat"
            matching["claimed_at"] = now.isoformat()
            matching["claim_expires_at"] = (now + timedelta(minutes=lease_minutes)).isoformat()
            atomic_write_json(store_path, requests)
            request = self._codex_work_request_from_dict(matching)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "codex_work_claimed",
                "actor": request.claimed_by,
                "request_id": request.request_id,
                "requirement_id": request.requirement_id,
                "requested_role": request.requested_role,
            },
        )
        return request

    def resolve_codex_work_request(
        self,
        project_name: str,
        request_id: str,
        *,
        actor: str,
        status: str,
        summary: str,
        implementation_run_id: str = "",
        result_proposal_id: str = "",
        result_proposal_revision: int = 0,
        diagnosis_id: str = "",
    ) -> CodexWorkRequest:
        terminal_status = status.strip().upper()
        if terminal_status not in {"COMPLETED", "BLOCKED", "FAILED", "CANCELLED", "DISMISSED"}:
            raise ValueError("status must be COMPLETED, BLOCKED, FAILED, CANCELLED, or DISMISSED")
        clean_summary = " ".join(summary.split()).strip()
        if not clean_summary:
            raise ValueError("summary must not be empty")
        if len(clean_summary) > 2_000:
            raise ValueError("summary must be 2000 characters or fewer")
        if terminal_status == "DISMISSED" and not actor.strip():
            raise ValueError("Diagnosis dismissal requires an explicit actor")
        clean_diagnosis_id = diagnosis_id.strip()
        store_path = control_data_dir(project_name) / "codex_work_requests.json"
        diagnosis = None
        signal = None
        seed = None
        with project_lock(project_name):
            requests = load_json(store_path, [])
            matching = next((item for item in requests if item.get("request_id") == request_id), None)
            if matching is None:
                raise ValueError(f"Unknown Codex work request: {request_id}")
            if matching.get("status") not in {"READY_FOR_CODEX", "CLAIMED_BY_CODEX"}:
                raise ValueError(f"Codex work request is already {matching.get('status')}")
            request_kind = matching.get("request_kind", "general")
            if terminal_status == "DISMISSED" and request_kind != "os_learning_diagnosis":
                raise ValueError("Only OS-learning diagnosis work can be dismissed")
            if request_kind == "os_learning_diagnosis":
                from system_learning import OSLearningDiagnosisWork, SystemLearningStore, governed_diagnosis_next_role

                payload = dict(matching.get("payload", {}))
                provenance = str(payload.get("opportunity_provenance", "production_detected"))
                work = OSLearningDiagnosisWork.model_validate(payload) if provenance == "audit_seed" else None
                learning_store = SystemLearningStore(
                    project_name, namespace=str(payload.get("namespace", "operational"))
                )
                if provenance == "audit_seed" and work is not None:
                    seed = learning_store.audit_seed(work.signal_id)
                    if seed.capability_id != work.capability_id:
                        raise ValueError("Diagnosis request capability does not match its audit seed")
                else:
                    signal = learning_store.signal(str(payload.get("signal_id", "")))
                    if signal.capability_id != str(payload.get("capability_id", "")):
                        raise ValueError("Diagnosis request capability does not match its signal")
                if terminal_status == "COMPLETED":
                    if not clean_diagnosis_id:
                        raise ValueError("Completed OS-learning work requires a diagnosis ID")
                    diagnosis = learning_store.diagnosis(clean_diagnosis_id)
                    opportunity_id = work.signal_id if work is not None else signal.signal_id
                    if diagnosis.signal_id != opportunity_id:
                        raise ValueError("Diagnosis does not belong to the request opportunity")
                    if diagnosis.opportunity_provenance != provenance:
                        raise ValueError("Diagnosis provenance does not match the request opportunity")
                    matching["recommended_next_role"] = governed_diagnosis_next_role(diagnosis)
                    matching["change_risk"] = diagnosis.change_risk
                elif clean_diagnosis_id:
                    raise ValueError("Only completed OS-learning work may bind a diagnosis ID")
            elif clean_diagnosis_id:
                raise ValueError("Only OS-learning diagnosis work may bind a diagnosis ID")
            clean_proposal_id = result_proposal_id.strip()
            if bool(clean_proposal_id) != (result_proposal_revision > 0):
                raise ValueError("Proposal result ID and revision must be provided together")
            if matching.get("request_kind", "general") == "pm_decision":
                if terminal_status == "COMPLETED" and (
                    not clean_proposal_id or result_proposal_revision <= 0
                ):
                    raise ValueError("PM Codex work requests require a resulting proposal ID and revision")
                if clean_proposal_id or result_proposal_revision:
                    proposals = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
                    proposal = self._find_pm_proposal(proposals, clean_proposal_id, result_proposal_revision)
                    if proposal.get("origin_request_id") != request_id:
                        raise ValueError("PM proposal does not belong to this Codex work request")
            elif clean_proposal_id or result_proposal_revision:
                raise ValueError("Only PM Codex work requests may resolve with a proposal result")
            matching["status"] = terminal_status
            matching["resolved_at"] = utc_now()
            matching["summary"] = clean_summary
            matching["implementation_run_id"] = implementation_run_id.strip()
            matching["result_proposal_id"] = clean_proposal_id
            matching["result_proposal_revision"] = result_proposal_revision
            matching["diagnosis_id"] = clean_diagnosis_id
            matching["dismissal_reason"] = clean_summary if terminal_status == "DISMISSED" else ""
            atomic_write_json(store_path, requests)
            request = self._codex_work_request_from_dict(matching)
        if terminal_status == "DISMISSED" and signal is not None:
            from system_learning import SystemLearningStore

            learning_store = SystemLearningStore(
                project_name, namespace=str(request.payload.get("namespace", "operational"))
            )
            learning_store.save_signal(signal.model_copy(update={"status": "dismissed"}))
        if seed is not None:
            from system_learning import SystemLearningStore

            learning_store = SystemLearningStore(
                project_name, namespace=str(request.payload.get("namespace", "operational"))
            )
            if terminal_status == "DISMISSED":
                next_status = "dismissed"
            elif terminal_status == "COMPLETED" and diagnosis is not None:
                next_status = {
                    "experiment_proposed": "experimenting",
                    "insufficient_evidence": "insufficient_evidence",
                    "audit_hypothesis_rejected": "rejected",
                }[diagnosis.diagnosis_outcome]
            else:
                next_status = seed.status
            if next_status != seed.status:
                learning_store.save_audit_seed(seed.model_copy(update={"status": next_status}))
        resolved_event = append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "codex_work_resolved",
                "actor": actor.strip() or "codex-chat",
                "request_id": request.request_id,
                "requirement_id": request.requirement_id,
                "status": terminal_status,
                "summary": clean_summary,
                "implementation_run_id": request.implementation_run_id,
                "result_proposal_id": request.result_proposal_id,
                "result_proposal_revision": request.result_proposal_revision,
                "diagnosis_id": request.diagnosis_id,
                "signal_id": str(request.payload.get("signal_id", "")),
                "capability_id": str(request.payload.get("capability_id", "")),
                "namespace": str(request.payload.get("namespace", "")),
                "recommended_next_role": request.recommended_next_role,
                "change_risk": request.change_risk,
                "dismissal_reason": request.dismissal_reason,
            },
        )
        _refresh_codex_native_learning_observations(
            project_name, str(resolved_event.get("event_id", request.request_id))
        )
        return request

    @staticmethod
    def _codex_work_request_from_dict(payload: dict[str, Any]) -> CodexWorkRequest:
        return CodexWorkRequest(
            request_id=str(payload.get("request_id", "")),
            project_name=str(payload.get("project_name", "")),
            task=str(payload.get("task", "")),
            requested_role=str(payload.get("requested_role", "")),
            requirement_id=str(payload.get("requirement_id", "")),
            status=str(payload.get("status", "")),
            requested_by=str(payload.get("requested_by", "")),
            source=str(payload.get("source", "")),
            created_at=str(payload.get("created_at", "")),
            claimed_by=str(payload.get("claimed_by", "")),
            claimed_at=str(payload.get("claimed_at", "")),
            claim_expires_at=str(payload.get("claim_expires_at", "")),
            resolved_at=str(payload.get("resolved_at", "")),
            summary=str(payload.get("summary", "")),
            implementation_run_id=str(payload.get("implementation_run_id", "")),
            request_kind=str(payload.get("request_kind", "general") or "general"),
            payload=dict(payload.get("payload", {})) if isinstance(payload.get("payload", {}), dict) else {},
            result_proposal_id=str(payload.get("result_proposal_id", "")),
            result_proposal_revision=int(payload.get("result_proposal_revision", 0) or 0),
            diagnosis_id=str(payload.get("diagnosis_id", "")),
            recommended_next_role=str(payload.get("recommended_next_role", "")),
            change_risk=str(payload.get("change_risk", "")),
            dismissal_reason=str(payload.get("dismissal_reason", "")),
        )

    def _validate_pm_work_request(
        self,
        project_name: str,
        payload: PMWorkRequestPayload,
    ) -> None:
        from workspace import load_requirement_document

        document = load_requirement_document(project_name)
        requirements = {
            item.id: item for item in document.all_requirements
        }
        unknown = [
            item
            for item in payload.target_requirement_ids
            if payload.mode != "artifact_review" and item not in requirements
        ]
        if unknown:
            raise ValueError(f"Unknown PM work-request requirements: {', '.join(unknown)}")
        if payload.mode == "prioritisation":
            in_progress = [item.id for item in requirements.values() if item.status == "IN_PROGRESS"]
            if in_progress:
                raise ValueError(
                    f"Prioritisation cannot activate new work while {', '.join(in_progress)} is IN_PROGRESS"
                )
            ineligible = [
                item for item in payload.target_requirement_ids if requirements[item].status != "NEW"
            ]
            if ineligible:
                raise ValueError(
                    f"Prioritisation targets must be NEW: {', '.join(ineligible)}"
                )
        elif payload.mode == "task_plan":
            target = requirements[payload.target_requirement_ids[0]]
            active_ids = [item.id for item in requirements.values() if item.status == "IN_PROGRESS"]
            if target.status != "IN_PROGRESS" or active_ids != [target.id]:
                raise ValueError("Task planning requires one IN_PROGRESS requirement")
            if payload.authorization_proposal_id:
                self._validate_requirement_authorization(
                    project_name,
                    target.id,
                    payload.authorization_proposal_id,
                    payload.authorization_proposal_revision,
                )
        elif payload.mode == "artifact_review":
            from workspace import list_approvals

            artifact_id = payload.target_requirement_ids[0]
            artifact = next(
                (item for item in list_approvals(project_name) if item.approval_id == artifact_id),
                None,
            )
            if artifact is None or artifact.status != "APPROVED":
                raise ValueError("Artifact review requires one approved workflow artifact")

        if payload.parent_proposal_id:
            proposals = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
            parent = self._find_pm_proposal(
                proposals,
                payload.parent_proposal_id,
                payload.parent_proposal_revision,
            )
            if parent.get("status") != "NEEDS_INPUT":
                raise ValueError("A PM continuation must reference a NEEDS_INPUT proposal")
            parent_decision = PMDecisionEnvelope.model_validate(parent.get("proposal", {}))
            if parent_decision.mode != payload.mode:
                raise ValueError("PM continuation mode must match its parent proposal")
            if not payload.operator_context.strip():
                raise ValueError("PM continuation requires an operator answer")

    def next_action(self, project_name: str) -> WorkflowDecision:
        # Read queue, canonical state and terminal projections in one transaction.
        # This is a derived view: retries/crashes require no repair writes.
        with project_lock(project_name):
            return self._next_action_locked(project_name)

    def _next_action_locked(self, project_name: str) -> WorkflowDecision:
        from workspace import (
            NEEDS_INSPECTION,
            WORKER_INFRASTRUCTURE_FAILURE,
            active_approvals,
            list_implementation_runs,
            load_requirement_document,
            load_task_document,
            orchestrator_recommendation,
        )

        pending_proposals = self.list_pm_proposals(project_name, statuses=("PENDING_APPROVAL",))
        if pending_proposals:
            proposal = pending_proposals[0]
            return WorkflowDecision(
                project_name=project_name,
                next_action=(
                    f"Review requirement proposal {proposal['proposal_id']} "
                    f"revision {proposal['proposal_revision']}."
                ),
                next_role="Product Director",
                why="The workflow is waiting only at the requirement approval boundary.",
            )
        queued = self.list_codex_work_requests(
            project_name,
            statuses=("READY_FOR_CODEX", "CLAIMED_BY_CODEX"),
        )
        actionable_queue = []
        for request in queued:
            if request.payload.get("diagnosis_request_id"):
                projection = self._review_origin_route(project_name, request)
                if projection.outcome in {"consumed", "satisfied", "superseded"}:
                    continue
                if projection.outcome == "ambiguous":
                    return WorkflowDecision(
                        project_name=project_name, next_action="Inspect queued diagnosis review lineage.",
                        next_role="Product Director", why=projection.reason,
                        context={"request_id": request.request_id, "lineage_outcome": "ambiguous"},
                    )
            actionable_queue.append(request)
        queued = actionable_queue
        claimed_requirement_ids = {
            item.requirement_id
            for item in queued
            if item.status == "CLAIMED_BY_CODEX" and item.requirement_id
        }
        inspection_runs = sorted(
            (
                run for run in list_implementation_runs(project_name)
                if run.status in {NEEDS_INSPECTION, WORKER_INFRASTRUCTURE_FAILURE}
                and run.requirement_id in claimed_requirement_ids
            ),
            key=lambda run: (run.created_at, run.run_id),
        )
        if inspection_runs:
            run = inspection_runs[0]
            return WorkflowDecision(
                project_name=project_name,
                next_action=f"Inspect managed implementation run {run.run_id} before any replay.",
                next_role="Engineer",
                why=(
                    f"{run.requirement_id} is paused at {run.status}; {getattr(run, 'last_safe_error', '')} The claimed queue item "
                    "must not be reported as actively implementing until this ambiguity is resolved."
                ),
                context={
                    "run_id": run.run_id,
                    "requirement_id": run.requirement_id,
                    "safe_category": run.safe_category,
                    "safe_code": run.safe_code,
                },
            )
        if queued:
            claimed = sorted(
                (item for item in queued if item.status == "CLAIMED_BY_CODEX"),
                key=lambda item: (item.claimed_at, item.request_id),
            )
            ordinary = sorted(
                (
                    item for item in queued
                    if item.status == "READY_FOR_CODEX"
                    and item.request_kind != "os_learning_diagnosis"
                ),
                key=lambda item: (item.created_at, item.request_id),
            )
            diagnoses = sorted(
                (
                    item for item in queued
                    if item.status == "READY_FOR_CODEX"
                    and item.request_kind == "os_learning_diagnosis"
                ),
                key=lambda item: (
                    -float(item.payload.get("priority", 0) or 0),
                    -float(item.payload.get("impact", 0) or 0),
                    item.created_at,
                    item.request_id,
                ),
            )
            request = (claimed or ordinary or diagnoses)[0]
            waiting = request.status == "READY_FOR_CODEX"
            diagnosis_context = (
                {"request_id": request.request_id, **request.payload}
                if request.request_kind == "os_learning_diagnosis"
                else {}
            )
            return WorkflowDecision(
                project_name=project_name,
                next_action=(
                    f"Claim and continue Codex work request {request.request_id}."
                    if waiting
                    else f"Continue claimed Codex work request {request.request_id}."
                ),
                next_role=(
                    "OS Learning Agent"
                    if request.requested_role == "os_learning_agent"
                    else request.requested_role.replace("_", " ").title()
                ),
                why=(
                    (
                        "The highest-priority deterministic system-learning signal is durably queued "
                        "for bounded read-only diagnosis."
                        if request.request_kind == "os_learning_diagnosis"
                        else "Approved work is durably queued and waiting for an active Codex host."
                    )
                    if waiting
                    else "The approved workflow is already running under a bounded Codex claim."
                ),
                context=diagnosis_context,
            )
        requirements = load_requirement_document(project_name)
        active = [
            item
            for item in requirements.all_requirements
            if item.status == "IN_PROGRESS"
        ]
        if len(active) == 1:
            blocked = self._latest_blocked_run(project_name, active[0].id)
            if blocked is not None:
                evidence = blocked.get("evidence", {})
                boundary = str(evidence.get("blocking_boundary", "") or "technical")
                reason = str(evidence.get("blocking_reason", "")).strip()
                remaining = evidence.get("remaining_task_numbers", [])
                task_label = (
                    f" Remaining tasks: {', '.join(str(item) for item in remaining)}."
                    if remaining
                    else ""
                )
                return WorkflowDecision(
                    project_name=project_name,
                    next_action=f"Resolve the {boundary.replace('_', ' ')} blocker for {active[0].id}.",
                    next_role="Product Director" if boundary != "technical" else "Engineer",
                    why=(reason or str(evidence.get("summary", "")).strip() or "Delivery is blocked.") + task_label,
                )
        if not active:
            routed = sorted(
                (
                    item for item in self.list_codex_work_requests(project_name)
                    if item.request_kind == "os_learning_diagnosis"
                    and item.status == "COMPLETED"
                    and item.diagnosis_id
                    and item.recommended_next_role
                ),
                key=lambda item: (item.resolved_at, item.request_id),
                reverse=True,
            )
            for request in routed:
                projection = self._diagnosis_route(project_name, request)
                if projection.outcome in {"consumed", "satisfied", "superseded"}:
                    continue
                if projection.outcome == "ambiguous":
                    return WorkflowDecision(
                        project_name=project_name,
                        next_action=f"Inspect terminal lineage for diagnosis {request.diagnosis_id}.",
                        next_role="Product Director",
                        why=projection.reason,
                        context={"request_id": request.request_id,
                                 "diagnosis_id": request.diagnosis_id,
                                 "lineage_outcome": "ambiguous"},
                    )
                reviews = [item for item in self.list_codex_work_requests(project_name)
                           if item.payload.get("diagnosis_request_id") == request.request_id]
                if len(reviews) > 1:
                    return WorkflowDecision(
                        project_name=project_name, next_action="Inspect ambiguous diagnosis review identities.",
                        next_role="Product Director", why="Multiple reviews reference one exact diagnosis request.",
                    )
                if reviews and reviews[0].status == "COMPLETED":
                    review = reviews[0]
                    if self._review_origin_route(project_name, review).outcome == "ambiguous":
                        return WorkflowDecision(
                            project_name=project_name, next_action="Inspect conflicting diagnosis review lineage.",
                            next_role="Product Director", why="Completed review does not match its exact origin.",
                        )
                    return WorkflowDecision(
                        project_name=project_name,
                        next_action=f"Review completed specialist result {review.request_id} through PM.",
                        next_role="PM", why="The exact specialist review is consumed; product disposition remains unresolved.",
                        context={"request_id": review.request_id, "diagnosis_id": request.diagnosis_id},
                    )
                return WorkflowDecision(
                    project_name=project_name,
                    next_action=(
                        f"Review diagnosis {request.diagnosis_id} through the governed "
                        f"{request.recommended_next_role} workflow."
                    ),
                    next_role=request.recommended_next_role,
                    why=(
                        f"Read-only diagnosis {request.diagnosis_id} completed for signal "
                        f"{request.payload.get('signal_id', '')}; its {request.change_risk} risk "
                        "recommendation has no implementation or approval authority."
                    ),
                    context={
                        "request_id": request.request_id,
                        "diagnosis_id": request.diagnosis_id,
                        "signal_id": str(request.payload.get("signal_id", "")),
                        "capability_id": str(request.payload.get("capability_id", "")),
                        "namespace": str(request.payload.get("namespace", "")),
                        "change_risk": request.change_risk,
                    },
                )
        recommendation = orchestrator_recommendation(project_name)
        if len(active) == 1 and recommendation.next_role in {
            "Architect",
            "Experience Designer",
            "UI Designer",
            "QA",
        }:
            completed_roles = self._completed_specialist_roles(project_name, active[0].id)
            if recommendation.next_role in completed_roles:
                pending = [
                    item
                    for item in load_task_document(project_name).tasks
                    if active[0].id in item.requirements and item.status in {"TODO", "IN_PROGRESS"}
                ]
                if pending:
                    first = pending[0]
                    return WorkflowDecision(
                        project_name=project_name,
                        next_action=f"Run Engineer on Task {first.number}.",
                        next_role="Engineer",
                        why=(
                            f"The {recommendation.next_role} gate is already satisfied by durable evidence "
                            f"for {active[0].id}; Task {first.number} remains {first.status}."
                        ),
                    )
        approvals = active_approvals(project_name)
        return WorkflowDecision(
            project_name=project_name,
            next_action=recommendation.next_action,
            next_role=recommendation.next_role,
            why=recommendation.why,
            blocking_approval_ids=tuple(item.approval_id for item in approvals),
        )

    def _review_origin_route(self, project_name: str, review: CodexWorkRequest):
        from control_plane.terminal_lineage import DiagnosisRoute

        sources = [item for item in self.list_codex_work_requests(project_name)
                   if item.request_id == review.payload.get("diagnosis_request_id")]
        if len(sources) != 1:
            return DiagnosisRoute("ambiguous", "Review origin is missing or multiply matching.")
        source = sources[0]
        if (source.request_kind != "os_learning_diagnosis" or source.status != "COMPLETED"
                or review.requested_role != source.recommended_next_role.lower().replace(" ", "_")
                or any(review.payload.get(key) != value for key, value in {
                    "diagnosis_id": source.diagnosis_id,
                    "signal_id": source.payload.get("signal_id", ""),
                    "capability_id": source.payload.get("capability_id", ""),
                    "namespace": source.payload.get("namespace", "operational"),
                }.items())):
            return DiagnosisRoute("ambiguous", "Review identity does not match its completed origin.")
        return self._diagnosis_route(project_name, source)

    def _diagnosis_route(self, project_name: str, request: CodexWorkRequest):
        from system_learning import SystemLearningStore
        from control_plane.terminal_lineage import DiagnosisRoute, diagnosis_route

        namespace = str(request.payload.get("namespace") or "operational")
        origins = [item for item in self.list_codex_work_requests(project_name)
                   if item.request_kind == "os_learning_diagnosis" and item.status == "COMPLETED"
                   and item.diagnosis_id == request.diagnosis_id
                   and str(item.payload.get("namespace") or "operational") == namespace]
        if len(origins) != 1:
            return DiagnosisRoute("ambiguous", "Diagnosis has missing or multiple completed origins.")
        store = SystemLearningStore(
            project_name, namespace=str(request.payload.get("namespace") or "operational")
        )
        return diagnosis_route(
            request, signals=store._read(
                "audit_seeds" if request.payload.get("opportunity_provenance") == "audit_seed" else "signals"
            ), diagnoses=store._read("diagnoses"), experiments=store._read("experiments"),
        )

    def _latest_blocked_run(self, project_name: str, requirement_id: str) -> dict[str, Any] | None:
        runs = load_json(control_data_dir(project_name) / "interactive_runs.json", [])
        terminal = [
            item
            for item in runs
            if item.get("requirement_id") == requirement_id
            and item.get("status") in {"COMPLETED", "BLOCKED", "FAILED"}
        ]
        if not terminal:
            return None
        latest = max(
            terminal,
            key=lambda item: str(item.get("completed_at", "") or item.get("claimed_at", "")),
        )
        return latest if latest.get("status") == "BLOCKED" else None

    def _completed_specialist_roles(self, project_name: str, requirement_id: str) -> set[str]:
        role_names = {
            "architect": "Architect",
            "experience_designer": "Experience Designer",
            "ui_designer": "UI Designer",
            "qa": "QA",
        }
        completed: set[str] = set()
        approved = [
            item
            for item in self.list_pm_proposals(project_name, statuses=("APPROVED",))
            if any(
                change.get("requirement_id") == requirement_id
                for change in item.get("proposal", {}).get("requirement_changes", [])
            )
        ]
        latest_approval = max(
            approved,
            key=lambda item: str(item.get("resolved_at", "")),
            default=None,
        )
        if latest_approval is not None:
            completed.update(
                str(item.get("role", ""))
                for item in latest_approval.get("proposal", {}).get("consultations", [])
                if str(item.get("role", "")) in role_names.values()
            )
            approved_at = str(latest_approval.get("resolved_at", ""))
        else:
            approved_at = ""
        for request in self.list_codex_work_requests(project_name):
            if (
                request.requirement_id == requirement_id
                and request.status == "COMPLETED"
                and request.requested_role in role_names
                and (not approved_at or request.resolved_at >= approved_at)
            ):
                completed.add(role_names[request.requested_role])
        return completed

    def _validate_requirement_authorization(
        self,
        project_name: str,
        requirement_id: str,
        proposal_id: str,
        proposal_revision: int,
    ) -> PMDecisionEnvelope:
        records = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
        record = self._find_pm_proposal(records, proposal_id, proposal_revision)
        if record.get("status") != "APPROVED":
            raise ValueError("Derived work requires an approved requirement proposal")
        decision = PMDecisionEnvelope.model_validate(record.get("proposal", {}))
        matching = [
            change
            for change in decision.requirement_changes
            if change.requirement_id == requirement_id and change.status == "IN_PROGRESS"
        ]
        if decision.mode != "requirement_draft" or len(matching) != 1:
            raise ValueError("Proposal does not authorize this active requirement")
        return decision

    def ensure_autonomous_progress(
        self,
        project_name: str,
        *,
        requirement_id: str = "",
        authorization_proposal_id: str = "",
        authorization_proposal_revision: int = 0,
        retry_identity: str = "",
        retry_authorization_id: str = "",
    ) -> dict[str, Any]:
        """Materialize the next model-free queue transition for approved internal work."""
        from workspace import load_requirement_document, load_task_document

        requirements = load_requirement_document(project_name)
        active = [
            item
            for item in requirements.all_requirements
            if item.status == "IN_PROGRESS"
        ]
        if requirement_id:
            active = [item for item in active if item.id == requirement_id]
        if len(active) != 1:
            return {
                "state": "IDLE" if not active else "BLOCKED",
                "requirement_id": requirement_id,
                "detail": "Autonomous delivery requires exactly one active requirement.",
            }
        target = active[0]
        authorization = None
        if authorization_proposal_id:
            authorization = self._validate_requirement_authorization(
                project_name,
                target.id,
                authorization_proposal_id,
                authorization_proposal_revision,
            )
        else:
            approved = self.list_pm_proposals(project_name, statuses=("APPROVED",))
            for record in approved:
                decision = PMDecisionEnvelope.model_validate(record.get("proposal", {}))
                if any(
                    change.requirement_id == target.id and change.status == "IN_PROGRESS"
                    for change in decision.requirement_changes
                ):
                    authorization_proposal_id = str(record["proposal_id"])
                    authorization_proposal_revision = int(record["proposal_revision"])
                    authorization = self._validate_requirement_authorization(
                        project_name,
                        target.id,
                        authorization_proposal_id,
                        authorization_proposal_revision,
                    )
                    break
        if authorization is None:
            return {
                "state": "WAITING_FOR_REQUIREMENT_APPROVAL",
                "requirement_id": target.id,
                "detail": "The active requirement has no exact approved requirement authorization.",
            }

        all_tasks = load_task_document(project_name).tasks
        linked = [item for item in all_tasks if target.id in item.requirements]
        pending = [item for item in linked if item.status in {"TODO", "IN_PROGRESS"}]
        queued = [
            item
            for item in self.list_codex_work_requests(project_name)
            if item.requirement_id == target.id
            and item.status in {"READY_FOR_CODEX", "CLAIMED_BY_CODEX"}
        ]
        if queued:
            request = sorted(queued, key=lambda item: item.created_at)[0]
            return {
                "state": "QUEUED_FOR_CODEX" if request.status == "READY_FOR_CODEX" else "RUNNING",
                "requirement_id": target.id,
                "request": request.to_dict(),
                "detail": "Approved internal work already has one durable Codex request.",
            }
        if not linked:
            payload = PMWorkRequestPayload(
                mode="task_plan",
                target_requirement_ids=[target.id],
                operator_context=(
                    "Derive bounded internal delivery tasks from the exact approved requirement. "
                    "The controller may apply a valid plan without another product approval."
                ),
                authorization_proposal_id=authorization_proposal_id,
                authorization_proposal_revision=authorization_proposal_revision,
            )
            request = self.create_pm_codex_work_request(
                project_name,
                payload,
                requested_by="deterministic-controller",
                source="controller-autonomous",
                idempotency_key=(
                    f"autonomous-task-plan:{target.id}:"
                    f"{authorization_proposal_id}:{authorization_proposal_revision}"
                ),
            )
            return {
                "state": "QUEUED_FOR_CODEX",
                "requirement_id": target.id,
                "request": request.to_dict(),
                "detail": "Task planning was queued automatically from requirement approval.",
            }
        if pending:
            task_numbers = sorted(item.number for item in pending)
            blocked_run = self._latest_blocked_run(project_name, target.id)
            has_retry_identity = bool(retry_identity.strip())
            has_retry_authorization = bool(retry_authorization_id.strip())
            if has_retry_identity != has_retry_authorization:
                raise ValueError(
                    "A blocked retry requires both a new retry identity and exact authorization ID"
                )
            if blocked_run is not None and not has_retry_identity:
                evidence = blocked_run.get("evidence", {})
                return {
                    "state": "BLOCKED",
                    "requirement_id": target.id,
                    "blocking_boundary": str(
                        evidence.get("blocking_boundary", "") or "technical"
                    ),
                    "blocking_reason": str(
                        evidence.get("blocking_reason", "")
                        or evidence.get("summary", "")
                        or "Delivery is blocked."
                    ),
                    "remaining_task_numbers": task_numbers,
                    "implementation_run_id": str(blocked_run.get("run_id", "")),
                    "detail": (
                        "A terminal blocked implementation remains unresolved. "
                        "Provide a new exact authorization and retry identity before queueing another attempt."
                    ),
                }
            if blocked_run is not None:
                prior_evidence = blocked_run.get("evidence", {})
                if retry_identity.strip() == str(prior_evidence.get("retry_identity", "")):
                    raise ValueError("A blocked retry must use a new retry identity")
                if retry_authorization_id.strip() == str(
                    prior_evidence.get("retry_authorization_id", "")
                ):
                    raise ValueError("A blocked retry must use a new exact authorization ID")
            request = self.create_codex_work_request(
                project_name,
                (
                    f"Implement approved requirement {target.id} across Tasks "
                    f"{', '.join(str(item) for item in task_numbers)}. Continue through proportionate "
                    "specialist checks, implementation, tests, QA, evidence, and canonical reconciliation. "
                    "Stop only for a genuine blocker or separately governed external/high-risk action."
                ),
                requested_by="deterministic-controller",
                source="controller-autonomous",
                requested_role="engineer",
                requirement_id=target.id,
                idempotency_key=(
                    f"autonomous-implementation:{target.id}:"
                    + "-".join(str(item) for item in task_numbers)
                    + (f":retry:{retry_identity.strip()}" if retry_identity.strip() else "")
                ),
                request_kind="implementation",
                payload={
                    "task_numbers": task_numbers,
                    "authorization_proposal_id": authorization_proposal_id,
                    "authorization_proposal_revision": authorization_proposal_revision,
                    "retry_identity": retry_identity.strip(),
                    "retry_authorization_id": retry_authorization_id.strip(),
                },
            )
            return {
                "state": "QUEUED_FOR_CODEX",
                "requirement_id": target.id,
                "request": request.to_dict(),
                "detail": "Implementation was queued automatically from approved derived tasks.",
            }
        return {
            "state": "READY_TO_COMPLETE",
            "requirement_id": target.id,
            "detail": "All linked tasks are terminal; completion evidence can reconcile the requirement.",
        }

    def build_pm_review_evidence(
        self,
        project_name: str,
        review_mode: str,
        target_id: str,
    ) -> dict[str, Any]:
        from pm_evidence import build_pm_mode_evidence
        from pm_review import build_pm_review_evidence

        source_state = self._pm_source_state(project_name)
        mode_evidence = (
            build_pm_mode_evidence(
                project_name,
                "outcome_review",
                [target_id],
                source_state,
            )
            if review_mode == "outcome_review"
            else None
        )
        return build_pm_review_evidence(
            project_name,
            review_mode,
            target_id,
            mode_evidence=mode_evidence,
            source_state=source_state.model_copy(update={"history_event_id": ""}),
        ).model_dump(mode="json")

    def build_pm_evidence_packet(
        self,
        project_name: str,
        mode: str,
        target_requirement_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """Build mode-aware first-party evidence without invoking a model."""
        from pm_evidence import build_pm_mode_evidence

        if mode not in {
            "discovery",
            "requirement_draft",
            "prioritisation",
            "task_plan",
            "artifact_review",
            "outcome_review",
        }:
            raise ValueError(f"Unsupported PM mode: {mode}")
        return build_pm_mode_evidence(
            project_name,
            mode,  # type: ignore[arg-type]
            target_requirement_ids or [],
            self._pm_source_state(project_name),
        ).model_dump(mode="json")

    def preflight_pm_proposal(
        self,
        project_name: str,
        proposal: PMDecisionEnvelope | dict[str, Any],
    ) -> dict[str, Any]:
        """Validate a PM decision without persisting, applying, or reserving identifiers."""
        source_state = self._pm_source_state(project_name)
        findings: list[dict[str, Any]] = []
        try:
            decision = (
                PMDecisionEnvelope.model_validate(proposal.model_dump(mode="json"))
                if isinstance(proposal, PMDecisionEnvelope)
                else PMDecisionEnvelope.model_validate(proposal)
            )
            if decision.project_name and decision.project_name != project_name:
                raise ValueError("PM proposal project does not match the controller project")
            decision = self._materialize_pm_proposal_ids(
                project_name,
                decision.model_copy(update={"project_name": project_name, "source_state": source_state}),
            )
            from pm_guardrails import collect_pm_guardrail_findings

            quality_findings = collect_pm_guardrail_findings(project_name, decision)
            findings = [item.model_dump(mode="json") for item in quality_findings]
            blocking = [item for item in quality_findings if item.severity == "blocking"]
            if blocking:
                raise ValueError("; ".join(f"{item.code}: {item.message}" for item in blocking))
            self._validate_pm_proposal(project_name, decision, include_quality_guardrails=False)
            if decision.work_request is not None:
                self._validate_pm_work_request(project_name, decision.work_request)
                self._validate_pm_proposal_against_work_request(decision, decision.work_request)
        except (TypeError, ValueError) as exc:
            valid = False
            errors = [str(exc)]
            mode = str(proposal.get("mode", "")) if isinstance(proposal, dict) else proposal.mode
        else:
            valid = True
            errors = []
            mode = decision.mode
        from agents_runtime.support import pm_mode_tool_names

        return {
            "valid": valid,
            "errors": errors,
            "findings": findings,
            "source_state": source_state.model_dump(mode="json"),
            "mode": mode,
            "allowed_tools": list(pm_mode_tool_names(mode)) if mode else [],
            "persisted": False,
        }

    def record_intent(
        self,
        project_name: str,
        intent: str,
        *,
        actor: str,
        source: str,
        idempotency_key: str = "",
    ) -> dict[str, Any]:
        clean = " ".join(intent.split()).strip()
        if not clean:
            raise ValueError("intent must not be empty")
        if len(clean) > 4000:
            raise ValueError("intent must be 4000 characters or fewer")
        if idempotency_key:
            existing = next(
                (event for event in reversed(read_history(project_name, limit=500)) if event.get("idempotency_key") == idempotency_key),
                None,
            )
            if existing:
                return existing
        return append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "intent_recorded",
                "actor": actor,
                "source": source,
                "intent": clean,
                "idempotency_key": idempotency_key,
            },
        )

    def retire_requirement(
        self,
        project_name: str,
        requirement_id: str,
        *,
        reason: str,
        actor: str,
        authorization: str,
        idempotency_key: str = "",
    ) -> dict[str, Any]:
        from workspace import load_requirement_document, retire_requirement

        clean_reason = " ".join(reason.split()).strip()
        clean_actor = " ".join(actor.split()).strip()
        clean_authorization = " ".join(authorization.split()).strip()
        if not clean_reason or not clean_actor or not clean_authorization:
            raise ValueError("Retirement requires reason, actor, and authorization")
        key = idempotency_key or f"requirement-retired:{requirement_id}:{clean_authorization}"
        existing_event = next(
            (event for event in reversed(read_history(project_name, limit=1000)) if event.get("idempotency_key") == key),
            None,
        )
        if existing_event is not None:
            return existing_event

        current = next(
            (item for item in load_requirement_document(project_name).all_requirements if item.id == requirement_id),
            None,
        )
        if current is None:
            raise ValueError(f"Requirement not found: {requirement_id}")
        if current.status == "RETIRED":
            raise ValueError(f"Retired requirement is missing its canonical idempotency event: {requirement_id}")

        retired_at = utc_now()
        result = retire_requirement(
            project_name,
            requirement_id,
            reason=clean_reason,
            actor=clean_actor,
            retired_at=retired_at,
            authorization=clean_authorization,
        )
        return append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "requirement_retired",
                "actor": clean_actor,
                "source": "deterministic-controller",
                "requirement_id": requirement_id,
                "reason": clean_reason,
                "retired_at": retired_at,
                "authorization": clean_authorization,
                "retired_tasks": result.retired_tasks,
                "updated_tasks": result.updated_tasks,
                "preserved_done_tasks": result.preserved_done_tasks,
                "idempotency_key": key,
            },
        )

    def list_pm_proposals(
        self,
        project_name: str,
        *,
        statuses: tuple[str, ...] = (),
    ) -> list[dict[str, Any]]:
        values = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
        allowed = {status.strip().upper() for status in statuses}
        if allowed:
            values = [item for item in values if str(item.get("status", "")).upper() in allowed]
        return sorted(
            [dict(item) for item in values if isinstance(item, dict)],
            key=lambda item: (str(item.get("submitted_at", "")), int(item.get("proposal_revision", 0))),
            reverse=True,
        )

    def approval_risk_policy(self) -> dict[str, Any]:
        return {
            "tools": {
                action_name: risk.value
                for action_name, risk in sorted(ACTION_RISKS.items())
            },
            "external_approval_types": {
                approval_type: risk.value
                for approval_type, risk in sorted(EXTERNAL_APPROVAL_RISKS.items())
            },
            "unknown_action_policy": "fail_closed",
            "destructive_or_secret_sensitive_policy": "dedicated_manual_path_only",
            "requirement_authorization": {
                "human_gate": "one exact requirement proposal revision",
                "derived_task_plan": (
                    "controller-applied without another human gate only when the typed work request "
                    "carries a valid exact approved active-requirement authorization"
                ),
                "implementation_and_qa": "reversible coordination under the same bounded authorization lineage",
                "external_and_api_billed": "separate exact human authorization remains required",
            },
        }

    def describe_pm_proposal_action(
        self,
        project_name: str,
        proposal_id: str,
        proposal_revision: int,
        *,
        decision: str,
    ) -> dict[str, Any]:
        clean_decision = decision.strip().lower()
        if clean_decision not in {"approve", "reject"}:
            raise ValueError("PM proposal decision must be approve or reject")
        proposals = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
        matching = self._find_pm_proposal(proposals, proposal_id, proposal_revision)
        allowed_statuses = {
            "approve": {"PENDING_APPROVAL", "APPROVED"},
            "reject": {"PENDING_APPROVAL", "REJECTED"},
        }
        if matching.get("status") not in allowed_statuses[clean_decision]:
            raise ValueError(f"PM proposal is already {matching.get('status')}")
        proposal = PMDecisionEnvelope.model_validate(matching.get("proposal", {}))
        action_name = f"{clean_decision}_pm_proposal"
        approval_summary = self._pm_approval_summary(proposal)
        descriptor = build_action_descriptor(
            project_name=project_name,
            action_name=action_name,
            target_type="pm_proposal",
            target_id=proposal_id,
            target_revision=proposal_revision,
            summary=approval_summary,
            source_state=proposal.source_state.model_dump(mode="json"),
            actor_boundary="product-director-human",
            idempotency_identity=(
                f"pm-proposal:{project_name}:{proposal_id}:{proposal_revision}:{clean_decision}"
            ),
            sealed_payload={
                "action_name": action_name,
                "project_name": project_name,
                "proposal_id": proposal_id,
                "proposal_revision": proposal_revision,
                "approval_summary": approval_summary,
                "source_state": proposal.source_state.model_dump(mode="json"),
                "proposal": proposal.model_dump(mode="json"),
            },
        )
        return descriptor.model_dump(mode="json")

    def render_pm_proposal_chat_fallback(
        self,
        project_name: str,
        proposal_id: str,
        proposal_revision: int,
    ) -> dict[str, Any]:
        """Return a safe, human-readable rendering of one exact sealed revision."""
        records = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
        record = self._find_pm_proposal(records, proposal_id, proposal_revision)
        decision = PMDecisionEnvelope.model_validate(record.get("proposal", {}))
        descriptor = self.describe_pm_proposal_decision(
            project_name,
            proposal_id,
            proposal_revision,
        )
        lines = [
            f"# AI Builder OS requirement proposal · revision {proposal_revision}",
            "",
            f"**Project:** {project_name}",
            f"**Proposal ID:** `{proposal_id}`",
            f"**Status:** {record.get('status', '')}",
            f"**Approval summary:** {descriptor['summary']}",
            "",
        ]
        if decision.facts:
            lines.extend(["## Facts", "", *[f"- {item}" for item in decision.facts], ""])
        if decision.assumptions:
            lines.extend(
                ["## Assumptions", "", *[f"- {item}" for item in decision.assumptions], ""]
            )
        lines.extend(["## Requirement changes", ""])
        for change in decision.requirement_changes:
            lines.extend(
                [
                    f"### {change.requirement_id} — {change.title}",
                    "",
                    f"- Action: {change.action}",
                    f"- Status: {change.status}",
                    f"- Priority: {change.priority}",
                    f"- Effort: {change.effort}",
                    f"- UI runtime: {change.ui_runtime or 'project default'}",
                    *(
                        [f"- Retirement reason: {change.retirement_reason}"]
                        if change.action == "retire"
                        else []
                    ),
                    "",
                    change.description,
                    "",
                ]
            )
        if decision.task_changes:
            lines.extend(["## Derived tasks", ""])
            for task in decision.task_changes:
                lines.extend(
                    [
                        f"### Task {task.task_number} — {task.title}",
                        "",
                        f"- Type: {task.task_type}",
                        f"- Requirement: {', '.join(task.requirement_ids)}",
                        f"- Goal: {task.goal}",
                        "- Required outcomes:",
                        *[f"  - {item}" for item in task.requirements],
                        "- Constraints:",
                        *[f"  - {item}" for item in task.constraints],
                        "- Validation:",
                        *[f"  - {item}" for item in task.validation],
                        "",
                    ]
                )
        requirement_label = (
            decision.requirement_changes[0].requirement_id
            if len(decision.requirement_changes) == 1
            else f"proposal {proposal_id}"
        )
        lines.extend(
            [
                "## Retained safety gates",
                "",
                "- Genuine missing product input",
                "- External or public actions, including release and deployment",
                "- API-billed Agents SDK execution",
                "- Destructive, privacy-sensitive, or secret-sensitive actions",
                "",
                "## Exact approval identity",
                "",
                f"- Proposal: `{proposal_id}`",
                f"- Revision: `{proposal_revision}`",
                f"- Seal: `{descriptor['sealed_payload_sha256']}`",
                "",
                f"To approve this exact displayed revision, reply: **Approve {requirement_label} revision {proposal_revision}**",
            ]
        )
        return {
            "project_name": project_name,
            "proposal_id": proposal_id,
            "proposal_revision": proposal_revision,
            "status": record.get("status", ""),
            "approval_summary": descriptor["summary"],
            "sealed_payload_sha256": descriptor["sealed_payload_sha256"],
            "markdown": "\n".join(lines).strip(),
        }

    def describe_pm_proposal_decision(
        self,
        project_name: str,
        proposal_id: str,
        proposal_revision: int,
    ) -> dict[str, Any]:
        proposals = load_json(control_data_dir(project_name) / "pm_proposals.json", [])
        matching = self._find_pm_proposal(proposals, proposal_id, proposal_revision)
        if matching.get("status") not in {
            "PENDING_APPROVAL",
            "APPROVED",
            "REJECTED",
        }:
            raise ValueError(f"PM proposal is already {matching.get('status')}")
        proposal = PMDecisionEnvelope.model_validate(matching.get("proposal", {}))
        approval_summary = self._pm_approval_summary(proposal)
        descriptor = build_action_descriptor(
            project_name=project_name,
            action_name="decide_pm_proposal",
            target_type="pm_proposal",
            target_id=proposal_id,
            target_revision=proposal_revision,
            summary=approval_summary,
            source_state=proposal.source_state.model_dump(mode="json"),
            actor_boundary="product-director-human",
            idempotency_identity=(
                f"pm-proposal:{project_name}:{proposal_id}:{proposal_revision}:decision"
            ),
            sealed_payload={
                "action_name": "decide_pm_proposal",
                "allowed_decisions": ["approve", "reject"],
                "project_name": project_name,
                "proposal_id": proposal_id,
                "proposal_revision": proposal_revision,
                "approval_summary": approval_summary,
                "source_state": proposal.source_state.model_dump(mode="json"),
                "proposal": proposal.model_dump(mode="json"),
            },
        )
        return descriptor.model_dump(mode="json")

    def decide_pm_proposal_from_native_prompt(
        self,
        project_name: str,
        proposal_id: str,
        proposal_revision: int,
        *,
        decision: str,
        expected_seal: str,
        actor: str,
        rejection_reason: str = "",
    ) -> dict[str, Any]:
        clean_decision = decision.strip().lower()
        descriptor = self.describe_pm_proposal_decision(
            project_name,
            proposal_id,
            proposal_revision,
        )
        if not expected_seal.strip() or expected_seal.strip() != descriptor["sealed_payload_sha256"]:
            raise ValueError("Native approval seal is stale or does not match the exact PM proposal action")
        clean_actor = actor.strip()
        if not clean_actor:
            raise ValueError("Native PM approval requires an explicit human actor label")
        if clean_decision == "approve":
            return self.approve_pm_proposal(
                project_name,
                proposal_id,
                proposal_revision,
                actor=clean_actor,
                source="codex-native-elicitation",
            )
        return self.reject_pm_proposal(
            project_name,
            proposal_id,
            proposal_revision,
            actor=clean_actor,
            source="codex-native-elicitation",
            reason=rejection_reason.strip() or "Rejected from the native Codex approval prompt.",
        )

    def record_native_external_approval_decision(
        self,
        project_name: str,
        *,
        approval_id: str,
        approval_type: str,
        decision: str,
        sealed_payload_sha256: str,
        actor: str,
    ) -> dict[str, Any]:
        clean_decision = decision.strip().lower()
        if clean_decision not in {"approve", "reject"}:
            raise ValueError("External approval decision must be approve or reject")
        if approval_type not in EXTERNAL_APPROVAL_RISKS:
            raise ValueError(f"Unknown external approval type: {approval_type}")
        if not sealed_payload_sha256.strip():
            raise ValueError("External approval decision requires an exact-action seal")
        clean_actor = actor.strip()
        if not clean_actor:
            raise ValueError("External approval decision requires an explicit human actor label")
        return append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "external_approval_decided",
                "actor": clean_actor,
                "source": "codex-native-elicitation",
                "approval_id": approval_id,
                "approval_type": approval_type,
                "decision": clean_decision,
                "sealed_payload_sha256": sealed_payload_sha256,
                "idempotency_key": (
                    f"native-external-approval:{project_name}:{approval_id}:{clean_decision}"
                ),
            },
        )

    def submit_pm_proposal(
        self,
        project_name: str,
        proposal: PMDecisionEnvelope | dict[str, Any],
        *,
        actor: str,
        source: str,
        idempotency_key: str = "",
        origin_request_id: str = "",
        origin_sdk_run_id: str = "",
    ) -> dict[str, Any]:
        decision = (
            PMDecisionEnvelope.model_validate(proposal.model_dump(mode="json"))
            if isinstance(proposal, PMDecisionEnvelope)
            else PMDecisionEnvelope.model_validate(proposal)
        )
        if decision.project_name and decision.project_name != project_name:
            raise ValueError("PM proposal project does not match the controller project")
        if not decision.assistant_message.strip():
            raise ValueError("PM proposal assistant_message must not be empty")
        if (
            decision.status == "READY_FOR_APPROVAL"
            and not decision.has_canonical_changes()
            and decision.mode not in {"artifact_review", "outcome_review"}
        ):
            raise ValueError("READY_FOR_APPROVAL proposals must contain canonical changes")
        if decision.status == "NEEDS_INPUT" and decision.has_canonical_changes():
            raise ValueError("NEEDS_INPUT proposals cannot contain canonical changes")

        origin_request: CodexWorkRequest | None = None
        origin_payload: PMWorkRequestPayload | None = None
        if origin_request_id.strip():
            origin_request = next(
                (
                    item
                    for item in self.list_codex_work_requests(project_name)
                    if item.request_id == origin_request_id.strip()
                ),
                None,
            )
            if origin_request is None:
                raise ValueError(f"Unknown originating Codex work request: {origin_request_id}")
            if origin_request.request_kind != "pm_decision" or origin_request.requested_role != "pm":
                raise ValueError("Originating work request is not a typed PM decision")
            if origin_request.status not in {"READY_FOR_CODEX", "CLAIMED_BY_CODEX"}:
                raise ValueError(f"Originating PM work request is already {origin_request.status}")
            origin_payload = PMWorkRequestPayload.model_validate(origin_request.payload)
            if decision.mode != origin_payload.mode:
                raise ValueError("PM proposal mode does not match its originating work request")
            if decision.work_request is not None and decision.work_request != origin_payload:
                raise ValueError("PM proposal work request does not match its origin")
            decision = decision.model_copy(update={"work_request": origin_payload})
            if origin_payload.parent_proposal_id:
                if decision.proposal_id and decision.proposal_id != origin_payload.parent_proposal_id:
                    raise ValueError("PM continuation must preserve its parent proposal ID")
                decision = decision.model_copy(
                    update={"proposal_id": origin_payload.parent_proposal_id}
                )
        elif decision.work_request is not None:
            origin_payload = decision.work_request
            if decision.mode != origin_payload.mode:
                raise ValueError("PM proposal mode does not match its typed work request")
            self._validate_pm_work_request(project_name, origin_payload)
            if origin_payload.parent_proposal_id:
                if decision.proposal_id and decision.proposal_id != origin_payload.parent_proposal_id:
                    raise ValueError("PM continuation must preserve its parent proposal ID")
                decision = decision.model_copy(
                    update={"proposal_id": origin_payload.parent_proposal_id}
                )
        elif origin_sdk_run_id.strip() and decision.mode in {
            "prioritisation",
            "task_plan",
            "artifact_review",
            "outcome_review",
        }:
            raise ValueError("Operational SDK PM proposals must echo their typed work request")

        automatic_task_plan = bool(
            decision.status == "READY_FOR_APPROVAL"
            and decision.mode == "task_plan"
            and origin_payload is not None
            and origin_payload.authorization_proposal_id
        )

        store_path = control_data_dir(project_name) / "pm_proposals.json"
        with project_lock(project_name):
            records = load_json(store_path, [])
            if idempotency_key:
                previous = next(
                    (item for item in records if item.get("idempotency_key") == idempotency_key),
                    None,
                )
                if previous:
                    return dict(previous)

            proposal_id = decision.proposal_id.strip() or str(uuid4())
            revisions = [
                int(item.get("proposal_revision", 0))
                for item in records
                if item.get("proposal_id") == proposal_id
            ]
            revision = max(revisions, default=0) + 1
            decision = self._materialize_pm_proposal_ids(
                project_name,
                decision.model_copy(
                    update={
                        "proposal_id": proposal_id,
                        "proposal_revision": revision,
                        "project_name": project_name,
                    }
                ),
            )
            current_source = self._pm_source_state(project_name)
            supplied = decision.source_state
            for field_name in ("requirements_sha256", "tasks_sha256", "memory_sha256"):
                expected = getattr(current_source, field_name)
                actual = getattr(supplied, field_name)
                if actual and actual != expected:
                    raise ValueError(f"PM proposal source state is stale: {field_name}")
            decision = decision.model_copy(update={"source_state": current_source})
            self._validate_pm_proposal(project_name, decision)
            if origin_payload is not None:
                self._validate_pm_proposal_against_work_request(decision, origin_payload)
            if automatic_task_plan:
                target_id = origin_payload.target_requirement_ids[0]
                self._validate_requirement_authorization(
                    project_name,
                    target_id,
                    origin_payload.authorization_proposal_id,
                    origin_payload.authorization_proposal_revision,
                )
                self._apply_pm_proposal(project_name, decision)

            for item in records:
                if (
                    item.get("proposal_id") == proposal_id
                    and item.get("status") in {"PENDING_APPROVAL", "NEEDS_INPUT"}
                ):
                    item["status"] = "SUPERSEDED"
                    item["resolved_at"] = utc_now()
                    item["resolved_by"] = actor.strip() or "unknown"
                    item["resolution_source"] = source.strip() or "unknown"

            record = PMProposalRecord(
                proposal_id=proposal_id,
                proposal_revision=revision,
                project_name=project_name,
                status=(
                    "AUTO_APPLIED"
                    if automatic_task_plan
                    else "PENDING_APPROVAL"
                    if decision.status == "READY_FOR_APPROVAL"
                    else "NEEDS_INPUT"
                ),
                actor=actor.strip() or "unknown",
                source=source.strip() or "unknown",
                submitted_at=utc_now(),
                proposal=decision.model_dump(mode="json"),
                idempotency_key=idempotency_key.strip(),
                origin_request_id=origin_request_id.strip(),
                parent_proposal_id=origin_payload.parent_proposal_id if origin_payload else "",
                parent_proposal_revision=origin_payload.parent_proposal_revision if origin_payload else 0,
                origin_sdk_run_id=origin_sdk_run_id.strip(),
            ).to_dict()
            records.append(record)
            atomic_write_json(store_path, records)

        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": (
                    "pm_derived_task_plan_auto_applied"
                    if automatic_task_plan
                    else "pm_proposal_submitted"
                ),
                "actor": record["actor"],
                "source": record["source"],
                "proposal_id": proposal_id,
                "proposal_revision": revision,
                "mode": decision.mode,
                "status": record["status"],
                "origin_request_id": record["origin_request_id"],
                "origin_sdk_run_id": record["origin_sdk_run_id"],
                "approval_summary": self._pm_approval_summary(decision),
                **self._pm_review_lineage(decision),
                "idempotency_key": f"pm-proposal:{idempotency_key}" if idempotency_key else "",
            },
        )
        if automatic_task_plan and origin_payload is not None:
            for index, intent in enumerate(decision.durable_intents):
                self.record_intent(
                    project_name,
                    intent,
                    actor=actor,
                    source=source,
                    idempotency_key=f"pm-auto:{proposal_id}:{revision}:intent:{index}",
                )
            assert origin_request is not None
            self.resolve_codex_work_request(
                project_name,
                origin_request.request_id,
                actor="deterministic-controller",
                status="COMPLETED",
                summary="Validated and auto-applied the task plan authorized by the approved requirement.",
                result_proposal_id=proposal_id,
                result_proposal_revision=revision,
            )
            self.ensure_autonomous_progress(
                project_name,
                requirement_id=origin_payload.target_requirement_ids[0],
                authorization_proposal_id=origin_payload.authorization_proposal_id,
                authorization_proposal_revision=origin_payload.authorization_proposal_revision,
            )
        return record

    def approve_pm_proposal(
        self,
        project_name: str,
        proposal_id: str,
        proposal_revision: int,
        *,
        actor: str,
        source: str,
    ) -> dict[str, Any]:
        store_path = control_data_dir(project_name) / "pm_proposals.json"
        durable_intents: list[str] = []
        retirement_events: list[dict[str, Any]] = []
        with project_lock(project_name):
            records = load_json(store_path, [])
            matching = self._find_pm_proposal(records, proposal_id, proposal_revision)
            if matching.get("status") == "APPROVED":
                return dict(matching)
            if matching.get("status") != "PENDING_APPROVAL":
                raise ValueError(f"PM proposal is already {matching.get('status')}")
            decision = PMDecisionEnvelope.model_validate(matching.get("proposal", {}))
            current_source = self._pm_source_state(project_name)
            if any(
                getattr(decision.source_state, field_name) != getattr(current_source, field_name)
                for field_name in (
                    "requirements_sha256",
                    "tasks_sha256",
                    "memory_sha256",
                    "history_event_id",
                )
            ):
                raise ValueError("PM proposal source state is stale; submit a refreshed revision")
            self._validate_pm_proposal(project_name, decision)
            retirement_events = self._apply_pm_proposal(
                project_name,
                decision,
                retirement_actor=actor.strip() or "unknown",
                retirement_authorization=f"pm-proposal:{proposal_id}:{proposal_revision}",
            )
            durable_intents = list(decision.durable_intents)
            matching["status"] = "APPROVED"
            matching["resolved_at"] = utc_now()
            matching["resolved_by"] = actor.strip() or "unknown"
            matching["resolution_source"] = source.strip() or "unknown"
            atomic_write_json(store_path, records)
            approved = dict(matching)

        for retirement in retirement_events:
            append_history(
                project_name,
                {
                    "event_id": str(uuid4()),
                    "event_type": "requirement_retired",
                    "actor": actor.strip() or "unknown",
                    "source": source.strip() or "unknown",
                    **retirement,
                    "idempotency_key": (
                        f"pm-proposal:{proposal_id}:{proposal_revision}:"
                        f"requirement-retired:{retirement['requirement_id']}"
                    ),
                },
            )
        for index, intent in enumerate(durable_intents):
            self.record_intent(
                project_name,
                intent,
                actor=actor,
                source=source,
                idempotency_key=f"pm-proposal:{proposal_id}:{proposal_revision}:intent:{index}",
            )
        approval_event = append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "pm_proposal_approved",
                "actor": actor.strip() or "unknown",
                "source": source.strip() or "unknown",
                "proposal_id": proposal_id,
                "proposal_revision": proposal_revision,
                "mode": decision.mode,
                "approval_summary": self._pm_approval_summary(decision),
                **self._pm_review_lineage(decision),
                "idempotency_key": f"pm-proposal:{proposal_id}:{proposal_revision}:approved",
            },
        )
        active_changes = [
            change
            for change in decision.requirement_changes
            if change.status == "IN_PROGRESS"
        ]
        if decision.mode == "requirement_draft" and len(active_changes) == 1:
            self.ensure_autonomous_progress(
                project_name,
                requirement_id=active_changes[0].requirement_id,
                authorization_proposal_id=proposal_id,
                authorization_proposal_revision=proposal_revision,
            )
        _refresh_codex_native_learning_observations(
            project_name, str(approval_event.get("event_id", proposal_id))
        )
        return approved

    def reject_pm_proposal(
        self,
        project_name: str,
        proposal_id: str,
        proposal_revision: int,
        *,
        actor: str,
        source: str,
        reason: str = "",
    ) -> dict[str, Any]:
        store_path = control_data_dir(project_name) / "pm_proposals.json"
        with project_lock(project_name):
            records = load_json(store_path, [])
            matching = self._find_pm_proposal(records, proposal_id, proposal_revision)
            if matching.get("status") == "REJECTED":
                return dict(matching)
            if matching.get("status") != "PENDING_APPROVAL":
                raise ValueError(f"PM proposal is already {matching.get('status')}")
            decision = PMDecisionEnvelope.model_validate(matching.get("proposal", {}))
            matching["status"] = "REJECTED"
            matching["resolved_at"] = utc_now()
            matching["resolved_by"] = actor.strip() or "unknown"
            matching["resolution_source"] = source.strip() or "unknown"
            matching["rejection_reason"] = " ".join(reason.split()).strip()
            atomic_write_json(store_path, records)
            rejected = dict(matching)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "pm_proposal_rejected",
                "actor": actor.strip() or "unknown",
                "source": source.strip() or "unknown",
                "proposal_id": proposal_id,
                "proposal_revision": proposal_revision,
                "mode": decision.mode,
                **self._pm_review_lineage(decision),
                "reason": rejected["rejection_reason"],
                "idempotency_key": f"pm-proposal:{proposal_id}:{proposal_revision}:rejected",
            },
        )
        return rejected

    @staticmethod
    def _find_pm_proposal(
        records: list[dict[str, Any]],
        proposal_id: str,
        proposal_revision: int,
    ) -> dict[str, Any]:
        matching = next(
            (
                item
                for item in records
                if item.get("proposal_id") == proposal_id
                and int(item.get("proposal_revision", 0)) == proposal_revision
            ),
            None,
        )
        if matching is None:
            raise ValueError(f"Unknown PM proposal revision: {proposal_id}:{proposal_revision}")
        return matching

    def _pm_source_state(self, project_name: str) -> PMSourceState:
        root = project_path(project_name)
        memory_path = root / "memory.md"
        if not memory_path.exists():
            memory_path = root / "product" / "memory.md"
        history = [
            event
            for event in read_history(project_name, limit=1_000)
            if event.get("event_type") in self.PM_RELEVANT_HISTORY_EVENTS
        ]
        return PMSourceState(
            requirements_sha256=sha256_file(root / "product" / "requirements.md"),
            tasks_sha256=sha256_file(root / "product" / "tasks.md"),
            memory_sha256=sha256_file(memory_path),
            history_event_id=str(history[-1].get("event_id", "")) if history else "",
        )

    def _materialize_pm_proposal_ids(
        self,
        project_name: str,
        decision: PMDecisionEnvelope,
    ) -> PMDecisionEnvelope:
        from workspace import load_requirement_document, load_task_document

        requirement_document = load_requirement_document(project_name)
        existing_requirement_ids = {
            item.id for item in requirement_document.all_requirements
        }
        next_requirement_number = max(
            (int(item.removeprefix("R")) for item in existing_requirement_ids),
            default=0,
        ) + 1
        requirement_changes = []
        for change in decision.requirement_changes:
            if change.action == "create" and not change.requirement_id.strip():
                while f"R{next_requirement_number}" in existing_requirement_ids:
                    next_requirement_number += 1
                change = change.model_copy(update={"requirement_id": f"R{next_requirement_number}"})
                existing_requirement_ids.add(change.requirement_id)
                next_requirement_number += 1
            requirement_changes.append(change)

        task_document = load_task_document(project_name)
        task_numbers = {item.number for item in task_document.tasks}
        next_task_number = max(task_numbers, default=0) + 1
        task_changes = []
        for change in decision.task_changes:
            if change.action == "create" and change.task_number <= 0:
                while next_task_number in task_numbers:
                    next_task_number += 1
                change = change.model_copy(update={"task_number": next_task_number})
                task_numbers.add(next_task_number)
                next_task_number += 1
            task_changes.append(change)
        return decision.model_copy(
            update={
                "requirement_changes": requirement_changes,
                "task_changes": task_changes,
            }
        )

    def _validate_pm_proposal(
        self,
        project_name: str,
        decision: PMDecisionEnvelope,
        *,
        include_quality_guardrails: bool = True,
    ) -> None:
        from workspace import load_requirement_document, load_task_document

        if include_quality_guardrails:
            from pm_guardrails import collect_pm_guardrail_findings

            blocking = [
                item
                for item in collect_pm_guardrail_findings(project_name, decision)
                if item.severity == "blocking"
            ]
            if blocking:
                raise ValueError("; ".join(f"{item.code}: {item.message}" for item in blocking))

        if len(decision.assistant_message) > 12_000:
            raise ValueError("PM proposal assistant_message is too long")
        for item in decision.evidence:
            normalized = item.strip().casefold()
            if normalized.startswith(("external research:", "public web:")) and not re.search(
                r"https?://[^\s]+", item
            ):
                raise ValueError("External PM research evidence requires a source URL citation")
        if any(not value.strip() or len(value) > 4_000 for value in decision.durable_intents):
            raise ValueError("PM durable intents must be non-empty and 4000 characters or fewer")
        if decision.mode in {"artifact_review", "outcome_review"}:
            if decision.review_evidence is None:
                raise ValueError("PM review proposals require a deterministic evidence packet")
            review_target_id = (
                decision.artifact_review.artifact_id
                if decision.mode == "artifact_review"
                else decision.outcome_review.requirement_id
            )
            expected_evidence = self.build_pm_review_evidence(
                project_name,
                decision.mode,
                review_target_id,
            )
            if decision.review_evidence.model_dump(mode="json") != expected_evidence:
                raise ValueError(
                    "PM review evidence is stale or does not match the controller-built packet"
                )
        if decision.status == "NEEDS_INPUT":
            if decision.next_action not in {"ask_question", "request_clarification"}:
                raise ValueError("NEEDS_INPUT PM proposals must ask a question or request clarification")
            if decision.next_action == "request_clarification" and not decision.clarification.questions:
                raise ValueError("PM clarification requests must include at least one question")
            return

        expected_action = {
            "requirement_draft": "draft_requirement",
            "prioritisation": "prioritise_requirements",
            "task_plan": "plan_tasks",
            "artifact_review": "review_artifact",
            "outcome_review": "review_outcome",
        }
        if decision.mode in expected_action and decision.next_action != expected_action[decision.mode]:
            raise ValueError(f"PM mode {decision.mode} requires next_action {expected_action[decision.mode]}")
        if decision.mode == "requirement_draft" and not decision.requirement_changes:
            raise ValueError("Requirement draft proposals must include a requirement change")
        if decision.mode == "task_plan" and not decision.task_changes:
            raise ValueError("Task-plan proposals must include task changes")
        if decision.mode == "prioritisation" and not decision.prioritisation.selected_requirement_id:
            raise ValueError("Prioritisation proposals must select a requirement")
        requirement_document = load_requirement_document(project_name)
        requirements = {
            item.id: item for item in requirement_document.all_requirements
        }
        if decision.mode == "prioritisation":
            selected_id = decision.prioritisation.selected_requirement_id.strip()
            selected = requirements.get(selected_id)
            if selected is None or selected.status != "NEW":
                raise ValueError("Prioritisation must select an existing NEW requirement")
            deferred = decision.prioritisation.deferred_requirement_ids
            if (
                selected_id in deferred
                or len(deferred) != len(set(deferred))
                or any(item not in requirements or requirements[item].status != "NEW" for item in deferred)
            ):
                raise ValueError("Prioritisation must identify unique deferred NEW requirements")
            if not decision.prioritisation.rationale.strip() or not decision.prioritisation.evidence_basis.strip():
                raise ValueError("Prioritisation requires rationale and evidence basis")
            activation_changes = [
                item
                for item in decision.requirement_changes
                if item.action == "update"
                and item.requirement_id == selected_id
                and item.status == "IN_PROGRESS"
            ]
            if len(activation_changes) != 1 or len(decision.requirement_changes) != 1:
                raise ValueError("Prioritisation must activate exactly the selected requirement")
            if decision.task_changes:
                raise ValueError("Prioritisation proposals cannot also change tasks")

        if decision.mode == "task_plan":
            if decision.requirement_changes:
                raise ValueError("Task-plan proposals cannot also change requirements")
            linked_ids = {
                requirement_id
                for task in decision.task_changes
                for requirement_id in task.requirement_ids
            }
            if len(linked_ids) != 1:
                raise ValueError("Task planning must target exactly one requirement")
            target_id = next(iter(linked_ids))
            target = requirements.get(target_id)
            active_ids = [item.id for item in requirements.values() if item.status == "IN_PROGRESS"]
            if target is None or target.status != "IN_PROGRESS" or active_ids != [target_id]:
                raise ValueError("Task planning requires one IN_PROGRESS requirement")
            if any(set(task.requirement_ids) != {target_id} for task in decision.task_changes):
                raise ValueError("Every planned task must link only to the active requirement")
            if _requires_mockup_first(target):
                mockup_tasks = [task for task in decision.task_changes if _is_mockup_approval_task(task)]
                if not mockup_tasks:
                    raise ValueError(
                        "New user-facing projects and major UI features require a mockup-first Validation Task "
                        "with rendered route/state coverage, explicit Product Director approval, and a functionality-preservation map"
                    )
                first_task_number = min(task.task_number for task in decision.task_changes)
                if min(task.task_number for task in mockup_tasks) != first_task_number:
                    raise ValueError("The mockup approval Validation Task must be first in the task plan")

        if decision.mode == "artifact_review":
            artifact = decision.artifact_review
            assert decision.review_evidence is not None
            if decision.review_evidence.target_id != artifact.artifact_id:
                raise ValueError("Artifact review decision and evidence packet must target the same artifact")
            artifact_reference = next(
                (
                    item
                    for item in decision.review_evidence.references
                    if item.evidence_type == "artifact" and item.source_id == artifact.artifact_id
                ),
                None,
            )
            if artifact_reference is None or not artifact_reference.available or artifact_reference.status != "APPROVED":
                raise ValueError("Artifact review requires attributable approved-artifact evidence")
            from workspace import list_approvals

            source_artifact = next(
                (item for item in list_approvals(project_name) if item.approval_id == artifact.artifact_id),
                None,
            )
            if source_artifact is None or source_artifact.status != "APPROVED":
                raise ValueError("Artifact review source is not an approved workflow artifact")
            if not artifact.rationale.strip():
                raise ValueError("Artifact review requires rationale")
            if artifact.action == "merge":
                matching = [
                    item
                    for item in decision.requirement_changes
                    if item.action == "update" and item.requirement_id == artifact.target_requirement_id
                ]
                if not artifact.target_requirement_id.strip() or len(matching) != 1 or len(decision.requirement_changes) != 1:
                    raise ValueError("Artifact merge must update exactly its target requirement")
            elif artifact.action == "follow_up":
                if len(decision.requirement_changes) != 1 or decision.requirement_changes[0].action != "create":
                    raise ValueError("Artifact follow-up must propose exactly one new requirement")
            elif decision.requirement_changes or decision.task_changes:
                raise ValueError("Deferred or rejected artifacts cannot change requirements or tasks")

        if decision.mode == "outcome_review":
            outcome = decision.outcome_review
            assert decision.review_evidence is not None
            if decision.review_evidence.target_id != outcome.requirement_id:
                raise ValueError("Outcome review decision and evidence packet must target the same requirement")
            if outcome.requirement_id not in requirements:
                raise ValueError(f"Unknown outcome-review requirement: {outcome.requirement_id}")
            if not outcome.rationale.strip():
                raise ValueError("Outcome review requires rationale")
            if outcome.action in {"accept", "close"}:
                if decision.requirement_changes or decision.task_changes:
                    raise ValueError("Outcome acceptance cannot also mutate requirements or tasks")
                if outcome.follow_up_requirement_ids:
                    raise ValueError("Outcome closure cannot declare follow-up requirements")
                if (
                    outcome.action == "close"
                    and decision.review_evidence.missing_evidence
                    and not outcome.evidence_limitation.strip()
                ):
                    raise ValueError("Outcome closure with missing evidence requires an explicit limitation")
            elif outcome.action == "stop":
                if decision.requirement_changes or decision.task_changes or outcome.follow_up_requirement_ids:
                    raise ValueError("Stopping investment cannot create or modify follow-up work")
            elif not decision.has_canonical_changes():
                raise ValueError("Outcome follow-up decisions must propose bounded product work or durable intent")
            changed_ids = {
                item.requirement_id
                for item in decision.requirement_changes
            }
            if outcome.action in {"experiment", "revise"}:
                if (
                    not outcome.follow_up_requirement_ids
                    or set(outcome.follow_up_requirement_ids) != changed_ids
                ):
                    raise ValueError(
                        "Experiment and revise decisions must bind every changed follow-up requirement"
                    )
            elif changed_ids or outcome.follow_up_requirement_ids:
                if set(outcome.follow_up_requirement_ids) != changed_ids:
                    raise ValueError("Outcome follow-up lineage must match changed requirements")

            if outcome.follow_up_requirement_ids:
                from control_plane.storage import read_history

                for event in read_history(project_name, limit=500):
                    if (
                        event.get("event_type") != "pm_proposal_approved"
                        or event.get("review_target_id") != outcome.requirement_id
                        or event.get("review_action") != outcome.action
                    ):
                        continue
                    prior_ids = {
                        str(item)
                        for item in event.get("follow_up_requirement_ids", [])
                    }
                    if any(
                        item in requirements and requirements[item].status != "DONE"
                        for item in prior_ids
                    ):
                        raise ValueError(
                            "Equivalent outcome follow-up work is already open for this requirement"
                        )

        normalized_requirement_titles = {item.title.casefold(): item.id for item in requirements.values()}
        proposed_ids: set[str] = set()
        resulting_statuses = {item.id: item.status for item in requirements.values()}
        retirement_changes = [item for item in decision.requirement_changes if item.action == "retire"]
        if retirement_changes:
            if (
                decision.mode != "requirement_draft"
                or len(retirement_changes) != 1
                or len(decision.requirement_changes) != 1
                or decision.task_changes
            ):
                raise ValueError("Retirement must be one bounded requirement-draft change without task changes")
        for change in decision.requirement_changes:
            requirement_id = change.requirement_id.strip()
            if not requirement_id or not requirement_id.removeprefix("R").isdigit():
                raise ValueError("PM requirement changes require a valid R-number")
            if not change.title.strip() or not change.description.strip():
                raise ValueError("PM requirement changes require title and description")
            if change.action == "create":
                if requirement_id in requirements or requirement_id in proposed_ids:
                    raise ValueError(f"Duplicate PM requirement ID: {requirement_id}")
                duplicate = normalized_requirement_titles.get(change.title.strip().casefold())
                if duplicate:
                    raise ValueError(f"Duplicate PM requirement title matches {duplicate}")
                if change.status not in {"NEW", "BACKLOG", "IN_PROGRESS"}:
                    raise ValueError("New PM requirements require a valid initial status")
                proposed_ids.add(requirement_id)
            elif change.action == "update":
                existing = requirements.get(requirement_id)
                if existing is None:
                    raise ValueError(f"Unknown PM requirement update: {requirement_id}")
                if existing.status in {"DONE", "RETIRED"}:
                    raise ValueError(f"PM cannot update completed requirement: {requirement_id}")
                allowed_transitions = {
                    "NEW": {"NEW", "BACKLOG", "IN_PROGRESS"},
                    "BACKLOG": {"BACKLOG", "NEW", "IN_PROGRESS"},
                    "IN_PROGRESS": {"IN_PROGRESS"},
                }
                if change.status not in allowed_transitions.get(existing.status, {existing.status}):
                    raise ValueError(
                        f"Invalid PM requirement status transition: {existing.status} -> {change.status}"
                    )
            else:
                existing = requirements.get(requirement_id)
                if existing is None:
                    raise ValueError(f"Unknown PM requirement retirement: {requirement_id}")
                if existing.status not in {"NEW", "BACKLOG"}:
                    raise ValueError("Only NEW or BACKLOG requirements may be retired")
                unchanged_fields = (
                    change.title.strip() == existing.title.strip()
                    and change.priority == existing.priority
                    and change.effort == existing.effort
                    and change.description.strip() == existing.description.strip()
                    and change.ui_runtime.strip() == existing.ui_runtime.strip()
                )
                if not unchanged_fields:
                    raise ValueError("Retirement proposals must preserve the existing requirement content")
            resulting_statuses[requirement_id] = change.status
        if sum(status == "IN_PROGRESS" for status in resulting_statuses.values()) > 1:
            raise ValueError("PM proposals may leave only one requirement IN_PROGRESS")

        task_document = load_task_document(project_name)
        tasks = {item.number: item for item in task_document.tasks}
        task_titles = {item.title.casefold(): item.number for item in task_document.tasks}
        proposed_task_numbers: set[int] = set()
        known_requirement_ids = set(requirements) | proposed_ids
        for change in decision.task_changes:
            if change.task_number <= 0:
                raise ValueError("PM task changes require a positive task number")
            if not change.title.strip() or not change.goal.strip():
                raise ValueError("PM task changes require title and goal")
            if not change.requirement_ids or not set(change.requirement_ids).issubset(known_requirement_ids):
                raise ValueError("PM tasks must link only to known requirement IDs")
            if not change.requirements or not change.validation:
                raise ValueError("PM tasks require explicit requirements and validation")
            if change.action == "create":
                if change.task_number in tasks or change.task_number in proposed_task_numbers:
                    raise ValueError(f"Duplicate PM task number: {change.task_number}")
                duplicate_number = task_titles.get(change.title.strip().casefold())
                if duplicate_number:
                    raise ValueError(f"Duplicate PM task title matches Task {duplicate_number}")
                proposed_task_numbers.add(change.task_number)
            else:
                existing = tasks.get(change.task_number)
                if existing is None:
                    raise ValueError(f"Unknown PM task update: {change.task_number}")
                if existing.status != "TODO":
                    raise ValueError(f"PM cannot update task in status {existing.status}")

    @staticmethod
    def _validate_pm_proposal_against_work_request(
        decision: PMDecisionEnvelope,
        payload: PMWorkRequestPayload,
    ) -> None:
        if decision.status == "NEEDS_INPUT":
            if decision.mode == "artifact_review":
                if {decision.artifact_review.artifact_id} != set(payload.target_requirement_ids):
                    raise ValueError("Artifact-review proposal does not match its requested artifact")
            elif decision.mode == "outcome_review":
                if {decision.outcome_review.requirement_id} != set(payload.target_requirement_ids):
                    raise ValueError("Outcome-review proposal does not match its requested requirement")
            return
        targets = set(payload.target_requirement_ids)
        if decision.mode == "prioritisation":
            represented = {
                decision.prioritisation.selected_requirement_id,
                *decision.prioritisation.deferred_requirement_ids,
            }
            if represented != targets:
                raise ValueError("Prioritisation proposal does not cover its requested candidates")
        elif decision.mode == "task_plan":
            linked = {
                requirement_id
                for task in decision.task_changes
                for requirement_id in task.requirement_ids
            }
            if linked != targets:
                raise ValueError("Task-plan proposal does not match its requested requirement")
        elif decision.mode == "artifact_review":
            if {decision.artifact_review.artifact_id} != targets:
                raise ValueError("Artifact-review proposal does not match its requested artifact")
        elif decision.mode == "outcome_review":
            if {decision.outcome_review.requirement_id} != targets:
                raise ValueError("Outcome-review proposal does not match its requested requirement")

    def _apply_pm_proposal(
        self,
        project_name: str,
        decision: PMDecisionEnvelope,
        *,
        retirement_actor: str = "",
        retirement_authorization: str = "",
    ) -> list[dict[str, Any]]:
        from workspace import (
            RequirementRecord,
            TaskBlock,
            TaskDocument,
            load_requirement_document,
            load_task_document,
            save_requirement_document,
            save_task_document,
            retire_requirement,
        )

        root = project_path(project_name)
        requirements_path = root / "product" / "requirements.md"
        tasks_path = root / "product" / "tasks.md"
        runtime_decisions_path = root / "product" / "openai-runtime.json"
        original_requirements = requirements_path.read_text(encoding="utf-8")
        original_tasks = tasks_path.read_text(encoding="utf-8")
        original_runtime_decisions = (
            runtime_decisions_path.read_text(encoding="utf-8")
            if runtime_decisions_path.exists()
            else None
        )
        requirement_document = load_requirement_document(project_name)
        requirement_records = list(
            requirement_document.all_requirements
        )
        requirement_by_id = {item.id: index for index, item in enumerate(requirement_records)}
        retirement_changes = []
        for change in decision.requirement_changes:
            if change.action == "retire":
                retirement_changes.append(change)
                continue
            record = RequirementRecord(
                id=change.requirement_id,
                title=change.title.strip(),
                status=change.status,
                priority=change.priority,
                effort=change.effort,
                description=change.description.strip(),
                ui_runtime=change.ui_runtime.strip(),
            )
            if change.action == "create":
                requirement_records.append(record)
            else:
                requirement_records[requirement_by_id[change.requirement_id]] = record

        task_document = load_task_document(project_name)
        task_records = list(task_document.tasks)
        task_by_number = {item.number: index for index, item in enumerate(task_records)}
        for change in decision.task_changes:
            body_parts = ["Goal:", change.goal.strip()]
            for heading, values in (
                ("Requirements:", change.requirements),
                ("Constraints:", change.constraints),
                ("Validation:", change.validation),
            ):
                body_parts.extend(["", heading, *[f"- {value.strip()}" for value in values if value.strip()]])
            task = TaskBlock(
                number=change.task_number,
                title=change.title.strip(),
                task_type=change.task_type,
                status=change.status,
                requirements=tuple(change.requirement_ids),
                body="\n".join(body_parts).rstrip(),
            )
            if change.action == "create":
                task_records.append(task)
            else:
                task_records[task_by_number[change.task_number]] = task

        retirement_events: list[dict[str, Any]] = []
        try:
            if any(change.action != "retire" for change in decision.requirement_changes):
                save_requirement_document(project_name, requirement_records, requirement_document)
            if decision.task_changes:
                save_task_document(
                    project_name,
                    TaskDocument(intro=task_document.intro, tasks=tuple(task_records)),
                )
            for change in retirement_changes:
                if not retirement_actor.strip() or not retirement_authorization.strip():
                    raise ValueError("Approved retirement requires an actor and sealed authorization")
                retired_at = utc_now()
                result = retire_requirement(
                    project_name,
                    change.requirement_id,
                    reason=change.retirement_reason,
                    actor=retirement_actor,
                    retired_at=retired_at,
                    authorization=retirement_authorization,
                )
                retirement_events.append(
                    {
                        "requirement_id": change.requirement_id,
                        "reason": change.retirement_reason,
                        "retired_at": retired_at,
                        "authorization": retirement_authorization,
                        "retired_tasks": result.retired_tasks,
                        "updated_tasks": result.updated_tasks,
                        "preserved_done_tasks": result.preserved_done_tasks,
                    }
                )
        except Exception:
            atomic_write_text(requirements_path, original_requirements)
            atomic_write_text(tasks_path, original_tasks)
            if original_runtime_decisions is None:
                runtime_decisions_path.unlink(missing_ok=True)
            else:
                atomic_write_text(runtime_decisions_path, original_runtime_decisions)
            raise
        return retirement_events

    @staticmethod
    def _pm_approval_summary(decision: PMDecisionEnvelope) -> str:
        if decision.approval_summary.strip():
            return " ".join(decision.approval_summary.split()).strip()
        changes = [
            *[
                f"{item.action.title()} requirement {item.requirement_id}"
                for item in decision.requirement_changes
            ],
            *[
                f"{item.action.title()} Task {item.task_number}"
                for item in decision.task_changes
            ],
        ]
        if decision.durable_intents:
            changes.append(f"Record {len(decision.durable_intents)} durable intent item(s)")
        if decision.mode == "artifact_review":
            target = (
                f" into {decision.artifact_review.target_requirement_id}"
                if decision.artifact_review.target_requirement_id
                else ""
            )
            changes.append(
                f"{decision.artifact_review.action.replace('_', ' ').title()} "
                f"artifact {decision.artifact_review.artifact_id}{target}"
            )
        elif decision.mode == "outcome_review":
            changes.append(
                f"{decision.outcome_review.action.replace('_', ' ').title()} "
                f"outcome for {decision.outcome_review.requirement_id}"
            )
        return "; ".join(changes)

    @staticmethod
    def _pm_review_lineage(decision: PMDecisionEnvelope) -> dict[str, Any]:
        if decision.mode == "artifact_review":
            return {
                "review_target_id": decision.artifact_review.artifact_id,
                "review_action": decision.artifact_review.action,
            }
        if decision.mode == "outcome_review":
            return {
                "review_target_id": decision.outcome_review.requirement_id,
                "review_action": decision.outcome_review.action,
                "follow_up_requirement_ids": list(
                    decision.outcome_review.follow_up_requirement_ids
                ),
                "evidence_limitation": decision.outcome_review.evidence_limitation,
                "review_evidence_ids": (
                    [
                        f"{item.evidence_type}:{item.source_id}"
                        for item in decision.review_evidence.references
                    ]
                    if decision.review_evidence is not None
                    else []
                ),
                "review_missing_evidence": (
                    list(decision.review_evidence.missing_evidence)
                    if decision.review_evidence is not None
                    else []
                ),
            }
        return {}

    def claim_implementation(
        self,
        project_name: str,
        requirement_id: str,
        *,
        executor: str,
        idempotency_key: str = "",
        lease_minutes: int = 120,
        continuity_run_id: str = "",
        attempt_id: str = "",
    ) -> WorkPacket:
        from workspace import (
            _load_implementation_runs,
            _implementation_run_from_dict,
            implementation_entry_allowed,
            load_requirement_document,
            load_task_document,
        )

        if lease_minutes < 5 or lease_minutes > 480:
            raise ValueError("lease_minutes must be between 5 and 480")
        document = load_requirement_document(project_name)
        record = next(
            (item for item in document.all_requirements if item.id == requirement_id),
            None,
        )
        if record is None:
            raise ValueError(f"Unknown requirement: {requirement_id}")
        if not implementation_entry_allowed(record):
            raise ValueError(f"{requirement_id} is not eligible for implementation")

        store_path = control_data_dir(project_name) / "interactive_runs.json"
        now = datetime.now(timezone.utc)
        with project_lock(project_name):
            runs = load_json(store_path, [])
            continuity_runs = _load_implementation_runs(project_name)
            managed_requests = load_json(
                control_data_dir(project_name) / "codex_work_requests.json", []
            )
            managed_request = next(
                (
                    item for item in managed_requests
                    if item.get("request_kind") == "implementation"
                    and item.get("requirement_id") == requirement_id
                    and item.get("status") == "CLAIMED_BY_CODEX"
                    and item.get("implementation_run_id")
                ),
                None,
            )
            managed_owner = (
                next(
                    (item for item in continuity_runs
                     if item.get("run_id") == managed_request.get("implementation_run_id")),
                    None,
                )
                if managed_request is not None
                else None
            )
            if managed_request is not None:
                exact_managed_worker = (
                    managed_owner is not None
                    and executor == "managed_codex_exec"
                    and continuity_run_id
                    and attempt_id
                    and managed_owner.get("run_id") == continuity_run_id
                    and managed_owner.get("attempt_id") == attempt_id
                    and str(managed_owner.get("status", "")).upper() == "QUEUED"
                    and str(managed_owner.get("launch_state", "")) == "OWNED"
                    and managed_request.get("implementation_run_id") == continuity_run_id
                    and managed_request.get("requirement_id") == requirement_id
                )
                if not exact_managed_worker:
                    raise RuntimeError(
                        f"{requirement_id} is owned by an active managed continuity run"
                    )
            if idempotency_key:
                previous = next((item for item in runs if item.get("idempotency_key") == idempotency_key), None)
                if previous:
                    materialized = {
                        key: previous.get(key, () if key in {"tasks", "instructions"} else {})
                        for key in WorkPacket.__dataclass_fields__
                    }
                    materialized["tasks"] = tuple(materialized["tasks"])
                    materialized["instructions"] = tuple(materialized["instructions"])
                    # Identity and scope are replayable; a lease credential is not.
                    materialized["lease_token"] = ""
                    return WorkPacket(**materialized)
            active = next(
                (
                    item
                    for item in runs
                    if item.get("project_name") == project_name
                    and item.get("requirement_id") == requirement_id
                    and item.get("status") == "CLAIMED"
                    and datetime.fromisoformat(item["expires_at"]) > now
                ),
                None,
            )
            if active:
                raise RuntimeError(f"{requirement_id} already has an active implementation lease")

            root = project_path(project_name)
            memory_path = root / "memory.md"
            if not memory_path.exists():
                memory_path = root / "product" / "memory.md"
            packet_instructions = [
                "Implement only the claimed requirement and preserve unrelated worktree changes.",
                "Continue through every task in this packet without requesting task-level product approval.",
                "Run proportionate specialist checks, tests, and QA, then record evidence before completing the run.",
                "Do not bypass approval gates for external or high-impact actions.",
            ]
            if _requires_mockup_first(record):
                packet_instructions.append(
                    "Apply the mockup-first product gate. If exact Product Director approval is absent, complete and render the mockup across core routes/states and desktop/mobile layouts, record a functionality-preservation map, and stop before application implementation. If exact approval is already recorded, preserve the approved artifacts as the implementation contract."
                )
            lease_token = secrets.token_urlsafe(32)
            verifier_salt = secrets.token_hex(16)
            packet = WorkPacket(
                run_id=str(uuid4()),
                lease_token=lease_token,
                project_name=project_name,
                requirement_id=requirement_id,
                executor=executor,
                status="CLAIMED",
                claimed_at=now.isoformat(),
                expires_at=(now + timedelta(minutes=lease_minutes)).isoformat(),
                requirement=asdict(record),
                tasks=tuple(
                    asdict(item)
                    for item in load_task_document(project_name).tasks
                    if record.id in item.requirements and item.status in {"TODO", "IN_PROGRESS"}
                ),
                product_files={
                    "requirements": str(root / "product" / "requirements.md"),
                    "tasks": str(root / "product" / "tasks.md"),
                    "memory": str(memory_path),
                    "history": str(root / "product" / "history.jsonl"),
                },
                instructions=tuple(packet_instructions),
            )
            payload = packet.to_dict() | {
                "idempotency_key": idempotency_key,
                "evidence": [],
                "lease_verifier_version": _LEASE_VERIFIER_VERSION,
                "lease_verifier_salt": verifier_salt,
                "lease_verifier": _lease_verifier(lease_token, verifier_salt),
            }
            try:
                from context_engine import build_implementation_context_package

                context_package = build_implementation_context_package(
                    project_name,
                    requirement=dict(packet.requirement),
                    tasks=(dict(item) for item in packet.tasks),
                    run_id=packet.run_id,
                    executor=executor,
                    work_request_id=str((managed_request or {}).get("request_id", "")),
                )
                payload.update(
                    {
                        "context_package_status": "available",
                        "context_package_id": context_package.package_id,
                        "context_package_reason": "",
                    }
                )
            except Exception as exc:
                payload.update(
                    {
                        "context_package_status": "unavailable",
                        "context_package_id": "",
                        "context_package_reason": (
                            f"{type(exc).__name__}: {str(exc)}"[:500]
                        ),
                    }
                )
            payload.pop("lease_token", None)
            runs.append(payload)
            atomic_write_json(store_path, runs)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "implementation_claimed",
                "actor": executor,
                "run_id": packet.run_id,
                "requirement_id": requirement_id,
            },
        )
        return packet

    def inspect_known_defect_recovery(self, project_name: str, run_id: str) -> dict[str, Any]:
        """Classify one exact historical terminal run without mutating it."""
        history = read_history(project_name, limit=1_000_000)
        claimed = next(
            (item for item in history if item.get("event_type") == "implementation_claimed" and item.get("run_id") == run_id),
            None,
        )
        evidence = next(
            (item for item in history if item.get("event_type") == "implementation_evidence_recorded" and item.get("run_id") == run_id),
            None,
        )
        requirement_id = str((claimed or evidence or {}).get("requirement_id", ""))
        result = {
            "run_id": run_id,
            "requirement_id": requirement_id,
            "policy_version": _KNOWN_DEFECT_POLICY_VERSION,
            "eligible": False,
            "reason_code": "INSUFFICIENT_EVIDENCE",
            "safe_summary": "Historical recovery is not eligible.",
        }
        if claimed is None or evidence is None or not requirement_id:
            return result
        if evidence.get("status") != "FAILED":
            return result | {"reason_code": "NOT_FAILED", "safe_summary": "Only a failed historical run can be inspected."}
        if str(evidence.get("summary", "")).strip() != "Codex exited with code 2.":
            return result | {"reason_code": "NOT_ALLOWLISTED_DEFECT", "safe_summary": "The terminal evidence is not an allowlisted code-2 misclassification."}
        if any(evidence.get(key) for key in ("files_changed", "tests", "completed_task_numbers")):
            return result | {"reason_code": "SUBSTANTIVE_OUTCOME_PRESENT", "safe_summary": "The run contains substantive outcome evidence and cannot be replayed."}

        stored_run = next(
            (
                item for item in load_json(
                    control_data_dir(project_name) / "interactive_runs.json", []
                )
                if item.get("run_id") == run_id
            ),
            None,
        )
        if not isinstance(stored_run, dict):
            return result | {
                "reason_code": "MISSING_SOURCE_LINEAGE",
                "safe_summary": "The historical run has no immutable source snapshot for exact recovery.",
            }
        requirement_snapshot = stored_run.get("requirement")
        task_snapshots = stored_run.get("tasks")
        if not isinstance(requirement_snapshot, dict) or not isinstance(task_snapshots, list):
            return result | {
                "reason_code": "MISSING_SOURCE_LINEAGE",
                "safe_summary": "The historical run source snapshot is incomplete.",
            }
        if str(requirement_snapshot.get("id", "")) != requirement_id:
            return result | {
                "reason_code": "LINEAGE_MISMATCH",
                "safe_summary": "The historical run requirement lineage does not match its terminal evidence.",
            }

        from workspace import load_requirement_document

        record = next(
            (item for item in load_requirement_document(project_name).all_requirements if item.id == requirement_id),
            None,
        )
        if record is None:
            return result | {"reason_code": "MISSING_REQUIREMENT", "safe_summary": "The historical requirement no longer exists."}
        if record.status == "DONE":
            return result | {
                "reason_code": "COMPLETED_PRODUCT_OUTCOME",
                "safe_summary": "The requirement was completed by later governed work; supersession would duplicate a completed outcome.",
            }
        if record.status not in {"NEW", "IN_PROGRESS"}:
            return result | {"reason_code": "REQUIREMENT_NOT_ACTIVE", "safe_summary": "The requirement is not eligible for implementation."}
        return result | {
            "eligible": True,
            "reason_code": "ELIGIBLE_ALLOWLISTED_CODE2",
            "safe_summary": "The exact code-2 run has no substantive outcome and may be superseded through normal queue authority.",
            "historical_requirement_sha256": _stable_json_sha256(requirement_snapshot),
            "historical_tasks_sha256": _stable_json_sha256(task_snapshots),
            "requirements_sha256": sha256_file(project_path(project_name) / "product" / "requirements.md"),
            "tasks_sha256": sha256_file(project_path(project_name) / "product" / "tasks.md"),
        }

    def describe_known_defect_recovery(self, project_name: str, run_id: str) -> dict[str, Any]:
        """Build an exact, source-bound descriptor for one allowlisted recovery."""
        inspection = self.inspect_known_defect_recovery(project_name, run_id)
        if not inspection["eligible"]:
            raise ValueError(str(inspection["safe_summary"]))
        payload = {
            "action": "recover_known_defect",
            "project_name": project_name,
            "run_id": run_id,
            "requirement_id": str(inspection["requirement_id"]),
            "policy_version": _KNOWN_DEFECT_POLICY_VERSION,
            "retry_identity": f"known-defect:{run_id}:{_KNOWN_DEFECT_POLICY_VERSION}",
            "historical_requirement_sha256": str(inspection["historical_requirement_sha256"]),
            "historical_tasks_sha256": str(inspection["historical_tasks_sha256"]),
            "requirements_sha256": str(inspection["requirements_sha256"]),
            "tasks_sha256": str(inspection["tasks_sha256"]),
        }
        return payload | {"sealed_payload_sha256": _stable_json_sha256(payload)}

    def recover_known_defect(
        self, project_name: str, run_id: str, *, authorization_event_id: str,
        expected_seal: str, actor: str
    ) -> CodexWorkRequest:
        """Append supersession history and create a fresh request through normal paths."""
        descriptor = self.describe_known_defect_recovery(project_name, run_id)
        seal = str(descriptor["sealed_payload_sha256"])
        if not expected_seal or not secrets.compare_digest(expected_seal, seal):
            raise ValueError("Known-defect recovery authorization is stale or mismatched")
        if actor.strip().casefold().replace(" ", "-") != "product-director":
            raise ValueError("Known-defect recovery requires the Product Director actor")
        authorization = next(
            (
                item for item in read_history(project_name, limit=1_000_000)
                if item.get("event_id") == authorization_event_id
                and item.get("event_type") == "known_defect_recovery_authorized"
                and str(item.get("actor", "")).strip().casefold().replace(" ", "-") == "product-director"
                and item.get("run_id") == run_id
                and item.get("policy_version") == _KNOWN_DEFECT_POLICY_VERSION
                and item.get("sealed_payload_sha256") == seal
            ),
            None,
        )
        if authorization is None:
            raise ValueError("Known-defect recovery requires exact Product Director authorization")
        from workspace import load_task_document

        requirement_id = str(descriptor["requirement_id"])
        task_numbers = [
            task.number for task in load_task_document(project_name).tasks
            if requirement_id in task.requirements and task.status in {"TODO", "IN_PROGRESS"}
        ]
        if not task_numbers:
            raise ValueError("Known-defect recovery has no unfinished linked tasks")
        request = self.create_codex_work_request(
            project_name,
            f"Retry {requirement_id} after governed supersession of historical run {run_id}.",
            requested_by=actor,
            source="known-defect-recovery",
            requested_role="engineer",
            requirement_id=requirement_id,
            idempotency_key=f"known-defect-recovery:{run_id}:{authorization_event_id}",
            request_kind="implementation",
            payload={
                "task_numbers": task_numbers,
                "retry_authorization_id": authorization_event_id,
                "retry_identity": str(descriptor["retry_identity"]),
            },
        )
        supersession_key = f"known-defect-supersession:{run_id}:{authorization_event_id}"
        if not any(
            item.get("idempotency_key") == supersession_key
            for item in read_history(project_name, limit=1_000_000)
        ):
            append_history(project_name, {
                "event_id": str(uuid4()), "event_type": "implementation_known_defect_superseded",
                "actor": actor, "run_id": run_id, "requirement_id": requirement_id,
                "replacement_request_id": request.request_id, "authorization_event_id": authorization_event_id,
                "policy_version": _KNOWN_DEFECT_POLICY_VERSION,
                "recovery_seal": seal,
                "idempotency_key": supersession_key,
            })
        return request

    def describe_implementation_lease_recovery(self, project_name: str, run_id: str) -> dict[str, Any]:
        """Seal a recovery decision without exposing any lease credential."""
        store_path = control_data_dir(project_name) / "interactive_runs.json"
        run = next((item for item in load_json(store_path, []) if item.get("run_id") == run_id), None)
        if run is None or run.get("status") != "CLAIMED":
            raise ValueError("Only an active implementation lease can be recovered")
        if datetime.fromisoformat(run["expires_at"]) <= datetime.now(timezone.utc):
            raise ValueError("Expired implementation leases must be reclaimed normally")
        source_state = {
            "requirements": sha256_file(project_path(project_name) / "product" / "requirements.md"),
            "tasks": sha256_file(project_path(project_name) / "product" / "tasks.md"),
        }
        return build_action_descriptor(
            project_name=project_name,
            action_name="recover_implementation_lease",
            target_type="implementation_lease",
            target_id=run_id,
            target_revision=0,
            summary="Revoke the interrupted implementation lease and issue a fresh scoped lease.",
            source_state=source_state,
            actor_boundary="product-director-human",
            idempotency_identity=f"lease-recovery:{project_name}:{run_id}",
            sealed_payload={
                "run_id": run_id,
                "project_name": project_name,
                "requirement_id": run.get("requirement_id", ""),
                "executor": run.get("executor", ""),
                "claimed_at": run.get("claimed_at", ""),
                "expires_at": run.get("expires_at", ""),
                "source_state": source_state,
            },
        ).model_dump(mode="json")

    def _verified_reset_resume_snapshot(
        self, project_name: str, run_id: str
    ) -> dict[str, Any]:
        """Return the exact safe state eligible for a Product Director reset resume."""
        from executor_continuity import CODEX_USAGE_LIMIT, WAITING_FOR_EXECUTOR
        from workspace import _resume_state_is_safe, list_implementation_runs

        run = next(
            (item for item in list_implementation_runs(project_name) if item.run_id == run_id),
            None,
        )
        if run is None or run.project_name != project_name:
            raise ValueError("Verified-reset resume target is outside the registered project")
        if run.status != WAITING_FOR_EXECUTOR:
            raise ValueError("Only a waiting managed implementation can use verified-reset resume")
        if run.wait_reason_code != CODEX_USAGE_LIMIT:
            raise ValueError("Verified-reset resume requires a supported Codex usage-limit wait")
        # WAITING_FOR_EXECUTOR intentionally retains the prior attempt's
        # launch_state for audit.  Live ownership is represented by a PID;
        # rejecting the historical OWNED marker would make every mid-attempt
        # quota wait permanently ineligible.
        if run.worker_pid is not None:
            raise ValueError("Waiting implementation still has live worker ownership")
        if run.safe_code == "CODEX_REJECTION_AMBIGUOUS" or run.safe_category == "needs_inspection":
            raise ValueError("Ambiguous executor outcomes cannot use verified-reset resume")

        request_store = control_data_dir(project_name) / "codex_work_requests.json"
        request = next(
            (
                item
                for item in load_json(request_store, [])
                if item.get("request_id") == run.queue_request_id
            ),
            None,
        )
        if request is None or request.get("request_kind") != "implementation":
            raise ValueError("Waiting run has no authoritative implementation request")
        if request.get("status") != "CLAIMED_BY_CODEX":
            raise ValueError("Waiting implementation request is not actively claimed")
        if request.get("implementation_run_id") != run_id:
            raise ValueError("Managed request and waiting-run linkage disagree")
        if request.get("requirement_id") != run.requirement_id:
            raise ValueError("Managed request requirement lineage disagrees")
        payload = request.get("payload", {}) if isinstance(request.get("payload"), dict) else {}
        proposal_id = str(payload.get("authorization_proposal_id", ""))
        proposal_revision = int(payload.get("authorization_proposal_revision", 0) or 0)
        expected_authorization = (
            f"{proposal_id}:{proposal_revision}"
            if proposal_id and proposal_revision > 0
            else str(request["request_id"])
        )
        if run.authorization_id != expected_authorization:
            raise ValueError("Waiting run authorization lineage is stale")

        root = project_path(project_name)
        source_state = {
            "requirements": sha256_file(root / "product" / "requirements.md"),
            "tasks": sha256_file(root / "product" / "tasks.md"),
        }
        if run.source_requirements_sha256 != source_state["requirements"]:
            raise ValueError("Waiting run requirement source is stale")
        if run.source_tasks_sha256 != source_state["tasks"]:
            raise ValueError("Waiting run task source is stale")
        if not _resume_state_is_safe(asdict(run)):
            raise ValueError("Waiting run requirement or task fingerprints are stale")

        task_numbers = tuple(sorted(int(item) for item in payload.get("task_numbers", [])))
        fingerprint_numbers = tuple(
            sorted(int(item) for item in (run.task_fingerprints or {}).keys())
        )
        if not task_numbers or task_numbers != fingerprint_numbers:
            raise ValueError("Waiting run task scope disagrees with its approved request")
        active_states = {"QUEUED", "RUNNING", WAITING_FOR_EXECUTOR, "NEEDS_INSPECTION"}
        competing = [
            item
            for item in list_implementation_runs(project_name)
            if item.run_id != run_id
            and item.requirement_id == run.requirement_id
            and item.status in active_states
        ]
        if competing:
            raise ValueError("Another logical implementation run already owns this requirement")
        return {
            "run_id": run_id,
            "project_name": project_name,
            "requirement_id": run.requirement_id,
            "queue_request_id": run.queue_request_id,
            "authorization_id": run.authorization_id,
            "attempt_id": run.attempt_id,
            "attempt_version": run.attempt_version,
            "retry_after": run.retry_after,
            "launch_state": run.launch_state,
            "task_numbers": list(task_numbers),
            "requirement_fingerprint": run.requirement_fingerprint,
            "task_fingerprints": dict(run.task_fingerprints or {}),
            "source_state": source_state,
        }

    def describe_verified_reset_resume(
        self, project_name: str, run_id: str
    ) -> dict[str, Any]:
        """Seal one exact early resume without reading or consuming a reset credit."""
        snapshot = self._verified_reset_resume_snapshot(project_name, run_id)
        return build_action_descriptor(
            project_name=project_name,
            action_name="resume_waiting_implementation_after_verified_reset",
            target_type="managed_implementation_run",
            target_id=run_id,
            target_revision=int(snapshot["attempt_version"]),
            summary=(
                "After a fresh supported availability check, atomically resume this exact "
                "waiting managed implementation before its prior retry time."
            ),
            source_state=dict(snapshot["source_state"]),
            actor_boundary="product-director-human",
            idempotency_identity=f"verified-reset-resume:{project_name}:{run_id}",
            sealed_payload=snapshot,
        ).model_dump(mode="json")

    def resume_waiting_implementation_after_verified_reset(
        self,
        project_name: str,
        run_id: str,
        *,
        expected_seal: str,
        actor: str,
    ) -> dict[str, Any]:
        """Verify live availability, converge one transaction, and launch via the existing CAS."""
        from executor_continuity import CodexAppServerClient, CodexAppServerError
        from workspace import (
            _implementation_run_from_dict,
            _load_implementation_runs,
            _resume_state_is_safe,
            _save_implementation_runs,
            launch_scheduled_implementation,
            next_event,
        )

        clean_actor = actor.strip()
        if not clean_actor:
            raise ValueError("Verified-reset resume requires an explicit human actor label")
        if not expected_seal.strip():
            raise ValueError("Verified-reset resume requires the exact action seal")
        history_key = f"verified-reset-resume:{project_name}:{run_id}:{expected_seal}"
        transaction_store = control_data_dir(project_name) / "verified_reset_resume_transactions.json"
        prior = next(
            (item for item in read_history(project_name, limit=1_000_000) if item.get("idempotency_key") == history_key),
            None,
        )
        if prior is not None:
            with project_lock(project_name):
                transactions = load_json(transaction_store, [])
                prepared = next(
                    (
                        item
                        for item in transactions
                        if item.get("sealed_payload_sha256") == expected_seal
                    ),
                    None,
                )
                if prepared is not None and prepared.get("status") != "COMMITTED":
                    prepared.update(
                        {
                            "status": "COMMITTED",
                            "committed_at": utc_now(),
                        }
                    )
                    atomic_write_json(transaction_store, transactions)
                raw_runs = _load_implementation_runs(project_name)
                current_raw = next(
                    (item for item in raw_runs if item.get("run_id") == run_id),
                    None,
                )
                if current_raw is None:
                    raise ValueError("Verified-reset resume history has no matching run")
            return {
                **asdict(_implementation_run_from_dict(current_raw)),
                "verified_reset_result": "IDEMPOTENT_REPLAY",
            }

        # Recover a crash after the run transition but before history/journal
        # convergence.  The approval seal and run event are the exact replay
        # identity; a merely PREPARED transaction never authorizes a launch.
        transactions = load_json(transaction_store, [])
        prepared = next(
            (item for item in transactions if item.get("sealed_payload_sha256") == expected_seal),
            None,
        )
        if prepared is not None:
            with project_lock(project_name):
                raw_runs = _load_implementation_runs(project_name)
                matching = next((item for item in raw_runs if item.get("run_id") == run_id), None)
                resume_event = next(
                    (
                        item
                        for item in (matching or {}).get("events", [])
                        if item.get("event") == "verified_reset_resume_claimed"
                        and item.get("approval_seal") == expected_seal
                    ),
                    None,
                )
                if matching is not None and resume_event is not None:
                    history = read_history(project_name, limit=1_000_000)
                    if not any(item.get("idempotency_key") == history_key for item in history):
                        append_history_locked(
                            project_name,
                            {
                                "event_id": str(uuid4()),
                                "event_type": "verified_reset_implementation_resumed",
                                "actor": clean_actor,
                                "run_id": run_id,
                                "requirement_id": str(matching.get("requirement_id", "")),
                                "request_id": str(matching.get("queue_request_id", "")),
                                "attempt_id": str(matching.get("attempt_id", "")),
                                "approval_seal": expected_seal,
                                "availability_observed_at": str(matching.get("observed_at", "")),
                                "idempotency_key": history_key,
                            },
                        )
                    prepared.update(
                        {
                            "status": "COMMITTED",
                            "attempt_id": str(matching.get("attempt_id", "")),
                            "committed_at": utc_now(),
                        }
                    )
                    atomic_write_json(transaction_store, transactions)
                    recovered = _implementation_run_from_dict(matching)
                else:
                    recovered = None
            if recovered is not None:
                if recovered.status == "QUEUED":
                    recovered = launch_scheduled_implementation(recovered.run_id)
                return {**asdict(recovered), "verified_reset_result": "IDEMPOTENT_REPLAY"}

        descriptor = self.describe_verified_reset_resume(project_name, run_id)
        if not secrets.compare_digest(expected_seal, descriptor["sealed_payload_sha256"]):
            raise ValueError("Verified-reset resume seal is stale or mismatched")
        try:
            availability = CodexAppServerClient().availability()
        except (CodexAppServerError, FileNotFoundError, OSError, subprocess.SubprocessError) as exc:
            raise ValueError("Fresh supported Codex availability could not be confirmed") from exc
        if (
            not availability.available
            or availability.rate_limit_reached
            or availability.blocking_windows
        ):
            raise ValueError("Codex availability still has a blocking usage window")

        approved_snapshot = self._verified_reset_resume_snapshot(project_name, run_id)
        current_descriptor = self.describe_verified_reset_resume(project_name, run_id)
        if not secrets.compare_digest(expected_seal, current_descriptor["sealed_payload_sha256"]):
            raise ValueError("Verified-reset resume state changed after approval")
        launched_by_this_call = False
        with project_lock(project_name):
            prior = next(
                (item for item in read_history(project_name, limit=1_000_000) if item.get("idempotency_key") == history_key),
                None,
            )
            if prior is not None:
                raw_runs = _load_implementation_runs(project_name)
                current_raw = next(item for item in raw_runs if item.get("run_id") == run_id)
                return {
                    **asdict(_implementation_run_from_dict(current_raw)),
                    "verified_reset_result": "IDEMPOTENT_REPLAY",
                }
            raw_runs = _load_implementation_runs(project_name)
            matching = next((item for item in raw_runs if item.get("run_id") == run_id), None)
            if matching is None or not _resume_state_is_safe(matching):
                raise ValueError("Waiting run failed locked lineage revalidation")
            if str(matching.get("status", "")) != "WAITING_FOR_EXECUTOR":
                raise ValueError("Waiting run state changed after approval")
            if matching.get("worker_pid") is not None:
                raise ValueError("Waiting run acquired worker ownership during approval")
            exact_fields = (
                "requirement_id",
                "queue_request_id",
                "authorization_id",
                "attempt_id",
                "attempt_version",
                "retry_after",
                "launch_state",
                "requirement_fingerprint",
            )
            if any(matching.get(key) != approved_snapshot.get(key) for key in exact_fields):
                raise ValueError("Waiting run identity changed after approval")
            if dict(matching.get("task_fingerprints", {})) != dict(
                approved_snapshot.get("task_fingerprints", {})
            ):
                raise ValueError("Waiting run task fingerprints changed after approval")
            root = project_path(project_name)
            locked_source_state = {
                "requirements": sha256_file(root / "product" / "requirements.md"),
                "tasks": sha256_file(root / "product" / "tasks.md"),
            }
            if locked_source_state != dict(approved_snapshot.get("source_state", {})):
                raise ValueError("Canonical source changed after approval")
            requests = load_json(
                control_data_dir(project_name) / "codex_work_requests.json", []
            )
            request = next(
                (
                    item
                    for item in requests
                    if item.get("request_id") == matching.get("queue_request_id")
                ),
                None,
            )
            if (
                request is None
                or request.get("status") != "CLAIMED_BY_CODEX"
                or request.get("implementation_run_id") != run_id
                or request.get("requirement_id") != matching.get("requirement_id")
            ):
                raise ValueError("Managed request ownership changed after approval")
            active_states = {"QUEUED", "RUNNING", "WAITING_FOR_EXECUTOR", "NEEDS_INSPECTION"}
            if any(
                item.get("run_id") != run_id
                and item.get("requirement_id") == matching.get("requirement_id")
                and item.get("status") in active_states
                for item in raw_runs
            ):
                raise ValueError("Another logical implementation run acquired ownership")

            transactions = load_json(transaction_store, [])
            transaction = next(
                (item for item in transactions if item.get("sealed_payload_sha256") == expected_seal),
                None,
            )
            if transaction is None:
                transaction = {
                    "transaction_id": str(uuid4()),
                    "run_id": run_id,
                    "project_name": project_name,
                    "requirement_id": str(matching.get("requirement_id", "")),
                    "queue_request_id": str(matching.get("queue_request_id", "")),
                    "sealed_payload_sha256": expected_seal,
                    "status": "PREPARED",
                    "prepared_at": utc_now(),
                    "source_state": dict(current_descriptor["source_state"]),
                }
                transactions.append(transaction)
                atomic_write_json(transaction_store, transactions)

            now = datetime.now(timezone.utc).isoformat()
            attempt_id = str(uuid4())
            authorization_expires = str(matching.get("authorization_expires_at", ""))
            try:
                authorization_expired = bool(
                    authorization_expires
                    and datetime.fromisoformat(authorization_expires) <= datetime.now(timezone.utc)
                )
            except ValueError:
                authorization_expired = True
            matching.update(
                {
                    "status": "QUEUED",
                    "attempt_id": attempt_id,
                    "attempt_version": int(matching.get("attempt_version", 0) or 0) + 1,
                    "attempt_started_at": now,
                    "heartbeat_at": now,
                    "launch_state": "SCHEDULED",
                    "wait_reason": "",
                    "wait_reason_code": "",
                    "retry_after": "",
                    "error": "",
                    "retry_check_count": 0,
                    "controller_run_id": "" if authorization_expired else matching.get("controller_run_id", ""),
                    "authorization_mode": (
                        "sealed_lineage_reacquire"
                        if authorization_expired
                        else matching.get("authorization_mode", "")
                    ),
                    "availability": {
                        "available": True,
                        "blocking_windows": [],
                        "observed_at": availability.observed_at,
                        "source": "codex_app_server",
                    },
                    "observed_at": availability.observed_at,
                    "app_server_status": "healthy",
                    "safe_category": "executor_available",
                    "safe_code": "CODEX_AVAILABLE",
                    "evidence_source": "verified_reset_approval",
                    "gate_outcome": "VERIFIED_RESET_RESUME_CLAIMED",
                    "last_safe_error": "Verified availability allowed an approved early resume.",
                }
            )
            matching["events"] = next_event(
                matching.get("events", []),
                "verified_reset_resume_claimed",
                attempt_id=attempt_id,
                approval_seal=expected_seal,
            )
            _save_implementation_runs(raw_runs, project_name)
            append_history_locked(
                project_name,
                {
                    "event_id": str(uuid4()),
                    "event_type": "verified_reset_implementation_resumed",
                    "actor": clean_actor,
                    "run_id": run_id,
                    "requirement_id": str(matching.get("requirement_id", "")),
                    "request_id": str(matching.get("queue_request_id", "")),
                    "attempt_id": attempt_id,
                    "approval_seal": expected_seal,
                    "availability_observed_at": availability.observed_at,
                    "idempotency_key": history_key,
                },
            )
            transaction.update(
                {
                    "status": "COMMITTED",
                    "attempt_id": attempt_id,
                    "committed_at": utc_now(),
                }
            )
            atomic_write_json(transaction_store, transactions)
            queued = _implementation_run_from_dict(matching)
            launched_by_this_call = True

        launched = launch_scheduled_implementation(queued.run_id)
        return {
            **asdict(launched),
            "verified_reset_result": (
                "LAUNCH_REQUESTED" if launched_by_this_call else "IDEMPOTENT_REPLAY"
            ),
        }

    def prepare_implementation_lease_recovery_chat_fallback(
        self,
        project_name: str,
        run_id: str,
    ) -> dict[str, Any]:
        """Persist and render one exact, privacy-safe recovery action for chat review."""
        approval_store = control_data_dir(project_name) / "implementation_recovery_approvals.json"
        with project_lock(project_name):
            descriptor = self.describe_implementation_lease_recovery(project_name, run_id)
            approvals = load_json(approval_store, [])
            seal = str(descriptor["sealed_payload_sha256"])
            for item in approvals:
                if (
                    item.get("run_id") == run_id
                    and item.get("status") == "PENDING_APPROVAL"
                    and item.get("sealed_payload_sha256") != seal
                ):
                    item["status"] = "SUPERSEDED"
                    item["superseded_at"] = utc_now()
            approval = next(
                (
                    item for item in approvals
                    if item.get("run_id") == run_id
                    and item.get("sealed_payload_sha256") == seal
                    and item.get("status") == "PENDING_APPROVAL"
                ),
                None,
            )
            if approval is None:
                approval = {
                    "approval_id": str(uuid4()),
                    "project_name": project_name,
                    "run_id": run_id,
                    "requirement_id": str(descriptor.get("sealed_payload", {}).get("requirement_id", "")),
                    "sealed_payload_sha256": seal,
                    "source_state": dict(descriptor.get("source_state", {})),
                    "status": "PENDING_APPROVAL",
                    "rendered_at": utc_now(),
                }
                # The public descriptor intentionally omits its private sealed
                # payload, so derive the requirement from the active run.
                runs = load_json(
                    control_data_dir(project_name) / "interactive_runs.json", []
                )
                active = next(item for item in runs if item.get("run_id") == run_id)
                approval["requirement_id"] = str(active.get("requirement_id", ""))
                approvals.append(approval)
            atomic_write_json(approval_store, approvals)

        markdown = "\n".join(
            [
                "# AI Builder OS implementation lease recovery",
                "",
                f"**Project:** {project_name}",
                f"**Run ID:** `{run_id}`",
                f"**Requirement:** {approval['requirement_id']}",
                "**Action:** Revoke the inaccessible active lease and issue one fresh scope-bound lease.",
                "",
                "## Retained safety gates",
                "",
                "- The run must still be active and match this exact seal.",
                "- Current requirement and task hashes must still match.",
                "- The old credential is revoked before a new credential is issued.",
                "- No bearer token is rendered, persisted, or written to history.",
                "- This approval is single-use; stale, mismatched, duplicate, or unrendered decisions fail closed.",
                "",
                "## Exact approval identity",
                "",
                f"- Approval: `{approval['approval_id']}`",
                f"- Run: `{run_id}`",
                f"- Seal: `{seal}`",
                "",
                "To approve this exact displayed action, reply: "
                f"**Approve lease recovery for run {run_id} with seal {seal}**",
            ]
        )
        return {
            "status": "PENDING_APPROVAL",
            "approval_id": approval["approval_id"],
            "project_name": project_name,
            "run_id": run_id,
            "requirement_id": approval["requirement_id"],
            "sealed_payload_sha256": seal,
            "markdown": markdown,
        }

    def _recover_implementation_lease_locked(
        self,
        project_name: str,
        run_id: str,
        *,
        now: datetime,
    ) -> tuple[dict[str, Any], str, Any]:
        """Revoke and replace one lease while the caller holds the project lock."""
        from workspace import load_requirement_document, load_task_document

        store_path = control_data_dir(project_name) / "interactive_runs.json"
        runs = load_json(store_path, [])
        old = next((item for item in runs if item.get("run_id") == run_id), None)
        if (
            old is None
            or old.get("status") != "CLAIMED"
            or datetime.fromisoformat(old["expires_at"]) <= now
        ):
            raise ValueError("Lease recovery target is no longer an active lease")
        requirement_id = str(old.get("requirement_id", ""))
        document = load_requirement_document(project_name)
        requirement = next(
            (item for item in document.all_requirements if item.id == requirement_id),
            None,
        )
        if requirement is None:
            raise ValueError("Lease recovery requirement lineage is unavailable")
        old["status"] = "REVOKED"
        old["revoked_at"] = now.isoformat()
        old["revocation_reason"] = "EXPLICIT_INTERRUPTED_LEASE_RECOVERY"
        _discard_lease_verifier(old)
        token, salt = secrets.token_urlsafe(32), secrets.token_hex(16)
        fresh = {
            "run_id": str(uuid4()), "project_name": project_name,
            "requirement_id": requirement_id, "executor": old.get("executor", "codex"),
            "status": "CLAIMED", "claimed_at": now.isoformat(),
            "expires_at": (now + timedelta(minutes=120)).isoformat(), "evidence": [],
            "lease_verifier_version": _LEASE_VERIFIER_VERSION,
            "lease_verifier_salt": salt, "lease_verifier": _lease_verifier(token, salt),
            "recovered_from_run_id": run_id,
        }
        runs.append(fresh)
        atomic_write_json(store_path, runs)
        return fresh, token, requirement

    def _recovery_work_packet(
        self,
        project_name: str,
        fresh: dict[str, Any],
        token: str,
        requirement: Any,
    ) -> WorkPacket:
        from workspace import load_task_document

        requirement_id = str(fresh["requirement_id"])
        root = project_path(project_name)
        memory_path = root / "memory.md"
        if not memory_path.exists():
            memory_path = root / "product" / "memory.md"
        tasks = tuple(asdict(item) for item in load_task_document(project_name).tasks if requirement_id in item.requirements and item.status in {"TODO", "IN_PROGRESS"})
        return WorkPacket(fresh["run_id"], token, project_name, requirement_id, str(fresh["executor"]), "CLAIMED", fresh["claimed_at"], fresh["expires_at"], asdict(requirement), tasks, {"requirements": str(root / "product" / "requirements.md"), "tasks": str(root / "product" / "tasks.md"), "memory": str(memory_path), "history": str(root / "product" / "history.jsonl")})

    def recover_implementation_lease(self, project_name: str, run_id: str, *, expected_seal: str, actor: str) -> WorkPacket:
        """Atomically invalidate a lost credential and mint a new, scoped one."""
        clean_actor = actor.strip()
        if not clean_actor:
            raise ValueError("Lease recovery requires an explicit human actor label")
        descriptor = self.describe_implementation_lease_recovery(project_name, run_id)
        if not expected_seal or not secrets.compare_digest(expected_seal, descriptor["sealed_payload_sha256"]):
            raise ValueError("Lease recovery confirmation is stale or does not match the active lease")
        now = datetime.now(timezone.utc)
        with project_lock(project_name):
            current = self.describe_implementation_lease_recovery(project_name, run_id)
            if not secrets.compare_digest(expected_seal, current["sealed_payload_sha256"]):
                raise ValueError("Lease recovery confirmation is stale or does not match the active lease")
            fresh, token, requirement = self._recover_implementation_lease_locked(
                project_name, run_id, now=now
            )
        packet = self._recovery_work_packet(project_name, fresh, token, requirement)
        append_history(project_name, {"event_id": str(uuid4()), "event_type": "implementation_lease_recovered", "actor": clean_actor, "revoked_run_id": run_id, "run_id": packet.run_id, "requirement_id": packet.requirement_id, "recovery_seal": descriptor["sealed_payload_sha256"], "recovery_source": "native_confirmation", "idempotency_key": f"implementation-lease-recovery:{project_name}:{run_id}"})
        return packet

    def decide_implementation_lease_recovery_chat_fallback(
        self,
        project_name: str,
        run_id: str,
        *,
        expected_seal: str,
        decision: str,
        actor: str,
    ) -> WorkPacket | dict[str, Any]:
        """Apply one exact rendered chat decision, or record its rejection."""
        clean_actor = actor.strip()
        clean_decision = decision.strip().lower()
        if not clean_actor:
            raise ValueError("Chat recovery decisions require an explicit human actor label")
        if clean_decision not in {"approve", "reject"}:
            raise ValueError("Chat recovery decision must be approve or reject")
        if not expected_seal.strip():
            raise ValueError("Chat recovery decision requires the exact rendered seal")
        approval_store = control_data_dir(project_name) / "implementation_recovery_approvals.json"
        now = datetime.now(timezone.utc)
        fresh: dict[str, Any] | None = None
        token = ""
        requirement = None
        with project_lock(project_name):
            approvals = load_json(approval_store, [])
            approval = next(
                (
                    item for item in approvals
                    if item.get("run_id") == run_id
                    and item.get("sealed_payload_sha256") == expected_seal
                ),
                None,
            )
            if approval is None:
                raise ValueError("Exact lease recovery action was not rendered for chat approval")
            if approval.get("status") != "PENDING_APPROVAL":
                raise ValueError(f"Chat lease recovery approval is already {approval.get('status')}")
            current = self.describe_implementation_lease_recovery(project_name, run_id)
            if not secrets.compare_digest(expected_seal, current["sealed_payload_sha256"]):
                raise ValueError("Chat recovery seal is stale or does not match the active lease")
            approval["decision"] = clean_decision
            approval["decided_at"] = now.isoformat()
            approval["decided_by"] = clean_actor
            if clean_decision == "reject":
                approval["status"] = "REJECTED"
                atomic_write_json(approval_store, approvals)
            else:
                fresh, token, requirement = self._recover_implementation_lease_locked(
                    project_name, run_id, now=now
                )
                approval["status"] = "APPROVED"
                approval["replacement_run_id"] = str(fresh["run_id"])
                atomic_write_json(approval_store, approvals)
        if clean_decision == "reject":
            append_history(project_name, {"event_id": str(uuid4()), "event_type": "implementation_lease_recovery_rejected", "actor": clean_actor, "run_id": run_id, "requirement_id": str(approval.get("requirement_id", "")), "recovery_seal": expected_seal, "recovery_source": "sealed_chat_fallback", "idempotency_key": f"implementation-lease-recovery-rejected:{project_name}:{run_id}:{expected_seal}"})
            return {"status": "REJECTED", "run_id": run_id, "sealed_payload_sha256": expected_seal}
        assert fresh is not None and requirement is not None
        packet = self._recovery_work_packet(project_name, fresh, token, requirement)
        append_history(project_name, {"event_id": str(uuid4()), "event_type": "implementation_lease_recovered", "actor": clean_actor, "revoked_run_id": run_id, "run_id": packet.run_id, "requirement_id": packet.requirement_id, "recovery_seal": expected_seal, "recovery_source": "sealed_chat_fallback", "idempotency_key": f"implementation-lease-recovery:{project_name}:{run_id}"})
        return packet

    def register_managed_implementation_handoff(
        self,
        project_name: str,
        request_id: str,
        *,
        actor: str,
    ) -> dict[str, Any]:
        """Bind one claimed implementation request to one durable managed run."""
        from workspace import (
            _load_implementation_runs,
            launch_scheduled_implementation,
            list_implementation_runs,
            load_requirement_document,
            reconcile_implementation_runs,
            register_controller_implementation_run,
        )

        store_path = control_data_dir(project_name) / "codex_work_requests.json"
        document = load_requirement_document(project_name)
        self.reconcile_managed_implementation_terminals(project_name)
        reconcile_implementation_runs(project_name)
        with project_lock(project_name):
            requests = load_json(store_path, [])
            request = next((item for item in requests if item.get("request_id") == request_id), None)
            if request is None:
                raise ValueError(f"Unknown Codex work request: {request_id}")
            if request.get("request_kind") != "implementation":
                raise ValueError("Only implementation requests may be handed to the managed executor")
            if request.get("status") != "CLAIMED_BY_CODEX":
                raise ValueError(f"Codex work request is already {request.get('status')}")
            requirement_id = str(request.get("requirement_id", ""))
            active_direct_lease = None
            now = datetime.now(timezone.utc)
            for item in load_json(
                control_data_dir(project_name) / "interactive_runs.json", []
            ):
                if (
                    item.get("project_name") != project_name
                    or item.get("requirement_id") != requirement_id
                    or item.get("status") != "CLAIMED"
                ):
                    continue
                try:
                    lease_is_active = datetime.fromisoformat(str(item.get("expires_at", ""))) > now
                except ValueError:
                    lease_is_active = True
                if lease_is_active:
                    active_direct_lease = item
                    break
            if active_direct_lease is not None:
                raise RuntimeError(
                    f"{requirement_id} already has an active direct implementation lease"
                )
            existing_run_id = str(request.get("implementation_run_id", ""))
            prepared_attempt_id = str(request.get("managed_attempt_id", ""))
            existing = next(
                (item for item in _load_implementation_runs(project_name) if item.get("run_id") == existing_run_id),
                None,
            ) if existing_run_id else None
            if existing is not None:
                if prepared_attempt_id and str(existing.get("attempt_id", "")) != prepared_attempt_id:
                    raise RuntimeError("Managed handoff journal and continuity attempt disagree")
                run_id = str(existing["run_id"])
            else:
                record = next((item for item in document.all_requirements if item.id == requirement_id), None)
                if record is None:
                    raise ValueError(f"Unknown requirement: {requirement_id}")
                payload = request.get("payload", {}) if isinstance(request.get("payload"), dict) else {}
                proposal_id = str(payload.get("authorization_proposal_id", ""))
                proposal_revision = int(payload.get("authorization_proposal_revision", 0) or 0)
                authorization_id = (
                    f"{proposal_id}:{proposal_revision}" if proposal_id and proposal_revision > 0 else request_id
                )
                run_id = existing_run_id or str(uuid4())
                prepared_attempt_id = prepared_attempt_id or str(uuid4())
                request.update(
                    {
                        "implementation_run_id": run_id,
                        "managed_attempt_id": prepared_attempt_id,
                        "handoff_state": "PREPARED",
                        "managed_executor": "managed_codex_exec",
                        "handoff_actor": actor.strip() or "codex-chat",
                        "handoff_authorization_id": authorization_id,
                    }
                )
                # This is the write-ahead commit point. A crash after this
                # write repairs the same run and attempt identities.
                atomic_write_json(store_path, requests)
                run = register_controller_implementation_run(
                    project_name,
                    record,
                    queue_request_id=request_id,
                    authorization_id=authorization_id,
                    initial_attempt=True,
                    run_id=run_id,
                    attempt_id=prepared_attempt_id,
                    _lock_held=True,
                )
                if run.run_id != run_id or run.attempt_id != prepared_attempt_id:
                    raise RuntimeError("Managed handoff repair produced conflicting continuity identity")
            request["handoff_state"] = "MANAGED"
            request["managed_attempt_id"] = str(existing.get("attempt_id", "")) if existing is not None else prepared_attempt_id
            atomic_write_json(store_path, requests)
        launched = launch_scheduled_implementation(run_id)
        if launched.status == "FAILED":
            self.reconcile_managed_implementation_terminals(project_name)
            launched = next(
                item for item in list_implementation_runs(project_name)
                if item.run_id == run_id
            )
        return asdict(launched)

    def reconcile_expired_interactive_unavailability(
        self,
        project_name: str,
        *,
        availability: Any | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        """Move an expired direct claim into managed waiting on supported evidence.

        A live interactive claim is never pre-empted.  Once its authority has
        expired, an exact claimed implementation request may be handed to the
        existing managed continuity path only when supported Codex availability
        reports exhaustion (or the supported App Server itself is temporarily
        unavailable).  Available or ambiguous executor state remains fail-closed.
        """
        from executor_continuity import (
            CODEX_APP_SERVER_UNAVAILABLE,
            CODEX_USAGE_LIMIT,
            CodexAppServerClient,
            CodexAppServerError,
            WAITING_FOR_EXECUTOR,
        )
        from workspace import (
            _load_implementation_runs,
            implementation_entry_allowed,
            load_requirement_document,
            load_task_document,
            register_controller_implementation_run,
        )

        observed_now = now or datetime.now(timezone.utc)
        interactive_store = control_data_dir(project_name) / "interactive_runs.json"
        request_store = control_data_dir(project_name) / "codex_work_requests.json"

        def expired(value: object) -> bool:
            try:
                return datetime.fromisoformat(str(value)) <= observed_now
            except (TypeError, ValueError):
                return False

        with project_lock(project_name):
            interactive = load_json(interactive_store, [])
            requests = load_json(request_store, [])
            candidates: list[tuple[dict[str, Any], dict[str, Any]]] = []
            for request in reversed(requests):
                if request.get("handoff_state") not in {
                    "PREPARED_WAITING", "PREPARED_INSPECTION"
                }:
                    continue
                direct_id = str(request.get("superseded_interactive_run_id", ""))
                direct_run = next(
                    (
                        item for item in interactive
                        if item.get("run_id") == direct_id
                        and item.get("status") in {"CLAIMED", "REVOKED"}
                    ),
                    None,
                )
                if direct_run is not None:
                    candidates.append((direct_run, request))
            for direct_run in reversed(interactive):
                if (
                    direct_run.get("project_name") != project_name
                    or direct_run.get("status") != "CLAIMED"
                    or direct_run.get("evidence")
                    or not expired(direct_run.get("expires_at", ""))
                ):
                    continue
                requirement_id = str(direct_run.get("requirement_id", ""))
                newer_active = any(
                    item is not direct_run
                    and item.get("requirement_id") == requirement_id
                    and item.get("status") == "CLAIMED"
                    and not expired(item.get("expires_at", ""))
                    for item in interactive
                )
                if newer_active:
                    continue
                request = next(
                    (
                        item for item in reversed(requests)
                        if item.get("request_kind") == "implementation"
                        and item.get("requirement_id") == requirement_id
                        and item.get("status") == "CLAIMED_BY_CODEX"
                    ),
                    None,
                )
                if request is not None:
                    if not any(item[0] is direct_run for item in candidates):
                        candidates.append((direct_run, request))
                    break
        if not candidates:
            return {"state": "NO_EXPIRED_INTERACTIVE_IMPLEMENTATION"}

        app_server_status = "healthy"
        app_server_detail = ""
        if availability is None:
            try:
                availability = CodexAppServerClient().availability(observed_at=observed_now)
            except (
                CodexAppServerError,
                FileNotFoundError,
                OSError,
                subprocess.SubprocessError,
            ) as exc:
                app_server_status = "unavailable"
                app_server_detail = " ".join(str(exc).split())[:480]
        if availability is not None and availability.available:
            direct_run, request = candidates[0]
            requirement_id = str(direct_run.get("requirement_id", ""))
            document = load_requirement_document(project_name)
            record = next(
                (item for item in document.all_requirements if item.id == requirement_id),
                None,
            )
            if record is None or not implementation_entry_allowed(record):
                return {"state": "CANONICAL_STATE_CHANGED", "controller_run_id": str(direct_run.get("run_id", ""))}
            pending_tasks = sorted(
                item.number for item in load_task_document(project_name).tasks
                if requirement_id in item.requirements and item.status in {"TODO", "IN_PROGRESS"}
            )
            payload = request.get("payload", {}) if isinstance(request.get("payload"), dict) else {}
            if sorted(int(item) for item in payload.get("task_numbers", [])) != pending_tasks:
                return {"state": "CANONICAL_STATE_CHANGED", "controller_run_id": str(direct_run.get("run_id", ""))}
            proposal_id = str(payload.get("authorization_proposal_id", ""))
            proposal_revision = int(payload.get("authorization_proposal_revision", 0) or 0)
            authorization_id = (
                f"{proposal_id}:{proposal_revision}"
                if proposal_id and proposal_revision > 0 else str(request.get("request_id", ""))
            )
            continuity_run_id = str(request.get("implementation_run_id", "")) or str(uuid4())
            inspection_recorded = False
            with project_lock(project_name):
                interactive = load_json(interactive_store, [])
                requests = load_json(request_store, [])
                exact_direct = next(
                    (
                        item for item in interactive
                        if item.get("run_id") == candidates[0][0].get("run_id")
                    ),
                    None,
                )
                exact_request = next(
                    (item for item in requests if item.get("request_id") == request.get("request_id")),
                    None,
                )
                if exact_direct is None or exact_request is None:
                    return {"state": "CANONICAL_STATE_CHANGED"}
                existing = next(
                    (item for item in _load_implementation_runs(project_name) if item.get("run_id") == continuity_run_id),
                    None,
                )
                if existing is None:
                    if exact_direct.get("status") != "CLAIMED" or not expired(exact_direct.get("expires_at", "")):
                        return {"state": "CANONICAL_STATE_CHANGED"}
                    exact_request.update({
                        "implementation_run_id": continuity_run_id,
                        "managed_attempt_id": "",
                        "handoff_state": "PREPARED_INSPECTION",
                        "managed_executor": "managed_codex_exec",
                        "handoff_actor": "execution-supervisor",
                        "handoff_authorization_id": authorization_id,
                        "superseded_interactive_run_id": str(exact_direct.get("run_id", "")),
                    })
                    atomic_write_json(request_store, requests)
                    inspection = register_controller_implementation_run(
                        project_name, record,
                        queue_request_id=str(exact_request.get("request_id", "")),
                        authorization_id=authorization_id,
                        controller_run_id=str(exact_direct.get("run_id", "")),
                        authorization_claimed_at=str(exact_direct.get("claimed_at", "")),
                        authorization_expires_at=str(exact_direct.get("expires_at", "")),
                        authorization_mode="expired_interactive_available_inspection",
                        initial_inspection_reason=(
                            "Executor availability returned after the direct authority expired; "
                            "the prior attempt requires governed inspection before replay."
                        ),
                        initial_app_server_status="healthy",
                        run_id=continuity_run_id,
                        _lock_held=True,
                    )
                    inspection_recorded = True
                elif str(existing.get("status", "")).upper() != "NEEDS_INSPECTION":
                    return {"state": "CANONICAL_STATE_CHANGED"}
                else:
                    inspection = _implementation_run_from_dict(existing)
                if exact_direct.get("status") == "CLAIMED":
                    exact_direct["expiry_inspection_recorded_at"] = observed_now.isoformat()
                    exact_direct["expiry_inspection_reason"] = "EXECUTOR_AVAILABLE_AFTER_LEASE_EXPIRY"
                    exact_direct["availability_observed_at"] = str(availability.observed_at)
                    exact_direct["status"] = "REVOKED"
                    exact_direct["revoked_at"] = observed_now.isoformat()
                    exact_direct["revocation_reason"] = "EXPIRED_INTERACTIVE_NEEDS_INSPECTION"
                    exact_direct["replacement_continuity_run_id"] = inspection.run_id
                    _discard_lease_verifier(exact_direct)
                exact_request["handoff_state"] = "MANAGED_INSPECTION"
                atomic_write_json(interactive_store, interactive)
                atomic_write_json(request_store, requests)
            if inspection_recorded:
                append_history(
                    project_name,
                    {
                        "event_id": str(uuid4()),
                        "event_type": "expired_interactive_implementation_needs_inspection",
                        "actor": "execution-supervisor",
                        "requirement_id": str(candidates[0][0].get("requirement_id", "")),
                        "request_id": str(candidates[0][1].get("request_id", "")),
                        "run_id": str(direct_run.get("run_id", "")),
                        "continuity_run_id": inspection.run_id,
                        "reason_code": "EXECUTOR_AVAILABLE_AFTER_LEASE_EXPIRY",
                        "idempotency_key": (
                            f"expired-interactive-inspection:{project_name}:"
                            f"{candidates[0][0].get('run_id', '')}"
                        ),
                    },
                )
            return {
                "state": (
                    "EXECUTOR_AVAILABLE_NEEDS_INSPECTION"
                    if inspection_recorded
                    else "ALREADY_NEEDS_INSPECTION"
                ),
                "controller_run_id": str(candidates[0][0].get("run_id", "")),
                "request_id": str(candidates[0][1].get("request_id", "")),
                "run_id": inspection.run_id,
            }

        direct_run, request = candidates[0]
        requirement_id = str(direct_run.get("requirement_id", ""))
        document = load_requirement_document(project_name)
        record = next(
            (item for item in document.all_requirements if item.id == requirement_id),
            None,
        )
        if record is None or not implementation_entry_allowed(record):
            return {
                "state": "CANONICAL_STATE_CHANGED",
                "controller_run_id": str(direct_run.get("run_id", "")),
            }
        pending_tasks = sorted(
            item.number for item in load_task_document(project_name).tasks
            if requirement_id in item.requirements and item.status in {"TODO", "IN_PROGRESS"}
        )
        payload = request.get("payload", {}) if isinstance(request.get("payload"), dict) else {}
        requested_tasks = sorted(int(item) for item in payload.get("task_numbers", []))
        if requested_tasks != pending_tasks:
            return {
                "state": "CANONICAL_STATE_CHANGED",
                "controller_run_id": str(direct_run.get("run_id", "")),
            }

        reason = (
            "Codex App Server is temporarily unavailable after an interactive implementation lease expired."
            if availability is None
            else "Codex usage is temporarily unavailable after an interactive implementation lease expired."
        )
        reason_code = CODEX_APP_SERVER_UNAVAILABLE if availability is None else CODEX_USAGE_LIMIT
        proposal_id = str(payload.get("authorization_proposal_id", ""))
        proposal_revision = int(payload.get("authorization_proposal_revision", 0) or 0)
        authorization_id = (
            f"{proposal_id}:{proposal_revision}"
            if proposal_id and proposal_revision > 0
            else str(request.get("request_id", ""))
        )
        continuity_run_id = str(request.get("implementation_run_id", "")) or str(uuid4())

        with project_lock(project_name):
            interactive = load_json(interactive_store, [])
            requests = load_json(request_store, [])
            exact_direct = next(
                (item for item in interactive if item.get("run_id") == direct_run.get("run_id")),
                None,
            )
            exact_request = next(
                (item for item in requests if item.get("request_id") == request.get("request_id")),
                None,
            )
            if exact_direct is None or exact_request is None:
                return {"state": "CANONICAL_STATE_CHANGED"}
            existing = next(
                (
                    item for item in _load_implementation_runs(project_name)
                    if item.get("run_id") == continuity_run_id
                ),
                None,
            )
            if existing is not None and str(existing.get("status", "")).upper() == WAITING_FOR_EXECUTOR:
                if exact_direct.get("status") == "CLAIMED":
                    exact_direct.update({
                        "status": "REVOKED",
                        "revoked_at": observed_now.isoformat(),
                        "revocation_reason": "EXPIRED_INTERACTIVE_EXECUTOR_UNAVAILABLE",
                        "replacement_continuity_run_id": continuity_run_id,
                    })
                    _discard_lease_verifier(exact_direct)
                exact_request["handoff_state"] = "MANAGED_WAITING"
                atomic_write_json(interactive_store, interactive)
                atomic_write_json(request_store, requests)
                return {
                    "state": "ALREADY_WAITING",
                    "run_id": continuity_run_id,
                    "controller_run_id": str(exact_direct.get("run_id", "")),
                }
            if (
                exact_direct.get("status") not in {"CLAIMED", "REVOKED"}
                or (exact_direct.get("status") == "CLAIMED" and not expired(exact_direct.get("expires_at", "")))
                or exact_request.get("status") != "CLAIMED_BY_CODEX"
                or exact_request.get("requirement_id") != requirement_id
            ):
                return {"state": "CANONICAL_STATE_CHANGED"}

            exact_request.update(
                {
                    "implementation_run_id": continuity_run_id,
                    "managed_attempt_id": "",
                    "handoff_state": "PREPARED_WAITING",
                    "managed_executor": "managed_codex_exec",
                    "handoff_actor": "execution-supervisor",
                    "handoff_authorization_id": authorization_id,
                    "superseded_interactive_run_id": str(exact_direct.get("run_id", "")),
                }
            )
            atomic_write_json(request_store, requests)
            waiting = register_controller_implementation_run(
                project_name,
                record,
                queue_request_id=str(exact_request.get("request_id", "")),
                authorization_id=authorization_id,
                controller_run_id=str(exact_direct.get("run_id", "")),
                authorization_claimed_at=str(exact_direct.get("claimed_at", "")),
                authorization_expires_at=str(exact_direct.get("expires_at", "")),
                authorization_mode="expired_interactive_unavailability_handoff",
                initial_wait_reason=reason,
                initial_wait_reason_code=reason_code,
                initial_availability=availability,
                initial_app_server_status=app_server_status,
                run_id=continuity_run_id,
                _lock_held=True,
            )
            exact_direct.update(
                {
                    "status": "REVOKED",
                    "revoked_at": observed_now.isoformat(),
                    "revocation_reason": "EXPIRED_INTERACTIVE_EXECUTOR_UNAVAILABLE",
                    "replacement_continuity_run_id": waiting.run_id,
                }
            )
            _discard_lease_verifier(exact_direct)
            exact_request["handoff_state"] = "MANAGED_WAITING"
            atomic_write_json(interactive_store, interactive)
            atomic_write_json(request_store, requests)

        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "expired_interactive_implementation_waiting",
                "actor": "execution-supervisor",
                "requirement_id": requirement_id,
                "request_id": str(request.get("request_id", "")),
                "revoked_run_id": str(direct_run.get("run_id", "")),
                "run_id": waiting.run_id,
                "wait_reason_code": reason_code,
                "retry_after": waiting.retry_after,
                "app_server_status": app_server_status,
                "safe_detail": app_server_detail,
                "idempotency_key": (
                    f"expired-interactive-waiting:{project_name}:{direct_run.get('run_id', '')}"
                ),
            },
        )
        return {
            "state": WAITING_FOR_EXECUTOR,
            "run_id": waiting.run_id,
            "controller_run_id": str(direct_run.get("run_id", "")),
            "request_id": str(request.get("request_id", "")),
            "retry_after": waiting.retry_after,
            "wait_reason_code": reason_code,
        }

    def prepare_managed_implementation_attempt(
        self,
        project_name: str,
        continuity_run_id: str,
        attempt_id: str,
    ) -> dict[str, Any]:
        """Revalidate controller-owned lineage before any fresh claim is issued."""
        from workspace import (
            _resume_state_is_safe,
            implementation_entry_allowed,
            list_implementation_runs,
            load_requirement_document,
            load_task_document,
        )

        location = resolve_project(project_name)
        if location.name != project_name or not location.workspace_path.is_dir():
            raise ValueError("Managed attempt project scope is not registered")
        run = next(
            (item for item in list_implementation_runs(project_name) if item.run_id == continuity_run_id),
            None,
        )
        if run is None or run.project_name != project_name:
            raise ValueError("Managed continuity run is outside the registered project scope")
        if run.attempt_id != attempt_id or run.status != "QUEUED":
            raise ValueError("Managed attempt identity or state is stale")
        request_store = control_data_dir(project_name) / "codex_work_requests.json"
        requests = load_json(request_store, [])
        request = next((item for item in requests if item.get("request_id") == run.queue_request_id), None)
        if request is None or request.get("request_kind") != "implementation":
            raise ValueError("Managed run has no authoritative implementation request")
        if request.get("status") != "CLAIMED_BY_CODEX":
            raise ValueError("Managed implementation request is not actively claimed")
        if request.get("implementation_run_id") != continuity_run_id:
            raise ValueError("Managed request and continuity run linkage disagree")
        if request.get("requirement_id") != run.requirement_id:
            raise ValueError("Managed request requirement lineage disagrees")
        payload = request.get("payload", {}) if isinstance(request.get("payload"), dict) else {}
        proposal_id = str(payload.get("authorization_proposal_id", ""))
        proposal_revision = int(payload.get("authorization_proposal_revision", 0) or 0)
        expected_authorization = (
            f"{proposal_id}:{proposal_revision}" if proposal_id and proposal_revision > 0 else request["request_id"]
        )
        if run.authorization_id != expected_authorization:
            raise ValueError("Managed run authorization lineage is stale")
        try:
            queue_claim_active = (
                datetime.fromisoformat(str(request.get("claim_expires_at", "")))
                > datetime.now(timezone.utc)
            )
        except ValueError:
            queue_claim_active = False
        if not queue_claim_active:
            # A legitimate quota wait can outlive the coordinating queue
            # lease. Renew only after the exact managed request/run/attempt
            # and sealed authorization lineage have been revalidated above.
            request = self.claim_codex_work_request(
                project_name,
                str(request["request_id"]),
                actor="managed_codex_exec",
                lease_minutes=480,
            ).to_dict()
            if (
                request.get("implementation_run_id") != continuity_run_id
                or request.get("requirement_id") != run.requirement_id
            ):
                raise ValueError("Renewed managed request lineage disagrees")
        raw_run = asdict(run)
        if not _resume_state_is_safe(raw_run):
            raise ValueError("Canonical requirement or task state drifted after handoff")
        requirement = next(
            (item for item in load_requirement_document(project_name).all_requirements if item.id == run.requirement_id),
            None,
        )
        if requirement is None or not implementation_entry_allowed(requirement):
            raise ValueError("Requirement is no longer eligible for implementation")
        linked_tasks = [
            item for item in load_task_document(project_name).tasks
            if run.requirement_id in item.requirements and item.status in {"TODO", "IN_PROGRESS"}
        ]
        requested_tasks = sorted(int(item) for item in payload.get("task_numbers", []))
        if requested_tasks != sorted(item.number for item in linked_tasks):
            raise ValueError("Managed request task scope is stale")

        interactive = load_json(control_data_dir(project_name) / "interactive_runs.json", [])
        terminal = next(
            (
                item for item in reversed(interactive)
                if item.get("requirement_id") == run.requirement_id
                and item.get("status") in {"COMPLETED", "FAILED", "BLOCKED"}
                and item.get("run_id") == run.controller_run_id
            ),
            None,
        )
        if terminal is not None:
            return {
                "state": "TERMINAL_EVIDENCE",
                "status": str(terminal.get("status")),
                "summary": str(terminal.get("evidence", {}).get("summary", "")),
                "controller_run_id": str(terminal.get("run_id", "")),
            }
        # The managed request, continuity run, canonical requirement/tasks,
        # authorization lineage, source fingerprints, and terminal evidence
        # have all been revalidated above.  Do not consult the project-wide
        # next-action router here: an unrelated pending PM proposal is ordered
        # ahead of claimed implementation work for the operator UI, but it is
        # not a governance change and must not invalidate an already-authorized
        # exact managed attempt after a quota wait.
        return {
            "state": "READY_FOR_FRESH_CLAIM",
            "project_name": project_name,
            "continuity_run_id": continuity_run_id,
            "attempt_id": attempt_id,
            "requirement_id": run.requirement_id,
            "task_numbers": requested_tasks,
            "authorization_id": expected_authorization,
        }

    def reconcile_managed_implementation_terminals(self, project_name: str) -> int:
        """Make committed controller evidence authoritative over managed runtime stores.

        The stores are separate files, so this repair is deliberately idempotent:
        any crash between writes is completed by the next supervisor cycle.
        A queue request's first durable terminal resolution is immutable; later
        continuity or controller failures cannot rewrite that outcome.
        """
        from workspace import (
            _load_implementation_runs,
            _save_implementation_runs,
            _worker_process_alive,
            load_requirement_document,
            load_task_document,
            next_event,
        )

        preclaim_failure_events = {
            "worker_spawn_failed",
            "prelaunch_availability_failed",
            "managed_attempt_gate_failed",
            "fresh_authority_failed",
            "resume_gate_failed",
            "worker_reconciled_failed",
            "legacy_blank_attempt_rejected",
        }
        continuity_changed = False
        request_transition_count = 0
        queue_events: list[dict[str, str]] = []
        correction_events: list[dict[str, str]] = []
        supersession_events: list[dict[str, str]] = []
        with project_lock(project_name):
            continuity_runs = _load_implementation_runs(project_name)
            controller_runs = load_json(
                control_data_dir(project_name) / "interactive_runs.json", []
            )
            request_store = control_data_dir(project_name) / "codex_work_requests.json"
            requests = load_json(request_store, [])
            request_changed = False
            now = utc_now()
            first_terminal_by_request: dict[str, dict[str, Any]] = {}
            completed_evidence_by_run: dict[str, dict[str, Any]] = {}
            final_completed_evidence_by_requirement: dict[str, list[dict[str, Any]]] = {}
            history_events = read_history(project_name, limit=1_000_000)
            for event in history_events:
                event_type = str(event.get("event_type", ""))
                if event_type == "codex_work_resolved":
                    request_id = str(event.get("request_id", ""))
                    if request_id:
                        first_terminal_by_request.setdefault(request_id, event)
                elif (
                    event_type == "implementation_evidence_recorded"
                    and str(event.get("status", "")).upper() == "COMPLETED"
                ):
                    run_id = str(event.get("run_id", ""))
                    if run_id:
                        completed_evidence_by_run.setdefault(run_id, event)
                    requirement_id = str(event.get("requirement_id", ""))
                    remaining = event.get("remaining_task_numbers")
                    if requirement_id and isinstance(remaining, list) and not remaining:
                        final_completed_evidence_by_requirement.setdefault(
                            requirement_id, []
                        ).append(event)

            requirement_statuses = {
                item.id: item.status
                for item in load_requirement_document(project_name).all_requirements
            }
            task_statuses_by_requirement: dict[str, list[str]] = {}
            for task in load_task_document(project_name).tasks:
                for requirement_id in task.requirements:
                    task_statuses_by_requirement.setdefault(requirement_id, []).append(
                        task.status
                    )

            terminal_request_statuses = {
                "COMPLETED", "BLOCKED", "FAILED", "CANCELLED", "DISMISSED"
            }
            for request in requests:
                request_id = str(request.get("request_id", ""))
                first_terminal = first_terminal_by_request.get(request_id)
                if (
                    first_terminal is None
                    or request.get("status") not in terminal_request_statuses
                ):
                    continue
                expected_status = str(first_terminal.get("status", ""))
                expected_run_id = str(first_terminal.get("implementation_run_id", ""))
                expected_summary = str(first_terminal.get("summary", ""))
                if (
                    request.get("status") == expected_status
                    and str(request.get("implementation_run_id", "")) == expected_run_id
                    and str(request.get("summary", "")) == expected_summary
                ):
                    continue
                previous_status = str(request.get("status", ""))
                previous_run_id = str(request.get("implementation_run_id", ""))
                request.update(
                    {
                        "status": expected_status,
                        "resolved_at": str(first_terminal.get("recorded_at", "")) or now,
                        "summary": expected_summary,
                        "implementation_run_id": expected_run_id,
                        "result_proposal_id": str(first_terminal.get("result_proposal_id", "")),
                        "result_proposal_revision": int(
                            first_terminal.get("result_proposal_revision", 0) or 0
                        ),
                        "diagnosis_id": str(first_terminal.get("diagnosis_id", "")),
                        "dismissal_reason": str(first_terminal.get("dismissal_reason", "")),
                        "resolution_source": "first_terminal_history_repair",
                    }
                )
                request_changed = True
                request_transition_count += 1
                correction_events.append(
                    {
                        "request_id": request_id,
                        "requirement_id": str(request.get("requirement_id", "")),
                        "status": expected_status,
                        "implementation_run_id": expected_run_id,
                        "superseded_status": previous_status,
                        "superseded_implementation_run_id": previous_run_id,
                        "first_terminal_event_id": str(first_terminal.get("event_id", "")),
                        "idempotency_key": f"codex-work-first-terminal-repair:{request_id}",
                    }
                )
            for continuity in continuity_runs:
                request_id = str(continuity.get("queue_request_id", ""))
                controller_run_id = str(continuity.get("controller_run_id", ""))
                if not request_id:
                    continue
                request = next(
                    (item for item in requests if item.get("request_id") == request_id),
                    None,
                )
                # Terminal queue outcomes are immutable. In particular, a late
                # stale-worker failure must not overwrite completed work.
                if request is not None and request.get("status") in terminal_request_statuses:
                    first_terminal = first_terminal_by_request.get(request_id)
                    replacement_run_id = str(
                        (first_terminal or {}).get("implementation_run_id", "")
                    )
                    replacement = next(
                        (
                            item for item in controller_runs
                            if item.get("run_id") == replacement_run_id
                            and item.get("requirement_id") == continuity.get("requirement_id")
                            and item.get("status") == "COMPLETED"
                        ),
                        None,
                    )
                    replacement_evidence = completed_evidence_by_run.get(
                        replacement_run_id
                    )
                    continuity_status = str(continuity.get("status", "")).upper()
                    attempts = continuity.get("executor_attempts", [])
                    superseded_summary = (
                        "Obsolete managed continuity superseded by the queue "
                        "request's verified completed implementation."
                    )
                    output_paths = [
                        str(continuity.get(field, "")).strip()
                        for field in ("output_path", "log_path")
                    ]
                    no_unmatched_output = (
                        (
                            not str(continuity.get("summary", "")).strip()
                            if continuity_status == "NEEDS_INSPECTION"
                            else str(continuity.get("summary", "")) == superseded_summary
                        )
                        and not continuity.get("evidence")
                        and not continuity.get("completed_task_numbers")
                        and isinstance(attempts, list)
                        and all(
                            isinstance(item, dict)
                            and int(item.get("input_tokens", 0) or 0) == 0
                            and int(item.get("output_tokens", 0) or 0) == 0
                            for item in attempts
                        )
                        and all(
                            path
                            and Path(path).is_file()
                            and Path(path).stat().st_size == 0
                            for path in output_paths
                        )
                    )
                    later_completion_candidates: list[
                        tuple[dict[str, Any], dict[str, Any], dict[str, Any]]
                    ] = []
                    if (
                        continuity_status
                        in {"NEEDS_INSPECTION", "WORKER_INFRASTRUCTURE_FAILURE", "SUPERSEDED"}
                        and requirement_statuses.get(str(continuity.get("requirement_id", "")))
                        == "DONE"
                        and task_statuses_by_requirement.get(
                            str(continuity.get("requirement_id", ""))
                        )
                        and all(
                            status == "DONE"
                            for status in task_statuses_by_requirement.get(
                                str(continuity.get("requirement_id", "")), []
                            )
                        )
                    ):
                        for evidence_event in final_completed_evidence_by_requirement.get(
                            str(continuity.get("requirement_id", "")), []
                        ):
                            candidate_run_id = str(evidence_event.get("run_id", ""))
                            candidate_run = next(
                                (
                                    item
                                    for item in controller_runs
                                    if item.get("run_id") == candidate_run_id
                                    and item.get("requirement_id")
                                    == continuity.get("requirement_id")
                                    and item.get("status") == "COMPLETED"
                                ),
                                None,
                            )
                            candidate_request = next(
                                (
                                    item
                                    for item in requests
                                    if item.get("requirement_id")
                                    == continuity.get("requirement_id")
                                    and item.get("status") == "COMPLETED"
                                    and item.get("implementation_run_id")
                                    == candidate_run_id
                                ),
                                None,
                            )
                            if (
                                candidate_run is not None
                                and candidate_request is not None
                                and candidate_run_id != controller_run_id
                                and str(evidence_event.get("recorded_at", ""))
                                > str(continuity.get("created_at", ""))
                            ):
                                later_completion_candidates.append(
                                    (evidence_event, candidate_run, candidate_request)
                                )

                    later_completion = (
                        later_completion_candidates[0]
                        if len(later_completion_candidates) == 1
                        else None
                    )
                    output_path = str(continuity.get("output_path", "")).strip()
                    output_is_empty = bool(
                        output_path
                        and (
                            not Path(output_path).exists()
                            or (
                                Path(output_path).is_file()
                                and Path(output_path).stat().st_size == 0
                            )
                        )
                    )
                    attempts_are_empty = (
                        not attempts
                        or (
                            isinstance(attempts, list)
                            and all(
                                isinstance(item, dict)
                                and int(item.get("input_tokens", 0) or 0) == 0
                                and int(item.get("output_tokens", 0) or 0) == 0
                                and not bool(item.get("substantive_work_began", False))
                                for item in attempts
                            )
                        )
                    )
                    cross_request_supersession = (
                        later_completion is not None
                        and continuity_status
                        in {"NEEDS_INSPECTION", "WORKER_INFRASTRUCTURE_FAILURE", "SUPERSEDED"}
                        and not _worker_process_alive(
                            int(continuity.get("worker_pid", 0) or 0)
                        )
                        and not str(continuity.get("summary", "")).strip()
                        and not continuity.get("evidence")
                        and not continuity.get("completed_task_numbers")
                        and output_is_empty
                        and attempts_are_empty
                    )
                    verified_supersession = (
                        continuity_status in {"NEEDS_INSPECTION", "SUPERSEDED"}
                        and first_terminal is not None
                        and str(first_terminal.get("status", "")).upper() == "COMPLETED"
                        and str(first_terminal.get("requirement_id", ""))
                        == str(continuity.get("requirement_id", ""))
                        and str(request.get("requirement_id", ""))
                        == str(continuity.get("requirement_id", ""))
                        and replacement_run_id
                        and replacement_run_id != controller_run_id
                        and str(request.get("implementation_run_id", ""))
                        == replacement_run_id
                        and replacement is not None
                        and replacement_evidence is not None
                        and str(replacement_evidence.get("requirement_id", ""))
                        == str(continuity.get("requirement_id", ""))
                        and continuity.get("worker_pid") is None
                        and no_unmatched_output
                    )
                    if cross_request_supersession:
                        evidence_event, replacement, replacement_request = later_completion
                        replacement_run_id = str(evidence_event.get("run_id", ""))
                        first_terminal = first_terminal_by_request.get(
                            str(replacement_request.get("request_id", ""))
                        )
                        verified_supersession = True
                    if verified_supersession:
                        supersession_key = (
                            f"managed-continuity-superseded:{request_id}:"
                            f"{continuity.get('run_id', '')}:{replacement_run_id}"
                        )
                        if continuity_status in {
                            "NEEDS_INSPECTION", "WORKER_INFRASTRUCTURE_FAILURE"
                        }:
                            completed_at = str(replacement.get("completed_at", "")) or now
                            continuity.update(
                                {
                                    "status": "SUPERSEDED",
                                    "summary": superseded_summary,
                                    "error": "",
                                    "finished_at": completed_at,
                                    "heartbeat_at": completed_at,
                                    "worker_pid": None,
                                    "gate_outcome": "superseded_by_verified_terminal_delivery",
                                }
                            )
                            continuity["events"] = next_event(
                                continuity.get("events", []),
                                "managed_continuity_superseded",
                                replacement_run_id=replacement_run_id,
                                first_terminal_event_id=str(
                                    first_terminal.get("event_id", "")
                                ),
                            )
                            continuity_changed = True
                        supersession_events.append(
                            {
                                "request_id": request_id,
                                "requirement_id": str(
                                    continuity.get("requirement_id", "")
                                ),
                                "run_id": str(continuity.get("run_id", "")),
                                "replacement_run_id": replacement_run_id,
                                "replacement_request_id": str(
                                    replacement_request.get("request_id", "")
                                ) if cross_request_supersession else request_id,
                                "first_terminal_event_id": str(
                                    first_terminal.get("event_id", "")
                                ),
                                "idempotency_key": supersession_key,
                            }
                        )
                    resolution_key = str(request.get("resolution_idempotency_key", ""))
                    if (
                        request.get("resolution_source") == "managed_terminal_reconciliation"
                        and resolution_key
                    ):
                        queue_events.append(
                            {
                                "request_id": request_id,
                                "requirement_id": str(continuity.get("requirement_id", "")),
                                "status": str(request.get("status", "")),
                                "summary": str(request.get("summary", "")),
                                "implementation_run_id": str(
                                    request.get("implementation_run_id", "")
                                ),
                                "idempotency_key": resolution_key,
                            }
                        )
                    continue
                terminal = (
                    next(
                        (
                            item for item in controller_runs
                            if item.get("run_id") == controller_run_id
                            and item.get("requirement_id") == continuity.get("requirement_id")
                            and item.get("status") in {"COMPLETED", "FAILED", "BLOCKED"}
                        ),
                        None,
                    )
                    if controller_run_id
                    else None
                )
                terminal_status = ""
                summary = ""
                resolution_run_id = controller_run_id
                if terminal is not None:
                    terminal_status = str(terminal["status"])
                    evidence = terminal.get("evidence", {})
                    summary = (
                        str(evidence.get("summary", "")).strip()
                        if isinstance(evidence, dict)
                        else ""
                    ) or f"Controller implementation ended {terminal_status.lower()}."
                else:
                    event_types = {
                        str(item.get("event", ""))
                        for item in (continuity.get("events", []) or [])
                        if isinstance(item, dict)
                    }
                    safe_preclaim_failure = (
                        str(continuity.get("status", "")).upper() == "FAILED"
                        and bool(event_types & preclaim_failure_events)
                    )
                    if not safe_preclaim_failure:
                        continue
                    terminal_status = "FAILED"
                    summary = (
                        str(continuity.get("last_safe_error", "")).strip()
                        or str(continuity.get("error", "")).strip()
                        or "Managed implementation failed before fresh controller authority was acquired."
                    )
                    resolution_run_id = str(continuity.get("run_id", ""))

                if terminal is not None and (
                    continuity.get("status") != terminal_status
                    or str(continuity.get("summary", "")) != summary
                ):
                    continuity.update(
                        {
                            "status": terminal_status,
                            "summary": summary,
                            "error": "" if terminal_status == "COMPLETED" else summary,
                            "finished_at": str(terminal.get("completed_at", "")) or now,
                            "heartbeat_at": str(terminal.get("completed_at", "")) or now,
                            "worker_pid": None,
                        }
                    )
                    continuity["events"] = next_event(
                        continuity.get("events", []),
                        "controller_terminal_evidence_reconciled",
                        controller_run_id=controller_run_id,
                    )
                    continuity_changed = True
                if request is None:
                    continue
                resolution_key = str(request.get("resolution_idempotency_key", ""))
                if (
                    request.get("status") != terminal_status
                    or request.get("implementation_run_id") != resolution_run_id
                ):
                    resolution_key = (
                        f"managed-terminal-reconciliation:{request_id}:"
                        f"{resolution_run_id}:{terminal_status}"
                    )
                    request.update(
                        {
                            "status": terminal_status,
                            "resolved_at": now,
                            "summary": summary,
                            "implementation_run_id": resolution_run_id,
                            "resolution_source": "managed_terminal_reconciliation",
                            "resolution_idempotency_key": resolution_key,
                        }
                    )
                    request_changed = True
                    request_transition_count += 1
                if (
                    request.get("resolution_source") == "managed_terminal_reconciliation"
                    and resolution_key
                ):
                    queue_events.append(
                        {
                            "request_id": request_id,
                            "requirement_id": str(continuity.get("requirement_id", "")),
                            "status": terminal_status,
                            "summary": summary,
                            "implementation_run_id": resolution_run_id,
                            "idempotency_key": resolution_key,
                        }
                    )
            if continuity_changed:
                _save_implementation_runs(continuity_runs, project_name)
            if request_changed:
                atomic_write_json(request_store, requests)

        for event in queue_events:
            append_history(
                project_name,
                {
                    "event_id": str(uuid4()),
                    "event_type": "codex_work_resolved",
                    "actor": "deterministic-controller-reconciliation",
                    **event,
                },
            )
        for event in correction_events:
            append_history(
                project_name,
                {
                    "event_id": str(uuid4()),
                    "event_type": "codex_work_terminal_conflict_repaired",
                    "actor": "deterministic-controller-reconciliation",
                    **event,
                },
            )
        for event in supersession_events:
            append_history(
                project_name,
                {
                    "event_id": str(uuid4()),
                    "event_type": "managed_continuity_superseded",
                    "actor": "deterministic-controller-reconciliation",
                    **event,
                },
            )
        return request_transition_count + int(continuity_changed)

    def reconcile_unsupported_model_inspection(
        self,
        project_name: str,
        run_id: str,
        *,
        replacement_run_id: str,
        authorization_proposal_id: str,
        authorization_proposal_revision: int,
    ) -> dict[str, Any]:
        """Apply the exact approved Task 466 compatibility reconciliation."""
        from workspace import reconcile_unsupported_model_inspection

        reconciled = reconcile_unsupported_model_inspection(
            run_id,
            replacement_run_id=replacement_run_id,
            authorization_proposal_id=authorization_proposal_id,
            authorization_proposal_revision=authorization_proposal_revision,
        )
        if reconciled.project_name != project_name:
            raise ValueError("Reconciled run belongs to a different project")
        return asdict(reconciled)

    def record_implementation_evidence(
        self,
        project_name: str,
        run_id: str,
        lease_token: str,
        *,
        summary: str,
        files_changed: list[str],
        tests: list[str],
        status: str = "COMPLETED",
        completed_task_numbers: list[int] | None = None,
        blocking_boundary: str = "",
        blocking_reason: str = "",
        retry_identity: str = "",
        retry_authorization_id: str = "",
        source_requirements_sha256: str = "",
        source_tasks_sha256: str = "",
    ) -> dict[str, Any]:
        if status not in {"COMPLETED", "FAILED", "BLOCKED"}:
            raise ValueError("status must be COMPLETED, FAILED, or BLOCKED")
        completed_numbers = list(completed_task_numbers or [])
        if (
            any(not isinstance(item, int) or item <= 0 for item in completed_numbers)
            or len(completed_numbers) != len(set(completed_numbers))
        ):
            raise ValueError("completed_task_numbers must contain unique positive task numbers")
        completed_numbers.sort()
        boundary = blocking_boundary.strip()
        if boundary not in self.BLOCKING_BOUNDARIES:
            raise ValueError(f"Unsupported blocking boundary: {boundary}")
        if status != "BLOCKED" and (boundary or blocking_reason.strip()):
            raise ValueError("Blocking details are valid only for BLOCKED evidence")
        if status == "BLOCKED" and boundary and not blocking_reason.strip():
            raise ValueError("Typed BLOCKED evidence requires a blocking reason")
        if completed_numbers and (
            not source_requirements_sha256.strip() or not source_tasks_sha256.strip()
        ):
            raise ValueError("Partial task reconciliation requires exact requirement and task source hashes")
        store_path = control_data_dir(project_name) / "interactive_runs.json"
        with project_lock(project_name):
            runs = load_json(store_path, [])
            run = next((item for item in runs if item.get("run_id") == run_id), None)
            if run is None or not _verify_lease(run, lease_token):
                raise ValueError("Invalid run or lease token")
            if run.get("status") != "CLAIMED":
                raise ValueError(f"Run is already {run.get('status')}")
            requirement_id = str(run.get("requirement_id", ""))
            remaining_task_numbers = self._reconcile_partial_delivery(
                project_name,
                requirement_id,
                completed_numbers,
                complete_requirement=status == "COMPLETED",
                source_requirements_sha256=source_requirements_sha256,
                source_tasks_sha256=source_tasks_sha256,
            )
            run["status"] = status
            run["completed_at"] = utc_now()
            run["evidence"] = {
                "summary": summary.strip(),
                "files_changed": sorted(set(files_changed)),
                "tests": tests,
                "completed_task_numbers": completed_numbers,
                "remaining_task_numbers": remaining_task_numbers,
                "blocking_boundary": boundary,
                "blocking_reason": blocking_reason.strip(),
                "retry_identity": retry_identity.strip(),
                "retry_authorization_id": retry_authorization_id.strip(),
                "source_requirements_sha256": source_requirements_sha256.strip(),
                "source_tasks_sha256": source_tasks_sha256.strip(),
            }
            _discard_lease_verifier(run)
            atomic_write_json(store_path, runs)
            public_run = dict(run)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "implementation_evidence_recorded",
                "actor": run.get("executor", "unknown"),
                "run_id": run_id,
                "requirement_id": run.get("requirement_id", ""),
                "status": status,
                "summary": summary.strip(),
                "files_changed": sorted(set(files_changed)),
                "tests": tests,
                "completed_task_numbers": completed_numbers,
                "remaining_task_numbers": remaining_task_numbers,
                "blocking_boundary": boundary,
                "blocking_reason": blocking_reason.strip(),
                "retry_identity": retry_identity.strip(),
                "retry_authorization_id": retry_authorization_id.strip(),
            },
        )
        if completed_numbers:
            append_history(
                project_name,
                {
                    "event_id": str(uuid4()),
                    "event_type": "partial_delivery_reconciled",
                    "actor": "deterministic-controller",
                    "requirement_id": str(run.get("requirement_id", "")),
                    "run_id": run_id,
                    "completed_task_numbers": completed_numbers,
                    "remaining_task_numbers": remaining_task_numbers,
                    "idempotency_key": f"partial-delivery:{run_id}",
                },
            )
        if status == "COMPLETED" and not completed_numbers:
            self._reconcile_completed_delivery(
                project_name,
                str(run.get("requirement_id", "")),
                run_id=run_id,
            )
        return public_run

    def suspend_implementation_claim(
        self,
        project_name: str,
        run_id: str,
        lease_token: str,
        *,
        reason: str,
    ) -> dict[str, Any]:
        """Release an attempt lease without creating terminal product evidence."""
        store_path = control_data_dir(project_name) / "interactive_runs.json"
        with project_lock(project_name):
            runs = load_json(store_path, [])
            run = next((item for item in runs if item.get("run_id") == run_id), None)
            if run is None or not _verify_lease(run, lease_token):
                raise ValueError("Invalid run or lease token")
            if run.get("status") != "CLAIMED":
                raise ValueError(f"Run is already {run.get('status')}")
            run["status"] = "SUSPENDED"
            run["suspended_at"] = utc_now()
            run["suspend_reason"] = " ".join(reason.split())[:480]
            _discard_lease_verifier(run)
            atomic_write_json(store_path, runs)
            public_run = dict(run)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "implementation_claim_suspended",
                "actor": run.get("executor", "managed_codex_exec"),
                "run_id": run_id,
                "requirement_id": run.get("requirement_id", ""),
                "reason": public_run.get("suspend_reason", ""),
            },
        )
        return public_run

    def _reconcile_partial_delivery(
        self,
        project_name: str,
        requirement_id: str,
        completed_task_numbers: list[int],
        *,
        complete_requirement: bool,
        source_requirements_sha256: str,
        source_tasks_sha256: str,
    ) -> list[int]:
        from workspace import (
            RequirementRecord,
            TaskBlock,
            TaskDocument,
            load_requirement_document,
            load_task_document,
            save_requirement_document,
            save_task_document,
        )

        if not completed_task_numbers:
            try:
                task_document = load_task_document(project_name)
            except (FileNotFoundError, ValueError):
                return []
            return sorted(
                item.number
                for item in task_document.tasks
                if requirement_id in item.requirements and item.status in {"TODO", "IN_PROGRESS"}
            )
        requirement_document = load_requirement_document(project_name)
        task_document = load_task_document(project_name)
        linked = [item for item in task_document.tasks if requirement_id in item.requirements]
        root = project_path(project_name)
        if sha256_file(root / "product" / "requirements.md") != source_requirements_sha256:
            raise ValueError("Requirement source state changed before partial reconciliation")
        if sha256_file(root / "product" / "tasks.md") != source_tasks_sha256:
            raise ValueError("Task source state changed before partial reconciliation")
        records = list(
            requirement_document.all_requirements
        )
        target = next((item for item in records if item.id == requirement_id), None)
        if target is None or target.status != "IN_PROGRESS":
            raise ValueError("Partial reconciliation requires one active linked requirement")
        indexed = {item.number: item for item in linked}
        unknown = [item for item in completed_task_numbers if item not in indexed]
        if unknown:
            raise ValueError(
                f"Partial reconciliation contains unlinked tasks: {', '.join(str(item) for item in unknown)}"
            )
        ineligible = [
            item
            for item in completed_task_numbers
            if indexed[item].status not in {"TODO", "IN_PROGRESS"}
        ]
        if ineligible:
            raise ValueError(
                f"Partial reconciliation tasks are not pending: {', '.join(str(item) for item in ineligible)}"
            )
        updated_tasks: list[TaskBlock] = []
        for task in task_document.tasks:
            if task.number in completed_task_numbers:
                task = TaskBlock(
                    number=task.number,
                    title=task.title,
                    task_type=task.task_type,
                    status="DONE",
                    requirements=task.requirements,
                    body=task.body,
                    task_type_explicit=task.task_type_explicit,
                )
            updated_tasks.append(task)
        remaining = sorted(
            task.number
            for task in updated_tasks
            if requirement_id in task.requirements and task.status in {"TODO", "IN_PROGRESS"}
        )
        save_task_document(
            project_name,
            TaskDocument(intro=task_document.intro, tasks=tuple(updated_tasks)),
        )
        if complete_requirement and not remaining:
            updated_records = [
                RequirementRecord(
                    id=item.id,
                    title=item.title,
                    status="DONE",
                    priority=item.priority,
                    effort=item.effort,
                    description=item.description,
                    ui_runtime=item.ui_runtime,
                )
                if item.id == requirement_id
                else item
                for item in records
            ]
            save_requirement_document(project_name, updated_records, requirement_document)
            self._supersede_orphaned_terminal_tasks(project_name)
        return remaining

    def _reconcile_completed_delivery(
        self,
        project_name: str,
        requirement_id: str,
        *,
        run_id: str,
    ) -> None:
        from workspace import (
            RequirementRecord,
            TaskBlock,
            TaskDocument,
            load_requirement_document,
            load_task_document,
            save_requirement_document,
            save_task_document,
        )

        try:
            requirement_document = load_requirement_document(project_name)
            task_document = load_task_document(project_name)
        except (FileNotFoundError, ValueError):
            return
        records = list(
            requirement_document.all_requirements
        )
        target = next((item for item in records if item.id == requirement_id), None)
        linked = [item for item in task_document.tasks if requirement_id in item.requirements]
        if target is None or target.status != "IN_PROGRESS" or not linked:
            return
        updated_tasks = []
        completed_numbers: list[int] = []
        for task in task_document.tasks:
            if requirement_id in task.requirements and task.status in {"TODO", "IN_PROGRESS"}:
                completed_numbers.append(task.number)
                task = TaskBlock(
                    number=task.number,
                    title=task.title,
                    task_type=task.task_type,
                    status="DONE",
                    requirements=task.requirements,
                    body=task.body,
                    task_type_explicit=task.task_type_explicit,
                )
            updated_tasks.append(task)
        records = [
            RequirementRecord(
                id=item.id,
                title=item.title,
                status="DONE",
                priority=item.priority,
                effort=item.effort,
                description=item.description,
                ui_runtime=item.ui_runtime,
            )
            if item.id == requirement_id
            else item
            for item in records
        ]
        save_task_document(
            project_name,
            TaskDocument(intro=task_document.intro, tasks=tuple(updated_tasks)),
        )
        save_requirement_document(project_name, records, requirement_document)
        self._supersede_orphaned_terminal_tasks(project_name)
        append_history(
            project_name,
            {
                "event_id": str(uuid4()),
                "event_type": "automatic_delivery_reconciled",
                "actor": "deterministic-controller",
                "requirement_id": requirement_id,
                "run_id": run_id,
                "completed_task_numbers": completed_numbers,
                "idempotency_key": f"automatic-delivery:{run_id}",
            },
        )

    def _supersede_orphaned_terminal_tasks(self, project_name: str) -> list[int]:
        from workspace import TaskBlock, TaskDocument, load_requirement_document, load_task_document, save_task_document

        requirements = load_requirement_document(project_name)
        statuses = {
            item.id: item.status
            for item in requirements.all_requirements
        }
        document = load_task_document(project_name)
        superseded: list[int] = []
        tasks = []
        for task in document.tasks:
            if (
                task.status in {"TODO", "IN_PROGRESS"}
                and task.requirements
                and all(statuses.get(item) == "DONE" for item in task.requirements)
            ):
                superseded.append(task.number)
                note = (
                    "\n\nLifecycle reconciliation:\n"
                    "Superseded because every linked requirement was already DONE; no completion evidence was inferred."
                )
                task = TaskBlock(
                    number=task.number,
                    title=task.title,
                    task_type=task.task_type,
                    status="SUPERSEDED",
                    requirements=task.requirements,
                    body=task.body.rstrip() + note,
                    task_type_explicit=task.task_type_explicit,
                )
            tasks.append(task)
        if superseded:
            save_task_document(project_name, TaskDocument(intro=document.intro, tasks=tuple(tasks)))
        return superseded

    def history(self, project_name: str, *, limit: int = 50) -> list[dict[str, Any]]:
        return read_history(project_name, limit=limit)
