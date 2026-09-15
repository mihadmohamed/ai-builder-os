from __future__ import annotations

import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import yaml

from .models import ContractCheck, ContractStatus, DeploymentManifest, ExternalDependency


SCHEMA_VERSION = "2026-09-09.deployment.v1"
PROJECT_ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
ROUTE_PATTERN = re.compile(r"^[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$")
ROUTE_PATH_PATTERN = re.compile(r"^/[a-z0-9]+(?:[/-][a-z0-9]+)*$")
ENVIRONMENT_NAME_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")


class ManifestError(ValueError):
    def __init__(self, message: str, checks: tuple[ContractCheck, ...] = ()) -> None:
        super().__init__(message)
        self.checks = checks


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, dict) else {}


def _strings(value: Any) -> tuple[str, ...]:
    if not isinstance(value, list):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


def _external_dependencies(value: Any) -> tuple[tuple[ExternalDependency, ...], bool]:
    if value is None:
        return (), True
    if not isinstance(value, list):
        return (), False
    dependencies: list[ExternalDependency] = []
    valid = True
    seen: set[str] = set()
    for raw in value:
        item = _mapping(raw)
        dependency_id = str(item.get("id", "")).strip()
        kind = str(item.get("kind", "https")).strip().lower()
        required_environment = _strings(item.get("required_environment"))
        url_environment = str(item.get("url_environment", "")).strip()
        health_url = str(item.get("health_url", "")).strip()
        parsed = urlsplit(health_url) if health_url else None
        item_valid = bool(
            PROJECT_ID_PATTERN.fullmatch(dependency_id)
            and dependency_id not in seen
            and kind == "https"
            and (url_environment or health_url)
            and all(ENVIRONMENT_NAME_PATTERN.fullmatch(name) for name in required_environment)
            and (not url_environment or ENVIRONMENT_NAME_PATTERN.fullmatch(url_environment))
            and (
                not parsed
                or (
                    parsed.scheme == "https"
                    and bool(parsed.hostname)
                    and parsed.username is None
                    and parsed.password is None
                    and not parsed.fragment
                )
            )
        )
        valid = valid and item_valid
        if item_valid:
            seen.add(dependency_id)
            dependencies.append(
                ExternalDependency(
                    dependency_id=dependency_id,
                    kind=kind,
                    required_environment=required_environment,
                    url_environment=url_environment,
                    health_url=health_url,
                    persistent=bool(item.get("persistent", False)),
                )
            )
    return tuple(dependencies), valid


def _check(
    key: str,
    label: str,
    passed: bool | None,
    success: str,
    failure: str,
    next_action: str = "",
) -> ContractCheck:
    status = (
        ContractStatus.NOT_APPLICABLE
        if passed is None
        else ContractStatus.PASS
        if passed
        else ContractStatus.FAIL
    )
    detail = "Not applicable." if passed is None else success if passed else failure
    return ContractCheck(key, label, status, detail, next_action if passed is False else "")


