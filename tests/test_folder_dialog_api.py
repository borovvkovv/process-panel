from pathlib import Path

from httpx import AsyncClient

from tests.fakes import FakeFolderPicker


async def test_folder_dialog_returns_selected_path(
    client: AsyncClient, picker: FakeFolderPicker, tmp_path: Path
) -> None:
    picker.selected = str(tmp_path)

    response = await client.post("/api/folder-dialog")

    assert response.status_code == 200
    assert response.json() == {"path": str(tmp_path)}
    assert picker.calls == 1


async def test_folder_dialog_returns_null_when_cancelled(
    client: AsyncClient,
) -> None:
    response = await client.post("/api/folder-dialog")

    assert response.status_code == 200
    assert response.json() == {"path": None}


async def test_folder_dialog_failure_returns_500(
    client: AsyncClient, picker: FakeFolderPicker
) -> None:
    picker.error = OSError("COM is not available")

    response = await client.post("/api/folder-dialog")

    assert response.status_code == 500
