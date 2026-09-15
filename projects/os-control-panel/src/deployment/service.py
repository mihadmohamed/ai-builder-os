from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping

from .engine import DeploymentEngine
from .host import CommandDeploymentHost, HostSettings
from .manifest import load_manifest
from .models import DeploymentManifest
from .preflight import LocalHostProbe, run_preflight
from .state import DeploymentStateStore


AuthorizationValidator = Callable[[str, str, str], bool]


def default_runtime_root() -> Path:
    configured = os.getenv("AI_BUILDER_OS_DEPLOYMENT_RUNTIME_ROOT", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    repository = Path(__file__).resolve().parents[4]
    return repository / "private" / "ai-builder-os" / "runtime" / "deployments"


def configured_manifest_paths() -> tuple[Path, ...]:
    raw = os.getenv("AI_BUILDER_OS_DEPLOYMENT_MANIFESTS", "")
    return tuple(Path(item).expanduser().resolve() for item in raw.split(os.pathsep) if item.strip())


def environment_for(manifest: DeploymentManifest) -> dict[str, str]:
    return {name: os.environ[name] for name in manifest.required_environment if name in os.environ}


@dataclass(frozen=True)
class RegisteredDeployment:
    manifest_path: Path
    manifest: DeploymentManifest
    source_root: Path


class DeploymentService:
    def __init__(
        self,
        manifests: tuple[Path, ...],
        *,
        runtime_root: Path | None = None,
        authorization_validator: AuthorizationValidator | None = None,
    ) -> None:
        self.runtime_root = runtime_root or default_runtime_root()
        self.authorization_validator = authorization_validator or (lambda authorization_id, project_id, action: False)
        registrations: dict[str, RegisteredDeployment] = {}
        for path in manifests:
            manifest, _ = load_manifest(path)
            if manifest.project_id in registrations:
                raise ValueError(f"Duplicate deployment project id: {manifest.project_id}")
            registrations[manifest.project_id] = RegisteredDeployment(path, manifest, path.parent)
        self.registrations = registrations

    @classmethod
    def from_environment(cls) -> "DeploymentService":
        allowed = {
            item.strip()
            for item in os.getenv("AI_BUILDER_OS_DEPLOYMENT_AUTHORIZATION_IDS", "").split(",")
            if item.strip()
        }
        return cls(
            configured_manifest_paths(),
            authorization_validator=lambda authorization_id, project_id, action: bool(authorization_id)
            and f"{project_id}:{action}:{authorization_id}" in allowed,
        )

    def _registration(self, project_id: str) -> RegisteredDeployment:
        try:
            return self.registrations[project_id]
        except KeyError as exc:
            raise KeyError(f"Unknown deployable project: {project_id}") from exc

    def _store(self, registration: RegisteredDeployment) -> DeploymentStateStore:
        manifest = registration.manifest
        return DeploymentStateStore(self.runtime_root, manifest.project_id, manifest.environment)

    def list_projects(self) -> list[dict[str, object]]:
        return [self.project_view(project_id) for project_id in sorted(self.registrations)]

    def project_view(self, project_id: str) -> dict[str, object]:
        registration = self._registration(project_id)
        store = self._store(registration)
        snapshot = store.snapshot()
        return {
            "project": registration.manifest.to_dict(),
            "current": snapshot["current"].to_dict() if snapshot["current"] else None,
            "previous": snapshot["previous"].to_dict() if snapshot["previous"] else None,
            "last_known_good": snapshot["last_known_good"].to_dict() if snapshot["last_known_good"] else None,
            "latest": snapshot["latest"].to_dict() if snapshot["latest"] else None,
            "rollback_available": snapshot["previous"] is not None,
        }

    def history(self, project_id: str, *, limit: int = 25) -> list[dict[str, object]]:
        return self._store(self._registration(project_id)).history(limit)

    def log(self, project_id: str, reference: str) -> str:
        return self._store(self._registration(project_id)).read_log(reference)

    def preflight(
        self,
        project_id: str,
        *,
        environment: Mapping[str, str] | None = None,
        migration_authorization_id: str = "",
    ) -> dict[str, object]:
        registration = self._registration(project_id)
        return run_preflight(
            registration.manifest,
            source_root=registration.source_root,
            environment=environment or environment_for(registration.manifest),
            probe=LocalHostProbe(),
            migration_authorization_id=migration_authorization_id,
        ).to_dict()

    def _engine(self, registration: RegisteredDeployment, environment: Mapping[str, str]) -> DeploymentEngine:
        values = tuple(str(value) for value in environment.values() if value)
        return DeploymentEngine(
            manifest=registration.manifest,
            source_root=registration.source_root,
            store=self._store(registration),
            host=CommandDeploymentHost(HostSettings.from_environment(self.runtime_root), secret_values=values),
            probe=LocalHostProbe(),
        )

    def deploy(
        self,
        project_id: str,
        *,
        version: str,
        commit_sha: str,
        authorization_id: str,
        migration_authorization_id: str = "",
    ) -> dict[str, object]:
        if not self.authorization_validator(authorization_id, project_id, "deploy"):
            raise PermissionError("Deployment authorization is missing, stale, or invalid.")
        registration = self._registration(project_id)
        environment = environment_for(registration.manifest)
        return self._engine(registration, environment).deploy(
            version=version,
            commit_sha=commit_sha,
            environment=environment,
            authorization_id=authorization_id,
            migration_authorization_id=migration_authorization_id,
        ).to_dict()

    def rollback(self, project_id: str, *, authorization_id: str) -> dict[str, object]:
        if not self.authorization_validator(authorization_id, project_id, "rollback"):
            raise PermissionError("Rollback authorization is missing, stale, or invalid.")
        registration = self._registration(project_id)
        return self._engine(registration, environment_for(registration.manifest)).rollback(
            authorization_id=authorization_id,
            environment=environment_for(registration.manifest),
        ).to_dict()
