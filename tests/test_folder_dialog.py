import subprocess
import sys

import pytest

from process_panel.dialog import parse_dialog_result


def completed(
    returncode: int = 0, stdout: bytes = b"", stderr: bytes = b""
) -> subprocess.CompletedProcess[bytes]:
    return subprocess.CompletedProcess([], returncode, stdout=stdout, stderr=stderr)


def test_returns_selected_path() -> None:
    stdout = "C:/Проекты/Мой проект\n".encode()

    assert parse_dialog_result(completed(stdout=stdout)) == "C:/Проекты/Мой проект"


def test_returns_none_when_dialog_is_cancelled() -> None:
    assert parse_dialog_result(completed()) is None


def test_raises_error_when_process_fails() -> None:
    stderr = "Tk не загрузился".encode()

    with pytest.raises(OSError) as error:
        parse_dialog_result(completed(returncode=1, stderr=stderr))

    assert "код 1" in str(error.value)
    assert "Tk не загрузился" in str(error.value)


def test_strips_trailing_line_break() -> None:
    assert parse_dialog_result(completed(stdout=b"C:/work\r\n")) == "C:/work"


def test_main_writes_selected_path(
    monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    options: list[dict[str, object]] = []

    def fake_askdirectory(**values: object) -> str:
        options.append(values)
        return "C:/Проекты/Мой проект"

    monkeypatch.setattr("tkinter.filedialog.askdirectory", fake_askdirectory)

    from process_panel import dialog_process

    exit_code = dialog_process.main(["dialog_process", "Мой заголовок"])

    assert exit_code == 0
    assert options[0]["title"] == "Мой заголовок"
    assert capsysbinary.readouterr().out == "C:/Проекты/Мой проект\n".encode()


def test_main_writes_nothing_when_dialog_is_cancelled(
    monkeypatch: pytest.MonkeyPatch, capsysbinary: pytest.CaptureFixture[bytes]
) -> None:
    def fake_askdirectory(**values: object) -> str:
        return ""

    monkeypatch.setattr("tkinter.filedialog.askdirectory", fake_askdirectory)

    from process_panel import dialog_process

    exit_code = dialog_process.main(["dialog_process", "Мой заголовок"])

    assert exit_code == 0
    assert capsysbinary.readouterr().out == b""


def test_dialog_module_imports_without_tk_or_ctypes() -> None:
    script = (
        "import sys\n"
        "import process_panel.dialog\n"
        "assert 'ctypes' not in sys.modules, 'the dialog module loads ctypes'\n"
        "assert 'tkinter' not in sys.modules, 'the dialog module loads tkinter'\n"
    )

    completed = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, check=False
    )

    assert completed.returncode == 0, completed.stderr.decode(errors="replace")
