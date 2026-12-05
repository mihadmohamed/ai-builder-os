from __future__ import annotations

import os
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Callable

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from local_intelligence import discover_local_hardware, profile_from_observation
from .service import DeploymentService


class DeployRequest(BaseModel):
    version: str = Field(min_length=1, max_length=128)
    commit_sha: str = Field(min_length=1, max_length=128)
    migration_authorization_id: str = Field(default="", max_length=128)


class PreflightRequest(BaseModel):
    migration_authorization_id: str = Field(default="", max_length=128)


def _console_dist() -> Path:
    configured = os.getenv("AI_BUILDER_OS_DEPLOYMENT_CONSOLE_DIST", "").strip()
    if configured:
        return Path(configured).expanduser().resolve()
    return Path(__file__).resolve().parents[2] / "deployment-console" / "dist"


def _empty_execution_graph_projection() -> dict[str, object]:
    """Fail closed without importing the mutable execution runtime into the host release."""
    return {
        "authority": "controller-read-only",
        "available": False,
        "reason": "NO_EXECUTION_GRAPH_RUNTIME",
        "graphs": [],
    }


def _laboratory_projection() -> dict[str, object]:
    project = os.getenv("AI_BUILDER_OS_LAB_PROJECT", "").strip()
    unavailable = {"authority": "controller-read-only", "available": False,
                   "reason": "LABORATORY_PROJECT_NOT_CONFIGURED", "experiments": []}
    if not project:
        return unavailable
    try:
        from laboratory import Laboratory
        return Laboratory(project).projection()
    except (ImportError, ValueError, OSError, KeyError, TypeError):
        return {**unavailable, "reason": "LABORATORY_EVIDENCE_UNAVAILABLE"}


def _release_projection() -> dict[str, object]:
    manifest_path = Path(__file__).resolve().parents[2] / "release-manifest.json"
    manifest: dict[str, object] = {}
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            manifest = {}
    release_id = str(manifest.get("release_id") or os.getenv("AI_BUILDER_OS_RELEASE_ID", "unidentified")).strip() or "unidentified"
    content_sha256 = str(manifest.get("content_sha256") or os.getenv("AI_BUILDER_OS_RELEASE_SHA256", "")).strip()
    rollback_id = str(manifest.get("rollback_release_id") or os.getenv("AI_BUILDER_OS_ROLLBACK_RELEASE_ID", "")).strip()
    return {
        "authority": "release-manifest-read-only",
        "release_id": release_id,
        "content_sha256": content_sha256 if len(content_sha256) == 64 else "",
        "rollback_release_id": rollback_id,
    }


def create_app(
    service: DeploymentService | None = None,
    *,
    console_dist: Path | None = None,
    execution_graph_projection: Callable[[], dict[str, object]] | None = None,
    laboratory_projection: Callable[[], dict[str, object]] | None = None,
) -> FastAPI:
    deployment_service = service or DeploymentService.from_environment()
    graph_projection = execution_graph_projection or _empty_execution_graph_projection
    app = FastAPI(title="AI Builder OS Deployment API", version="1.0.0", docs_url=None, redoc_url=None)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/projects")
    def projects() -> dict[str, object]:
        return {"projects": deployment_service.list_projects()}

    @app.get("/api/v1/release")
    def release_projection() -> dict[str, object]:
        return _release_projection()

    @app.get("/api/v1/local-intelligence")
    def local_intelligence_projection() -> dict[str, object]:
        observation = discover_local_hardware(observed_at=datetime.now(timezone.utc).isoformat())
        profile = profile_from_observation(
            observation,
            model="qwen3.5:9b-q4_K_M",
            version="locally-observed",
            quantisation="q4_K_M",
            context_window=16_384,
            licensed=True,
        )
        public_profile = profile.to_dict()
        public_profile.pop("hardware_identity", None)
        available = observation.runtime_available and profile.state.value == "available"
        return {
            "authority": "controller-read-only",
            "available": available,
            "reason": "" if available else observation.state_reason or "LOCAL_RUNTIME_UNAVAILABLE",
            "hardware": observation.public_projection(),
            "profiles": [public_profile] if available else [],
            "eligibility": {
                "state": "insufficient_evidence",
                "reason": "MINIMUM_SUCCESSFUL_OUTCOMES_NOT_MET",
                "fallback": "governed_codex",
            },
        }

    @app.get("/api/v1/execution-graphs")
    def execution_graphs() -> dict[str, object]:
        projection = graph_projection()
        if projection.get("authority") != "controller-read-only":
            raise HTTPException(status_code=503, detail="Execution graph projection is not controller-authoritative")
        return projection

    @app.get("/operations/laboratory")
    def laboratory_route():
        return RedirectResponse(url="../#laboratory", status_code=307)

    @app.get("/api/v1/laboratory")
    def laboratory() -> dict[str, object]:
        try:
            value = (laboratory_projection or _laboratory_projection)()
            if value.get("authority") != "controller-read-only":
                raise ValueError("Invalid laboratory authority")
            return value
        except (ValueError, OSError, KeyError, TypeError):
            raise HTTPException(status_code=503, detail="Laboratory evidence unavailable")

    @app.get("/api/v1/projects/{project_id}")
    def project(project_id: str) -> dict[str, object]:
        try:
            return deployment_service.project_view(project_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/v1/projects/{project_id}/history")
    def history(project_id: str, limit: int = 25) -> dict[str, object]:
        try:
            return {"history": deployment_service.history(project_id, limit=min(max(limit, 1), 100))}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/v1/projects/{project_id}/logs")
    def logs(project_id: str, reference: str) -> dict[str, str]:
        try:
            return {"reference": reference, "content": deployment_service.log(project_id, reference)}
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v1/projects/{project_id}/preflight")
    def preflight(project_id: str, request: PreflightRequest) -> dict[str, object]:
        try:
            return deployment_service.preflight(
                project_id,
                migration_authorization_id=request.migration_authorization_id,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/projects/{project_id}/deploy")
    def deploy(
        project_id: str,
        request: DeployRequest,
        authorization_id: Annotated[str, Header(alias="X-AI-Builder-OS-Authorization")] = "",
    ) -> dict[str, object]:
        try:
            return deployment_service.deploy(
                project_id,
                version=request.version,
                commit_sha=request.commit_sha,
                authorization_id=authorization_id,
                migration_authorization_id=request.migration_authorization_id,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    @app.post("/api/v1/projects/{project_id}/rollback")
    def rollback(
        project_id: str,
        authorization_id: Annotated[str, Header(alias="X-AI-Builder-OS-Authorization")] = "",
    ) -> dict[str, object]:
        try:
            return deployment_service.rollback(project_id, authorization_id=authorization_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc

    static_root = console_dist or _console_dist()
    if static_root.is_dir():
        app.mount("/", StaticFiles(directory=static_root, html=True), name="deployment-console")

    return app


app = create_app()
