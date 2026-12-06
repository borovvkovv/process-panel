"""HTTP API of the panel."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .dialog import FolderPicker, WindowsFolderPicker
from .projects import InvalidProjectPath, Project, ProjectList

_NOT_BUILT_PAGE = """<!doctype html>
<html lang="ru">
<head><meta charset="utf-8"><title>Панель не собрана</title></head>
<body>
<p>Фронтенд не собран. Выполните <code>npm run build</code> в папке <code>frontend</code>.</p>
</body>
</html>
"""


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

    frontend = frontend_dir if frontend_dir is not None else default_frontend_dir()
    if (frontend / "index.html").is_file():
        app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    else:

        @app.get("/", response_class=HTMLResponse)
        async def frontend_not_built() -> HTMLResponse:
            return HTMLResponse(_NOT_BUILT_PAGE, status_code=503)

    return app


def default_frontend_dir() -> Path:
    """Directory with the built frontend inside the repository."""
    return Path(__file__).resolve().parents[2] / "frontend" / "dist"
