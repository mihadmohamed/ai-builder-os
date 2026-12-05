from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = PROJECT_ROOT / "tools" / "prepare_deployment_console_release.py"
SPEC = importlib.util.spec_from_file_location("prepare_deployment_console_release", MODULE_PATH)
assert SPEC and SPEC.loader
release_module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release_module)


class DeploymentConsoleReleaseTests(unittest.TestCase):
    def test_release_is_content_addressed_self_contained_and_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            with patch.object(release_module.subprocess, "run") as run:
                first = release_module.prepare_release(PROJECT_ROOT, output, "previous-release")
                second = release_module.prepare_release(PROJECT_ROOT, output, "previous-release")

            self.assertEqual(run.call_count, 2)
            self.assertEqual(first["release_id"], second["release_id"])
            self.assertEqual(first["content_sha256"], second["content_sha256"])
            release_root = output / str(first["release_id"])
            self.assertTrue((release_root / "app" / "deployment" / "api.py").is_file())
            self.assertTrue((release_root / "app" / "local_intelligence.py").is_file())
            self.assertFalse((release_root / "app" / "execution_graph.py").exists())
            self.assertTrue((release_root / "dist" / "assets" / "app.js").is_file())
            self.assertTrue((release_root / "tools" / "run_deployment_console.py").is_file())
            manifest = json.loads((release_root / "release-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["rollback_release_id"], "previous-release")
            self.assertEqual(manifest["bind"], "127.0.0.1")
            self.assertEqual(manifest["private_route"], "/deployments/")
            index = (release_root / "dist" / "index.html").read_text(encoding="utf-8")
            self.assertRegex(index, r'href="assets/styles\.css\?v=[0-9a-f]{16}"')
            self.assertRegex(index, r'src="assets/app\.js\?v=[0-9a-f]{16}"')
            self.assertNotIn('href="/assets/', index)


if __name__ == "__main__":
    unittest.main()
