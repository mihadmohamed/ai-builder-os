from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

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


def create_app(service: DeploymentService | None = None, *, console_dist: Path | None = None) -> FastAPI:
    deployment_service = service or DeploymentService.from_environment()
    app = FastAPI(title="AI Builder OS Deployment API", version="1.0.0", docs_url=None, redoc_url=None)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/v1/projects")
    def projects() -> dict[str, object]:
        return {"projects": deployment_service.list_projects()}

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
