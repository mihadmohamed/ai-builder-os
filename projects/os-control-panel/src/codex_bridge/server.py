from __future__ import annotations

import asyncio
from functools import wraps
import importlib
import inspect as python_inspect
import threading
from dataclasses import asdict
from pathlib import Path
from types import ModuleType
from typing import Any, Literal

from mcp.server.fastmcp import Context, FastMCP
from mcp.types import ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field
import pm_contract as pm_contract_module
import pm_evidence as pm_evidence_module
import pm_guardrails as pm_guardrails_module
import pm_review as pm_review_module
import project_foundation as project_foundation_module
import system_learning as system_learning_module
import workspace as workspace_module

from control_plane import (
    EXTERNAL_APPROVAL_RISKS,
    build_action_descriptor,
)
from control_plane import service as controller_service


mcp = FastMCP(
    "ai-builder-os",
    instructions=(
        "Use this server to run the deterministic AI Builder OS control plane from Codex. Codex-native execution is "
        "the default and does not call the OpenAI API. Agents SDK tools are an explicit API-billed optional backend. "
        "Never expose lease tokens outside the active implementation turn."
    ),
)


def instrumented_tool(*tool_args: Any, **tool_kwargs: Any):
    """Register a tool and measure its safe return size without coupling success to telemetry."""
    def decorate(function):
        signature = python_inspect.signature(function)

        def attribution_arguments(args: tuple[Any, ...], kwargs: dict[str, Any]) -> tuple[str, dict[str, str]]:
            try:
                bound = signature.bind_partial(*args, **kwargs).arguments
            except TypeError:
                return "", {}
            project_name = str(bound.get("project_name", "")).strip()
            allowed = {
                "run_id", "trace_id", "work_request_id", "request_id", "requirement_id",
                "proposal_id", "proposal_revision", "signal_id", "experiment_id", "namespace",
            }
            identity = {
                key: str(value).strip()
                for key, value in bound.items()
                if key in allowed and str(value).strip()
            }
            return project_name, identity

        def record(args: tuple[Any, ...], kwargs: dict[str, Any], result: object) -> None:
            project_name, identity = attribution_arguments(args, kwargs)
            if not project_name:
                return
            try:
                from context_attribution import record_mcp_result_contribution

                record_mcp_result_contribution(
                    project_name, function.__name__, result, workflow_identity=identity
                )
            except Exception:
                # Optional attribution evidence cannot alter a tool response or canonical state.
                return

        if asyncio.iscoroutinefunction(function):
            @wraps(function)
            async def async_wrapper(*args: Any, **kwargs: Any):
                result = await function(*args, **kwargs)
                record(args, kwargs, result)
                return result

            wrapped = async_wrapper
        else:
            @wraps(function)
            def sync_wrapper(*args: Any, **kwargs: Any):
                result = function(*args, **kwargs)
                record(args, kwargs, result)
                return result

            wrapped = sync_wrapper
        return mcp.tool(*tool_args, **tool_kwargs)(wrapped)

    return decorate

_controller_reload_lock = threading.RLock()
_controller_service: ModuleType = controller_service
_controller_service_mtime_ns = Path(controller_service.__file__).stat().st_mtime_ns
_controller_dependencies: tuple[ModuleType, ...] = (
    workspace_module,
    pm_contract_module,
    pm_evidence_module,
    pm_guardrails_module,
    pm_review_module,
    project_foundation_module,
    system_learning_module,
)
_controller_dependency_mtimes: dict[str, int] = {
    module.__name__: Path(module.__file__).stat().st_mtime_ns
    for module in _controller_dependencies
}


def _source_mtime_ns(module: ModuleType) -> int:
    source_path = getattr(module, "__file__", "")
    if not source_path:
        raise RuntimeError("The deterministic controller module has no source path.")
    return Path(source_path).stat().st_mtime_ns


def _controller():
    """Return a controller backed by the current on-disk service implementation."""
    global _controller_service, _controller_service_mtime_ns, _controller_dependency_mtimes

    with _controller_reload_lock:
        current_mtime_ns = _source_mtime_ns(_controller_service)
        dependency_mtimes = {
            module.__name__: _source_mtime_ns(module)
            for module in _controller_dependencies
        }
        if (
            current_mtime_ns != _controller_service_mtime_ns
            or dependency_mtimes != _controller_dependency_mtimes
        ):
            importlib.invalidate_caches()
            try:
                for dependency in _controller_dependencies:
                    importlib.reload(dependency)
                reloaded = importlib.reload(_controller_service)
            except Exception as exc:
                raise RuntimeError(
                    "The deterministic controller source changed but could not be "
                    "reloaded safely. Restart the ai_builder_os MCP server."
                ) from exc
            _controller_service = reloaded
            _controller_service_mtime_ns = _source_mtime_ns(reloaded)
            _controller_dependency_mtimes = {
                module.__name__: _source_mtime_ns(module)
                for module in _controller_dependencies
            }
        return _controller_service.WorkflowController()


def _system_learning() -> ModuleType:
    """Return the hot-reloaded system-learning module used by read-only diagnostics."""
    _controller()
    return system_learning_module


READ_ONLY_TOOL = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=False,
)
COORDINATION_TOOL = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=False,
    idempotentHint=False,
    openWorldHint=False,
)
CANONICAL_DECISION_TOOL = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=True,
    idempotentHint=True,
    openWorldHint=False,
)
EXTERNAL_DECISION_TOOL = ToolAnnotations(
    readOnlyHint=False,
    destructiveHint=True,
    idempotentHint=False,
    openWorldHint=True,
)


class NativeApprovalForm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(
        pattern="^(approve|reject)$",
        json_schema_extra={"enum": ["approve", "reject"]},
        description="Approve or reject the exact action displayed by Codex.",
    )
    rejection_reason: str = Field(
        default="",
        max_length=1_000,
        description="Optional reason when rejecting.",
    )


def _elicitation_action(result: object) -> str:
    action = getattr(result, "action", "")
    return str(getattr(action, "value", action)).lower()


