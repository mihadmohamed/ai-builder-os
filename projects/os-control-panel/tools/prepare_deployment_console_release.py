from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Iterable


SCHEMA_VERSION = "r138-deployment-console-release-v1"


def _hash_file(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _files(root: Path) -> Iterable[Path]:
    return sorted(path for path in root.rglob("*") if path.is_file())


def _copy_tree(source: Path, target: Path) -> None:
    if not source.is_dir():
        raise FileNotFoundError(f"Required release directory is missing: {source}")
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))


def _copy_file(source: Path, target: Path) -> None:
    if not source.is_file():
        raise FileNotFoundError(f"Required release file is missing: {source}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def _materialize(source_root: Path, stage: Path) -> None:
    _copy_tree(source_root / "src" / "deployment", stage / "app" / "deployment")
    _copy_file(source_root / "src" / "local_intelligence.py", stage / "app" / "local_intelligence.py")
    _copy_tree(source_root / "deployment-console" / "dist", stage / "dist")
    _copy_file(source_root / "tools" / "run_deployment_console.py", stage / "tools" / "run_deployment_console.py")
    for name in ("app.py", "Dockerfile", "deployment.yaml"):
        _copy_file(source_root / "deployment" / "disposable-app" / name, stage / "disposable-app" / name)


def _identity(stage: Path) -> tuple[str, list[dict[str, str]]]:
    records = [
        {"path": path.relative_to(stage).as_posix(), "sha256": _hash_file(path)}
        for path in _files(stage)
        if path.name != "release-manifest.json"
    ]
    encoded = json.dumps(records, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(encoded).hexdigest(), records


def prepare_release(source_root: Path, output_root: Path, rollback_release_id: str) -> dict[str, object]:
    source_root = source_root.resolve()
    output_root = output_root.resolve()
    console_root = source_root / "deployment-console"
    subprocess.run(["npm", "run", "build"], cwd=console_root, check=True)

    output_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="r138-release-", dir=output_root) as temporary:
        stage = Path(temporary)
        _materialize(source_root, stage)
        content_sha256, files = _identity(stage)
        release_id = f"r138-{content_sha256[:16]}"
        manifest = {
            "schema_version": SCHEMA_VERSION,
            "release_id": release_id,
            "content_sha256": content_sha256,
            "rollback_release_id": rollback_release_id.strip(),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "authority": "controller-read-only",
            "bind": "127.0.0.1",
            "private_route": "/deployments/",
            "files": files,
        }
        (stage / "release-manifest.json").write_text(
            json.dumps(manifest, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        target = output_root / release_id
        if target.exists():
            existing = json.loads((target / "release-manifest.json").read_text(encoding="utf-8"))
            if existing.get("content_sha256") != content_sha256:
                raise RuntimeError(f"Release identity collision: {release_id}")
            return existing
        shutil.move(str(stage), target)
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Build an immutable R138 deployment-console candidate.")
    parser.add_argument("--source-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output-root", type=Path, required=True)
    parser.add_argument("--rollback-release-id", required=True)
    args = parser.parse_args()
    manifest = prepare_release(args.source_root, args.output_root, args.rollback_release_id)
    print(json.dumps({
        "schema_version": manifest["schema_version"],
        "release_id": manifest["release_id"],
        "content_sha256": manifest["content_sha256"],
        "rollback_release_id": manifest["rollback_release_id"],
    }, sort_keys=True))


if __name__ == "__main__":
    main()
