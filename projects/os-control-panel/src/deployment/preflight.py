from __future__ import annotations

import os
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Protocol

from .models import ContractCheck, ContractStatus, DeploymentManifest


MIN_FREE_BYTES = 5 * 1024 * 1024 * 1024


class HostProbe(Protocol):
    def host_available(self) -> bool: ...
    def docker_available(self) -> bool: ...
    def compose_available(self) -> bool: ...
    def caddy_available(self) -> bool: ...
    def disk_free_bytes(self, path: Path) -> int: ...
    def postgres_available(self) -> bool: ...
    def local_llm_available(self) -> bool: ...
    def external_dependency_available(self, url: str) -> bool: ...
    def route_available(self, hostname: str, project_id: str) -> bool: ...
    def route_management_available(self) -> bool: ...
    def backup_available(self) -> bool: ...


class LocalHostProbe:
    def _command_result(self, args: list[str]) -> subprocess.CompletedProcess[str] | None:
        try:
            return subprocess.run(args, capture_output=True, text=True, timeout=8, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None

    def _command(self, args: list[str]) -> bool:
        result = self._command_result(args)
        return result is not None and result.returncode == 0

    def _command_has_output(self, args: list[str]) -> bool:
        result = self._command_result(args)
        return result is not None and result.returncode == 0 and bool(result.stdout.strip())

    def host_available(self) -> bool:
        return True

    def docker_available(self) -> bool:
        return self._command(["docker", "info"])

    def compose_available(self) -> bool:
        return self._command(["docker", "compose", "version"])

    def caddy_available(self) -> bool:
        return self._command_has_output(["docker", "ps", "--filter", "name=caddy", "--format", "{{.Names}}"])

    def disk_free_bytes(self, path: Path) -> int:
        return shutil.disk_usage(path).free

    def postgres_available(self) -> bool:
        return self._command_has_output(["docker", "ps", "--filter", "ancestor=postgres:16-alpine", "--format", "{{.Names}}"])

    def local_llm_available(self) -> bool:
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=3) as response:
                return response.status == 200
        except (OSError, urllib.error.URLError):
            return False

    def external_dependency_available(self, url: str) -> bool:
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            return False
        request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ai-builder-os-preflight/1"})
        try:
            with urllib.request.urlopen(request, timeout=4) as response:
                return response.status < 500
        except urllib.error.HTTPError as exc:
            return exc.code < 500
        except (OSError, urllib.error.URLError, ValueError):
            return False

    def route_available(self, hostname: str, project_id: str) -> bool:
        configured = os.getenv("AI_BUILDER_OS_CADDY_SNIPPETS_DIR", "").strip()
        if not configured:
            return False
        directory = Path(configured).expanduser().resolve()
        if not directory.is_dir():
            return False
        expected = (
            (
                f"handle_path {hostname} {{",
                f"handle_path {hostname}/* {{",
                f"handle {hostname} {{",
                f"handle {hostname}/* {{",
            )
            if hostname.startswith("/")
            else (f"{hostname} {{",)
        )
        for path in directory.glob("*.caddy"):
            if path.name == f"{project_id}.caddy":
                continue
            try:
                if any(value in path.read_text(encoding="utf-8") for value in expected):
                    return False
            except OSError:
                return False
        return True

    def route_management_available(self) -> bool:
        configured = os.getenv("AI_BUILDER_OS_CADDY_SNIPPETS_DIR", "").strip()
        if not configured:
            return False
        directory = Path(configured).expanduser().resolve()
        return directory.is_dir() and os.access(directory, os.W_OK)

    def backup_available(self) -> bool:
        configured = os.getenv("AI_BUILDER_OS_BACKUP_STATUS_PATH", "").strip()
        if not configured:
            return False
        return Path(configured).expanduser().resolve().exists()


@dataclass(frozen=True)
class PreflightReport:
    ok: bool
    checks: tuple[ContractCheck, ...]
    status: str = "READY"

    def to_dict(self) -> dict[str, object]:
        return {"ok": self.ok, "status": self.status, "checks": [item.to_dict() for item in self.checks]}


def _result(key: str, label: str, passed: bool | None, success: str, failure: str, next_action: str = "") -> ContractCheck:
    status = ContractStatus.NOT_APPLICABLE if passed is None else ContractStatus.PASS if passed else ContractStatus.FAIL
    detail = "Not applicable." if passed is None else success if passed else failure
    return ContractCheck(key, label, status, detail, next_action if passed is False else "")


