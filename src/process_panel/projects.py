"""Domain model for projects added to the panel."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Project:
    id: int
    path: str
    name: str


class InvalidProjectPath(ValueError):
    """The path cannot be added as a project."""


class ProjectList:
    """Projects added to the panel, kept in memory."""

    def __init__(self) -> None:
        self._projects: list[Project] = []
        self._projects_by_path: dict[str, Project] = {}
        self._next_id = 1

    def all(self) -> list[Project]:
        return list(self._projects)

    def add(self, raw_path: str) -> tuple[Project, bool]:
        """Add a project. Return it and whether the list changed."""
        path = _resolve_project_path(raw_path)
        key = os.path.normcase(str(path))
        existing = self._projects_by_path.get(key)
        if existing is not None:
            return existing, False

        project = Project(
            id=self._next_id,
            path=str(path),
            name=path.name or path.anchor,
        )
        self._next_id += 1
        self._projects.append(project)
        self._projects_by_path[key] = project
        return project, True


def _resolve_project_path(raw_path: str) -> Path:
    raw_path = raw_path.strip()
    if not raw_path:
        raise InvalidProjectPath("Путь не указан")

    try:
        candidate = Path(raw_path)
        exists = candidate.exists()
        is_directory = exists and candidate.is_dir()
        resolved = candidate.resolve() if is_directory else None
    except (OSError, ValueError) as error:
        raise InvalidProjectPath(f"Не удалось прочитать путь: {raw_path}") from error

    if not exists:
        raise InvalidProjectPath(f"Папка не существует: {raw_path}")
    if not is_directory:
        raise InvalidProjectPath(f"Путь не является папкой: {raw_path}")
    if resolved is None:
        raise InvalidProjectPath(f"Не удалось прочитать путь: {raw_path}")
    return resolved
