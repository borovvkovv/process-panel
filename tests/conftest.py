from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import AsyncClient

from process_panel.app import create_app
from tests.fakes import FakeFolderPicker
from tests.http_client import open_client


@pytest.fixture
def picker() -> FakeFolderPicker:
    return FakeFolderPicker()


@pytest.fixture
async def client(
    tmp_path: Path, picker: FakeFolderPicker
) -> AsyncIterator[AsyncClient]:
    frontend_dir = tmp_path / "dist"
    frontend_dir.mkdir()
    app = create_app(frontend_dir=frontend_dir, pick_folder=picker)
    async with open_client(app) as client:
        yield client
