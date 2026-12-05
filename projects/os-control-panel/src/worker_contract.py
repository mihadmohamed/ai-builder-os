"""Versioned startup compatibility, derived from the actual producer/consumer."""
from __future__ import annotations

import ast
from dataclasses import fields
import hashlib
import inspect
from pathlib import Path

CONTRACT_VERSION = "r139-worker-update-v1"
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_FILES = (
    "src/worker_contract.py", "src/workspace.py", "src/executor_continuity.py",
    "src/control_plane/service.py", "src/control_plane/storage.py",
    "tools/run_requirement_implementation.py", "tools/execution_supervisor.py",
    "tools/manage_execution_supervisor.py",
)


class WorkerContractError(RuntimeError):
    pass


def source_fingerprint(root: Path = PROJECT_ROOT) -> str:
    digest = hashlib.sha256()
    for name in SOURCE_FILES:
        digest.update(name.encode())
        digest.update(hashlib.sha256((root / name).read_bytes()).digest())
    return digest.hexdigest()


def verify_source(expected: str, *, current: str | None = None) -> None:
    if not expected or expected != (current or source_fingerprint()):
        raise WorkerContractError("Managed worker source changed; compatible reload is required.")


def validate_update_contract(updater, run_type, *, producer: str | None = None) -> dict:
    """Check every literal updater call, not a second hand-maintained field list."""
    if producer is None:
        producer = (PROJECT_ROOT / "tools/run_requirement_implementation.py").read_text()
    signature = inspect.signature(updater)
    names = set(signature.parameters)
    calls = [node for node in ast.walk(ast.parse(producer))
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
             and node.func.id == "update_implementation_run"]
    controls = {"run_id", "event", "expected_attempt_id", "expected_statuses",
                "expected_launch_states", "clear_worker_pid"}
    persisted = {field.name for field in fields(run_type)}
    for call in calls:
        keywords = {keyword.arg for keyword in call.keywords}
        if None in keywords or not keywords <= names or not (keywords - controls) <= persisted:
            raise WorkerContractError("Managed worker update contract is incompatible.")
        try:
            signature.bind(*[object() for _ in call.args], **{key: object() for key in keywords})
        except TypeError as exc:
            raise WorkerContractError("Managed worker required update fields are incompatible.") from None
    # These fields caused the production regression; both persistence and the
    # signature must support them even if a producer edit accidentally drops a call.
    required = {"managed_model", "managed_model_selection_reason", "startup_evidence"}
    if not calls or not required <= names & persisted:
        raise WorkerContractError("Managed worker update contract is incomplete.")
    return {"contract_version": CONTRACT_VERSION, "producer_calls": len(calls), "compatible": True}


def check_contract() -> dict:
    from workspace import ImplementationRun, update_implementation_run
    return validate_update_contract(update_implementation_run, ImplementationRun)
