from __future__ import annotations

import json
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import yaml


REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_ROOT = REPO_ROOT / "projects" / "os-control-panel" / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

from deployment.engine import DeploymentEngine  # noqa: E402
from deployment.host import CommandDeploymentHost, HostSettings  # noqa: E402
from deployment.manifest import SCHEMA_VERSION, load_manifest, validate_manifest  # noqa: E402
from deployment.models import (  # noqa: E402
    ContractStatus,
    DeploymentManifest,
    DeploymentStatus,
    HealthStatus,
    OperationResult,
)
from deployment.preflight import run_preflight  # noqa: E402
from deployment.service import DeploymentService  # noqa: E402
from deployment.state import DeploymentStateStore, InvalidStateTransition  # noqa: E402


def manifest_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "schema_version": SCHEMA_VERSION,
        "project": {"id": "sample-app", "application_name": "Sample App", "repository_path": "."},
        "build": {"type": "docker", "dockerfile": "Dockerfile", "context": "."},
        "service": {"name": "web", "internal_port": 8000, "health_endpoint": "/health", "restart": "unless-stopped", "network": "app-host"},
        "environment": {"name": "local-production", "required": ["APP_SECRET"]},
        "persistence": {"enabled": False, "volumes": [], "backup_required": False},
        "dependencies": {"postgres": False, "local_llm": False},
        "routing": {"enabled": True, "hostname": "sample-app.local"},
        "migrations": {"risk": "none"},
        "version": {"source": "git"},
    }
    payload.update(overrides)
    return payload


class Probe:
    def __init__(self, **values: bool) -> None:
        self.values = values

    def host_available(self) -> bool: return self.values.get("host", True)
    def docker_available(self) -> bool: return self.values.get("docker", True)
    def compose_available(self) -> bool: return self.values.get("compose", True)
    def caddy_available(self) -> bool: return self.values.get("caddy", True)
    def disk_free_bytes(self, path: Path) -> int: return 20 * 1024**3 if self.values.get("disk", True) else 1
    def postgres_available(self) -> bool: return self.values.get("postgres", True)
    def local_llm_available(self) -> bool: return self.values.get("llm", True)
    def external_dependency_available(self, url: str) -> bool: return self.values.get("external", True)
    def route_available(self, hostname: str, project_id: str) -> bool: return self.values.get("route", True)
    def route_management_available(self) -> bool: return self.values.get("route_management", True)
    def backup_available(self) -> bool: return self.values.get("backup", True)


