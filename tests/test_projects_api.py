from pathlib import Path

from httpx import AsyncClient


async def test_project_list_is_empty_at_start(client: AsyncClient) -> None:
    response = await client.get("/api/projects")

    assert response.status_code == 200
    assert response.json() == []


async def test_add_project_returns_folder_name_and_full_path(
    client: AsyncClient, tmp_path: Path
) -> None:
    project_dir = tmp_path / "shop-backend"
    project_dir.mkdir()

    response = await client.post("/api/projects", json={"path": str(project_dir)})

    assert response.status_code == 201
    assert response.json() == {
        "id": 1,
        "name": "shop-backend",
        "path": str(project_dir),
    }
    list_response = await client.get("/api/projects")
    assert list_response.json() == [response.json()]


async def test_adding_same_folder_twice_keeps_one_project(
    client: AsyncClient, tmp_path: Path
) -> None:
    project_dir = tmp_path / "shop-backend"
    project_dir.mkdir()

    first = await client.post("/api/projects", json={"path": str(project_dir)})
    second = await client.post("/api/projects", json={"path": str(project_dir)})

    assert second.status_code == 200
    assert second.json() == first.json()
    list_response = await client.get("/api/projects")
    assert list_response.json() == [first.json()]


async def test_adding_same_folder_in_another_case_keeps_one_project(
    client: AsyncClient, tmp_path: Path
) -> None:
    project_dir = tmp_path / "Shop-Backend"
    project_dir.mkdir()

    first = await client.post("/api/projects", json={"path": str(project_dir)})
    second = await client.post("/api/projects", json={"path": str(project_dir).lower()})

    assert second.status_code == 200
    assert second.json() == first.json()
    list_response = await client.get("/api/projects")
    assert list_response.json() == [first.json()]


async def test_add_project_with_unknown_path_returns_400(
    client: AsyncClient, tmp_path: Path
) -> None:
    missing_dir = tmp_path / "missing"

    response = await client.post("/api/projects", json={"path": str(missing_dir)})

    assert response.status_code == 400
    assert str(missing_dir) in response.json()["detail"]
    list_response = await client.get("/api/projects")
    assert list_response.json() == []


async def test_add_project_with_file_path_returns_400(
    client: AsyncClient, tmp_path: Path
) -> None:
    file_path = tmp_path / "notes.txt"
    file_path.write_text("hello", encoding="utf-8")

    response = await client.post("/api/projects", json={"path": str(file_path)})

    assert response.status_code == 400
    list_response = await client.get("/api/projects")
    assert list_response.json() == []


async def test_add_project_with_blank_path_returns_400(client: AsyncClient) -> None:
    response = await client.post("/api/projects", json={"path": "   "})

    assert response.status_code == 400
    list_response = await client.get("/api/projects")
    assert list_response.json() == []
