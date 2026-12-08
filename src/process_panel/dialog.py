"""Folder picker dialog of the panel."""

from __future__ import annotations

import asyncio
import subprocess
import sys
from typing import Protocol

_DIALOG_TITLE = "Выберите папку проекта"
_DIALOG_MODULE = "process_panel.dialog_process"
_OUTPUT_ENCODING = "utf-8"
_NO_WINDOW: int = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class FolderPicker(Protocol):
    async def pick(self) -> str | None: ...


class TkFolderPicker:
    """Shows the folder picker in a short-lived separate process."""

    async def pick(self) -> str | None:
        return await asyncio.to_thread(show_folder_dialog)


def show_folder_dialog() -> str | None:
    """Show the folder picker and return the selected path, or None."""
    command = [sys.executable, "-m", _DIALOG_MODULE, _DIALOG_TITLE]
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            check=False,
            creationflags=_NO_WINDOW,
        )
    except OSError as error:
        raise OSError(f"Не удалось запустить диалог выбора папки: {error}") from error
    return parse_dialog_result(completed.returncode, completed.stdout, completed.stderr)


def parse_dialog_result(returncode: int, stdout: bytes, stderr: bytes) -> str | None:
    """Read the dialog process result: a path, None for cancel, or an error."""
    if returncode != 0:
        details = _decode(stderr).strip()
        message = f"Диалог выбора папки завершился с ошибкой, код {returncode}"
        if details:
            message = f"{message}: {details}"
        raise OSError(message)
    return _decode(stdout).rstrip("\r\n") or None


def _decode(data: bytes) -> str:
    return data.decode(_OUTPUT_ENCODING, errors="replace")