class FakeHost:
    def __init__(self, fail: str = "") -> None:
        self.fail = fail
        self.calls: list[str] = []

    def _result(self, stage: str, summary: str, **metadata: object) -> OperationResult:
        self.calls.append(stage)
        return OperationResult(self.fail != stage, stage, summary if self.fail != stage else f"{stage} failed", metadata=metadata)

    def build(self, manifest: DeploymentManifest, *, source_root: Path, version: str, build_id: str) -> OperationResult:
        return self._result("BUILD", "built", image_id=f"sample:{build_id}")
    def start_candidate(self, manifest: DeploymentManifest, *, image_id: str, slot: str, environment: dict[str, str]) -> OperationResult:
        return self._result("CANDIDATE", "started")
    def candidate_health(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        return self._result("HEALTH_CHECK", "healthy")
    def validate_route(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        return self._result("ROUTE_VALIDATE", "valid")
    def promote_route(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        return self._result("PROMOTE", "promoted")
    def route_health(self, manifest: DeploymentManifest) -> OperationResult:
        return self._result("POST_PROMOTION_HEALTH", "healthy")
    def restore_route(self, manifest: DeploymentManifest, *, previous_slot: str) -> OperationResult:
        return self._result("RESTORE", "restored")
    def cleanup_candidate(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        return self._result("CLEANUP", "cleaned")
    def stop_slot(self, manifest: DeploymentManifest, *, slot: str) -> OperationResult:
        return self._result("STOP", "stopped")


class DeploymentPlatformTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        (self.root / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
        manifest, checks = validate_manifest(manifest_payload())
        assert manifest is not None
        self.manifest = manifest
        self.assertTrue(all(item.status != ContractStatus.FAIL for item in checks))

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def test_manifest_validates_full_contract_and_rejects_path_escape(self) -> None:
        path = self.root / "deployment.yaml"
        path.write_text("schema_version: 2026-09-09.deployment.v1\nproject:\n  id: sample-app\n  application_name: Sample\n  repository_path: ../outside\nbuild:\n  type: docker\n  dockerfile: Dockerfile\nservice:\n  name: web\n  internal_port: 8000\n  health_endpoint: /health\n  restart: unless-stopped\nenvironment:\n  name: local-production\n  required: []\npersistence:\n  enabled: false\ndependencies: {}\nrouting:\n  enabled: true\n  hostname: sample.local\nversion:\n  source: git\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "repository-relative"):
            load_manifest(path)

        broken = manifest_payload(service={"name": "web", "internal_port": 0, "health_endpoint": "", "restart": "never"})
        manifest, checks = validate_manifest(broken)
        self.assertIsNone(manifest)
        self.assertEqual({item.key for item in checks if item.status == ContractStatus.FAIL}, {"DC3", "DC5", "DC9"})

    def test_manifest_accepts_private_path_route(self) -> None:
        payload = manifest_payload(routing={"enabled": True, "path": "/apps/sample-app"})
        manifest, checks = validate_manifest(payload)
        self.assertIsNotNone(manifest)
        self.assertEqual(manifest.route, "/apps/sample-app")
        self.assertFalse(any(item.status == ContractStatus.FAIL for item in checks))

    def test_path_route_generates_handle_and_uses_private_caddy_base(self) -> None:
        payload = manifest_payload(routing={"enabled": True, "path": "/apps/sample-app"})
        manifest, _ = validate_manifest(payload)
        assert manifest is not None
        calls: list[list[str]] = []

        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "ok", "")

        host = CommandDeploymentHost(
            HostSettings(runtime_root=self.root / "runtime", caddy_base_url="http://127.0.0.1:8081"),
            runner=runner,
        )
        snippet = host._snippet(manifest, "candidate-123")
        self.assertIn("handle_path /apps/sample-app {", snippet)
        self.assertIn("handle_path /apps/sample-app/*", snippet)
        self.assertTrue(host.validate_route(manifest, slot="candidate-123").ok)
        validation = self.root / "runtime" / "sample-app" / "local-production" / "candidate-validation.Caddyfile"
        self.assertIn(":8080", validation.read_text(encoding="utf-8"))
        self.assertTrue(host.route_health(manifest).ok)
        self.assertEqual(calls[-1][-1], "http://127.0.0.1:8081/apps/sample-app/health")

    def test_path_route_can_preserve_framework_prefix(self) -> None:
        payload = manifest_payload(routing={"enabled": True, "path": "/apps/sample-app", "path_mode": "preserve"})
        manifest, checks = validate_manifest(payload)
        assert manifest is not None
        self.assertFalse(any(item.status == ContractStatus.FAIL for item in checks))
        host = CommandDeploymentHost(HostSettings(runtime_root=self.root / "runtime"))
        snippet = host._snippet(manifest, "candidate-next")
        self.assertIn("handle /apps/sample-app {", snippet)
        self.assertIn("handle /apps/sample-app/*", snippet)
        self.assertNotIn("handle_path", snippet)

    def test_external_https_dependency_can_own_persistence_and_fails_closed(self) -> None:
        payload = manifest_payload(
            persistence={"enabled": True, "volumes": [], "backup_required": False},
            dependencies={
                "postgres": False,
                "local_llm": False,
                "external": [
                    {
                        "id": "supabase",
                        "kind": "https",
                        "required_environment": ["SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY"],
                        "url_environment": "SUPABASE_URL",
                        "persistent": True,
                    },
                    {
                        "id": "openai",
                        "kind": "https",
                        "required_environment": ["OPENAI_API_KEY"],
                        "health_url": "https://api.openai.com/v1/models",
                        "persistent": False,
                    },
                ],
            },
        )
        manifest, checks = validate_manifest(payload)
        assert manifest is not None
        self.assertFalse(manifest.postgres)
        self.assertFalse(manifest.local_llm)
        self.assertTrue(manifest.persistent_data)
        self.assertEqual([item.dependency_id for item in manifest.external_dependencies], ["supabase", "openai"])
        self.assertTrue({"APP_SECRET", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "OPENAI_API_KEY"}.issubset(manifest.required_environment))
        self.assertFalse(any(item.status == ContractStatus.FAIL for item in checks))
        self.assertEqual(manifest.to_dict()["external_dependencies"][0]["dependency_id"], "supabase")
        json.dumps(manifest.to_dict())

        environment = {
            "APP_SECRET": "value",
            "SUPABASE_URL": "https://example.supabase.co",
            "SUPABASE_PUBLISHABLE_KEY": "publishable",
            "OPENAI_API_KEY": "secret",
        }
        blocked = run_preflight(manifest, source_root=self.root, environment=environment, probe=Probe(external=False))
        self.assertFalse(blocked.ok)
        external_failure = next(item for item in blocked.checks if item.key == "PF14")
        self.assertEqual(external_failure.status, ContractStatus.FAIL)
        self.assertIn("supabase, openai", external_failure.detail)
        self.assertNotIn("example.supabase.co", external_failure.detail)
        self.assertNotIn("secret", external_failure.detail)

        ready = run_preflight(manifest, source_root=self.root, environment=environment, probe=Probe(external=True))
        self.assertTrue(ready.ok)

        missing = run_preflight(manifest, source_root=self.root, environment={"APP_SECRET": "value"}, probe=Probe(external=True))
        self.assertFalse(missing.ok)
        self.assertEqual(next(item for item in missing.checks if item.key == "PF14").status, ContractStatus.FAIL)

    def test_external_dependency_rejects_insecure_or_credentialed_health_url(self) -> None:
        for health_url in ("http://provider.example/health", "https://user:secret@provider.example/health"):
            payload = manifest_payload(
                dependencies={
                    "external": [
                        {"id": "provider", "kind": "https", "health_url": health_url},
                    ]
                }
            )
            manifest, checks = validate_manifest(payload)
            self.assertIsNone(manifest)
            self.assertIn("DC7", {item.key for item in checks if item.status == ContractStatus.FAIL})

    def test_candidate_compose_declares_named_volume_with_stable_name(self) -> None:
        payload = manifest_payload(
            persistence={
                "enabled": True,
                "volumes": ["sample-data:/data", "/host/path:/host-data", "./relative:/relative"],
                "backup_required": False,
            }
        )
        manifest, checks = validate_manifest(payload)
        assert manifest is not None
        self.assertFalse(any(item.status == ContractStatus.FAIL for item in checks))

        def runner(args: list[str]) -> subprocess.CompletedProcess[str]:
            return subprocess.CompletedProcess(args, 0, "ok", "")

        host = CommandDeploymentHost(HostSettings(runtime_root=self.root / "runtime"), runner=runner)
        self.assertTrue(host.start_candidate(manifest, image_id="sample:test", slot="candidate-test", environment={}).ok)
        compose_path = self.root / "runtime" / "sample-app" / "local-production" / "compose-candidate-test.yaml"
        compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
        self.assertEqual(compose["volumes"], {"sample-data": {"name": "sample-data"}})
        self.assertEqual(
            compose["services"]["application"]["volumes"],
            ["sample-data:/data", "/host/path:/host-data", "./relative:/relative"],
        )

    def test_preflight_is_read_only_and_reports_missing_secret_and_dependency(self) -> None:
        report = run_preflight(self.manifest, source_root=self.root, environment={}, probe=Probe(docker=False))
        self.assertFalse(report.ok)
        self.assertEqual(report.status, "DEPLOYMENT_BLOCKED")
        failures = {item.key: item.detail for item in report.checks if item.status == ContractStatus.FAIL}
        self.assertIn("PF2", failures)
        self.assertEqual(failures["PF7"], "Missing required variables: APP_SECRET")

    def test_high_risk_migration_requires_exact_authorization(self) -> None:
        payload = manifest_payload(migrations={"risk": "high"})
        manifest, _ = validate_manifest(payload)
        assert manifest is not None
        blocked = run_preflight(manifest, source_root=self.root, environment={"APP_SECRET": "x"}, probe=Probe())
        allowed = run_preflight(manifest, source_root=self.root, environment={"APP_SECRET": "x"}, probe=Probe(), migration_authorization_id="approval-1")
        self.assertFalse(blocked.ok)
        self.assertTrue(allowed.ok)

    def test_declared_shared_dependencies_and_backup_fail_closed(self) -> None:
        payload = manifest_payload(
            persistence={"enabled": True, "volumes": ["sample-data:/data"], "backup_required": True},
            dependencies={"postgres": True, "local_llm": True},
        )
        manifest, checks = validate_manifest(payload)
        assert manifest is not None
        self.assertTrue(all(item.status != ContractStatus.FAIL for item in checks))
        report = run_preflight(
            manifest,
            source_root=self.root,
            environment={"APP_SECRET": "value"},
            probe=Probe(postgres=False, llm=False, backup=False, route_management=False),
        )
        failures = {item.key for item in report.checks if item.status == ContractStatus.FAIL}
        self.assertTrue({"PF9", "PF10", "PF11", "PF13"}.issubset(failures))

    def test_state_rejects_invalid_transition_and_promotion_before_health(self) -> None:
        store = DeploymentStateStore(self.root / "state", "sample-app", "local-production")
        record = store.begin(version="1.0.0", commit_sha="abc", build_id="build", route="sample.local")
        with self.assertRaises(InvalidStateTransition):
            store.transition(record, DeploymentStatus.DEPLOYED)
        building = store.transition(record, DeploymentStatus.BUILDING)
        deploying = store.transition(building, DeploymentStatus.DEPLOYING)
        checking = store.transition(deploying, DeploymentStatus.HEALTH_CHECKING)
        deployed = store.transition(checking, DeploymentStatus.DEPLOYED)
        with self.assertRaisesRegex(InvalidStateTransition, "healthy"):
            store.promote(deployed)

    def test_state_rejects_stale_attempt_writes(self) -> None:
        store = DeploymentStateStore(self.root / "state", "sample-app", "local-production")
        stale = store.begin(version="1.0.0", commit_sha="abc", build_id="build-1", route="sample.local")
        store.begin(version="2.0.0", commit_sha="def", build_id="build-2", route="sample.local")
        with self.assertRaisesRegex(InvalidStateTransition, "Stale"):
            store.transition(stale, DeploymentStatus.BUILDING)

    def _engine(self, host: FakeHost, probe: Probe | None = None) -> DeploymentEngine:
        store = DeploymentStateStore(self.root / "state", "sample-app", "local-production")
        return DeploymentEngine(manifest=self.manifest, source_root=self.root, store=store, host=host, probe=probe or Probe())

    def test_successful_deployment_promotes_only_after_route_health(self) -> None:
        host = FakeHost()
        engine = self._engine(host)
        result = engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="approved-action")
        self.assertTrue(result.ok)
        self.assertEqual(result.status, DeploymentStatus.DEPLOYED)
        snapshot = engine.store.snapshot()
        self.assertEqual(snapshot["last_known_good"].health_status, HealthStatus.HEALTHY)
        self.assertLess(host.calls.index("PROMOTE"), host.calls.index("POST_PROMOTION_HEALTH"))

    def test_build_and_candidate_health_failures_preserve_live(self) -> None:
        engine = self._engine(FakeHost())
        first = engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="a")
        self.assertTrue(first.ok)
        live_id = engine.store.current().deployment_id

        build_failure = self._engine(FakeHost("BUILD")).deploy(version="1.1.0", commit_sha="def", environment={"APP_SECRET": "value"}, authorization_id="b")
        self.assertEqual(build_failure.status, DeploymentStatus.BUILD_FAILED)
        self.assertEqual(engine.store.current().deployment_id, live_id)

        health_failure = self._engine(FakeHost("HEALTH_CHECK")).deploy(version="1.2.0", commit_sha="ghi", environment={"APP_SECRET": "value"}, authorization_id="c")
        self.assertEqual(health_failure.status, DeploymentStatus.DEPLOYMENT_FAILED)
        self.assertFalse(health_failure.live_affected)
        self.assertEqual(engine.store.current().deployment_id, live_id)

    def test_post_promotion_failure_restores_previous_release(self) -> None:
        engine = self._engine(FakeHost())
        first = engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="a")
        self.assertTrue(first.ok)
        live_id = engine.store.current().deployment_id
        host = FakeHost("POST_PROMOTION_HEALTH")
        # Let the restored-route verification pass after the first failure.
        calls = {"health": 0}
        def route_health(manifest: DeploymentManifest) -> OperationResult:
            calls["health"] += 1
            host.calls.append("POST_PROMOTION_HEALTH")
            return OperationResult(calls["health"] > 1, "POST_PROMOTION_HEALTH", "healthy" if calls["health"] > 1 else "failed")
        host.route_health = route_health  # type: ignore[method-assign]
        second_engine = self._engine(host)
        result = second_engine.deploy(version="2.0.0", commit_sha="def", environment={"APP_SECRET": "value"}, authorization_id="b")
        self.assertEqual(result.status, DeploymentStatus.ROLLBACK_SUCCEEDED)
        self.assertEqual(second_engine.store.current().deployment_id, live_id)

    def test_post_promotion_failure_preserves_immediately_prior_live_release(self) -> None:
        engine = self._engine(FakeHost())
        self.assertTrue(engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="a").ok)
        self.assertTrue(engine.deploy(version="2.0.0", commit_sha="def", environment={"APP_SECRET": "value"}, authorization_id="b").ok)
        live_id = engine.store.current().deployment_id
        host = FakeHost("POST_PROMOTION_HEALTH")
        calls = {"health": 0}

        def route_health(manifest: DeploymentManifest) -> OperationResult:
            calls["health"] += 1
            host.calls.append("POST_PROMOTION_HEALTH")
            return OperationResult(calls["health"] > 1, "POST_PROMOTION_HEALTH", "healthy" if calls["health"] > 1 else "failed")

        host.route_health = route_health  # type: ignore[method-assign]
        result = self._engine(host).deploy(version="3.0.0", commit_sha="ghi", environment={"APP_SECRET": "value"}, authorization_id="c")
        self.assertEqual(result.status, DeploymentStatus.ROLLBACK_SUCCEEDED)
        self.assertEqual(engine.store.current().deployment_id, live_id)
        self.assertEqual(engine.store.snapshot()["last_known_good"].deployment_id, live_id)

    def test_failed_automatic_route_restore_records_critical_live_impact(self) -> None:
        engine = self._engine(FakeHost())
        self.assertTrue(engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="a").ok)
        live_id = engine.store.current().deployment_id
        host = FakeHost("RESTORE")
        host.route_health = lambda manifest: OperationResult(False, "POST_PROMOTION_HEALTH", "failed")  # type: ignore[method-assign]
        result = self._engine(host).deploy(version="2.0.0", commit_sha="def", environment={"APP_SECRET": "value"}, authorization_id="b")
        self.assertEqual(result.status, DeploymentStatus.ROLLBACK_FAILED)
        self.assertTrue(result.live_affected)
        self.assertEqual(engine.store.current().deployment_id, live_id)

    def test_manual_rollback_restarts_previous_image_and_swaps_versions(self) -> None:
        engine = self._engine(FakeHost())
        self.assertTrue(engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="a").ok)
        self.assertTrue(engine.deploy(version="2.0.0", commit_sha="def", environment={"APP_SECRET": "value"}, authorization_id="b").ok)
        host = FakeHost()
        rollback_engine = self._engine(host)
        result = rollback_engine.rollback(authorization_id="rollback-approved", environment={"APP_SECRET": "value"})
        self.assertTrue(result.ok)
        self.assertEqual(result.status, DeploymentStatus.ROLLBACK_SUCCEEDED)
        snapshot = rollback_engine.store.snapshot()
        self.assertEqual(snapshot["current"].version, "1.0.0")
        self.assertEqual(snapshot["previous"].version, "2.0.0")
        self.assertLess(host.calls.index("HEALTH_CHECK"), host.calls.index("RESTORE"))

    def test_manual_rollback_health_failure_preserves_current_route(self) -> None:
        engine = self._engine(FakeHost())
        self.assertTrue(engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "value"}, authorization_id="a").ok)
        self.assertTrue(engine.deploy(version="2.0.0", commit_sha="def", environment={"APP_SECRET": "value"}, authorization_id="b").ok)
        current_id = engine.store.current().deployment_id
        result = self._engine(FakeHost("HEALTH_CHECK")).rollback(authorization_id="rollback-approved", environment={"APP_SECRET": "value"})
        self.assertEqual(result.status, DeploymentStatus.DEPLOYMENT_FAILED)
        self.assertFalse(result.live_affected)
        self.assertEqual(engine.store.current().deployment_id, current_id)

    def test_persisted_state_contains_no_environment_secret(self) -> None:
        engine = self._engine(FakeHost())
        engine.deploy(version="1.0.0", commit_sha="abc", environment={"APP_SECRET": "do-not-store"}, authorization_id="a")
        serialized = json.dumps(engine.store.snapshot()["current"].to_dict())
        self.assertNotIn("do-not-store", serialized)

    def test_runtime_authorization_is_bound_to_project_and_action(self) -> None:
        with patch.dict(
            "os.environ",
            {"AI_BUILDER_OS_DEPLOYMENT_AUTHORIZATION_IDS": "sample-app:deploy:exact-1"},
            clear=False,
        ):
            service = DeploymentService.from_environment()
        self.assertTrue(service.authorization_validator("exact-1", "sample-app", "deploy"))
        self.assertFalse(service.authorization_validator("exact-1", "other-app", "deploy"))
        self.assertFalse(service.authorization_validator("exact-1", "sample-app", "rollback"))

    def test_disposable_application_data_survives_process_restart(self) -> None:
        app_path = REPO_ROOT / "projects" / "os-control-panel" / "deployment" / "disposable-app" / "app.py"
        data_path = self.root / "persistent" / "value.json"

        def load_fresh(name: str):
            spec = importlib.util.spec_from_file_location(name, app_path)
            assert spec is not None and spec.loader is not None
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            module.DATA_FILE = data_path
            return module

        first_process = load_fresh("r122_disposable_app_first")
        first_process.write_value("survives-redeploy")
        second_process = load_fresh("r122_disposable_app_second")
        self.assertEqual(second_process.read_value()["value"], "survives-redeploy")
        second_process.FAIL_ROUTED_HEALTH = True
        self.assertFalse(second_process.health_is_unhealthy("127.0.0.1:8000"))
        self.assertTrue(second_process.health_is_unhealthy("127.0.0.1:8081"))


if __name__ == "__main__":
    unittest.main()
