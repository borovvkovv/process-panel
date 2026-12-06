from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from process_panel.app import create_app
from tests.fakes import FakeFolderPicker


@pytest.fixture
def picker() -> FakeFolderPicker:
    return FakeFolderPicker()


@pytest.fixture
async def client(tmp_path: Path, picker: FakeFolderPicker) -> AsyncIterator[AsyncClient]:
    frontend_dir = tmp_path / "dist"
    frontend_dir.mkdir()
    app = create_app(frontend_dir=frontend_dir, pick_folder=picker)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://panel.test") as client:
        yield client
