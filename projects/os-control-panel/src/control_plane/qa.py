"""Project-locked, immutable QA evidence. Public projections never contain runner output."""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .storage import atomic_write_json, control_data_dir, project_lock

IDENTITY = re.compile(r"^[A-Za-z0-9_.:-]{1,300}$")
HEX = re.compile(r"^[a-f0-9]{64}$")


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def source_digest(root: Path) -> str:
    files = []
    suffixes = {".py", ".json", ".toml", ".txt", ".tsx", ".ts", ".css", ".mjs", ".html", ".md", ".sh", ".yml", ".yaml"}
    for folder in (root / "src", root / "tools", root / "tests", root / "deployment", root / "deployment-console",
                   root.parents[1] / "tools", root.parent / "learning-agent" / "src"):
        if folder.exists():
            for path in sorted(folder.rglob("*")):
                if (path.is_file() and path.suffix in suffixes
                        and not {"node_modules", "__pycache__", "dist", "build"}.intersection(path.parts)):
                    files.append((str(path.relative_to(root.parents[1])), hashlib.sha256(path.read_bytes()).hexdigest()))
    return digest(files)


def validate_report(report: dict) -> None:
    if set(report) != {"version", "scope", "source_sha256", "observed_at", "order", "seed", "completed", "outcomes", "diagnostic"}:
        raise ValueError("Invalid QA report fields")
    if report["version"] != 1 or not HEX.fullmatch(report["source_sha256"]):
        raise ValueError("Invalid QA source")
    if datetime.fromisoformat(report["observed_at"]).tzinfo is None or report["scope"] not in ("full", "focused"):
        raise ValueError("Invalid QA time or scope")
    if report["order"] not in ("stable", "shuffled") or type(report["seed"]) is not int or type(report["completed"]) is not bool:
        raise ValueError("Invalid QA execution metadata")
    if report["diagnostic"] not in ("", "TIMEOUT", "CHILD_EXIT", "INVALID_RESULT"):
        raise ValueError("Invalid QA diagnostic")
    ids = set()
    for item in report["outcomes"]:
        if set(item) != {"test_id", "outcome", "fingerprint"} or not IDENTITY.fullmatch(item["test_id"]) or item["test_id"] in ids:
            raise ValueError("Invalid or duplicate QA case")
        ids.add(item["test_id"])
        if item["outcome"] not in ("PASS", "FAIL", "ERROR", "SKIP"):
            raise ValueError("Invalid QA outcome")
        if item["outcome"] in ("FAIL", "ERROR"):
            if not HEX.fullmatch(item["fingerprint"]):
                raise ValueError("Missing failure fingerprint")
        elif item["fingerprint"]:
            raise ValueError("Unexpected fingerprint")


def publish(project: str, report: dict) -> str:
    report = json.loads(json.dumps(report))
    validate_report(report)
    if report["scope"] != "full":
        raise ValueError("Only the full suite can become the project baseline")
    identity = digest(report)
    with project_lock(project):
        directory = control_data_dir(project) / "qa" / "reports"
        path = directory / (identity + ".json")
        if path.exists():
            if json.loads(path.read_text()) != report:
                raise ValueError("QA identity collision")
        else:
            atomic_write_json(path, report)
        # Replaying an older report cannot displace a newer observation.
        pointer = directory.parent / "latest.json"
        previous = json.loads(pointer.read_text()) if pointer.exists() else {}
        if not previous or datetime.fromisoformat(report["observed_at"]) >= datetime.fromisoformat(previous["observed_at"]):
            atomic_write_json(pointer, {"id": identity, "observed_at": report["observed_at"]})
    return identity


def validate_quarantine(entries: list[dict]) -> None:
    seen = set()
    for item in entries:
        if set(item) != {"test_id", "fingerprint", "source_sha256", "owner", "reason", "evidence", "expires_at", "removal_condition"}:
            raise ValueError("Invalid quarantine fields")
        if not IDENTITY.fullmatch(item["test_id"]) or item["test_id"] in seen:
            raise ValueError("Invalid quarantine identity")
        seen.add(item["test_id"])
        if not HEX.fullmatch(item["fingerprint"]) or not HEX.fullmatch(item["source_sha256"]):
            raise ValueError("Invalid quarantine attribution")
        for field in ("owner", "reason", "evidence", "removal_condition"):
            if not isinstance(item[field], str) or not item[field].strip() or len(item[field]) > 500:
                raise ValueError("Missing quarantine accountability")
        if datetime.fromisoformat(item["expires_at"]).tzinfo is None:
            raise ValueError("Quarantine expiry requires timezone")


def set_quarantine(project: str, entries: list[dict]) -> None:
    validate_quarantine(entries)
    with project_lock(project):
        directory = control_data_dir(project) / "qa"
        version = directory / "quarantines" / (digest(entries) + ".json")
        if not version.exists():
            atomic_write_json(version, entries)
        atomic_write_json(directory / "quarantine.json", entries)


def project_view(project: str, *, source_sha256: str, now: datetime | None = None) -> dict | None:
    now = now or datetime.now(timezone.utc)
    with project_lock(project):
        directory = control_data_dir(project) / "qa"
        pointer = directory / "latest.json"
        if not pointer.exists():
            return None
        identity = json.loads(pointer.read_text())["id"]
        if not HEX.fullmatch(identity):
            raise ValueError("Invalid QA pointer")
        report = json.loads((directory / "reports" / (identity + ".json")).read_text())
        validate_report(report)
        if digest(report) != identity:
            raise ValueError("QA evidence integrity failure")
        path = directory / "quarantine.json"
        entries = json.loads(path.read_text()) if path.exists() else []
        validate_quarantine(entries)
    known = {(i["test_id"], i["fingerprint"]) for i in entries
             if i["source_sha256"] == report["source_sha256"] and datetime.fromisoformat(i["expires_at"]) > now}
    failed = [i for i in report["outcomes"] if i["outcome"] in ("FAIL", "ERROR")]
    new = [i["test_id"] for i in failed if (i["test_id"], i["fingerprint"]) not in known]
    status = ("STALE" if report["source_sha256"] != source_sha256 else
              "BLOCKED_ENVIRONMENT" if not report["completed"] or report["diagnostic"] else
              "UNAVAILABLE" if not report["outcomes"] else
              "REGRESSION" if new else "KNOWN_FAILURES" if failed else
              "UNAVAILABLE" if all(i["outcome"] == "SKIP" for i in report["outcomes"]) else "PASS")
    passed = sum(i["outcome"] == "PASS" for i in report["outcomes"])
    return {"id": identity, "status": status, "source_sha256": report["source_sha256"],
            "occurred_at": report["observed_at"], "summary": f"{status}: {passed}/{len(report['outcomes'])} passing; {len(failed)} observed failures",
            "failures": [i["test_id"] for i in failed], "new_regressions": new,
            "diagnostic": report["diagnostic"], "order": report["order"], "seed": report["seed"]}


def execute_baseline(project: str) -> str:
    """Run the authorized local baseline and publish only structured evidence."""
    import importlib.util
    from .storage import project_path
    path = project_path(project) / "tools/qa_baseline_runner.py"
    spec = importlib.util.spec_from_file_location("project_qa_baseline", path)
    if spec is None or spec.loader is None:
        raise ValueError("QA baseline runner unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    report, _transient_output = module.run()
    return publish(project, report)
