from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import StrEnum
from typing import Any


class ContractStatus(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class DeploymentStatus(StrEnum):
    NOT_DEPLOYED = "NOT_DEPLOYED"
    PREFLIGHT = "PREFLIGHT"
    DEPLOYMENT_BLOCKED = "DEPLOYMENT_BLOCKED"
    BUILDING = "BUILDING"
    BUILD_FAILED = "BUILD_FAILED"
    DEPLOYING = "DEPLOYING"
    HEALTH_CHECKING = "HEALTH_CHECKING"
    DEPLOYED = "DEPLOYED"
    DEPLOYMENT_FAILED = "DEPLOYMENT_FAILED"
    ROLLING_BACK = "ROLLING_BACK"
    ROLLBACK_SUCCEEDED = "ROLLBACK_SUCCEEDED"
    ROLLBACK_FAILED = "ROLLBACK_FAILED"


class HealthStatus(StrEnum):
    UNKNOWN = "UNKNOWN"
    HEALTHY = "HEALTHY"
    UNHEALTHY = "UNHEALTHY"


@dataclass(frozen=True)
class ContractCheck:
    key: str
    label: str
    status: ContractStatus
    detail: str
    next_action: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ExternalDependency:
    dependency_id: str
    kind: str
    required_environment: tuple[str, ...] = ()
    url_environment: str = ""
    health_url: str = ""
    persistent: bool = False


@dataclass(frozen=True)
class DeploymentManifest:
    schema_version: str
    project_id: str
    application_name: str
    environment: str
    service_name: str
    repository_path: str
    dockerfile: str
    build_context: str
    internal_port: int
    health_endpoint: str
    restart_policy: str
    route: str
    required_environment: tuple[str, ...] = ()
    persistent_data: bool = False
    volumes: tuple[str, ...] = ()
    postgres: bool = False
    local_llm: bool = False
    external_dependencies: tuple[ExternalDependency, ...] = ()
    backup_required: bool = False
    migration_risk: str = "none"
    version_source: str = "git"
    docker_network: str = "app-host"
    route_path_mode: str = "strip"

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        for key in ("required_environment", "volumes", "external_dependencies"):
            payload[key] = list(payload[key])
        return payload


@dataclass(frozen=True)
class DeploymentRecord:
    project_id: str
    environment: str
    deployment_id: str
    version: str
    commit_sha: str
    build_id: str
    image_id: str
    status: DeploymentStatus
    started_at: str
    completed_at: str = ""
    health_status: HealthStatus = HealthStatus.UNKNOWN
    route: str = ""
    previous_deployment_id: str = ""
    rollback_status: str = ""
    live_affected: bool = False
    failure_stage: str = ""
    failure_summary: str = ""
    next_action: str = ""
    log_refs: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "DeploymentRecord":
        normalized = dict(payload)
        normalized["status"] = DeploymentStatus(str(payload.get("status", "NOT_DEPLOYED")))
        normalized["health_status"] = HealthStatus(str(payload.get("health_status", "UNKNOWN")))
        normalized["log_refs"] = {
            str(key): str(value) for key, value in dict(payload.get("log_refs", {})).items()
        }
        return cls(**normalized)


@dataclass(frozen=True)
class OperationResult:
    ok: bool
    stage: str
    summary: str
    detail: str = ""
    log_ref: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DeploymentSummary:
    ok: bool
    status: DeploymentStatus
    deployment: DeploymentRecord | None
    checks: tuple[ContractCheck, ...] = ()
    live_affected: bool = False
    rollback_status: str = ""
    summary: str = ""
    next_action: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "status": self.status,
            "deployment": self.deployment.to_dict() if self.deployment else None,
            "checks": [item.to_dict() for item in self.checks],
            "live_affected": self.live_affected,
            "rollback_status": self.rollback_status,
            "summary": self.summary,
            "next_action": self.next_action,
        }
