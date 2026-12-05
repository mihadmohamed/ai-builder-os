from __future__ import annotations

import json
from types import SimpleNamespace
import unittest

from local_intelligence import (
    HardwarePressure,
    EligibilityState,
    LocalResourceCoordinator,
    LocalModelProfile,
    ProfileState,
    TaskCapabilityProfile,
    ShadowEvaluationRecord,
    SuccessfulOutcomeMetrics,
    discover_local_hardware,
    evaluate_eligibility,
    profile_from_observation,
)


class _Response:
    def __init__(self, models: list[str]):
        self.payload = json.dumps({"models": [{"name": item} for item in models]}).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, limit: int) -> bytes:
        return self.payload[:limit]


class LocalIntelligenceContractTests(unittest.TestCase):
    def test_model_and_capability_contracts_round_trip(self) -> None:
        profile = LocalModelProfile(
            provider="ollama",
            model="qwen3.5:9b-q4_K_M",
            version="sha256:abc",
            quantisation="q4_K_M",
            context_window=16384,
            schema_support=True,
            tool_support=(),
            privacy_boundary="loopback-only",
            hardware_identity="darwin:arm64:17179869184",
            state=ProfileState.AVAILABLE,
        )
        capability = TaskCapabilityProfile(
            capability_id="bounded-transform-v1",
            task_types=("transform",),
            maximum_risk="low",
            permissions=("read_curated_context",),
            allowed_tools=(),
            context_ceiling=8192,
            requires_schema=True,
        )
        self.assertEqual(LocalModelProfile.from_dict(profile.to_dict()), profile)
        self.assertEqual(TaskCapabilityProfile.from_dict(capability.to_dict()), capability)
        self.assertIn("qwen3.5", profile.identity)

    def test_apple_silicon_observation_reports_installed_runtime_without_loading(self) -> None:
        observation = discover_local_hardware(
            observed_at="2026-10-11T00:00:00Z",
            available_memory_bytes=8_000_000_000,
            machine="Darwin",
            architecture="arm64",
            run=lambda *args, **kwargs: SimpleNamespace(stdout="17179869184\n"),
            fetch=lambda *args, **kwargs: _Response(["qwen3.5:9b-q4_K_M"]),
        )
        self.assertTrue(observation.runtime_available)
        self.assertEqual(observation.installed_models, ("qwen3.5:9b-q4_K_M",))
        self.assertEqual(observation.pressure, HardwarePressure.NORMAL)
        self.assertNotIn("machine", observation.public_projection())

    def test_missing_runtime_is_explicitly_unavailable(self) -> None:
        observation = discover_local_hardware(
            observed_at="now",
            machine="Darwin",
            architecture="arm64",
            run=lambda *args, **kwargs: SimpleNamespace(stdout="17179869184\n"),
            fetch=lambda *args, **kwargs: (_ for _ in ()).throw(OSError("offline")),
        )
        profile = profile_from_observation(
            observation,
            model="qwen3.5:9b-q4_K_M",
            version="unknown",
            quantisation="q4_K_M",
            context_window=8192,
            licensed=True,
        )
        self.assertFalse(observation.runtime_available)
        self.assertEqual(profile.state, ProfileState.UNAVAILABLE)
        self.assertEqual(profile.state_reason, "OLLAMA_UNAVAILABLE")

    def test_memory_pressure_and_incompatible_host_fail_closed(self) -> None:
        critical = discover_local_hardware(
            observed_at="now",
            available_memory_bytes=1,
            machine="Darwin",
            architecture="arm64",
            run=lambda *args, **kwargs: SimpleNamespace(stdout="100\n"),
            fetch=lambda *args, **kwargs: _Response(["model"]),
        )
        incompatible = discover_local_hardware(
            observed_at="now",
            machine="Linux",
            architecture="x86_64",
            fetch=lambda *args, **kwargs: _Response(["model"]),
        )
        critical_profile = profile_from_observation(
            critical, model="model", version="v1", quantisation="q4", context_window=1, licensed=True
        )
        incompatible_profile = profile_from_observation(
            incompatible, model="model", version="v1", quantisation="q4", context_window=1, licensed=True
        )
        self.assertEqual(critical.pressure, HardwarePressure.CRITICAL)
        self.assertEqual(critical_profile.state_reason, "CRITICAL_MEMORY_PRESSURE")
        self.assertEqual(incompatible_profile.state, ProfileState.INCOMPATIBLE)

    def test_unlicensed_profile_cannot_be_available(self) -> None:
        observation = discover_local_hardware(
            observed_at="now",
            available_memory_bytes=80,
            machine="Darwin",
            architecture="arm64",
            run=lambda *args, **kwargs: SimpleNamespace(stdout="100\n"),
            fetch=lambda *args, **kwargs: _Response(["model"]),
        )
        profile = profile_from_observation(
            observation, model="model", version="v1", quantisation="q4", context_window=1, licensed=False
        )
        self.assertEqual(profile.state, ProfileState.UNLICENSED)

    def _eligible_fixture(self):
        observation = discover_local_hardware(
            observed_at="now", available_memory_bytes=80, machine="Darwin", architecture="arm64",
            run=lambda *args, **kwargs: SimpleNamespace(stdout="100\n"), fetch=lambda *args, **kwargs: _Response(["model"]),
        )
        profile = profile_from_observation(observation, model="model", version="v1", quantisation="q4", context_window=8192, licensed=True)
        capability = TaskCapabilityProfile("transform-v1", ("transform",), "low", ("read",), (), 8192, True)
        metrics = SuccessfulOutcomeMetrics(True, True, True, True, 120, 10, 0, 0, 0, 0.0)
        records = [ShadowEvaluationRecord(profile.identity, capability.capability_id, "ctx-v1", "eval-v1", "fixture-v1", f"t{i}", metrics) for i in range(3)]
        return observation, profile, capability, records

    def test_successful_outcomes_not_nominal_price_authorize_eligibility(self) -> None:
        observation, profile, capability, records = self._eligible_fixture()
        self.assertEqual(evaluate_eligibility(profile, capability, records, hardware=observation).state, EligibilityState.ELIGIBLE)
        costly_rework = SuccessfulOutcomeMetrics(True, True, True, True, 1, 1, 0, 0, 1, 0.0)
        weak = [ShadowEvaluationRecord(profile.identity, capability.capability_id, "ctx-v1", "eval-v1", "fixture-v1", f"w{i}", costly_rework) for i in range(3)]
        self.assertEqual(evaluate_eligibility(profile, capability, weak, hardware=observation).state, EligibilityState.INSUFFICIENT_EVIDENCE)

    def test_version_drift_and_pressure_suspend_eligibility(self) -> None:
        observation, profile, capability, records = self._eligible_fixture()
        drifted = list(records)
        drifted[-1] = ShadowEvaluationRecord(profile.identity, capability.capability_id, "ctx-v2", "eval-v1", "fixture-v1", "t3", records[-1].metrics)
        self.assertEqual(evaluate_eligibility(profile, capability, drifted, hardware=observation).reason, "INCOMPATIBLE_EVIDENCE_WINDOWS")
        critical = type(observation)(**{**observation.__dict__, "pressure": HardwarePressure.CRITICAL})
        self.assertEqual(evaluate_eligibility(profile, capability, records, hardware=critical).state, EligibilityState.SUSPENDED)

    def test_resource_coordinator_is_bounded_idempotent_and_unloads(self) -> None:
        coordinator = LocalResourceCoordinator(100, 20, maximum_concurrency=1)
        self.assertEqual(coordinator.admit("work-1", "profile-1", 60), "ADMITTED")
        self.assertEqual(coordinator.admit("work-1", "profile-1", 60), "REUSED")
        self.assertEqual(coordinator.admit("work-2", "profile-1", 10), "CONCURRENCY_LIMIT")
        self.assertTrue(coordinator.release("work-1"))
        self.assertTrue(coordinator.unload_if_idle())

    def test_resource_pressure_cleanup_preserves_exact_work_ids(self) -> None:
        coordinator = LocalResourceCoordinator(100, 10, maximum_concurrency=2)
        coordinator.admit("b", "profile", 20)
        coordinator.admit("a", "profile", 20)
        self.assertEqual(coordinator.suspend_for_pressure(), ("a", "b"))
        self.assertFalse(coordinator.active)


if __name__ == "__main__":
    unittest.main()
