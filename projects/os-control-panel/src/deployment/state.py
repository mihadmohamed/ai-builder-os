from __future__ import annotations

import json
import os
import tempfile
import uuid
from contextlib import contextmanager
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import fcntl

from .models import DeploymentRecord, DeploymentStatus, HealthStatus


ALLOWED_TRANSITIONS: dict[DeploymentStatus, set[DeploymentStatus]] = {
    DeploymentStatus.NOT_DEPLOYED: {DeploymentStatus.PREFLIGHT},
    DeploymentStatus.PREFLIGHT: {DeploymentStatus.DEPLOYMENT_BLOCKED, DeploymentStatus.BUILDING},
    DeploymentStatus.DEPLOYMENT_BLOCKED: set(),
    DeploymentStatus.BUILDING: {DeploymentStatus.BUILD_FAILED, DeploymentStatus.DEPLOYING},
    DeploymentStatus.BUILD_FAILED: set(),
    DeploymentStatus.DEPLOYING: {DeploymentStatus.HEALTH_CHECKING, DeploymentStatus.DEPLOYMENT_FAILED},
    DeploymentStatus.HEALTH_CHECKING: {DeploymentStatus.DEPLOYMENT_FAILED, DeploymentStatus.DEPLOYED, DeploymentStatus.ROLLING_BACK},
    DeploymentStatus.DEPLOYED: {DeploymentStatus.ROLLING_BACK},
    DeploymentStatus.DEPLOYMENT_FAILED: {DeploymentStatus.ROLLING_BACK},
    DeploymentStatus.ROLLING_BACK: {DeploymentStatus.ROLLBACK_SUCCEEDED, DeploymentStatus.ROLLBACK_FAILED},
    DeploymentStatus.ROLLBACK_SUCCEEDED: set(),
    DeploymentStatus.ROLLBACK_FAILED: set(),
}


class InvalidStateTransition(ValueError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


class DeploymentStateStore:
    def __init__(self, root: Path, project_id: str, environment: str) -> None:
        safe_environment = environment.replace("/", "-")
        self.root = root / project_id / safe_environment
        self.root.mkdir(parents=True, exist_ok=True)
        self.state_path = self.root / "deployment-state.json"
        self.history_path = self.root / "deployment-history.jsonl"
        self.lock_path = self.root / "deployment.lock"

    @contextmanager
    def lock(self) -> Iterator[None]:
        with self.lock_path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _state(self) -> dict[str, object]:
        if not self.state_path.exists():
            return {"current": None, "previous": None, "last_known_good": None, "latest": None}
        payload = json.loads(self.state_path.read_text(encoding="utf-8"))
        return payload if isinstance(payload, dict) else {}

    def snapshot(self) -> dict[str, DeploymentRecord | None]:
        state = self._state()
        result: dict[str, DeploymentRecord | None] = {}
        for key in ("current", "previous", "last_known_good", "latest"):
            value = state.get(key)
            result[key] = DeploymentRecord.from_dict(value) if isinstance(value, dict) else None
        return result

    def current(self) -> DeploymentRecord | None:
        return self.snapshot()["current"]

    def begin(self, *, version: str, commit_sha: str, build_id: str, route: str) -> DeploymentRecord:
        current = self.current()
        record = DeploymentRecord(
            project_id=self.root.parent.name,
            environment=self.root.name,
            deployment_id=str(uuid.uuid4()),
            version=version,
            commit_sha=commit_sha,
            build_id=build_id,
            image_id="",
            status=DeploymentStatus.PREFLIGHT,
            started_at=utc_now(),
            route=route,
            previous_deployment_id=current.deployment_id if current else "",
        )
        with self.lock():
            state = self._state()
            state["latest"] = record.to_dict()
            _atomic_json(self.state_path, state)
            self._append(record, "deployment_started")
        return record

    def transition(self, record: DeploymentRecord, status: DeploymentStatus, **changes: object) -> DeploymentRecord:
        if status not in ALLOWED_TRANSITIONS.get(record.status, set()):
            raise InvalidStateTransition(f"{record.status} cannot transition to {status}")
        terminal = status in {
            DeploymentStatus.DEPLOYMENT_BLOCKED,
            DeploymentStatus.BUILD_FAILED,
            DeploymentStatus.DEPLOYMENT_FAILED,
            DeploymentStatus.DEPLOYED,
            DeploymentStatus.ROLLBACK_SUCCEEDED,
            DeploymentStatus.ROLLBACK_FAILED,
        }
        updated = replace(
            record,
            status=status,
            completed_at=utc_now() if terminal else str(changes.pop("completed_at", record.completed_at)),
            **changes,
        )
        with self.lock():
            state = self._state()
            latest = state.get("latest")
            if isinstance(latest, dict) and latest.get("deployment_id") not in {"", updated.deployment_id}:
                raise InvalidStateTransition("Stale deployment attempt cannot overwrite current state.")
            state["latest"] = updated.to_dict()
            _atomic_json(self.state_path, state)
            self._append(updated, "deployment_transition")
        return updated

    def promote(self, record: DeploymentRecord) -> None:
        if record.status != DeploymentStatus.DEPLOYED or record.health_status != HealthStatus.HEALTHY:
            raise InvalidStateTransition("Only a healthy deployed release can become last known good.")
        with self.lock():
            state = self._state()
            current = state.get("current")
            state["previous"] = current
            state["current"] = record.to_dict()
            state["last_known_good"] = record.to_dict()
            state["latest"] = record.to_dict()
            _atomic_json(self.state_path, state)
            self._append(record, "deployment_promoted")

    def restore_previous(self, rollback_record: DeploymentRecord) -> DeploymentRecord | None:
        with self.lock():
            state = self._state()
            previous = state.get("previous")
            if not isinstance(previous, dict):
                return None
            restored = DeploymentRecord.from_dict(previous)
            displaced = state.get("current")
            state["current"] = restored.to_dict()
            state["previous"] = displaced if isinstance(displaced, dict) else None
            state["last_known_good"] = restored.to_dict()
            state["latest"] = rollback_record.to_dict()
            _atomic_json(self.state_path, state)
            self._append(rollback_record, "deployment_rollback_restored")
            return restored

    def history(self, limit: int = 50) -> list[dict[str, object]]:
        if not self.history_path.exists():
            return []
        lines = self.history_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in lines[-max(0, limit) :] if line.strip()]

    def write_log(self, deployment_id: str, kind: str, value: str, *, limit: int = 32_000) -> str:
        safe_kind = "".join(character for character in kind.lower() if character.isalnum() or character in {"-", "_"})
        if not safe_kind:
            raise ValueError("Log kind is required.")
        directory = self.root / "logs" / deployment_id
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / f"{safe_kind}.log"
        bounded = value[-max(0, limit) :] if limit else ""
        path.write_text(bounded, encoding="utf-8")
        return str(path.relative_to(self.root))

    def read_log(self, reference: str, *, limit: int = 32_000) -> str:
        candidate = (self.root / reference).resolve()
        root = self.root.resolve()
        if root not in candidate.parents or not candidate.is_file():
            raise ValueError("Log reference is outside the deployment state boundary.")
        return candidate.read_text(encoding="utf-8")[-max(0, limit) :]

    def _append(self, record: DeploymentRecord, event: str) -> None:
        payload = {"event": event, "recorded_at": utc_now(), "deployment": record.to_dict()}
        with self.history_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
