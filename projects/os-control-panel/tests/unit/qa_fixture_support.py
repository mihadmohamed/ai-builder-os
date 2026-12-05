"""Real registered project fixtures for controller integration tests."""
from contextlib import contextmanager
from pathlib import Path
import tempfile
from unittest.mock import patch
from tools.project_registry import ProjectLocation, register_project, stable_embedded_project_id


@contextmanager
def registered_projects(root: Path, *, implementation=False):
    with tempfile.TemporaryDirectory() as private:
        with patch.dict("os.environ", {"AI_BUILDER_OS_PROJECT_REGISTRY": str(Path(private) / "registry.json"),
                        "AI_BUILDER_OS_RUNTIME_ROOT": str(Path(private) / "runtime"),
                        "AI_BUILDER_OS_HOME": private}):
            names = ("os-control-panel", "parentmate") if implementation else ("tmp-project",)
            for name in names:
                project = root / "projects" / name
                product = project / "product"
                product.mkdir(parents=True, exist_ok=True)
                if implementation:
                    ids = (("R15", "Allow initiation", "IN_PROGRESS"), ("R16", "Another flow", "NEW")) if name == "os-control-panel" else (("R1", "Parentmate flow", "NEW"),)
                    requirements = "# Product Requirements\n\n## Active Requirements\n\n"
                    for rid, title, status in ids:
                        requirements += f"### {rid} — {title}\n\nStatus: {status}\nPriority: HIGH\nEffort: L\nDescription:\nFixture.\n\n"
                    requirements += "---\n\n## Backlog (Not yet prioritised)\n\n---\n\n## Rules\n"
                    (product / "requirements.md").write_text(requirements)
                else:
                    import re
                    path = product / "requirements.md"
                    ids = [(rid, "Fixture", "NEW") for rid in re.findall(r"^### (R\d+)", path.read_text(), re.M)] if path.exists() else [("R1", "Fixture", "NEW")]
                if not (product / "requirements.md").exists():
                    (product / "requirements.md").write_text("# Product Requirements\n\n## Active Requirements\n\n"
                        "### R1 — Fixture\n\nStatus: NEW\nPriority: HIGH\nEffort: S\nDescription:\nFixture.\n\n"
                        "## Backlog (Not yet prioritised)\n\n## Rules\n")
                tasks = "# Tasks\n\n"
                for number, (rid, title, status) in enumerate(ids, 1):
                    tasks += f"## Task {number}: {title}\n\nType: Feature Task\nStatus: TODO\nRequirement: {rid}\n\nGoal:\nValidate fixture.\n\n"
                (product / "tasks.md").write_text(tasks)
                register_project(ProjectLocation(stable_embedded_project_id(name), name, name,
                    "attached_repository", project, "private", "self"))
            yield
