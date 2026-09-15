from __future__ import annotations

import hashlib
import fcntl
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Iterator

from .host import DeploymentHost
from .models import DeploymentManifest, DeploymentRecord, DeploymentStatus, DeploymentSummary, HealthStatus
from .preflight import HostProbe, run_preflight
from .state import DeploymentStateStore


def build_identity(project_id: str, version: str, commit_sha: str) -> str:
    seed = f"{project_id}:{version}:{commit_sha}".encode("utf-8")
    return hashlib.sha256(seed).hexdigest()[:16]


class DeploymentEngine:
    def __init__(
        self,
        *,
        manifest: DeploymentManifest,
        source_root: Path,
        store: DeploymentStateStore,
        host: DeploymentHost,
        probe: HostProbe,
    ) -> None:
        self.manifest = manifest
        self.source_root = source_root
        self.store = store
        self.host = host
        self.probe = probe

    def deploy(
        self,
        *,
        version: str,
        commit_sha: str,
        environment: dict[str, str],
        authorization_id: str,
        migration_authorization_id: str = "",
    ) -> DeploymentSummary:
        """Canonical lifecycle entry point.

        A separate lifecycle lock serializes the complete deployment while
        allowing the state store to keep its own short atomic-write lock.
        """
        with self._lifecycle_lock():
            return self._deploy_serialized(
                version=version,
                commit_sha=commit_sha,
                environment=environment,
                authorization_id=authorization_id,
                migration_authorization_id=migration_authorization_id,
            )

    @contextmanager
    def _lifecycle_lock(self) -> Iterator[None]:
        path = self.store.root / "lifecycle.lock"
        with path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _deploy_serialized(
        self,
        *,
        version: str,
        commit_sha: str,
        environment: dict[str, str],
        authorization_id: str,
        migration_authorization_id: str,
    ) -> DeploymentSummary:
        if not authorization_id.strip():
            return DeploymentSummary(False, DeploymentStatus.DEPLOYMENT_BLOCKED, None, summary="Deployment requires an exact authorization identity.", next_action="Approve the deployment action through the governed controller.")
        version = version.strip()
        commit_sha = commit_sha.strip()
        if not version or not commit_sha:
            return DeploymentSummary(False, DeploymentStatus.DEPLOYMENT_BLOCKED, None, summary="Version and commit identity are required.", next_action="Provide immutable release identity.")
        build_id = build_identity(self.manifest.project_id, version, commit_sha)
        record = self.store.begin(version=version, commit_sha=commit_sha, build_id=build_id, route=self.manifest.route)
        report = run_preflight(
            self.manifest,
            source_root=self.source_root,
            environment=environment,
            probe=self.probe,
            migration_authorization_id=migration_authorization_id,
        )
        if not report.ok:
            record = self.store.transition(record, DeploymentStatus.DEPLOYMENT_BLOCKED, failure_stage="PREFLIGHT", failure_summary="Deployment preflight failed.", next_action="Resolve failed preflight checks and retry.")
            return DeploymentSummary(False, record.status, record, report.checks, summary=record.failure_summary, next_action=record.next_action)

        record = self.store.transition(record, DeploymentStatus.BUILDING)
        built = self.host.build(self.manifest, source_root=self.source_root, version=version, build_id=build_id)
        build_log = self.store.write_log(record.deployment_id, "build", built.detail)
        if not built.ok:
            record = self.store.transition(record, DeploymentStatus.BUILD_FAILED, failure_stage="BUILD", failure_summary=built.summary, next_action="Inspect bounded build logs; the live application is unchanged.", log_refs={"build": build_log})
            return DeploymentSummary(False, record.status, record, report.checks, summary=record.failure_summary, next_action=record.next_action)
        image_id = str(built.metadata.get("image_id", ""))
        record = replace(record, image_id=image_id, log_refs={"build": build_log})

        slot = f"candidate-{build_id[:8]}"
        record = self.store.transition(record, DeploymentStatus.DEPLOYING, image_id=image_id)
        started = self.host.start_candidate(self.manifest, image_id=image_id, slot=slot, environment=environment)
        deployment_log = self.store.write_log(record.deployment_id, "deployment", started.detail)
        record = replace(record, log_refs={**record.log_refs, "deployment": deployment_log})
        if not started.ok:
            record = self.store.transition(record, DeploymentStatus.DEPLOYMENT_FAILED, failure_stage="CANDIDATE", failure_summary=started.summary, next_action="Inspect deployment logs; the live application is unchanged.")
            self.host.cleanup_candidate(self.manifest, slot=slot)
            return DeploymentSummary(False, record.status, record, report.checks, summary=record.failure_summary, next_action=record.next_action)

        record = self.store.transition(record, DeploymentStatus.HEALTH_CHECKING)
        candidate_health = self.host.candidate_health(self.manifest, slot=slot)
        health_log = self.store.write_log(record.deployment_id, "health", candidate_health.detail)
        record = replace(record, log_refs={**record.log_refs, "health": health_log})
        if not candidate_health.ok:
            self.host.cleanup_candidate(self.manifest, slot=slot)
            record = self.store.transition(record, DeploymentStatus.DEPLOYMENT_FAILED, health_status=HealthStatus.UNHEALTHY, failure_stage="HEALTH_CHECK", failure_summary=candidate_health.summary, next_action="Fix candidate health and redeploy; the live application is unaffected.")
            return DeploymentSummary(False, record.status, record, report.checks, summary=record.failure_summary, next_action=record.next_action)

        route_validation = self.host.validate_route(self.manifest, slot=slot)
        route_log = self.store.write_log(record.deployment_id, "route", route_validation.detail)
        record = replace(record, log_refs={**record.log_refs, "route": route_log})
        if not route_validation.ok:
            self.host.cleanup_candidate(self.manifest, slot=slot)
            record = self.store.transition(record, DeploymentStatus.DEPLOYMENT_FAILED, health_status=HealthStatus.HEALTHY, failure_stage="ROUTE_VALIDATE", failure_summary=route_validation.summary, next_action="Fix route configuration; the existing route is unchanged.")
            return DeploymentSummary(False, record.status, record, report.checks, summary=record.failure_summary, next_action=record.next_action)

        promoted = self.host.promote_route(self.manifest, slot=slot)
        promotion_log = self.store.write_log(record.deployment_id, "promotion", promoted.detail)
        record = replace(record, log_refs={**record.log_refs, "promotion": promotion_log})
        previous = self.store.current()
        previous_slot = f"candidate-{previous.build_id[:8]}" if previous else ""
        if not promoted.ok:
            self.host.cleanup_candidate(self.manifest, slot=slot)
            record = self.store.transition(record, DeploymentStatus.DEPLOYMENT_FAILED, health_status=HealthStatus.HEALTHY, failure_stage="PROMOTE", failure_summary=promoted.summary, next_action="Inspect route logs; verify the existing route remains healthy.")
            return DeploymentSummary(False, record.status, record, report.checks, summary=record.failure_summary, next_action=record.next_action)

        post_health = self.host.route_health(self.manifest)
        post_health_log = self.store.write_log(record.deployment_id, "post-promotion-health", post_health.detail)
        record = replace(record, log_refs={**record.log_refs, "post_promotion_health": post_health_log})
        if not post_health.ok:
            record = self.store.transition(record, DeploymentStatus.ROLLING_BACK, health_status=HealthStatus.UNHEALTHY, failure_stage="POST_PROMOTION_HEALTH", failure_summary=post_health.summary)
            restored = self.host.restore_route(self.manifest, previous_slot=previous_slot) if previous else None
            previous_health = self.host.route_health(self.manifest) if restored and restored.ok else None
            if previous and restored and restored.ok and previous_health and previous_health.ok:
                rollback_log = self.store.write_log(record.deployment_id, "rollback", "Previous route restored and health check passed.")
                record = replace(record, log_refs={**record.log_refs, "rollback": rollback_log})
                record = self.store.transition(record, DeploymentStatus.ROLLBACK_SUCCEEDED, rollback_status="ROLLBACK_SUCCEEDED", next_action="Investigate the failed candidate; the previous healthy release is live.")
                self.host.cleanup_candidate(self.manifest, slot=slot)
                return DeploymentSummary(False, record.status, record, report.checks, rollback_status=record.rollback_status, summary="Deployment failed after promotion; rollback succeeded.", next_action=record.next_action)
            record = self.store.transition(record, DeploymentStatus.ROLLBACK_FAILED, rollback_status="ROLLBACK_FAILED", live_affected=True, next_action="Critical operator action: restore the previous route and verify application health.")
            return DeploymentSummary(False, record.status, record, report.checks, live_affected=True, rollback_status=record.rollback_status, summary="Deployment and automatic rollback failed.", next_action=record.next_action)

        record = self.store.transition(record, DeploymentStatus.DEPLOYED, health_status=HealthStatus.HEALTHY)
        self.store.promote(record)
        if previous:
            self.host.stop_slot(self.manifest, slot=f"candidate-{previous.build_id[:8]}")
        return DeploymentSummary(True, record.status, record, report.checks, summary="Deployment completed and is healthy.", next_action="Monitor the post-deployment window.")

    def rollback(self, *, authorization_id: str, environment: dict[str, str] | None = None) -> DeploymentSummary:
        with self._lifecycle_lock():
            return self._rollback_serialized(authorization_id=authorization_id, environment=environment)

    def _rollback_serialized(self, *, authorization_id: str, environment: dict[str, str] | None = None) -> DeploymentSummary:
        if not authorization_id.strip():
            return DeploymentSummary(False, DeploymentStatus.DEPLOYMENT_BLOCKED, None, summary="Rollback requires an exact authorization identity.", next_action="Approve the rollback action through the governed controller.")
        snapshot = self.store.snapshot()
        current = snapshot["current"]
        previous = snapshot["previous"]
        if current is None or previous is None:
            return DeploymentSummary(False, DeploymentStatus.DEPLOYMENT_BLOCKED, current, summary="No previous healthy release is available.", next_action="Investigate deployment history and restore manually if required.")
        if not previous.image_id:
            return DeploymentSummary(False, DeploymentStatus.DEPLOYMENT_BLOCKED, current, summary="The previous healthy release has no reusable image identity.", next_action="Rebuild the known-good commit under an approved deployment action.")
        rollback_attempt = self.store.begin(
            version=previous.version,
            commit_sha=previous.commit_sha,
            build_id=previous.build_id,
            route=current.route,
        )
        rollback_attempt = self.store.transition(rollback_attempt, DeploymentStatus.BUILDING, image_id=previous.image_id)
        rollback_attempt = self.store.transition(rollback_attempt, DeploymentStatus.DEPLOYING)
        previous_slot = f"candidate-{previous.build_id[:8]}"
        started = self.host.start_candidate(
            self.manifest,
            image_id=previous.image_id,
            slot=previous_slot,
            environment=environment or {},
        )
        start_log = self.store.write_log(rollback_attempt.deployment_id, "rollback-start", started.detail)
        rollback_attempt = replace(rollback_attempt, log_refs={"rollback_start": start_log})
        if not started.ok:
            rollback_attempt = self.store.transition(
                rollback_attempt,
                DeploymentStatus.DEPLOYMENT_FAILED,
                failure_stage="ROLLBACK_START",
                failure_summary=started.summary,
                next_action="Restore the previous image and inspect rollback-start logs.",
            )
            return DeploymentSummary(False, rollback_attempt.status, rollback_attempt, summary="Rollback candidate could not be started.", next_action=rollback_attempt.next_action)
        rollback_attempt = self.store.transition(rollback_attempt, DeploymentStatus.HEALTH_CHECKING)
        candidate_health = self.host.candidate_health(self.manifest, slot=previous_slot)
        health_log = self.store.write_log(rollback_attempt.deployment_id, "rollback-health", candidate_health.detail)
        rollback_attempt = replace(rollback_attempt, log_refs={**rollback_attempt.log_refs, "rollback_health": health_log})
        if not candidate_health.ok:
            rollback_attempt = self.store.transition(
                rollback_attempt,
                DeploymentStatus.DEPLOYMENT_FAILED,
                health_status=HealthStatus.UNHEALTHY,
                failure_stage="ROLLBACK_HEALTH",
                failure_summary=candidate_health.summary,
                next_action="Inspect rollback health and preserve the current live route.",
            )
            return DeploymentSummary(False, rollback_attempt.status, rollback_attempt, summary="Previous image failed health validation; live remains unchanged.", next_action=rollback_attempt.next_action)
        route_validation = self.host.validate_route(self.manifest, slot=previous_slot)
        if not route_validation.ok:
            rollback_attempt = self.store.transition(
                rollback_attempt,
                DeploymentStatus.DEPLOYMENT_FAILED,
                health_status=HealthStatus.HEALTHY,
                failure_stage="ROLLBACK_ROUTE_VALIDATE",
                failure_summary=route_validation.summary,
                next_action="Correct the rollback route configuration; live remains unchanged.",
            )
            return DeploymentSummary(False, rollback_attempt.status, rollback_attempt, summary="Rollback route validation failed; live remains unchanged.", next_action=rollback_attempt.next_action)
        rolling = self.store.transition(rollback_attempt, DeploymentStatus.ROLLING_BACK)
        restored = self.host.restore_route(self.manifest, previous_slot=previous_slot)
        health = self.host.route_health(self.manifest) if restored.ok else None
        if restored.ok and health and health.ok:
            rolling = self.store.transition(rolling, DeploymentStatus.ROLLBACK_SUCCEEDED, rollback_status="ROLLBACK_SUCCEEDED", next_action="Previous healthy release restored.")
            self.store.restore_previous(rolling)
            self.host.stop_slot(self.manifest, slot=f"candidate-{current.build_id[:8]}")
            return DeploymentSummary(True, rolling.status, rolling, rollback_status=rolling.rollback_status, summary="Rollback succeeded.", next_action=rolling.next_action)
        rolling = self.store.transition(rolling, DeploymentStatus.ROLLBACK_FAILED, rollback_status="ROLLBACK_FAILED", live_affected=True, next_action="Critical operator action: inspect rollback logs and restore the route.")
        return DeploymentSummary(False, rolling.status, rolling, live_affected=True, rollback_status=rolling.rollback_status, summary="Rollback failed.", next_action=rolling.next_action)
