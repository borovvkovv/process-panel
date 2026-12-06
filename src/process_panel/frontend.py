"""Static frontend served by the panel."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

_NOT_BUILT_PAGE = """<!doctype html>
<html lang="ru">
<head><meta charset="utf-8"><title>Панель не собрана</title></head>
<body>
<p>Фронтенд не собран. Выполните <code>npm run build</code> в папке <code>frontend</code>.</p>
</body>
</html>
"""


def default_frontend_dir() -> Path:
    """Directory with the built frontend inside the repository."""
    return Path(__file__).resolve().parents[2] / "frontend" / "dist"


def mount_frontend(app: FastAPI, frontend_dir: Path | None = None) -> None:
    """Serve the built frontend, or explain why it is missing."""
    frontend = frontend_dir if frontend_dir is not None else default_frontend_dir()
    if (frontend / "index.html").is_file():
        app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
        return

    @app.get("/", response_class=HTMLResponse)
    async def frontend_not_built() -> HTMLResponse:
        return HTMLResponse(_NOT_BUILT_PAGE, status_code=503)