def _native_form_message(descriptor: dict[str, Any]) -> str:
    source_state = descriptor.get("source_state", {})
    source_lines = "\n".join(
        f"- {name}: {value}"
        for name, value in sorted(source_state.items())
    )
    source_section = f"Source state:\n{source_lines}\n" if source_lines else ""
    review = descriptor.get("review_details", {})
    review_section = ""
    if review:
        evidence = ", ".join(review.get("evidence_event_ids", []))
        review_section = (
            f"Task: 0 · {review.get('task_title', '')}\n"
            f"Task identity: {review.get('task_identity_sha256', '')}\n"
            f"Transition: {review.get('before_status', '')} → {review.get('after_status', '')}\n"
            f"Reason: {review.get('reason', '')}\n"
            f"Evidence events: {evidence}\n"
            f"Preservation: {review.get('preservation', '')}\n"
            f"Boundary: {review.get('external_boundary', '')}\n"
        )
    return (
        f"AI Builder OS approval · {descriptor['risk']}\n\n"
        f"Project: {descriptor['project_name']}\n"
        f"Action: {descriptor['action_name']}\n"
        f"Target: {descriptor['target_type']} {descriptor['target_id']}"
        f" rev {descriptor['target_revision']}\n"
        f"Summary: {descriptor['summary']}\n"
        f"Human authority: {descriptor['actor_boundary']}\n"
        f"Idempotency: {descriptor['idempotency_identity']}\n"
        f"{review_section}"
        f"{source_section}"
        f"Seal: {descriptor['sealed_payload_sha256']}\n\n"
        "Choose Approve only if this exact status-only action and revision are authorized. "
        "Reject or Cancel leaves canonical files unchanged."
    )


def _agents_sdk_runtime():
    from agents_runtime import AgentsWorkflowRuntime

    return AgentsWorkflowRuntime()


@instrumented_tool(annotations=READ_ONLY_TOOL)
def list_projects() -> list[str]:
    """List projects governed by AI Builder OS product files."""
    return _controller().list_projects()


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_project(project_name: str) -> dict[str, Any]:
    """Read canonical requirements, tasks, approvals, runs, and content hashes."""
    return _controller().snapshot(project_name)


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_legacy_task_zero(project_name: str) -> dict[str, Any]:
    """Inspect exact legacy scaffold Task 0 eligibility and attributable evidence."""
    return _controller().inspect_legacy_task_zero(project_name)


@instrumented_tool(annotations=READ_ONLY_TOOL)
def describe_verified_reset_resume(project_name: str, run_id: str) -> dict[str, Any]:
    """Describe the exact waiting run an approved reset resume would affect."""
    return _controller().describe_verified_reset_resume(project_name, run_id)


