from __future__ import annotations

import os
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterator, Mapping, Protocol

import fcntl

import yaml

from .models import DeploymentManifest, OperationResult
from .redaction import redact_text


class DeploymentHost(Protocol):
    def build(self, manifest: DeploymentManifest, *, source_root: Path, version: str, build_id: str) -> OperationResult: ...
    def start_candidate(self, manifest: DeploymentManifest, *, image_id: str, slot: str, environment: Mapping[str, str]) -> OperationResult: ...
    def candidate_health(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult: ...
    def validate_route(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult: ...
    def promote_route(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult: ...
    def route_health(self, manifest: DeploymentManifest) -> OperationResult: ...
    def restore_route(self, manifest: DeploymentManifest, *, previous_slot: str) -> OperationResult: ...
    def cleanup_candidate(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult: ...
    def stop_slot(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult: ...


@dataclass(frozen=True)
class HostSettings:
    runtime_root: Path
    caddy_container: str = "infrastructure-caddy-1"
    caddy_snippets_dir: Path | None = None
    caddy_base_url: str = "http://127.0.0.1:8081"
    health_attempts: int = 12
    health_interval_seconds: float = 1.0

    @classmethod
    def from_environment(cls, runtime_root: Path) -> "HostSettings":
        snippet_value = os.getenv("AI_BUILDER_OS_CADDY_SNIPPETS_DIR", "").strip()
        return cls(
            runtime_root=runtime_root,
            caddy_container=os.getenv("AI_BUILDER_OS_CADDY_CONTAINER", "infrastructure-caddy-1"),
            caddy_snippets_dir=Path(snippet_value).expanduser().resolve() if snippet_value else None,
            caddy_base_url=os.getenv("AI_BUILDER_OS_CADDY_BASE_URL", "http://127.0.0.1:8081").rstrip("/"),
        )


class CommandDeploymentHost:
    """Host adapter used only by an explicitly authorized deploy operation."""

    def __init__(
        self,
        settings: HostSettings,
        *,
        runner: Callable[[list[str]], subprocess.CompletedProcess[str]] | None = None,
        secret_values: tuple[str, ...] = (),
    ) -> None:
        self.settings = settings
        self.runner = runner or self._run
        self.secret_values = secret_values

    def _run(self, args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.run(args, capture_output=True, text=True, timeout=600, check=False)

    def _result(self, stage: str, result: subprocess.CompletedProcess[str], success: str) -> OperationResult:
        output = redact_text(
            "\n".join(item for item in (result.stdout, result.stderr) if item),
            secret_values=self.secret_values,
        )
        return OperationResult(result.returncode == 0, stage, success if result.returncode == 0 else f"{stage} failed.", output)

    def _slot_name(self, manifest: DeploymentManifest, slot: str) -> str:
        return f"{manifest.project_id}-{slot}"

    def _compose_path(self, manifest: DeploymentManifest, slot: str) -> Path:
        path = self.settings.runtime_root / manifest.project_id / manifest.environment / f"compose-{slot}.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def _named_volumes(volume_mounts: tuple[str, ...]) -> dict[str, dict[str, str]]:
        """Return stable top-level declarations for short-syntax named volumes."""
        declarations: dict[str, dict[str, str]] = {}
        for mount in volume_mounts:
            source, separator, _target = mount.partition(":")
            if not separator or source.startswith(("/", ".", "~")):
                continue
            declarations[source] = {"name": source}
        return declarations

    @contextmanager
    def _caddy_lock(self) -> Iterator[None]:
        path = self.settings.runtime_root / "locks" / "caddy.lock"
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def build(self, manifest: DeploymentManifest, *, source_root: Path, version: str, build_id: str) -> OperationResult:
        repository = (source_root / manifest.repository_path).resolve()
        image_id = f"ai-builder-os/{manifest.project_id}:{build_id}"
        result = self.runner(
            [
                "docker",
                "build",
                "--file",
                str(repository / manifest.dockerfile),
                "--label",
                f"ai-builder-os.version={version}",
                "--label",
                f"ai-builder-os.build-id={build_id}",
                "--tag",
                image_id,
                str(repository / manifest.build_context),
            ]
        )
        operation = self._result("BUILD", result, "Production image built.")
        return OperationResult(
            operation.ok,
            operation.stage,
            operation.summary,
            operation.detail,
            metadata={"image_id": image_id if operation.ok else ""},
        )

    def start_candidate(self, manifest: DeploymentManifest, *, image_id: str, slot: str, environment: Mapping[str, str]) -> OperationResult:
        service_name = self._slot_name(manifest, slot)
        env_path = self._compose_path(manifest, slot).with_suffix(".env")
        env_lines = [f"{name}={environment[name]}" for name in manifest.required_environment if name in environment]
        env_path.write_text("\n".join(env_lines) + ("\n" if env_lines else ""), encoding="utf-8")
        env_path.chmod(0o600)
        compose = {
            "services": {
                "application": {
                    "image": image_id,
                    "container_name": service_name,
                    "restart": manifest.restart_policy,
                    "env_file": [str(env_path)],
                    "networks": [manifest.docker_network],
                }
            },
            "networks": {manifest.docker_network: {"external": True}},
        }
        if manifest.volumes:
            compose["services"]["application"]["volumes"] = list(manifest.volumes)
            named_volumes = self._named_volumes(manifest.volumes)
            if named_volumes:
                # Explicit names prevent Compose's per-slot project prefix from
                # splitting persistent data between candidate releases.
                compose["volumes"] = named_volumes
        path = self._compose_path(manifest, slot)
        path.write_text(yaml.safe_dump(compose, sort_keys=False), encoding="utf-8")
        result = self.runner(["docker", "compose", "-p", service_name, "-f", str(path), "up", "-d"])
        return self._result("CANDIDATE", result, "Candidate started in an isolated slot.")

    def candidate_health(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        service_name = self._slot_name(manifest, slot)
        last = ""
        for _ in range(max(1, self.settings.health_attempts)):
            result = self.runner(["docker", "inspect", "--format", "{{.State.Health.Status}}", service_name])
            last = "\n".join((result.stdout, result.stderr)).strip()
            if result.returncode == 0 and result.stdout.strip() == "healthy":
                return OperationResult(True, "HEALTH_CHECK", "Candidate health check passed.", redact_text(last))
            time.sleep(max(0.0, self.settings.health_interval_seconds))
        return OperationResult(False, "HEALTH_CHECK", "Candidate health check failed.", redact_text(last))

    def _snippet(self, manifest: DeploymentManifest, slot: str) -> str:
        if manifest.route.startswith("/"):
            directive = "handle_path" if manifest.route_path_mode == "strip" else "handle"
            upstream = f"{self._slot_name(manifest, slot)}:{manifest.internal_port}"
            return (
                f"{directive} {manifest.route} {{\n\treverse_proxy {upstream}\n}}\n"
                f"{directive} {manifest.route}/* {{\n\treverse_proxy {upstream}\n}}\n"
            )
        return f"{manifest.route} {{\n\treverse_proxy {self._slot_name(manifest, slot)}:{manifest.internal_port}\n}}\n"

    def validate_route(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        snippet = self._snippet(manifest, slot)
        if not manifest.route or "{" in manifest.route or "}" in manifest.route:
            return OperationResult(False, "ROUTE_VALIDATE", "Generated route is invalid.")
        temporary = self.settings.runtime_root / manifest.project_id / manifest.environment / "candidate.Caddyfile"
        temporary.parent.mkdir(parents=True, exist_ok=True)
        temporary.write_text(snippet, encoding="utf-8")
        validation = temporary
        if manifest.route.startswith("/"):
            validation = temporary.with_name("candidate-validation.Caddyfile")
            validation.write_text(f":8080 {{\n\troute {{\n{snippet}\t}}\n}}\n", encoding="utf-8")
        result = self.runner(["docker", "run", "--rm", "-v", f"{validation}:/etc/caddy/Caddyfile:ro", "caddy:2-alpine", "caddy", "validate", "--config", "/etc/caddy/Caddyfile"])
        return self._result("ROUTE_VALIDATE", result, "Candidate Caddy route is valid.")

    def promote_route(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        directory = self.settings.caddy_snippets_dir
        if directory is None:
            return OperationResult(False, "PROMOTE", "Caddy snippets directory is not configured.")
        with self._caddy_lock():
            directory.mkdir(parents=True, exist_ok=True)
            destination = directory / f"{manifest.project_id}.caddy"
            previous = destination.read_bytes() if destination.exists() else None
            temporary = destination.with_suffix(".caddy.next")
            temporary.write_text(self._snippet(manifest, slot), encoding="utf-8")
            os.replace(temporary, destination)
            result = self.runner(["docker", "exec", self.settings.caddy_container, "caddy", "reload", "--config", "/etc/caddy/Caddyfile"])
            if result.returncode != 0:
                if previous is None:
                    destination.unlink(missing_ok=True)
                else:
                    rollback = destination.with_suffix(".caddy.rollback")
                    rollback.write_bytes(previous)
                    os.replace(rollback, destination)
                self.runner(["docker", "exec", self.settings.caddy_container, "caddy", "reload", "--config", "/etc/caddy/Caddyfile"])
            return self._result("PROMOTE", result, "Stable route promoted to candidate.")

    def route_health(self, manifest: DeploymentManifest) -> OperationResult:
        url = (
            f"{self.settings.caddy_base_url}{manifest.route}{manifest.health_endpoint}"
            if manifest.route.startswith("/")
            else f"http://{manifest.route}{manifest.health_endpoint}"
        )
        result = self.runner(["curl", "--fail", "--silent", "--show-error", "--max-time", "8", url])
        return self._result("POST_PROMOTION_HEALTH", result, "Stable route is healthy.")

    def restore_route(self, manifest: DeploymentManifest, *, previous_slot: str) -> OperationResult:
        return self.promote_route(manifest, slot=previous_slot)

    def cleanup_candidate(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        service_name = self._slot_name(manifest, slot)
        path = self._compose_path(manifest, slot)
        result = self.runner(["docker", "compose", "-p", service_name, "-f", str(path), "down", "--remove-orphans"])
        return self._result("CLEANUP", result, "Failed candidate removed.")

    def stop_slot(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        return self.cleanup_candidate(manifest, slot=slot)
