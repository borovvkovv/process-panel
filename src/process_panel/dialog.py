"""Folder picker dialog of the panel."""

from __future__ import annotations

import asyncio
import ctypes
import uuid
from ctypes import POINTER, WINFUNCTYPE, byref, c_uint, c_void_p, cast
from ctypes.wintypes import DWORD, HWND, LPCWSTR, LPWSTR
from typing import Protocol

_HRESULT = ctypes.c_long
_ULONG = ctypes.c_ulong

_COINIT_APARTMENTTHREADED = 0x2
_CLSCTX_INPROC_SERVER = 0x1
_ERROR_CANCELLED = 0x800704C7
_FOS_PICKFOLDERS = 0x20
_FOS_FORCEFILESYSTEM = 0x40
_FOS_PATHMUSTEXIST = 0x800
_SIGDN_FILESYSPATH = 0x80058000

_IUNKNOWN_RELEASE = 2
_IMODAL_WINDOW_SHOW = 3
_IFILE_DIALOG_SET_OPTIONS = 9
_IFILE_DIALOG_SET_TITLE = 17
_IFILE_DIALOG_GET_RESULT = 20
_ISHELL_ITEM_GET_DISPLAY_NAME = 5

_DIALOG_TITLE = "Выберите папку проекта"


class FolderPicker(Protocol):
    async def pick(self) -> str | None: ...


class WindowsFolderPicker:
    """Opens the Explorer folder picker in a separate STA thread."""

    async def pick(self) -> str | None:
        return await asyncio.to_thread(show_folder_dialog)


class _Guid(ctypes.Structure):
    _fields_ = (
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    )

    @classmethod
    def from_string(cls, value: str) -> _Guid:
        return cls.from_buffer_copy(uuid.UUID(value).bytes_le)


_CLSID_FILE_OPEN_DIALOG = _Guid.from_string("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7")
_IID_IFILE_OPEN_DIALOG = _Guid.from_string("D57C7288-D4AD-4768-BE02-9D969532D960")


_ole32 = ctypes.WinDLL("ole32")
_ole32.CoInitializeEx.argtypes = (c_void_p, DWORD)
_ole32.CoInitializeEx.restype = _HRESULT
_ole32.CoUninitialize.argtypes = ()
_ole32.CoUninitialize.restype = None
_ole32.CoCreateInstance.argtypes = (
    POINTER(_Guid),
    c_void_p,
    DWORD,
    POINTER(_Guid),
    POINTER(c_void_p),
)
_ole32.CoCreateInstance.restype = _HRESULT
_ole32.CoTaskMemFree.argtypes = (c_void_p,)
_ole32.CoTaskMemFree.restype = None

_Show = WINFUNCTYPE(_HRESULT, c_void_p, HWND)
_SetOptions = WINFUNCTYPE(_HRESULT, c_void_p, DWORD)
_SetTitle = WINFUNCTYPE(_HRESULT, c_void_p, LPCWSTR)
_GetResult = WINFUNCTYPE(_HRESULT, c_void_p, POINTER(c_void_p))
_GetDisplayName = WINFUNCTYPE(_HRESULT, c_void_p, c_uint, POINTER(LPWSTR))
_Release = WINFUNCTYPE(_ULONG, c_void_p)


def show_folder_dialog() -> str | None:
    """Show the folder picker and return the selected path, or None."""
    result = _ole32.CoInitializeEx(None, _COINIT_APARTMENTTHREADED)
    _check(result, "Не удалось инициализировать COM")
    try:
        dialog = _create_dialog()
        try:
            _check(
                _SetOptions(_vtable_entry(dialog, _IFILE_DIALOG_SET_OPTIONS))(
                    dialog,
                    _FOS_PICKFOLDERS | _FOS_FORCEFILESYSTEM | _FOS_PATHMUSTEXIST,
                ),
                "Не удалось настроить диалог",
            )
            _check(
                _SetTitle(_vtable_entry(dialog, _IFILE_DIALOG_SET_TITLE))(
                    dialog, _DIALOG_TITLE
                ),
                "Не удалось задать заголовок диалога",
            )
            # The dialog has no owner window: an owner from another process can
            # make IFileOpenDialog::Show fail with E_FAIL.
            result = _Show(_vtable_entry(dialog, _IMODAL_WINDOW_SHOW))(dialog, None)
            if _unsigned(result) == _ERROR_CANCELLED:
                return None
            _check(result, "Не удалось показать диалог")
            return _read_selected_path(dialog)
        finally:
            _Release(_vtable_entry(dialog, _IUNKNOWN_RELEASE))(dialog)
    finally:
        _ole32.CoUninitialize()


def _create_dialog() -> c_void_p:
    dialog = c_void_p()
    _check(
        _ole32.CoCreateInstance(
            byref(_CLSID_FILE_OPEN_DIALOG),
            None,
            _CLSCTX_INPROC_SERVER,
            byref(_IID_IFILE_OPEN_DIALOG),
            byref(dialog),
        ),
        "Не удалось создать диалог",
    )
    if not dialog.value:
        raise OSError("Диалог не создан")
    return dialog


def _read_selected_path(dialog: c_void_p) -> str:
    shell_item = c_void_p()
    _check(
        _GetResult(_vtable_entry(dialog, _IFILE_DIALOG_GET_RESULT))(
            dialog, byref(shell_item)
        ),
        "Не удалось получить выбранную папку",
    )
    if not shell_item.value:
        raise OSError("Диалог не вернул папку")
    try:
        name = LPWSTR()
        _check(
            _GetDisplayName(_vtable_entry(shell_item, _ISHELL_ITEM_GET_DISPLAY_NAME))(
                shell_item, _SIGDN_FILESYSPATH, byref(name)
            ),
            "Не удалось получить путь папки",
        )
        if not name.value:
            raise OSError("Диалог вернул пустой путь")
        return name.value
    finally:
        _ole32.CoTaskMemFree(cast(name, c_void_p))
        _Release(_vtable_entry(shell_item, _IUNKNOWN_RELEASE))(shell_item)


def _vtable_entry(interface: c_void_p, index: int) -> int:
    vtable = cast(interface, POINTER(POINTER(c_void_p))).contents
    return int(vtable[index])


def _check(result: int, action: str) -> None:
    if result < 0:
        raise OSError(f"{action}: HRESULT 0x{_unsigned(result):08X}")


def _unsigned(value: int) -> int:
    return value & 0xFFFFFFFF
