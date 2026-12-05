from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
import json
import platform
import subprocess
from typing import Callable, Mapping, Sequence
from urllib.error import URLError
from urllib.request import Request, urlopen


CONTRACT_VERSION = "r129-local-intelligence-v1"
OLLAMA_LOOPBACK_TAGS = "http://127.0.0.1:11434/api/tags"


class ProfileState(StrEnum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"
    INCOMPATIBLE = "incompatible"
    UNLICENSED = "unlicensed"
    STALE = "stale"
    CHANGED = "changed"


class HardwarePressure(StrEnum):
    NORMAL = "normal"
    ELEVATED = "elevated"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


class EligibilityState(StrEnum):
    ELIGIBLE = "eligible"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    SUSPENDED = "suspended"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class LocalModelProfile:
    provider: str
    model: str
    version: str
    quantisation: str
    context_window: int
    schema_support: bool
    tool_support: tuple[str, ...]
    privacy_boundary: str
    hardware_identity: str
    state: ProfileState
    state_reason: str = ""
    contract_version: str = CONTRACT_VERSION

    @property
    def identity(self) -> str:
        fields = (self.provider, self.model, self.version, self.quantisation, self.hardware_identity)
        return ":".join(item.strip().lower() for item in fields)

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["state"] = self.state.value
        payload["tool_support"] = list(self.tool_support)
        return payload

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "LocalModelProfile":
        return cls(
            provider=str(payload.get("provider", "")),
            model=str(payload.get("model", "")),
            version=str(payload.get("version", "")),
            quantisation=str(payload.get("quantisation", "")),
            context_window=int(payload.get("context_window", 0) or 0),
            schema_support=bool(payload.get("schema_support", False)),
            tool_support=tuple(sorted(str(item) for item in payload.get("tool_support", ()) or ())),
            privacy_boundary=str(payload.get("privacy_boundary", "")),
            hardware_identity=str(payload.get("hardware_identity", "")),
            state=ProfileState(str(payload.get("state", ProfileState.UNAVAILABLE.value))),
            state_reason=str(payload.get("state_reason", "")),
            contract_version=str(payload.get("contract_version", CONTRACT_VERSION)),
        )


@dataclass(frozen=True)
class TaskCapabilityProfile:
    capability_id: str
    task_types: tuple[str, ...]
    maximum_risk: str
    permissions: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    context_ceiling: int
    requires_schema: bool
    contract_version: str = CONTRACT_VERSION

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        for field in ("task_types", "permissions", "allowed_tools"):
            payload[field] = list(payload[field])
        return payload

    @classmethod
    def from_dict(cls, payload: Mapping[str, object]) -> "TaskCapabilityProfile":
        return cls(
            capability_id=str(payload.get("capability_id", "")),
            task_types=tuple(sorted(str(item) for item in payload.get("task_types", ()) or ())),
            maximum_risk=str(payload.get("maximum_risk", "low")),
            permissions=tuple(sorted(str(item) for item in payload.get("permissions", ()) or ())),
            allowed_tools=tuple(sorted(str(item) for item in payload.get("allowed_tools", ()) or ())),
            context_ceiling=int(payload.get("context_ceiling", 0) or 0),
            requires_schema=bool(payload.get("requires_schema", False)),
            contract_version=str(payload.get("contract_version", CONTRACT_VERSION)),
        )


@dataclass(frozen=True)
class LocalHardwareObservation:
    machine: str
    architecture: str
    total_memory_bytes: int | None
    available_memory_bytes: int | None
    pressure: HardwarePressure
    runtime: str
    runtime_available: bool
    installed_models: tuple[str, ...]
    observed_at: str
    state_reason: str = ""
    contract_version: str = CONTRACT_VERSION

    @property
    def identity(self) -> str:
        memory = str(self.total_memory_bytes or "unknown")
        return f"{self.machine.lower()}:{self.architecture.lower()}:{memory}"

    def public_projection(self) -> dict[str, object]:
        """Return only rebuildable machine observations; never canonical product truth."""
        return {
            "architecture": self.architecture,
            "total_memory_bytes": self.total_memory_bytes,
            "available_memory_bytes": self.available_memory_bytes,
            "pressure": self.pressure.value,
            "runtime": self.runtime,
            "runtime_available": self.runtime_available,
            "installed_models": list(self.installed_models),
            "observed_at": self.observed_at,
            "state_reason": self.state_reason,
            "contract_version": self.contract_version,
        }


def _system_memory_bytes(run: Callable[..., subprocess.CompletedProcess[str]]) -> int | None:
    try:
        result = run(
            ("sysctl", "-n", "hw.memsize"),
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        value = int(result.stdout.strip())
        return value if value > 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def _ollama_models(fetch: Callable[..., object]) -> tuple[bool, tuple[str, ...], str]:
    try:
        with fetch(Request(OLLAMA_LOOPBACK_TAGS, method="GET"), timeout=2) as response:
            payload = json.loads(response.read(128_000))
        models = tuple(sorted({
            str(item.get("name", "")).strip()
            for item in payload.get("models", ())
            if isinstance(item, Mapping) and str(item.get("name", "")).strip()
        }))
        return True, models, ""
    except (OSError, URLError, ValueError, json.JSONDecodeError, AttributeError):
        return False, (), "OLLAMA_UNAVAILABLE"


def discover_local_hardware(
    *,
    observed_at: str,
    available_memory_bytes: int | None = None,
    machine: str | None = None,
    architecture: str | None = None,
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    fetch: Callable[..., object] = urlopen,
) -> LocalHardwareObservation:
    """Inspect existing local capacity without downloading, loading, or licensing models."""
    machine_name = (machine or platform.system()).strip() or "unknown"
    architecture_name = (architecture or platform.machine()).strip() or "unknown"
    total = _system_memory_bytes(run) if machine_name == "Darwin" else None
    runtime_available, models, runtime_reason = _ollama_models(fetch)
    if total is None or available_memory_bytes is None:
        pressure = HardwarePressure.UNKNOWN
    else:
        ratio = available_memory_bytes / total
        pressure = (
            HardwarePressure.CRITICAL if ratio < 0.10
            else HardwarePressure.ELEVATED if ratio < 0.20
            else HardwarePressure.NORMAL
        )
    compatible = machine_name == "Darwin" and architecture_name in {"arm64", "aarch64"}
    reason = runtime_reason
    if not compatible:
        reason = "UNSUPPORTED_HOST"
    return LocalHardwareObservation(
        machine=machine_name,
        architecture=architecture_name,
        total_memory_bytes=total,
        available_memory_bytes=available_memory_bytes,
        pressure=pressure,
        runtime="ollama",
        runtime_available=runtime_available,
        installed_models=models,
        observed_at=observed_at,
        state_reason=reason,
    )


def profile_from_observation(
    observation: LocalHardwareObservation,
    *,
    model: str,
    version: str,
    quantisation: str,
    context_window: int,
    licensed: bool,
) -> LocalModelProfile:
    if not licensed:
        state, reason = ProfileState.UNLICENSED, "LICENCE_NOT_ACCEPTED"
    elif observation.state_reason == "UNSUPPORTED_HOST":
        state, reason = ProfileState.INCOMPATIBLE, observation.state_reason
    elif not observation.runtime_available:
        state, reason = ProfileState.UNAVAILABLE, "OLLAMA_UNAVAILABLE"
    elif model not in observation.installed_models:
        state, reason = ProfileState.UNAVAILABLE, "MODEL_NOT_INSTALLED"
    elif observation.pressure is HardwarePressure.CRITICAL:
        state, reason = ProfileState.UNAVAILABLE, "CRITICAL_MEMORY_PRESSURE"
    else:
        state, reason = ProfileState.AVAILABLE, ""
    return LocalModelProfile(
        provider="ollama",
        model=model,
        version=version,
        quantisation=quantisation,
        context_window=context_window,
        schema_support=True,
        tool_support=(),
        privacy_boundary="loopback-only; ephemeral curated context; no prompt persistence",
        hardware_identity=observation.identity,
        state=state,
        state_reason=reason,
    )


@dataclass(frozen=True)
class SuccessfulOutcomeMetrics:
    schema_valid: bool
    grounded: bool
    tests_passed: bool
    guardrails_passed: bool
    latency_ms: int
    peak_memory_bytes: int | None
    corrections: int
    escalations: int
    rework_events: int
    measurable_cost: float | None

    @property
    def successful(self) -> bool:
        return all((self.schema_valid, self.grounded, self.tests_passed, self.guardrails_passed))


@dataclass(frozen=True)
class ShadowEvaluationRecord:
    profile_identity: str
    capability_id: str
    context_policy_version: str
    evaluator_version: str
    fixture_version: str
    observed_at: str
    metrics: SuccessfulOutcomeMetrics

    @property
    def comparable_identity(self) -> str:
        return ":".join((
            self.profile_identity,
            self.capability_id,
            self.context_policy_version,
            self.evaluator_version,
            self.fixture_version,
        ))


@dataclass(frozen=True)
class EligibilityDecision:
    state: EligibilityState
    reason: str
    profile_identity: str
    capability_id: str
    evidence_count: int
    fallback_tier: str = "codex"


def evaluate_eligibility(
    profile: LocalModelProfile,
    capability: TaskCapabilityProfile,
    records: Sequence[ShadowEvaluationRecord],
    *,
    hardware: LocalHardwareObservation,
    minimum_successes: int = 3,
) -> EligibilityDecision:
    if profile.state is not ProfileState.AVAILABLE or not hardware.runtime_available:
        return EligibilityDecision(EligibilityState.UNAVAILABLE, profile.state_reason or "RUNTIME_UNAVAILABLE", profile.identity, capability.capability_id, 0)
    if hardware.pressure in {HardwarePressure.CRITICAL, HardwarePressure.UNKNOWN}:
        return EligibilityDecision(EligibilityState.SUSPENDED, "RESOURCE_PRESSURE", profile.identity, capability.capability_id, 0)
    matching = [item for item in records if item.profile_identity == profile.identity and item.capability_id == capability.capability_id]
    identities = {item.comparable_identity for item in matching}
    if len(identities) > 1:
        return EligibilityDecision(EligibilityState.INSUFFICIENT_EVIDENCE, "INCOMPATIBLE_EVIDENCE_WINDOWS", profile.identity, capability.capability_id, len(matching))
    successful = [item for item in matching if item.metrics.successful and item.metrics.corrections <= 1 and item.metrics.escalations == 0 and item.metrics.rework_events == 0]
    if len(successful) < minimum_successes:
        return EligibilityDecision(EligibilityState.INSUFFICIENT_EVIDENCE, "MINIMUM_SUCCESSFUL_OUTCOMES_NOT_MET", profile.identity, capability.capability_id, len(successful))
    return EligibilityDecision(EligibilityState.ELIGIBLE, "QUALIFIED_SUCCESSFUL_OUTCOMES", profile.identity, capability.capability_id, len(successful))


@dataclass
class LocalResourceCoordinator:
    total_memory_bytes: int
    safety_margin_bytes: int
    maximum_concurrency: int = 1
    active: dict[str, tuple[str, int]] = field(default_factory=dict)
    warm_profile_identity: str = ""

    @property
    def admitted_memory_bytes(self) -> int:
        return sum(item[1] for item in self.active.values())

    def admit(self, work_id: str, profile_identity: str, required_memory_bytes: int) -> str:
        if work_id in self.active:
            current = self.active[work_id]
            return "REUSED" if current == (profile_identity, required_memory_bytes) else "IDENTITY_CONFLICT"
        capacity = max(0, self.total_memory_bytes - self.safety_margin_bytes)
        if len(self.active) >= self.maximum_concurrency:
            return "CONCURRENCY_LIMIT"
        if required_memory_bytes <= 0 or self.admitted_memory_bytes + required_memory_bytes > capacity:
            return "INSUFFICIENT_CAPACITY"
        if self.warm_profile_identity and self.warm_profile_identity != profile_identity:
            return "WARM_PROFILE_CONFLICT"
        self.active[work_id] = (profile_identity, required_memory_bytes)
        self.warm_profile_identity = profile_identity
        return "ADMITTED"

    def release(self, work_id: str) -> bool:
        return self.active.pop(work_id, None) is not None

    def unload_if_idle(self) -> bool:
        if self.active:
            return False
        changed = bool(self.warm_profile_identity)
        self.warm_profile_identity = ""
        return changed

    def suspend_for_pressure(self) -> tuple[str, ...]:
        affected = tuple(sorted(self.active))
        self.active.clear()
        self.warm_profile_identity = ""
        return affected
