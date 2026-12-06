"""HTTP API of the panel."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel

from .dialog import FolderPicker, WindowsFolderPicker
from .frontend import mount_frontend
from .projects import InvalidProjectPath, Project, ProjectList


class AddProjectRequest(BaseModel):
    path: str


class FolderDialogResult(BaseModel):
    path: str | None


def create_app(
    *,
    pick_folder: FolderPicker | None = None,
    frontend_dir: Path | None = None,
) -> FastAPI:
    app = FastAPI(title="Process Panel")
    projects = ProjectList()
    picker: FolderPicker = pick_folder or WindowsFolderPicker()

    @app.get("/api/projects")
    async def list_projects() -> list[Project]:
        return projects.all()

    @app.post("/api/projects", status_code=201)
    async def add_project(payload: AddProjectRequest, response: Response) -> Project:
        try:
            project, created = projects.add(payload.path)
        except InvalidProjectPath as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        response.status_code = 201 if created else 200
        return project

    @app.post("/api/folder-dialog")
    async def open_folder_dialog() -> FolderDialogResult:
        try:
            path = await picker.pick()
        except OSError as error:
            raise HTTPException(
                status_code=500,
                detail="Не удалось открыть диалог выбора папки",
            ) from error
        return FolderDialogResult(path=path)

    mount_frontend(app, frontend_dir)
    return app
