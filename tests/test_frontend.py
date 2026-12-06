from pathlib import Path

from httpx import ASGITransport, AsyncClient

from process_panel.app import create_app


async def test_serves_built_frontend(tmp_path: Path) -> None:
    frontend_dir = tmp_path / "dist"
    frontend_dir.mkdir()
    (frontend_dir / "index.html").write_text(
        "<!doctype html><title>Панель</title>", encoding="utf-8"
    )
    assets_dir = frontend_dir / "assets"
    assets_dir.mkdir()
    (assets_dir / "app.js").write_text("console.log('panel')", encoding="utf-8")

    app = create_app(frontend_dir=frontend_dir)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://panel.test") as client:
        index = await client.get("/")
        script = await client.get("/assets/app.js")

    assert index.status_code == 200
    assert index.headers["content-type"].startswith("text/html")
    assert "Панель" in index.text
    assert script.status_code == 200
    assert script.text == "console.log('panel')"


async def test_missing_built_frontend_returns_503(tmp_path: Path) -> None:
    app = create_app(frontend_dir=tmp_path / "missing-dist")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://panel.test") as client:
        response = await client.get("/")

    assert response.status_code == 503
    assert "npm run build" in response.text