def run_preflight(
    manifest: DeploymentManifest,
    *,
    source_root: Path,
    environment: Mapping[str, str] | None = None,
    probe: HostProbe | None = None,
    migration_authorization_id: str = "",
) -> PreflightReport:
    runtime_environment = environment if environment is not None else os.environ
    host = probe or LocalHostProbe()
    repository = (source_root / manifest.repository_path).resolve()
    root = source_root.resolve()
    source_valid = repository == root or root in repository.parents
    dockerfile = repository / manifest.dockerfile
    missing = [name for name in manifest.required_environment if not str(runtime_environment.get(name, "")).strip()]
    risky_migration = manifest.migration_risk in {"high", "destructive", "non_backward_compatible"}
    unavailable_external: list[str] = []
    for dependency in manifest.external_dependencies:
        if any(not str(runtime_environment.get(name, "")).strip() for name in dependency.required_environment):
            unavailable_external.append(dependency.dependency_id)
            continue
        url = (
            str(runtime_environment.get(dependency.url_environment, "")).strip()
            if dependency.url_environment
            else dependency.health_url
        )
        if not url or not host.external_dependency_available(url):
            unavailable_external.append(dependency.dependency_id)

    checks = (
        _result("PF1", "Target host", host.host_available(), "Target host is available.", "Target host is unavailable.", "Restore host availability."),
        _result("PF2", "Docker", host.docker_available(), "Docker daemon is available.", "Docker daemon is unavailable.", "Start Docker Desktop or the configured daemon."),
        _result("PF3", "Docker Compose", host.compose_available(), "Docker Compose is available.", "Docker Compose is unavailable.", "Install or restore Docker Compose."),
        _result("PF4", "Caddy", host.caddy_available(), "Shared Caddy service is available.", "Shared Caddy service is unavailable.", "Restore the shared Caddy service."),
        _result("PF5", "Disk capacity", host.disk_free_bytes(source_root) >= MIN_FREE_BYTES, "At least 5 GiB is available.", "Less than 5 GiB is available.", "Free disk space before deploying."),
        _result("PF6", "Project source", source_valid and repository.exists() and dockerfile.is_file(), "Project source and Dockerfile are available.", "Project source or Dockerfile is unavailable.", "Restore the repository source and Dockerfile."),
        _result("PF7", "Environment", not missing, "All required environment variables are present.", f"Missing required variables: {', '.join(missing)}", "Provide missing values outside source control."),
        _result("PF8", "Route", host.route_available(manifest.route, manifest.project_id), "Stable route is available.", "Stable route conflicts with another deployment or route inventory is unavailable.", "Configure the Caddy snippet directory or choose a unique private route."),
        _result("PF9", "PostgreSQL", host.postgres_available() if manifest.postgres else None, "Shared PostgreSQL is available.", "Shared PostgreSQL is unavailable.", "Restore PostgreSQL before deploying."),
        _result("PF10", "Local LLM", host.local_llm_available() if manifest.local_llm else None, "Local LLM provider is available.", "Local LLM provider is unavailable.", "Restore Ollama/provider availability."),
        _result("PF11", "Persistent backup", host.backup_available() if manifest.backup_required else None, "Backup evidence is available.", "Backup evidence is unavailable.", "Configure AI_BUILDER_OS_BACKUP_STATUS_PATH after verifying a recent recoverable backup."),
        _result("PF12", "Migration safety", (not risky_migration) or bool(migration_authorization_id), "Migration is rollback-compatible or exactly authorized.", "High-risk migration requires exact approval.", "Obtain migration approval with a backup and recovery plan."),
        _result("PF13", "Route management", host.route_management_available(), "Caddy route management is configured.", "Caddy route management is unavailable.", "Configure a writable AI_BUILDER_OS_CADDY_SNIPPETS_DIR included by the shared Caddyfile."),
        _result("PF14", "External dependencies", not unavailable_external if manifest.external_dependencies else None, "Declared external dependencies are reachable.", f"Unavailable external dependencies: {', '.join(unavailable_external)}", "Restore the declared HTTPS providers or correct their private runtime configuration."),
    )
    ok = all(item.status != ContractStatus.FAIL for item in checks)
    return PreflightReport(ok=ok, checks=checks, status="READY" if ok else "DEPLOYMENT_BLOCKED")
