from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient


REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_ROOT = REPO_ROOT / "projects" / "os-control-panel" / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from deployment.api import create_app  # noqa: E402


class FakeService:
    def list_projects(self) -> list[dict[str, object]]:
        return [{"project": {"project_id": "sample-app"}}]

    def project_view(self, project_id: str) -> dict[str, object]:
        if project_id != "sample-app":
            raise KeyError(project_id)
        return {"project": {"project_id": project_id}, "current": None}

    def history(self, project_id: str, *, limit: int = 25) -> list[dict[str, object]]:
        return [{"event": "deployment_started"}][:limit]

    def log(self, project_id: str, reference: str) -> str:
        if ".." in reference:
            raise ValueError("outside deployment state boundary")
        return "bounded log"

    def preflight(self, project_id: str, *, migration_authorization_id: str = "") -> dict[str, object]:
        return {"ok": True, "status": "READY", "checks": []}

    def deploy(self, project_id: str, *, version: str, commit_sha: str, authorization_id: str, migration_authorization_id: str = "") -> dict[str, object]:
        if authorization_id != "approved":
            raise PermissionError("invalid")
        return {"ok": True, "status": "DEPLOYED"}

    def rollback(self, project_id: str, *, authorization_id: str) -> dict[str, object]:
        if authorization_id != "approved":
            raise PermissionError("invalid")
        return {"ok": True, "status": "ROLLBACK_SUCCEEDED"}


class DeploymentApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        static_root = Path(self.temporary.name)
        (static_root / "index.html").write_text("<!doctype html><title>Deployment Console</title>", encoding="utf-8")
        self.client = TestClient(create_app(
            FakeService(),
            console_dist=static_root,
            execution_graph_projection=lambda: {
                "authority": "controller-read-only",
                "available": True,
                "graphs": [{"graph_id": "graph_demo", "nodes": []}],
            },
        ))

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_health_and_read_views_are_available(self) -> None:
        self.assertEqual(self.client.get("/health").json(), {"status": "ok"})
        self.assertEqual(self.client.get("/api/v1/projects").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/projects/sample-app").status_code, 200)
        projection = self.client.get("/api/v1/local-intelligence")
        self.assertEqual(projection.status_code, 200)
        self.assertEqual(projection.json()["authority"], "controller-read-only")
        self.assertNotIn("machine", projection.json()["hardware"])
        graph_projection = self.client.get("/api/v1/execution-graphs")
        self.assertEqual(graph_projection.status_code, 200)
        self.assertEqual(graph_projection.json()["authority"], "controller-read-only")
        self.assertNotIn("token", graph_projection.text.lower())
        release_projection = self.client.get("/api/v1/release")
        self.assertEqual(release_projection.status_code, 200)
        self.assertEqual(release_projection.json()["authority"], "release-manifest-read-only")
        self.assertNotIn("path", release_projection.text.lower())
        self.assertIn("Deployment Console", self.client.get("/").text)

    def test_mutations_fail_closed_without_authorization(self) -> None:
        response = self.client.post("/api/v1/projects/sample-app/deploy", json={"version": "1", "commit_sha": "abc"})
        self.assertEqual(response.status_code, 403)
        response = self.client.post("/api/v1/projects/sample-app/rollback")
        self.assertEqual(response.status_code, 403)

    def test_exact_authorization_reaches_controller_service(self) -> None:
        headers = {"X-AI-Builder-OS-Authorization": "approved"}
        self.assertEqual(self.client.post("/api/v1/projects/sample-app/deploy", headers=headers, json={"version": "1", "commit_sha": "abc"}).json()["status"], "DEPLOYED")
        self.assertEqual(self.client.post("/api/v1/projects/sample-app/rollback", headers=headers).json()["status"], "ROLLBACK_SUCCEEDED")

    def test_log_path_escape_fails_closed(self) -> None:
        response = self.client.get("/api/v1/projects/sample-app/logs", params={"reference": "../secret"})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