@instrumented_tool(annotations=COORDINATION_TOOL)
async def resume_waiting_implementation_after_verified_reset(
    context: Context,
    project_name: str,
    run_id: str,
) -> dict[str, Any]:
    """Require native Product Director approval before one verified early resume."""
    controller = _controller()
    descriptor = controller.describe_verified_reset_resume(project_name, run_id)
    try:
        result = await context.elicit(
            message=_native_form_message(descriptor), schema=NativeApprovalForm
        )
    except Exception as exc:
        return {
            "status": "UNCHANGED",
            "run_id": run_id,
            "detail": (
                "Native confirmation was unavailable; no waiting run changed "
                f"({type(exc).__name__})."
            ),
        }
    if _elicitation_action(result) != "accept":
        return {
            "status": "UNCHANGED",
            "run_id": run_id,
            "detail": "Native confirmation was cancelled; no waiting run changed.",
        }
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        return {
            "status": "UNCHANGED",
            "run_id": run_id,
            "detail": "Native confirmation was malformed; no waiting run changed.",
        }
    if form.decision != "approve":
        return {
            "status": "UNCHANGED",
            "run_id": run_id,
            "detail": "Verified-reset resume was rejected; no waiting run changed.",
        }
    return controller.resume_waiting_implementation_after_verified_reset(
        project_name,
        run_id,
        expected_seal=descriptor["sealed_payload_sha256"],
        actor="product-director-via-codex",
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def describe_legacy_task_zero_reconciliation(
    project_name: str,
    task_identity_sha256: str,
    reason: str,
    evidence_event_ids: list[str],
    source_requirements_sha256: str,
    source_tasks_sha256: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """Return the sealed exact action for one eligible legacy Task 0 reconciliation."""
    return _controller().describe_legacy_task_zero_reconciliation(
        project_name,
        task_identity_sha256=task_identity_sha256,
        reason=reason,
        evidence_event_ids=evidence_event_ids,
        source_requirements_sha256=source_requirements_sha256,
        source_tasks_sha256=source_tasks_sha256,
        idempotency_key=idempotency_key,
    )


@instrumented_tool(annotations=CANONICAL_DECISION_TOOL)
async def reconcile_legacy_task_zero(
    context: Context,
    project_name: str,
    task_identity_sha256: str,
    reason: str,
    evidence_event_ids: list[str],
    source_requirements_sha256: str,
    source_tasks_sha256: str,
    idempotency_key: str,
) -> dict[str, Any]:
    """Elicit exact Product Director approval, then reconcile one verified legacy Task 0."""
    controller = _controller()
    descriptor = controller.describe_legacy_task_zero_reconciliation(
        project_name,
        task_identity_sha256=task_identity_sha256,
        reason=reason,
        evidence_event_ids=evidence_event_ids,
        source_requirements_sha256=source_requirements_sha256,
        source_tasks_sha256=source_tasks_sha256,
        idempotency_key=idempotency_key,
    )
    try:
        result = await context.elicit(
            message=_native_form_message(descriptor),
            schema=NativeApprovalForm,
        )
    except Exception as exc:
        return {
            "status": "FALLBACK_REQUIRED",
            "detail": (
                "Native Codex elicitation was unavailable; no product state changed. "
                f"Error type: {type(exc).__name__}."
            ),
            "chat_fallback": descriptor["chat_fallback"],
            "sealed_payload_sha256": descriptor["sealed_payload_sha256"],
        }
    action = _elicitation_action(result)
    if action != "accept":
        return {
            "status": "PENDING_APPROVAL",
            "detail": f"Native approval was {action or 'cancelled'}; no product state changed.",
            "chat_fallback": descriptor["chat_fallback"],
            "sealed_payload_sha256": descriptor["sealed_payload_sha256"],
        }
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        return {
            "status": "PENDING_APPROVAL",
            "detail": "Native approval response was malformed; no product state changed.",
            "chat_fallback": descriptor["chat_fallback"],
            "sealed_payload_sha256": descriptor["sealed_payload_sha256"],
        }
    if form.decision != "approve":
        return {
            "status": "REJECTED",
            "detail": "The exact legacy Task 0 reconciliation was rejected; no product state changed.",
            "sealed_payload_sha256": descriptor["sealed_payload_sha256"],
        }
    return controller.reconcile_legacy_task_zero(
        project_name,
        task_identity_sha256=task_identity_sha256,
        reason=reason,
        evidence_event_ids=evidence_event_ids,
        source_requirements_sha256=source_requirements_sha256,
        source_tasks_sha256=source_tasks_sha256,
        idempotency_key=idempotency_key,
        expected_authorization_seal=descriptor["sealed_payload_sha256"],
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def get_next_action(project_name: str) -> dict[str, Any]:
    """Return the deterministic controller's next action and role."""
    return _controller().next_action(project_name).to_dict()


@instrumented_tool(annotations=COORDINATION_TOOL)
def reconcile_unsupported_model_inspection(
    project_name: str,
    run_id: str,
    replacement_run_id: str,
    authorization_proposal_id: str,
    authorization_proposal_revision: int,
) -> dict[str, Any]:
    """Reconcile one exact approved zero-token account/model incompatibility."""
    return _controller().reconcile_unsupported_model_inspection(
        project_name,
        run_id,
        replacement_run_id=replacement_run_id,
        authorization_proposal_id=authorization_proposal_id,
        authorization_proposal_revision=authorization_proposal_revision,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def get_execution_backends() -> dict[str, dict[str, Any]]:
    """Describe the default Codex-native backend and the optional API-billed Agents SDK backend."""
    return {
        "codex_native": {
            "default": True,
            "billing": "Codex plan/credits",
            "model_runtime": "current Codex chat and optional Codex subagents",
            "controller": "local deterministic MCP tools",
            "token_reporting": "Codex usage is managed by Codex; the controller does not invent token counts",
        },
        "deterministic_controller": {
            "default": True,
            "billing": "No model tokens",
            "model_runtime": "none",
            "operations": "queues, PM proposals, approvals, validation, canonical application, and history",
        },
        "agents_sdk": {
            "default": False,
            "billing": "OpenAI API project",
            "model_runtime": "OpenAI Agents SDK",
            "requires_explicit_user_request": True,
            "token_reporting": "model requests and provider-reported input/output tokens are recorded",
            "dual_usage_warning": "Calling this backend from Codex uses Codex for the surrounding chat and API tokens for the SDK run",
        },
    }


@instrumented_tool(annotations=COORDINATION_TOOL)
def start_project_discovery(
    project_name: str,
    display_name: str,
    ui_runtime: Literal["streamlit", "web_app"] = "streamlit",
    repository_destination: Literal["standalone", "embedded_showcase"] = "standalone",
    visibility: Literal["private", "public"] = "private",
    ownership: Literal["self", "client", "organisation"] = "self",
    repository: str = "",
    organisation_or_client_boundary: str = "",
    execution_backend: Literal["codex_native", "openai_api"] = "codex_native",
) -> dict[str, Any]:
    """Start resumable new-project discovery; Codex-native is the non-API default."""
    return _controller().start_project_discovery(
        {
            "project_name": project_name,
            "display_name": display_name,
            "ui_runtime": ui_runtime,
            "repository_destination": repository_destination,
            "visibility": visibility,
            "ownership": ownership,
            "repository": repository,
            "organisation_or_client_boundary": organisation_or_client_boundary,
        },
        execution_backend=execution_backend,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def get_project_discovery(session_id: str) -> dict[str, Any]:
    """Resume a private project-foundation session and return its exact next gap."""
    return _controller().get_project_discovery(session_id)


@instrumented_tool(annotations=COORDINATION_TOOL)
def update_project_discovery_field(
    session_id: str,
    field: str,
    value: str = "",
    provenance: Literal["user_provided", "assumption_accepted", "not_applicable"] = "user_provided",
    rationale: str = "",
) -> dict[str, Any]:
    """Accept one user answer, explicit assumption, or not-applicable rationale."""
    return _controller().update_project_discovery_field(
        session_id,
        field,
        value=value,
        provenance=provenance,
        rationale=rationale,
    )


@instrumented_tool(annotations=COORDINATION_TOOL)
def offer_project_discovery_research(
    session_id: str,
    field: str,
    options: list[dict[str, Any]],
) -> dict[str, Any]:
    """Store two or three attributable Codex-researched options without accepting them as truth."""
    return _controller().offer_project_discovery_research(session_id, field, options)


@instrumented_tool(annotations=COORDINATION_TOOL)
def select_project_discovery_research(
    session_id: str,
    field: str,
    option_id: str,
) -> dict[str, Any]:
    """Explicitly accept one offered research option into the project foundation."""
    return _controller().select_project_discovery_research(session_id, field, option_id)


@instrumented_tool(annotations=COORDINATION_TOOL)
def prepare_pre_project_proposal(session_id: str) -> dict[str, Any]:
    """Seal a complete foundation and its single grounded R1 for exact review."""
    return _controller().prepare_pre_project_proposal(session_id)


@instrumented_tool(annotations=CANONICAL_DECISION_TOOL)
def approve_pre_project_proposal(
    session_id: str,
    exact_seal: str,
    actor: str = "codex-chat-product-director",
) -> dict[str, Any]:
    """Approve one exact non-stale foundation and R1; this does not authorize repository actions."""
    return _controller().approve_pre_project_proposal(
        session_id,
        exact_seal=exact_seal,
        actor=actor,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def get_approval_risk_policy() -> dict[str, Any]:
    """Return the deterministic action-to-risk policy without invoking a model."""
    return _controller().approval_risk_policy()


@instrumented_tool(annotations=COORDINATION_TOOL)
def record_product_intent(
    project_name: str,
    intent: str,
    actor: str = "codex-chat",
    idempotency_key: str = "",
) -> dict[str, Any]:
    """Record durable product intent, not a raw chat transcript or private reasoning."""
    return _controller().record_intent(
        project_name,
        intent,
        actor=actor,
        source="codex-mcp",
        idempotency_key=idempotency_key,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def list_pm_proposals(
    project_name: str,
    status: str = "PENDING_APPROVAL",
) -> list[dict[str, Any]]:
    """List durable PM proposals without invoking a model."""
    statuses = (status.strip().upper(),) if status.strip() else ()
    return _controller().list_pm_proposals(project_name, statuses=statuses)


@instrumented_tool(annotations=READ_ONLY_TOOL)
def get_pm_review_evidence(
    project_name: str,
    review_mode: Literal["artifact_review", "outcome_review"],
    target_id: str,
) -> dict[str, Any]:
    """Build a bounded, attributable PM review packet without invoking a model."""
    return _controller().build_pm_review_evidence(
        project_name,
        review_mode,
        target_id,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def get_pm_evidence(
    project_name: str,
    mode: Literal["discovery", "requirement_draft", "prioritisation", "task_plan", "artifact_review", "outcome_review"],
    target_requirement_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Build bounded first-party PM evidence with explicit unavailable-source states."""
    return _controller().build_pm_evidence_packet(
        project_name,
        mode,
        target_requirement_ids or [],
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def read_efficiency_signal(project_name: str, signal_id: str, namespace: str = "operational") -> dict[str, Any]:
    """Read one deterministic system-learning signal without invoking a model."""
    module = _system_learning()
    return module.SystemLearningStore(project_name, namespace=namespace).signal(signal_id).model_dump(mode="json")


@instrumented_tool(annotations=READ_ONLY_TOOL)
def read_audit_seed(project_name: str, seed_id: str, namespace: str = "operational") -> dict[str, Any]:
    """Read one durable low-confidence audit opportunity without loading unrelated state."""
    module = _system_learning()
    return module.SystemLearningStore(project_name, namespace=namespace).audit_seed(seed_id).model_dump(mode="json")


@instrumented_tool(annotations=READ_ONLY_TOOL)
def read_workflow_baseline(project_name: str, role: str, mode: str, namespace: str = "operational") -> dict[str, Any]:
    """Read or deterministically build the latest role-and-mode efficiency baseline."""
    module = _system_learning()
    return module.SystemLearningStore(project_name, namespace=namespace).baseline(role=role, workflow_mode=mode).model_dump(mode="json")


@instrumented_tool(annotations=READ_ONLY_TOOL)
def compare_run_windows(
    project_name: str,
    role: str,
    mode: str,
    baseline_run_ids: list[str],
    candidate_run_ids: list[str],
    namespace: str = "operational",
) -> dict[str, Any]:
    """Compare two explicit run windows using deterministic quality-controlled metrics."""
    module = _system_learning()
    store = module.SystemLearningStore(project_name, namespace=namespace)
    baseline = module.build_workflow_baseline(
        store.runs(run_ids=baseline_run_ids), role=role, workflow_mode=mode
    )
    candidate = module.build_workflow_baseline(
        store.runs(run_ids=candidate_run_ids), role=role, workflow_mode=mode
    )
    return {
        "baseline": baseline.model_dump(mode="json"),
        "candidate": candidate.model_dump(mode="json"),
        "changes": module.compare_baselines(baseline, candidate),
        "context_composition": module.compare_run_context_composition(
            store.runs(run_ids=baseline_run_ids), store.runs(run_ids=candidate_run_ids)
        ).model_dump(mode="json"),
    }


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_context_breakdown(project_name: str, run_ids: list[str], namespace: str = "operational") -> list[dict[str, Any]]:
    """Read major context-source sizes for selected runs."""
    module = _system_learning()
    from context_attribution import (
        ContextAttributionStore,
        aggregate_contributions,
        context_attribution_capability_report,
    )

    external = ContextAttributionStore(project_name).for_run_ids(run_ids)
    runs = module.SystemLearningStore(project_name, namespace=namespace).runs(run_ids=run_ids)
    def contributions_for(item):
        return [
            *item.context_contributions,
            *[
                contribution for contribution in external
                if item.run_id in {
                    contribution.workflow_identity.get("run_id", ""),
                    contribution.workflow_identity.get("trace_id", ""),
                    contribution.workflow_identity.get("work_request_id", ""),
                }
            ],
        ]
    return [
        {
            "run_id": item.run_id,
            "role": item.role,
            "mode": item.workflow_mode,
            "context": {
                field: (
                    None
                    if item.metric_evidence.get(f"context.{field}")
                    and item.metric_evidence[f"context.{field}"].status == "unavailable"
                    else value
                )
                for field, value in item.context.model_dump(mode="json").items()
            },
            "metric_evidence": {
                key: value.model_dump(mode="json")
                for key, value in item.metric_evidence.items()
                if key.startswith("context.")
            },
            "contributions": [
                contribution.model_dump(mode="json")
                for contribution in contributions_for(item)
            ],
            "composition": {
                unit: aggregate_contributions(contributions_for(item), unit=unit)
                for unit in ("characters", "bytes", "tokens", "provider_context_units")
            },
            "host_managed_context": {
                "status": "unavailable",
                "reason": "The AI Builder OS boundary measures contributions, not the complete Codex host prompt.",
            },
            "capability_report": context_attribution_capability_report(
                item.execution_backend
            ).model_dump(mode="json"),
        }
        for item in runs
    ]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_context_packages(project_name: str, package_id: str = "") -> list[dict[str, Any]]:
    """Read privacy-safe content-package manifests without exposing source bodies."""
    from context_engine import ContextPackageStore

    packages = ContextPackageStore(project_name).records()
    if package_id:
        packages = [item for item in packages if item.package_id == package_id]
    return [item.model_dump(mode="json") for item in packages]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_tool_usage(project_name: str, run_ids: list[str], namespace: str = "operational") -> list[dict[str, Any]]:
    """Read tool counts and result sizes for selected runs."""
    module = _system_learning()
    return [
        {
            "run_id": item.run_id,
            "tool_calls": None if item.metric_evidence.get("tool_calls") and item.metric_evidence["tool_calls"].status == "unavailable" else item.tool_calls,
            "tool_result_size": None if item.metric_evidence.get("tool_result_size") and item.metric_evidence["tool_result_size"].status == "unavailable" else item.tool_result_size,
            "metric_evidence": {
                key: value.model_dump(mode="json")
                for key, value in item.metric_evidence.items()
                if key in {"tool_calls", "tool_result_size"}
            },
        }
        for item in module.SystemLearningStore(project_name, namespace=namespace).runs(run_ids=run_ids)
    ]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_model_usage(project_name: str, run_ids: list[str], namespace: str = "operational") -> list[dict[str, Any]]:
    """Read model, reasoning, request, and token usage for selected runs."""
    module = _system_learning()
    return [
        {
            "run_id": item.run_id,
            "model": None if item.metric_evidence.get("model") and item.metric_evidence["model"].status == "unavailable" else item.model,
            "reasoning_effort": None if item.metric_evidence.get("reasoning_effort") and item.metric_evidence["reasoning_effort"].status == "unavailable" else item.reasoning_effort,
            "input_tokens": item.input_tokens,
            "cached_input_tokens": item.cached_input_tokens,
            "cache_write_tokens": item.cache_write_tokens,
            "output_tokens": item.output_tokens,
            "reasoning_tokens": item.reasoning_tokens,
            "model_requests": None if item.metric_evidence.get("model_requests") and item.metric_evidence["model_requests"].status == "unavailable" else item.model_requests,
            "unavailable_fields": item.unavailable_fields,
            "metric_evidence": {
                key: value.model_dump(mode="json")
                for key, value in item.metric_evidence.items()
                if key in {
                    "model", "reasoning_effort", "input_tokens", "cached_input_tokens",
                    "cache_write_tokens", "output_tokens", "reasoning_tokens", "model_requests",
                }
            },
        }
        for item in module.SystemLearningStore(project_name, namespace=namespace).runs(run_ids=run_ids)
    ]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_eval_results(project_name: str, run_ids: list[str], namespace: str = "operational") -> list[dict[str, Any]]:
    """Read outcome, quality, eval, and guardrail evidence for selected runs."""
    module = _system_learning()
    return [
        {
            "run_id": item.run_id,
            "outcome": item.outcome,
            "quality_score": item.quality_score,
            "eval_passed": item.eval_passed,
            "guardrail_passed": item.guardrail_passed,
            "quality_evidence": item.quality_evidence.model_dump(mode="json") if item.quality_evidence else None,
            "latency_seconds": item.latency_seconds,
            "latency_breakdown": item.latency_breakdown.model_dump(mode="json"),
            "metric_evidence": {
                key: value.model_dump(mode="json")
                for key, value in item.metric_evidence.items()
                if key in {
                    "outcome", "quality_score", "eval_passed", "guardrail_passed", "quality_evidence",
                    "latency.agent_execution", "latency.controller", "latency.queue_wait",
                    "latency.governance_wait", "latency.total_lifecycle",
                }
            },
        }
        for item in module.SystemLearningStore(project_name, namespace=namespace).runs(run_ids=run_ids)
    ]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_related_repo_changes(project_name: str, requirement_id: str = "", limit: int = 20) -> list[dict[str, Any]]:
    """Read privacy-safe repository-change evidence from canonical implementation history."""
    return _system_learning().inspect_related_repo_changes(project_name, requirement_id=requirement_id, limit=limit)


@instrumented_tool(annotations=READ_ONLY_TOOL)
def search_system_learning(project_name: str, query: str, limit: int = 10, namespace: str = "operational") -> list[dict[str, Any]]:
    """Search retained successful and failed optimisation learnings."""
    return [
        item.model_dump(mode="json")
        for item in _system_learning().SystemLearningStore(project_name, namespace=namespace).search_learnings(query, limit=min(50, max(1, limit)))
    ]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def read_optimisation_experiment(project_name: str, experiment_id: str, namespace: str = "operational") -> dict[str, Any]:
    """Read one typed optimisation experiment and decision status."""
    return _system_learning().SystemLearningStore(project_name, namespace=namespace).experiment(experiment_id).model_dump(mode="json")


@instrumented_tool(annotations=READ_ONLY_TOOL)
def inspect_relevant_code(paths: list[str], max_chars: int = 20_000) -> dict[str, str]:
    """Read bounded OS code from the system-learning diagnostic allowlist."""
    return _system_learning().inspect_relevant_code(paths, max_chars=min(50_000, max(1_000, max_chars)))


@instrumented_tool(annotations=READ_ONLY_TOOL)
def preflight_pm_proposal(
    project_name: str,
    proposal: dict[str, Any],
) -> dict[str, Any]:
    """Validate a typed PM proposal without persisting or applying it."""
    return _controller().preflight_pm_proposal(project_name, proposal)


@instrumented_tool(annotations=COORDINATION_TOOL)
def submit_pm_proposal(
    project_name: str,
    proposal: dict[str, Any],
    actor: str = "codex-chat",
    idempotency_key: str = "",
    origin_request_id: str = "",
) -> dict[str, Any]:
    """Submit a typed, read-only PM decision for conversational approval; this is model-free."""
    return _controller().submit_pm_proposal(
        project_name,
        proposal,
        actor=actor,
        source="codex-mcp",
        idempotency_key=idempotency_key,
        origin_request_id=origin_request_id,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def describe_pm_proposal_action(
    project_name: str,
    proposal_id: str,
    proposal_revision: int,
    decision: Literal["approve", "reject"] = "approve",
) -> dict[str, Any]:
    """Return the sealed exact-action descriptor that a human approval would authorize."""
    return _controller().describe_pm_proposal_action(
        project_name,
        proposal_id,
        proposal_revision,
        decision=decision,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def render_pm_proposal_chat_fallback(
    project_name: str,
    proposal_id: str,
    proposal_revision: int,
) -> dict[str, Any]:
    """Render one exact sealed requirement proposal for visible chat fallback review."""
    return _controller().render_pm_proposal_chat_fallback(
        project_name,
        proposal_id,
        proposal_revision,
    )


@instrumented_tool(annotations=CANONICAL_DECISION_TOOL)
async def decide_pm_proposal(
    context: Context,
    project_name: str,
    proposal_id: str,
    proposal_revision: int,
) -> dict[str, Any]:
    """Elicit a native human decision for one exact PM proposal revision.

    No canonical state changes before the client returns an accepted Approve or
    Reject form response. Decline, cancel, unsupported clients, and failures
    leave the proposal pending for chat or Streamlit review.
    """
    controller = _controller()
    decision_descriptor = controller.describe_pm_proposal_decision(
        project_name,
        proposal_id,
        proposal_revision,
    )
    try:
        result = await context.elicit(
            message=_native_form_message(decision_descriptor),
            schema=NativeApprovalForm,
        )
    except Exception as exc:
        fallback = controller.render_pm_proposal_chat_fallback(
            project_name,
            proposal_id,
            proposal_revision,
        )
        return {
            "status": "FALLBACK_REQUIRED",
            "proposal_id": proposal_id,
            "proposal_revision": proposal_revision,
            "detail": (
                "Native Codex elicitation was unavailable. Use explicit chat confirmation "
                f"or the Streamlit Workflow Inbox. Error type: {type(exc).__name__}."
            ),
            "chat_fallback": fallback,
        }
    action = _elicitation_action(result)
    if action != "accept":
        fallback = controller.render_pm_proposal_chat_fallback(
            project_name,
            proposal_id,
            proposal_revision,
        )
        return {
            "status": "PENDING_APPROVAL",
            "proposal_id": proposal_id,
            "proposal_revision": proposal_revision,
            "detail": f"Native approval was {action or 'cancelled'}; no product state changed.",
            "chat_fallback": fallback,
        }
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        fallback = controller.render_pm_proposal_chat_fallback(
            project_name,
            proposal_id,
            proposal_revision,
        )
        return {
            "status": "PENDING_APPROVAL",
            "proposal_id": proposal_id,
            "proposal_revision": proposal_revision,
            "detail": "Native approval response was malformed; no product state changed.",
            "chat_fallback": fallback,
        }
    decision = str(form.decision)
    try:
        record = controller.decide_pm_proposal_from_native_prompt(
            project_name,
            proposal_id,
            proposal_revision,
            decision=decision,
            expected_seal=decision_descriptor["sealed_payload_sha256"],
            actor="product-director-via-codex",
            rejection_reason=str(form.rejection_reason),
        )
    except ValueError as exc:
        return {
            "status": "STALE_OR_INVALID",
            "proposal_id": proposal_id,
            "proposal_revision": proposal_revision,
            "detail": f"No product state changed. {exc}",
        }
    return {
        "status": record["status"],
        "proposal_id": record["proposal_id"],
        "proposal_revision": record["proposal_revision"],
        "decision_source": "codex-native-elicitation",
        "sealed_payload_sha256": decision_descriptor["sealed_payload_sha256"],
    }


@instrumented_tool(annotations=CANONICAL_DECISION_TOOL)
def approve_pm_proposal(
    project_name: str,
    proposal_id: str,
    proposal_revision: int,
    actor: str = "codex-chat",
) -> dict[str, Any]:
    """Apply the exact PM proposal revision after the user has approved it in this chat."""
    return _controller().approve_pm_proposal(
        project_name,
        proposal_id,
        proposal_revision,
        actor=actor,
        source="codex-mcp",
    )


@instrumented_tool(annotations=CANONICAL_DECISION_TOOL)
def reject_pm_proposal(
    project_name: str,
    proposal_id: str,
    proposal_revision: int,
    reason: str = "",
    actor: str = "codex-chat",
) -> dict[str, Any]:
    """Reject the exact PM proposal revision and preserve the conversational decision."""
    return _controller().reject_pm_proposal(
        project_name,
        proposal_id,
        proposal_revision,
        actor=actor,
        source="codex-mcp",
        reason=reason,
    )


@instrumented_tool(annotations=COORDINATION_TOOL)
def create_codex_work_request(
    project_name: str,
    task: str,
    requirement_id: str = "",
    requested_role: str = "engineer",
    actor: str = "codex-chat",
    idempotency_key: str = "",
    diagnosis_request_id: str = "",
) -> dict[str, Any]:
    """Create a durable READY_FOR_CODEX request without invoking any API-backed agent runtime."""
    return _controller().create_codex_work_request(
        project_name,
        task,
        requested_by=actor,
        source="codex-mcp",
        requested_role=requested_role,
        requirement_id=requirement_id,
        idempotency_key=idempotency_key,
        diagnosis_request_id=diagnosis_request_id,
    ).to_dict()


@instrumented_tool(annotations=COORDINATION_TOOL)
def advance_autonomous_workflow(
    project_name: str,
    requirement_id: str = "",
    authorization_proposal_id: str = "",
    authorization_proposal_revision: int = 0,
    retry_identity: str = "",
    retry_authorization_id: str = "",
) -> dict[str, Any]:
    """Materialize the next authorized Codex-native queue transition without invoking a model."""
    return _controller().ensure_autonomous_progress(
        project_name,
        requirement_id=requirement_id,
        authorization_proposal_id=authorization_proposal_id,
        authorization_proposal_revision=authorization_proposal_revision,
        retry_identity=retry_identity,
        retry_authorization_id=retry_authorization_id,
    )


@instrumented_tool(annotations=COORDINATION_TOOL)
def create_pm_codex_work_request(
    project_name: str,
    mode: str,
    target_requirement_ids: list[str],
    operator_context: str = "",
    parent_proposal_id: str = "",
    parent_proposal_revision: int = 0,
    authorization_proposal_id: str = "",
    authorization_proposal_revision: int = 0,
    actor: str = "codex-chat",
    idempotency_key: str = "",
) -> dict[str, Any]:
    """Create a typed PM prioritisation or task-planning request for Codex without invoking a model."""
    return _controller().create_pm_codex_work_request(
        project_name,
        {
            "mode": mode,
            "target_requirement_ids": target_requirement_ids,
            "operator_context": operator_context,
            "parent_proposal_id": parent_proposal_id,
            "parent_proposal_revision": parent_proposal_revision,
            "authorization_proposal_id": authorization_proposal_id,
            "authorization_proposal_revision": authorization_proposal_revision,
        },
        requested_by=actor,
        source="codex-mcp",
        idempotency_key=idempotency_key,
    ).to_dict()


@instrumented_tool(annotations=READ_ONLY_TOOL)
def list_codex_work_requests(
    project_name: str,
    status: str = "READY_FOR_CODEX",
) -> list[dict[str, Any]]:
    """List Codex-native work requests; pass an empty status to include every state."""
    statuses = (status,) if status.strip() else ()
    return [item.to_dict() for item in _controller().list_codex_work_requests(project_name, statuses=statuses)]


@instrumented_tool(annotations=COORDINATION_TOOL)
def claim_codex_work_request(
    project_name: str,
    request_id: str,
    actor: str = "codex-chat",
    lease_minutes: int = 240,
) -> dict[str, Any]:
    """Claim one READY_FOR_CODEX request with a bounded, reclaimable coordination lease."""
    return _controller().claim_codex_work_request(
        project_name,
        request_id,
        actor=actor,
        lease_minutes=lease_minutes,
    ).to_dict()


@instrumented_tool(annotations=COORDINATION_TOOL)
def resolve_codex_work_request(
    project_name: str,
    request_id: str,
    status: str,
    summary: str,
    implementation_run_id: str = "",
    result_proposal_id: str = "",
    result_proposal_revision: int = 0,
    diagnosis_id: str = "",
    actor: str = "codex-chat",
) -> dict[str, Any]:
    """Close or dismiss Codex-native work, binding completed diagnosis work to its structured result."""
    return _controller().resolve_codex_work_request(
        project_name,
        request_id,
        actor=actor,
        status=status,
        summary=summary,
        implementation_run_id=implementation_run_id,
        result_proposal_id=result_proposal_id,
        result_proposal_revision=result_proposal_revision,
        diagnosis_id=diagnosis_id,
    ).to_dict()


@instrumented_tool(annotations=COORDINATION_TOOL)
def claim_implementation(
    project_name: str,
    requirement_id: str,
    actor: str = "codex-chat",
    idempotency_key: str = "",
) -> dict[str, Any]:
    """Acquire an exclusive bounded lease and return the work packet for this Codex chat."""
    return _controller().claim_implementation(
        project_name,
        requirement_id,
        executor=actor,
        idempotency_key=idempotency_key,
    ).to_dict()


@instrumented_tool(annotations=COORDINATION_TOOL)
async def recover_implementation_lease(
    context: Context,
    project_name: str,
    run_id: str,
) -> dict[str, Any]:
    """Ask for native confirmation before revoking one interrupted active lease."""
    controller = _controller()
    descriptor = controller.describe_implementation_lease_recovery(project_name, run_id)
    try:
        result = await context.elicit(message=_native_form_message(descriptor), schema=NativeApprovalForm)
    except Exception as exc:
        fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
            project_name, run_id
        )
        return {"status": "FALLBACK_REQUIRED", "run_id": run_id, "detail": f"Native confirmation was unavailable; no lease changed ({type(exc).__name__}).", "chat_fallback": fallback}
    if _elicitation_action(result) != "accept":
        fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
            project_name, run_id
        )
        return {"status": "FALLBACK_REQUIRED", "run_id": run_id, "detail": "Native confirmation was cancelled; no lease changed.", "chat_fallback": fallback}
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        fallback = controller.prepare_implementation_lease_recovery_chat_fallback(
            project_name, run_id
        )
        return {"status": "FALLBACK_REQUIRED", "run_id": run_id, "detail": "Native confirmation was malformed; no lease changed.", "chat_fallback": fallback}
    if form.decision != "approve":
        return {"status": "UNCHANGED", "run_id": run_id, "detail": "Recovery was rejected; no lease changed."}
    return controller.recover_implementation_lease(
        project_name, run_id, expected_seal=descriptor["sealed_payload_sha256"], actor="product-director-via-codex"
    ).to_dict()


@instrumented_tool(annotations=COORDINATION_TOOL)
def render_implementation_lease_recovery_chat_fallback(
    project_name: str,
    run_id: str,
) -> dict[str, Any]:
    """Render and persist one exact active-lease recovery action for chat review."""
    return _controller().prepare_implementation_lease_recovery_chat_fallback(
        project_name, run_id
    )


@instrumented_tool(annotations=COORDINATION_TOOL)
def decide_implementation_lease_recovery_chat_fallback(
    project_name: str,
    run_id: str,
    sealed_payload_sha256: str,
    decision: Literal["approve", "reject"],
    actor: str = "product-director-via-chat",
) -> dict[str, Any]:
    """Apply one exact sealed chat recovery decision after its visible rendering."""
    result = _controller().decide_implementation_lease_recovery_chat_fallback(
        project_name,
        run_id,
        expected_seal=sealed_payload_sha256,
        decision=decision,
        actor=actor,
    )
    return result.to_dict() if hasattr(result, "to_dict") else result


@instrumented_tool(annotations=COORDINATION_TOOL)
def register_managed_implementation_handoff(
    project_name: str,
    request_id: str,
    actor: str = "codex-chat",
) -> dict[str, Any]:
    """Register or reuse the durable managed run before substantive implementation work."""
    return _controller().register_managed_implementation_handoff(
        project_name,
        request_id,
        actor=actor,
    )


@instrumented_tool(annotations=COORDINATION_TOOL)
def record_implementation_evidence(
    project_name: str,
    run_id: str,
    lease_token: str,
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
    """Close a claimed implementation with file and test evidence in canonical history."""
    return _controller().record_implementation_evidence(
        project_name,
        run_id,
        lease_token,
        summary=summary,
        files_changed=files_changed,
        tests=tests,
        status=status,
        completed_task_numbers=completed_task_numbers,
        blocking_boundary=blocking_boundary,
        blocking_reason=blocking_reason,
        retry_identity=retry_identity,
        retry_authorization_id=retry_authorization_id,
        source_requirements_sha256=source_requirements_sha256,
        source_tasks_sha256=source_tasks_sha256,
    )


@instrumented_tool(annotations=READ_ONLY_TOOL)
def read_product_history(project_name: str, limit: int = 50) -> list[dict[str, Any]]:
    """Read recent canonical workflow history events."""
    return _controller().history(project_name, limit=min(200, max(1, limit)))


@instrumented_tool(annotations=READ_ONLY_TOOL)
def list_agent_approvals(project_name: str) -> list[dict[str, Any]]:
    """List optional API-backed SDK approvals without exposing serialized state or secrets."""
    return _controller().snapshot(project_name)["sdk_approvals"]


@instrumented_tool(annotations=READ_ONLY_TOOL)
def list_external_approvals(project_name: str) -> list[dict[str, Any]]:
    """List open external/public action approvals without exposing private runtime state."""
    from workspace import list_approvals

    return [
        {
            "approval_id": item.approval_id,
            "approval_type": item.approval_type,
            "project_name": item.project_name,
            "title": item.title,
            "summary": item.summary,
            "created_at": item.created_at,
        }
        for item in list_approvals(project_name)
        if item.status == "OPEN" and item.approval_type in EXTERNAL_APPROVAL_RISKS
    ]


@instrumented_tool(annotations=EXTERNAL_DECISION_TOOL)
async def decide_external_approval(
    context: Context,
    project_name: str,
    approval_id: str,
) -> dict[str, Any]:
    """Elicit a separate native human decision for an exact external action."""
    from workspace import approve_request, list_approvals, reject_request

    approval = next(
        (
            item
            for item in list_approvals(project_name)
            if item.approval_id == approval_id and item.status == "OPEN"
        ),
        None,
    )
    if approval is None:
        raise ValueError(f"Open external approval not found: {approval_id}")
    if approval.approval_type not in EXTERNAL_APPROVAL_RISKS:
        raise ValueError(f"Approval is not an external-action approval: {approval.approval_type}")
    descriptor = build_action_descriptor(
        project_name=project_name,
        action_name="decide_external_approval",
        target_type=approval.approval_type,
        target_id=approval.approval_id,
        target_revision=0,
        summary=f"{approval.title}: {approval.summary}",
        source_state={},
        actor_boundary="product-director-human",
        idempotency_identity=f"external-approval:{project_name}:{approval.approval_id}",
        sealed_payload=asdict(approval),
    ).model_dump(mode="json")
    try:
        result = await context.elicit(
            message=_native_form_message(descriptor),
            schema=NativeApprovalForm,
        )
    except Exception as exc:
        return {
            "status": "FALLBACK_REQUIRED",
            "approval_id": approval_id,
            "detail": (
                "Native Codex elicitation was unavailable. Use the Streamlit Workflow Inbox. "
                f"Error type: {type(exc).__name__}."
            ),
        }
    action = _elicitation_action(result)
    if action != "accept":
        return {
            "status": "OPEN",
            "approval_id": approval_id,
            "detail": f"Native approval was {action or 'cancelled'}; no external action ran.",
        }
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        return {
            "status": "OPEN",
            "approval_id": approval_id,
            "detail": "Native approval response was malformed; no external action ran.",
        }
    current = next(
        (
            item
            for item in list_approvals(project_name)
            if item.approval_id == approval_id and item.status == "OPEN"
        ),
        None,
    )
    if current is None or asdict(current) != asdict(approval):
        return {
            "status": "OPEN",
            "approval_id": approval_id,
            "detail": "External approval changed after display; refresh and approve the new exact action.",
        }
    resolved = (
        approve_request(project_name, approval_id)
        if form.decision == "approve"
        else reject_request(project_name, approval_id)
    )
    controller = _controller()
    controller.record_native_external_approval_decision(
        project_name,
        approval_id=approval_id,
        approval_type=approval.approval_type,
        decision=str(form.decision),
        sealed_payload_sha256=descriptor["sealed_payload_sha256"],
        actor="product-director-via-codex",
    )
    return {
        "status": resolved.status,
        "approval_id": approval_id,
        "decision_source": "codex-native-elicitation",
        "sealed_payload_sha256": descriptor["sealed_payload_sha256"],
    }


@instrumented_tool(annotations=EXTERNAL_DECISION_TOOL)
async def start_agent_workflow(
    context: Context,
    project_name: str,
    prompt: str,
    agent_name: str = "orchestrator",
    actor: str = "codex-chat",
    session_id: str = "",
) -> dict[str, Any]:
    """Elicit explicit human permission before starting an API-billed Agents SDK run."""
    descriptor = build_action_descriptor(
        project_name=project_name,
        action_name="start_agent_workflow",
        target_type="agents_sdk_run",
        target_id=session_id.strip() or "new-session",
        target_revision=0,
        summary=f"Start API-billed Agents SDK agent '{agent_name}' for {project_name}.",
        source_state={},
        actor_boundary="api-billing-authority-human",
        idempotency_identity=f"agents-sdk-start:{project_name}:{session_id.strip() or 'new'}",
        sealed_payload={
            "project_name": project_name,
            "prompt": prompt,
            "agent_name": agent_name,
            "actor": "product-director-via-codex",
            "session_id": session_id,
        },
    ).model_dump(mode="json")
    try:
        result = await context.elicit(
            message=_native_form_message(descriptor),
            schema=NativeApprovalForm,
        )
    except Exception as exc:
        return {
            "status": "FALLBACK_REQUIRED",
            "detail": (
                "Native Codex elicitation was unavailable. No API request was made. "
                f"Error type: {type(exc).__name__}."
            ),
        }
    action = _elicitation_action(result)
    if action != "accept":
        return {
            "status": "NOT_STARTED",
            "detail": "API-billed workflow was not approved; no API request was made.",
        }
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        return {
            "status": "NOT_STARTED",
            "detail": "Native approval response was malformed; no API request was made.",
        }
    if form.decision != "approve":
        return {
            "status": "NOT_STARTED",
            "detail": "API-billed workflow was rejected; no API request was made.",
        }
    return _agents_sdk_runtime().run(
        project_name,
        prompt,
        agent_name=agent_name,
        actor="product-director-via-codex",
        source="codex-native-elicitation",
        session_id=session_id,
    )


@instrumented_tool(annotations=EXTERNAL_DECISION_TOOL)
async def resolve_agent_approval(
    context: Context,
    project_name: str,
    run_id: str,
    approval_id: str,
    approve: bool,
    actor: str = "codex-chat",
    rejection_message: str = "",
) -> dict[str, Any]:
    """Elicit a separate human decision before resuming one exact API-backed approval."""
    decision = "approve" if approve else "reject"
    descriptor = build_action_descriptor(
        project_name=project_name,
        action_name="resolve_agent_approval",
        target_type="agents_sdk_approval",
        target_id=approval_id,
        target_revision=0,
        summary=f"{decision.title()} SDK approval {approval_id} in run {run_id}.",
        source_state={"run_id": run_id},
        actor_boundary="api-and-side-effect-authority-human",
        idempotency_identity=f"agents-sdk-resume:{project_name}:{run_id}:{approval_id}:{decision}",
        sealed_payload={
            "project_name": project_name,
            "run_id": run_id,
            "approval_id": approval_id,
            "approve": approve,
            "actor": "product-director-via-codex",
            "rejection_message": rejection_message,
        },
    ).model_dump(mode="json")
    try:
        result = await context.elicit(
            message=_native_form_message(descriptor),
            schema=NativeApprovalForm,
        )
    except Exception as exc:
        return {
            "status": "FALLBACK_REQUIRED",
            "detail": (
                "Native Codex elicitation was unavailable. The SDK run remains paused. "
                f"Error type: {type(exc).__name__}."
            ),
        }
    action = _elicitation_action(result)
    if action != "accept":
        return {
            "status": "AWAITING_APPROVAL",
            "detail": "SDK approval resolution was not authorized; the run remains paused.",
        }
    try:
        form = NativeApprovalForm.model_validate(getattr(result, "data", None))
    except Exception:
        return {
            "status": "AWAITING_APPROVAL",
            "detail": "Native approval response was malformed; the SDK run remains paused.",
        }
    if form.decision != "approve":
        return {
            "status": "AWAITING_APPROVAL",
            "detail": "SDK approval resolution was rejected; the run remains paused.",
        }
    return _agents_sdk_runtime().resume(
        project_name,
        run_id,
        approval_id,
        approve=approve,
        actor="product-director-via-codex",
        rejection_message=rejection_message,
    )


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