def validate_manifest(payload: dict[str, Any]) -> tuple[DeploymentManifest | None, tuple[ContractCheck, ...]]:
    identity = _mapping(payload.get("project"))
    build = _mapping(payload.get("build"))
    service = _mapping(payload.get("service"))
    environment = _mapping(payload.get("environment"))
    persistence = _mapping(payload.get("persistence"))
    dependencies = _mapping(payload.get("dependencies"))
    routing = _mapping(payload.get("routing"))
    migrations = _mapping(payload.get("migrations"))
    version = _mapping(payload.get("version"))

    project_id = str(identity.get("id", "")).strip()
    application_name = str(identity.get("application_name", "")).strip()
    environment_name = str(environment.get("name", "")).strip()
    service_name = str(service.get("name", "")).strip()
    repository_path = str(identity.get("repository_path", ".")).strip() or "."
    dockerfile = str(build.get("dockerfile", "")).strip()
    build_context = str(build.get("context", ".")).strip() or "."
    port_value = service.get("internal_port", 0)
    internal_port = int(port_value) if isinstance(port_value, int) or str(port_value).isdigit() else 0
    health_endpoint = str(service.get("health_endpoint", "")).strip()
    restart_policy = str(service.get("restart", "")).strip()
    route = str(routing.get("path") or routing.get("hostname", "")).strip().lower()
    required_environment = _strings(environment.get("required"))
    persistent_data = bool(persistence.get("enabled", False))
    volumes = _strings(persistence.get("volumes"))
    postgres = bool(dependencies.get("postgres", False))
    local_llm = bool(dependencies.get("local_llm", False))
    external_dependencies, external_dependencies_valid = _external_dependencies(dependencies.get("external"))
    external_persistence = any(item.persistent for item in external_dependencies)
    required_environment = tuple(
        dict.fromkeys(
            (*required_environment, *(name for item in external_dependencies for name in item.required_environment))
        )
    )
    backup_required = bool(persistence.get("backup_required", persistent_data))
    migration_risk = str(migrations.get("risk", "none")).strip().lower()
    version_source = str(version.get("source", "git")).strip().lower()
    docker_network = str(service.get("network", "app-host")).strip() or "app-host"
    route_path_mode = str(routing.get("path_mode", "strip")).strip().lower()

    identity_valid = bool(
        PROJECT_ID_PATTERN.fullmatch(project_id)
        and application_name
        and environment_name
        and service_name
    )
    build_valid = bool(dockerfile and build.get("type", "docker") == "docker")
    descriptor_valid = bool(internal_port in range(1, 65536) and service_name)
    environment_valid = isinstance(environment.get("required", []), list)
    health_valid = health_endpoint.startswith("/") and len(health_endpoint) > 1
    persistence_valid = not persistent_data or bool(volumes or postgres or external_persistence)
    database_valid: bool | None = (
        False
        if not external_dependencies_valid or (persistent_data and not (volumes or postgres or external_persistence))
        else True
        if postgres or external_persistence
        else None
    )
    routing_valid = bool(
        routing.get("enabled", True)
        and (ROUTE_PATTERN.fullmatch(route) or ROUTE_PATH_PATTERN.fullmatch(route))
        and route_path_mode in {"strip", "preserve"}
    )
    restart_valid = restart_policy in {"always", "unless-stopped", "on-failure"}
    version_valid = version_source in {"git", "build_id", "release"}

    checks = (
        _check("DC1", "Project identity", identity_valid, "Stable project identity is defined.", "Project id, application name, environment, and service name are required.", "Complete project identity fields."),
        _check("DC2", "Production build", build_valid, "Docker production build is defined.", "A Docker production build and Dockerfile are required.", "Add build.type=docker and build.dockerfile."),
        _check("DC3", "Deployment descriptor", descriptor_valid, "Service and internal port are valid.", "Service name and a valid internal port are required.", "Declare service.name and service.internal_port."),
        _check("DC4", "Environment configuration", environment_valid, "Required environment variable names are declared.", "environment.required must be a list of variable names.", "Document required environment variables without values."),
        _check("DC5", "Health check", health_valid, "HTTP health endpoint is defined.", "A path such as /health or /healthz is required.", "Expose a production health endpoint."),
        _check("DC6", "Persistent data", persistence_valid, "Persistence declaration is complete.", "Persistent projects must declare volumes or shared PostgreSQL.", "Declare persistent volumes or PostgreSQL."),
        _check("DC7", "Database and external dependencies", database_valid, "Persistence and dependency ownership are explicitly declared.", "External dependency or persistent-data declaration is invalid.", "Declare valid HTTPS dependencies and mark externally owned persistence explicitly."),
        _check("DC8", "Routing", routing_valid, "Stable private route is valid.", "A valid private hostname or path is required.", "Declare routing.hostname or routing.path."),
        _check("DC9", "Restart behaviour", restart_valid, "Production restart policy is valid.", "Use always, unless-stopped, or on-failure.", "Set service.restart."),
        _check("DC10", "Version identity", version_valid, "Version identity source is defined.", "Version source must be git, build_id, or release.", "Declare version.source."),
    )
    if any(item.status == ContractStatus.FAIL for item in checks):
        return None, checks
    return (
        DeploymentManifest(
            schema_version=str(payload.get("schema_version", SCHEMA_VERSION)),
            project_id=project_id,
            application_name=application_name,
            environment=environment_name,
            service_name=service_name,
            repository_path=repository_path,
            dockerfile=dockerfile,
            build_context=build_context,
            internal_port=internal_port,
            health_endpoint=health_endpoint,
            restart_policy=restart_policy,
            route=route,
            required_environment=required_environment,
            persistent_data=persistent_data,
            volumes=volumes,
            postgres=postgres,
            local_llm=local_llm,
            external_dependencies=external_dependencies,
            backup_required=backup_required,
            migration_risk=migration_risk,
            version_source=version_source,
            docker_network=docker_network,
            route_path_mode=route_path_mode,
        ),
        checks,
    )


def load_manifest(path: Path) -> tuple[DeploymentManifest, tuple[ContractCheck, ...]]:
    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as exc:
        raise ManifestError(f"Unable to read deployment manifest: {exc}") from exc
    if not isinstance(payload, dict):
        raise ManifestError("Deployment manifest must be a YAML mapping.")
    manifest, checks = validate_manifest(payload)
    if manifest is None:
        raise ManifestError("Deployment contract validation failed.", checks)
    if manifest.schema_version != SCHEMA_VERSION:
        check = ContractCheck(
            "SCHEMA",
            "Schema version",
            ContractStatus.FAIL,
            f"Unsupported schema_version: {manifest.schema_version}",
            f"Use {SCHEMA_VERSION}.",
        )
        raise ManifestError(check.detail, checks + (check,))
    for relative in (manifest.repository_path, manifest.dockerfile, manifest.build_context):
        candidate = Path(relative)
        if candidate.is_absolute() or ".." in candidate.parts:
            raise ManifestError("Manifest paths must be repository-relative and cannot escape the project.")
    return manifest, checks
