from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import threading
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import fcntl

from tools.project_registry import resolve_project


REPO_ROOT = Path(__file__).resolve().parents[4]


@dataclass
class _ProcessProjectLock:
    """Process-local ownership layered over the cross-process file lock.

    ``flock`` remains the authority between processes.  The reentrant mutex
    serializes threads in this process, while ``depth`` lets the owning thread
    compose helpers that use the same project transaction without opening and
    blocking on a second file description.
    """

    mutex: threading.RLock = field(default_factory=threading.RLock)
    depth: int = 0
    owner_thread_id: int | None = None


_PROJECT_LOCKS_GUARD = threading.Lock()
_PROJECT_LOCKS: dict[str, _ProcessProjectLock] = {}


def _reset_process_project_locks() -> None:
    """Discard inherited process-local ownership after ``fork``.

    A child must always acquire its own file description and ``flock``.  It
    must never interpret the parent's inherited nesting state as ownership.
    """

    global _PROJECT_LOCKS_GUARD, _PROJECT_LOCKS
    _PROJECT_LOCKS_GUARD = threading.Lock()
    _PROJECT_LOCKS = {}


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_process_project_locks)


def _process_project_lock(lock_path: Path) -> _ProcessProjectLock:
    identity = str(lock_path.resolve())
    with _PROJECT_LOCKS_GUARD:
        return _PROJECT_LOCKS.setdefault(identity, _ProcessProjectLock())


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def project_path(project_name: str) -> Path:
    return resolve_project(project_name).workspace_path


def project_id(project_name: str) -> str:
    return resolve_project(project_name).project_id


def runtime_root() -> Path:
    configured = os.getenv("AI_BUILDER_OS_RUNTIME_ROOT", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    home = os.getenv("AI_BUILDER_OS_HOME", "").strip()
    base = Path(home).expanduser().resolve() if home else REPO_ROOT / "private" / "ai-builder-os"
    return base / "runtime"


def control_data_dir(project_name: str) -> Path:
    location = resolve_project(project_name)
    path = runtime_root() / "projects" / location.project_id / "data" / "control_plane"
    legacy = runtime_root() / "projects" / location.name / "data" / "control_plane"
    if not path.exists() and legacy.exists() and legacy != path:
        shutil.copytree(legacy, path, dirs_exist_ok=True)
    repository_legacy = location.workspace_path / "data" / "control_plane"
    if not path.exists() and repository_legacy.exists():
        shutil.copytree(repository_legacy, path, dirs_exist_ok=True)
    path.mkdir(parents=True, exist_ok=True)
    return path


def pre_project_data_dir() -> Path:
    path = runtime_root() / "pre_projects"
    path.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def project_lock(project_name: str) -> Iterator[None]:
    """Hold the project transaction lock, safely composing same-thread calls.

    Only the outermost call opens and acquires the file lock.  Other threads in
    this process wait on the per-project reentrant mutex; other processes wait
    on ``flock``.  The outermost exit releases both layers exactly once.
    """

    lock_path = control_data_dir(project_name) / "controller.lock"
    process_lock = _process_project_lock(lock_path)
    with process_lock.mutex:
        thread_id = threading.get_ident()
        if process_lock.depth:
            if process_lock.owner_thread_id != thread_id:
                raise RuntimeError("Project lock ownership is inconsistent")
            process_lock.depth += 1
            try:
                yield
            finally:
                process_lock.depth -= 1
            return

        with lock_path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            process_lock.owner_thread_id = thread_id
            process_lock.depth = 1
            try:
                yield
            finally:
                process_lock.depth = 0
                process_lock.owner_thread_id = None
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def atomic_write_json(path: Path, payload: Any) -> None:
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


def atomic_write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(value)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def append_history_locked(project_name: str, event: dict[str, Any]) -> dict[str, Any]:
    """Append one event while the caller already holds the project lock."""
    path = project_path(project_name) / "product" / "history.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = {"recorded_at": utc_now(), **event}
    line = json.dumps(normalized, sort_keys=True, separators=(",", ":")) + "\n"
    idempotency_key = str(event.get("idempotency_key", ""))
    existing_text = path.read_text(encoding="utf-8") if path.exists() else ""
    if idempotency_key and existing_text:
        for existing_line in reversed(existing_text.splitlines()):
            existing = json.loads(existing_line)
            if existing.get("idempotency_key") == idempotency_key:
                return existing
    # Replace the complete JSONL file atomically so a failed write cannot leave a
    # torn final line that prevents deterministic transaction recovery.
    atomic_write_text(path, existing_text + line)
    return normalized


def append_history(project_name: str, event: dict[str, Any]) -> dict[str, Any]:
    with project_lock(project_name):
        return append_history_locked(project_name, event)


def read_history(project_name: str, *, limit: int | None = 50) -> list[dict[str, Any]]:
    path = project_path(project_name) / "product" / "history.jsonl"
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    selected = lines if limit is None else lines[-max(0, limit) :]
    return [json.loads(line) for line in selected if line.strip()]


def sha256_file(path: Path) -> str:
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()
