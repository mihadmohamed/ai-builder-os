from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PROJECT_ROOT.parents[1]
LABEL = "com.openai.ai-builder-os.execution-supervisor"
DEFAULT_DESTINATION = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"


def source_fingerprint() -> str:
    # Includes "run_requirement_implementation.py", "workspace.py" and
    # "control_plane" / "service.py" plus the shared contract and supervisor.
    source_root = str(PROJECT_ROOT / "src")
    if source_root not in sys.path:
        sys.path.insert(0, source_root)
    from worker_contract import source_fingerprint as fingerprint
    return fingerprint()


def validate_installation() -> dict[str, str]:
    before = source_fingerprint()
    supervisor = PROJECT_ROOT / "tools" / "execution_supervisor.py"
    if not supervisor.is_file():
        raise FileNotFoundError("Execution supervisor source is unavailable")
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{PROJECT_ROOT / 'src'}:{REPO_ROOT}"
    result = subprocess.run(
        [sys.executable, "-c", "import executor_continuity, workspace; print('ok')"],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, timeout=20, check=False,
    )
    if result.returncode != 0 or result.stdout.strip() != "ok":
        raise RuntimeError("Execution supervisor imports failed validation")
    contract = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "tools" / "run_requirement_implementation.py"), "--check-contract"],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, timeout=20, check=False,
    )
    try:
        report = json.loads(contract.stdout)
    except (ValueError, TypeError):
        report = {}
    if (contract.returncode != 0 or report.get("compatible") is not True
            or report.get("source_sha256") != before or source_fingerprint() != before):
        raise RuntimeError("Managed worker update contract failed clean-process validation")
    return {"source_sha256": before, "python": sys.executable}


def launch_agent_payload() -> dict[str, object]:
    runtime_root = Path(os.getenv("AI_BUILDER_OS_RUNTIME_ROOT", REPO_ROOT / "private" / "ai-builder-os" / "runtime"))
    environment = {
        "PYTHONPATH": f"{PROJECT_ROOT / 'src'}:{REPO_ROOT}",
        "AI_BUILDER_OS_RUNTIME_ROOT": str(runtime_root),
    }
    configured_codex = os.getenv("AI_BUILDER_OS_CODEX_PATH", "").strip()
    if configured_codex:
        environment["AI_BUILDER_OS_CODEX_PATH"] = configured_codex
    return {
        "Label": LABEL,
        "ProgramArguments": [
            sys.executable,
            str(PROJECT_ROOT / "tools" / "execution_supervisor.py"),
            "--loop",
            "--interval-seconds",
            "60",
        ],
        "WorkingDirectory": str(REPO_ROOT),
        "EnvironmentVariables": environment,
        "RunAtLoad": True,
        "KeepAlive": True,
        "ProcessType": "Background",
        "ThrottleInterval": 30,
        "StandardOutPath": "/dev/null",
        "StandardErrorPath": "/dev/null",
    }


def write_plist(destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    runtime_root = Path(os.getenv("AI_BUILDER_OS_RUNTIME_ROOT", REPO_ROOT / "private" / "ai-builder-os" / "runtime"))
    log_dir = runtime_root / "supervisor"
    log_dir.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        plistlib.dump(launch_agent_payload(), handle, sort_keys=True)
    try:
        log_dir.chmod(0o700)
        destination.chmod(0o600)
    except OSError:
        pass
    return destination


def _launchctl(*args: str) -> int:
    return subprocess.run(["launchctl", *args], check=False).returncode


def _service_is_loaded(service: str) -> bool:
    """Confirm the exact launchd label without relying on bootstrap's generic EIO."""
    return subprocess.run(
        ["launchctl", "print", service],
        check=False,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ).returncode == 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage the per-user AI Builder OS execution supervisor.")
    parser.add_argument("action", choices=("render", "validate", "install", "reload", "uninstall", "status"))
    parser.add_argument("--destination", type=Path, default=DEFAULT_DESTINATION)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    domain = f"gui/{os.getuid()}"
    service = f"{domain}/{LABEL}"
    if args.action == "render":
        plistlib.dump(launch_agent_payload(), sys.stdout.buffer, sort_keys=True)
        return 0
    if args.action == "validate":
        report = validate_installation()
        print(f"VALID source_sha256={report['source_sha256']}")
        return 0
    if args.action == "status":
        return _launchctl("print", service)
    if args.action == "uninstall":
        return _launchctl("bootout", service)
    validate_installation()
    destination = write_plist(args.destination.expanduser())
    _launchctl("bootout", service)
    bootstrap_result = _launchctl("bootstrap", domain, str(destination))
    if bootstrap_result == 0 or _service_is_loaded(service):
        return 0
    return bootstrap_result


if __name__ == "__main__":
    raise SystemExit(main())
