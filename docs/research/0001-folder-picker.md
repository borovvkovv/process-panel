# Выбор папки: ctypes, альтернативы и границы браузера

**Дата проверки**: 2026-12-06.
**Среда проверки**: Windows 10.0.26300, Python 3.13.3, Tk 8.6.15, Windows SDK 10.0.19041.0, PowerShell 7.7 на .NET 11.
**Расположение**: `docs/research/0001-folder-picker.md`.
**Причина пути**: в `docs/` была только папка `adr/`, другой конвенции записей нет. Поэтому создана папка `docs/research/`.
**Статус**: решение принято. Диалог заменяется на `tkinter.filedialog.askdirectory` в отдельном короткоживущем процессе. Реализация — в #9. Раздел 2 описывает COM-код до замены.

## Краткий ответ

1. Браузер не отдаёт абсолютный путь выбранной папки. Ни File System Access API, ни `<input type="file" webkitdirectory>` не дают путь. Поэтому `POST /api/projects {path}` напрямую из фронтенда невозможен. Единственный вариант — серверный обозреватель каталогов, которым управляет веб-интерфейс.
2. Код `dialog.py` в основном корректен. Порядок vtable, CLSID, IID, HRESULT, STA и `Release` совпадают с документацией. Локальный зонд подтвердил работу слотов.
3. Но есть доказанный дефект: вызов `SetOptions` теряет флаг `FOS_NOCHANGEDIR`. Диалог может сменить рабочий каталог процесса.
4. Слой ctypes слишком низкоуровневый для задачи. `tkinter.filedialog.askdirectory` в CPython 3.13 на Windows уже вызывает тот же современный `IFileOpenDialog`. Отдельный короткоживущий процесс снимает ограничения Tk.
5. `psutil` не может заменить диалог. Он читает процессы, порты и систему, но не показывает окна.

## 1. Может ли браузерный фронтенд дать абсолютный путь папки?

### Короткий ответ

Нет. Браузер намеренно скрывает путь файловой системы. `showDirectoryPicker()` возвращает непрозрачный handle. `webkitdirectory` даёт только относительный путь внутри выбранной папки. Значение `<input type="file">` всегда подменено на `C:\fakepath\...`. Поэтому путь для `POST /api/projects` из браузера получить нельзя.

### Доказательства

| Утверждение | Источник | Свежесть |
| --- | --- | --- |
| `showDirectoryPicker()` возвращает `FileSystemDirectoryHandle`, а не строку пути. | [Спецификация File System Access, § 3.5](https://wicg.github.io/file-system-access/#api-showdirectorypicker) | Черновик WICG от 2025-10-10. |
| Спецификация добавляет к `FileSystemHandle` только `queryPermission()` и `requestPermission()`. | [File System Access, § 2.3](https://wicg.github.io/file-system-access/#api-filesystemhandle) | Черновик WICG от 2025-10-10. |
| У `FileSystemHandle` есть только `kind` и `name`, свойства пути нет. | [MDN: FileSystemHandle](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemHandle) | Проверено 2026-12-06; статус Baseline с марта 2023. |
| `FileSystemDirectoryHandle` даёт `getDirectoryHandle()`, `getFileHandle()`, `resolve()` и итераторы. Пути среди методов нет. | [MDN: FileSystemDirectoryHandle](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemDirectoryHandle) | Проверено 2026-12-06. |
| `resolve()` возвращает массив имён каталогов, а не абсолютный путь. | [MDN: FileSystemDirectoryHandle, пример resolve](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemDirectoryHandle#return_file_path) | Проверено 2026-12-06. |
| `webkitRelativePath` задаётся как относительный путь от выбранного каталога. | [File and Directory Entries API, § 4](https://wicg.github.io/entries-api/#dom-file-webkitrelativepath) | Черновик WICG от 2025-02-04. |
| Пример спецификации: для папки `to_upload` путь равен `to_upload/a/b/1.txt`. | [Entries API, § 5](https://wicg.github.io/entries-api/#html-forms) | Черновик WICG от 2025-02-04. |
| `webkitRelativePath` не содержит буквы диска и корня файловой системы. | [MDN: File.webkitRelativePath](https://developer.mozilla.org/en-US/docs/Web/API/File/webkitRelativePath) | Baseline 2025, доступно с августа 2025. |
| Значение файлового input всегда равно `C:\fakepath\` плюс имя файла. Это не настоящий путь. | [MDN: `<input type="file">`, раздел Value](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/file#value) | Проверено 2026-12-06. |
| Подмена пути сделана намеренно, чтобы сайт не узнал структуру каталогов пользователя. | [HTML Standard: fakepath](https://html.spec.whatwg.org/multipage/input.html#fakepath-srsly) | Ссылка из MDN, проверена 2026-12-06. |
| `showDirectoryPicker()` помечен как Experimental и Limited availability. | [MDN: showDirectoryPicker](https://developer.mozilla.org/en-US/docs/Web/API/Window/showDirectoryPicker) | Проверено 2026-12-06. |
| Для вызова нужен secure context и transient user activation. | [MDN: showDirectoryPicker, раздел Security](https://developer.mozilla.org/en-US/docs/Web/API/Window/showDirectoryPicker#security) | Проверено 2026-12-06. |
| API работает в большинстве Chromium-браузеров; в Brave он за флагом. | [Chrome for Developers: File System Access API](https://developer.chrome.com/docs/capabilities/web-apis/file-system-access) | Материал опубликован 2024-08-19. |
| Спецификация является черновиком сообщества W3C, а не стандартом W3C. | [File System Access, статус документа](https://wicg.github.io/file-system-access/#sotd) | Черновик от 2025-10-10. |

### Вывод по вопросу 1

Handle привязан к origin и к разрешению пользователя. Серверный процесс не может превратить handle в путь. Даже успешный выбор не даёт строку для API.

Загрузка файлов через `webkitdirectory` тоже не решает задачу. Она копирует содержимое, а не сообщает путь. Сервер получил бы данные, но не каталог проекта.

Единственный вариант с путём для бэкенда — серверный обозреватель каталогов. Веб-интерфейс показывает список папок. Бэкенд возвращает имена и принимает выбранный путь. Это уже не системный диалог, а отдельный экран. Для пользователя это привычнее, но путь нужен серверу. Стандарта, который отдаёт абсолютный путь, нет.

## 2. Корректен ли текущий код на ctypes?

### Короткий ответ

Да, по ABI и COM-протоколу код корректен. Это подтверждают документация Microsoft и локальный зонд без показа окна. Но код нарушает документированную рекомендацию для `SetOptions`. Один флаг теряется, и рабочий каталог процесса может измениться.

### Что проверено и совпадает

| Элемент кода | Значение | Документ Microsoft | Результат |
| --- | --- | --- | --- |
| `Release` в vtable | слот 2 | [IUnknown](https://learn.microsoft.com/en-us/windows/win32/api/unknwn/nn-unknwn-iunknown) | Верно. |
| `IModalWindow::Show` | слот 3 | [IModalWindow](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-imodalwindow), [Show](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-imodalwindow-show) | Верно. |
| `IFileDialog::SetOptions` | слот 9 | [SetOptions](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ifiledialog-setoptions) | Верно. |
| `IFileDialog::SetTitle` | слот 17 | [IFileDialog](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifiledialog) | Верно. |
| `IFileDialog::GetResult` | слот 20 | [GetResult](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ifiledialog-getresult) | Верно. |
| `IShellItem::GetDisplayName` | слот 5 | [IShellItem](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ishellitem), [GetDisplayName](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ishellitem-getdisplayname) | Верно. |
| `CLSID_FileOpenDialog` | `DC1C5A9C-...` | [Common Item Dialog](https://learn.microsoft.com/en-us/windows/win32/shell/common-file-dialog) | Верно. |
| `IID_IFileOpenDialog` | `D57C7288-...` | [IFileOpenDialog](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifileopendialog) | Верно. |
| Флаги `FOS_PICKFOLDERS`, `FOS_FORCEFILESYSTEM`, `FOS_PATHMUSTEXIST` | `0x20`, `0x40`, `0x800` | [FILEOPENDIALOGOPTIONS](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/ne-shobjidl_core-_fileopendialogoptions) | Верно. |
| `SIGDN_FILESYSPATH` | `0x80058000` | [SIGDN](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/ne-shobjidl_core-sigdn) | Верно. |
| Отмена диалога | `HRESULT_FROM_WIN32(ERROR_CANCELLED)` | [IModalWindow::Show](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-imodalwindow-show) | Верно. |
| `CoInitializeEx(NULL, COINIT_APARTMENTTHREADED)` | STA | [CoInitializeEx](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-coinitializeex) | Верно. |
| Баланс `CoUninitialize` | включая `S_FALSE` | [CoUninitialize](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-couninitialize) | Верно. |
| `CoCreateInstance` с `CLSCTX_INPROC_SERVER` | `1` | [CoCreateInstance](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-cocreateinstance) | Верно. |
| Освобождение строки `GetDisplayName` | `CoTaskMemFree` | [GetDisplayName, Remarks](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ishellitem-getdisplayname) | Верно. |
| `Show(NULL)` | владелец не задан | [Show](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-imodalwindow-show) | Допустимо: `hwndOwner` может быть `NULL`. |

Порядок методов сверен с файлом `ShObjIdl_core.idl` из Windows SDK 10.0.19041.0. В нём `SetOptions` идёт после `Unadvise`, а `GetResult` после `SetFileNameLabel`. Это те же номера слотов, что в коде.

Страницы Microsoft Learn проверены 2026-12-06. Даты обновления: `SetOptions`, `Show` и `GetDisplayName` — 2024-02-22; `CoInitializeEx` — 2024-11-12; `GetResult` — 2021-10-13; `Common Item Dialog` — 2026-07-17.

### Локальная проверка

Зонд создал объект `IFileOpenDialog`, но не показывал окно. Код зонда лежит вне репозитория. Проверка выполнена 2026-12-06 на Python 3.13.3.

```text
sizeof(GUID) = 16
sizeof(c_long) = 4
CoInitializeEx: 0x00000000
CoCreateInstance(IFileOpenDialog): 0x00000000
QueryInterface(IFileDialog): 0x00000000
GetOptions before SetOptions: flags=0x1808
SetOptions(0x860): 0x00000000
GetOptions after SetOptions: flags=0x1860
SetTitle(slot 17): 0x00000000
GetResult before Show: 0x8000FFFF
Release: 0
```

`0x1808` — это `FOS_PATHMUSTEXIST | FOS_FILEMUSTEXIST | FOS_NOCHANGEDIR`. Документация называет эти флаги значениями по умолчанию для Open-диалога.

### Доказанные дефекты и хрупкости

| № | Проблема | Доказательство | Последствие |
| --- | --- | --- | --- |
| 1 | `SetOptions` вызывается с литералом, а не с `GetOptions() \| flags`. | `dialog.py:93-96`. Документация [SetOptions, Remarks](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nf-shobjidl_core-ifiledialog-setoptions) велит сначала вызвать `GetOptions`. | Зонд: флаг `0x8` ([`FOS_NOCHANGEDIR`](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/ne-shobjidl_core-_fileopendialogoptions)) исчез. Диалог может сменить текущий каталог процесса. |
| 2 | Смена CWD влияет на относительные пути в API. | `projects.py:60-72` разрешает относительный путь через `Path.resolve()`. | `POST /api/projects` с относительным путём может попасть в другой каталог. |
| 3 | Модуль падает при импорте вне Windows. | `dialog.py:61`: `_ole32 = ctypes.WinDLL("ole32")`. `app.py:10` импортирует модуль сразу. [`ctypes.WinDLL`](https://docs.python.org/3/library/ctypes.html#ctypes.WinDLL) есть только в Windows. | На Linux и macOS не запускается даже API. Это противоречит цели ADR. |
| 4 | Сырые индексы vtable без типа. | `dialog.py:23-28`. | Ошибка в номере вызывает случайный адрес и падение процесса. Типы не проверяются. |
| 5 | Нет защиты от параллельных запросов. | `dialog.py:41` и `app.py:45-54`. [`asyncio.to_thread`](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread) использует пул потоков. | Два одновременных POST могут открыть два диалога на разных потоках пула. |
| 6 | Нет отмены и тайм-аута. | `dialog.py:107`: `Show` блокирует поток до действия пользователя. | HTTP-запрос висит, пока диалог открыт. Закрытая вкладка не закрывает окно. |
| 7 | Ошибка COM теряется. | `app.py:49-53` возвращает общий текст 500. | В ответе нет HRESULT, диагностика затруднена. |
| 8 | Комментарий про `E_FAIL` не подтверждён. | `dialog.py:105-106` утверждает, что чужой владелец ломает `Show`. | Документация разрешает `NULL`; все примеры Microsoft вызывают `Show(NULL)`. Утверждение не доказано. |

### Минимальное исправление, если слой оставить

```python
_GetOptions = WINFUNCTYPE(_HRESULT, c_void_p, POINTER(DWORD))
options = DWORD()
_check(_GetOptions(_vtable_entry(dialog, 10))(dialog, byref(options)), "...")
_check(_SetOptions(_vtable_entry(dialog, 9))(
    dialog,
    options.value | _FOS_PICKFOLDERS | _FOS_FORCEFILESYSTEM,
), "...")
```

Это сохраняет `FOS_NOCHANGEDIR` и остальные текущие флаги. Но такой код всё равно остаётся сырым ABI-слоем.

### Вывод по вопросу 2

Код не «сломан». Он корректен для текущей Windows и текущего SDK. Риск в другом: 172 строки ручных вызовов COM не проверяются типами. Один неверный слот или флаг даёт падение либо скрытое изменение состояния процесса.

## 3. Альтернативы

### 3.1. pywin32

**Короткий ответ**: типизированного `IFileOpenDialog` в pywin32 нет. Практически доступен только dispatch-путь `win32com.client.Dispatch("Shell.Application").BrowseForFolder`. Это старый диалог с флагами `BROWSEINFO`, а не современный `IFileDialog`.

| Утверждение | Источник |
| --- | --- |
| pywin32 не умеет обращаться к «custom» COM-интерфейсам без C++-обёртки. | [comtypes: The comtypes package](https://comtypes.readthedocs.io/en/stable/) |
| `IFileDialog` наследует `IModalWindow`, а не `IDispatch`. | [IFileDialog, Inheritance](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifiledialog) |
| `Shell.BrowseForFolder` принимает флаги `BROWSEINFO` и возвращает `Folder`. | [Shell.BrowseForFolder](https://learn.microsoft.com/en-us/windows/win32/shell/shell-browseforfolder) |
| С Windows Vista Microsoft рекомендует `IFileDialog` с `FOS_PICKFOLDERS`, а не старый диалог. | [Getting a Folder's ID](https://learn.microsoft.com/en-us/windows/win32/shell/folder-id) |

Объём: около 5–15 строк. Зависимость: пакет [`pywin32`](https://pypi.org/project/pywin32/). Диалог старый, без `FOS_*`. Тестируемость: подменяемый picker, но сам диалог не проверить автоматически. Платформа: только Windows. Вывод: это не современный диалог. В его API нет FOS-флагов, только `BROWSEINFO`.

### 3.2. comtypes

**Короткий ответ**: comtypes даёт типизированные интерфейсы, но их надо описать вручную. Документация прямо описывает случай без тип-библиотеки. Методы перечисляются в порядке vtable, пропускать нельзя.

| Утверждение | Источник |
| --- | --- |
| Интерфейс описывается классом с `_iid_` и `_methods_`. | [comtypes: COM interfaces](https://comtypes.readthedocs.io/en/stable/com_interfaces.html) |
| Методы должны идти в порядке vtable. | [comtypes: The `_methods_` list](https://comtypes.readthedocs.io/en/stable/com_interfaces.html#the-methods-list) |
| `GetModule()` работает с тип-библиотеками; при их отсутствии интерфейс пишут вручную. | [comtypes: Overview](https://comtypes.readthedocs.io/en/stable/com_interfaces.html#overview) |
| Документация по потокам — заглушка, вопрос STA не решён. | [comtypes: Threading](https://comtypes.readthedocs.io/en/stable/threading.html) |

Чтобы `GetResult` попал в слот 20, нужно объявить все методы с 4-го по 20-й. Это около 17 методов `IFileDialog`, плюс `Show`, плюс три метода `IShellItem`. Итого примерно 55–70 строк описаний и 15 строк выбора.

Плюс: типы проверяются, падения из-за номера слота невозможны. Минус: COM-жизненный цикл, STA-поток и блокировка остаются. Зависимость: `comtypes` 1.5.0. Платформа: только Windows.

### 3.3. tkinter.filedialog.askdirectory

**Короткий ответ**: это самый дешёвый путь. CPython 3.13 несёт Tk 8.6.15. На Windows Tk 8.6.15 сам вызывает `IFileOpenDialog` с `FOS_PICKFOLDERS`. Отдельный процесс снимает ограничение Tk на один поток.

| Утверждение | Источник |
| --- | --- |
| CPython 3.13 собирается с Tcl/Tk 8.6.15.0. | [CPython 3.13: PCbuild/tcltk.props](https://raw.githubusercontent.com/python/cpython/3.13/PCbuild/tcltk.props) |
| `askdirectory()` вызывает Tcl-команду `tk_chooseDirectory`. | [CPython 3.13: Lib/tkinter/filedialog.py](https://raw.githubusercontent.com/python/cpython/3.13/Lib/tkinter/filedialog.py) |
| Если нет корневого окна, диалог создаёт временный root и потом удаляет его. | [CPython 3.13: Lib/tkinter/commondialog.py](https://raw.githubusercontent.com/python/cpython/3.13/Lib/tkinter/commondialog.py) |
| На Vista+ `tk_chooseDirectory` вызывает `GetFileNameVista(..., OFN_DIR_CHOOSE)`. | [Tk 8.6.15: win/tkWinDialog.c](https://raw.githubusercontent.com/tcltk/tk/core-8-6-15/win/tkWinDialog.c) |
| В этом режиме Tk ставит `FOS_PICKFOLDERS` и `FOS_FORCEFILESYSTEM`. | [Tk 8.6.15: tkWinDialog.c, GetFileNameVista](https://raw.githubusercontent.com/tcltk/tk/core-8-6-15/win/tkWinDialog.c) |
| Tk вызывает `GetOptions` перед `SetOptions`. | [Tk 8.6.15: tkWinDialog.c](https://raw.githubusercontent.com/tcltk/tk/core-8-6-15/win/tkWinDialog.c) |
| Tk нормализует возвращённый путь к прямым слэшам. | [Tk 8.6.15: tkWinDialog.c, ConvertExternalFilename](https://raw.githubusercontent.com/tcltk/tk/core-8-6-15/win/tkWinDialog.c) |
| Tk «предназначен для загрузки ровно в одном потоке». | [Tk 8.6.15: tkWinDialog.c, комментарий LoadShellProcs](https://raw.githubusercontent.com/tcltk/tk/core-8-6-15/win/tkWinDialog.c) |

Локальная проверка: `tkinter.Tcl().eval('info patchlevel')` вернул `8.6.15`. Версия Python — 3.13.3.

**Схема для сервера**: отдельный короткоживущий процесс. Он создаёт Tk в своём главном потоке, показывает диалог, печатает путь в stdout и завершается. Родитель запускает его через [`subprocess`](https://docs.python.org/3/library/subprocess.html). Да, это безопасный шаблон. Tk остаётся в одном потоке одного процесса. Uvicorn не делит с ним состояние.

Объём: около 30 строк на скрипт и асинхронную обёртку. Зависимость: стандартная библиотека и Tk из установщика Python. Платформа: Windows, Linux, macOS. На каждой ОС свой диалог. Тестируемость: picker подменяется, скрипт проверяется отдельно.

Ограничение: Tk возвращает путь с прямыми слэшами. `pathlib.Path` нормализует его при сохранении.

### 3.4. PowerShell и System.Windows.Forms.FolderBrowserDialog

**Короткий ответ**: оба хост-процесса по умолчанию работают в STA. В PowerShell 7 `FolderBrowserDialog` на .NET Core 3.1+ использует современное окно. В Windows PowerShell 5.1 остаётся старый диалог: там .NET Framework. Это рабочий вариант без Python-зависимостей, но с запуском внешнего процесса.

| Утверждение | Источник |
| --- | --- |
| В `pwsh` параметр `-STA` — значение по умолчанию. | [about_Pwsh](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pwsh) (обновлено 2026-01-18) |
| В `powershell.exe` 3.0+ STA — значение по умолчанию. | [about_PowerShell_exe](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_powershell_exe) (обновлено 2024-07-23) |
| В .NET Core 3.1 и новее `FolderBrowserDialog` использует модернизированное окно. | [FolderBrowserDialog, Remarks](https://learn.microsoft.com/en-us/dotnet/api/system.windows.forms.folderbrowserdialog?view=windowsdesktop-11.0) |
| В Windows PowerShell 5.1 диалог остаётся старым: это .NET Framework. | [FolderBrowserDialog, Remarks](https://learn.microsoft.com/en-us/dotnet/api/system.windows.forms.folderbrowserdialog?view=windowsdesktop-11.0) |
| Флаг `-MTA` меняет режим, но по умолчанию он не нужен. | [about_Pwsh](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pwsh#-mta) |
| Локально `pwsh` 7.7 работает на .NET 11 и загружает `System.Windows.Forms`. | Проверка 2026-12-06: `[Environment]::Version` = 11.0.0, `Add-Type` успешен. |

Объём: около 10 строк скрипта и 15–20 строк обёртки. Зависимость: PowerShell в Windows, без pip. Запуск процесса добавляет примерно 0,5–1 с. Платформа: только Windows. Тестируемость: picker подменяется, скрипт проверяется вручную. Риск: кодировка stdout и кавычки в пути.

### 3.5. Настольные оболочки

| Вариант | Что даёт путь | Зависимость | Объём | Цена перехода |
| --- | --- | --- | --- | --- |
| pywebview | `create_file_dialog(FOLDER_DIALOG)` возвращает кортеж путей. На Windows используется `IFileDialog` через reflection, иначе `FolderBrowserDialog`. | `pywebview`, WebView2, .NET 6+ или .NET Framework 4.6.2. | около 35 строк. | Своё окно вместо браузера. Vue и FastAPI можно сохранить. |
| Tauri | `open({ directory: true })` возвращает `string \| null`. | Rust 1.94+, plugin-dialog, системный webview. | около 40 строк кода и конфигурации. | Новый тулчейн, сборка, capabilities. Браузерный вход теряется. |
| Electron | `dialog.showOpenDialog({ properties: ['openDirectory'] })` возвращает `filePaths`. | Node.js, Electron, упаковка. | около 60 строк main и preload. | Самый тяжёлый рантайм. |

Источники: [pywebview API](https://pywebview.flowrl.com/api/), [pywebview winforms.py](https://raw.githubusercontent.com/r0x0r/pywebview/master/webview/platforms/winforms.py), [Tauri Dialog](https://v2.tauri.app/plugin/dialog/), [Tauri guest-js](https://raw.githubusercontent.com/tauri-apps/plugins-workspace/v2/plugins/dialog/guest-js/index.ts), [Electron dialog](https://www.electronjs.org/docs/latest/api/dialog).

Все три варианта дают настоящий путь. Но они меняют продукт: локальная веб-панель становится настольным приложением. Для одной кнопки «Добавить» это несоразмерно.

Переход стоит дороже самого диалога. Нужно окно, IPC и упаковка Python. Нужно обновлять два рантайма вместо одного. Браузерный вход по `http://127.0.0.1:8765` можно сохранить, но доставка приложения меняется.

### 3.6. Серверный обозреватель каталогов

Это единственный вариант с путём, который остаётся в браузере. UI запрашивает список папок у бэкенда. Бэкенд возвращает имена и принимает выбранный путь.

Объём: около 40–60 строк бэкенда и 60–100 строк Vue. Зависимостей нет. Тестируемость: лучшая, всё проверяется через HTTP. Платформа: любая. Минус: нет системного диалога, нет «Быстрого доступа» и сетевых мест. Нужно ограничить корень и проверять путь.

## 4. psutil

### Короткий ответ

`psutil` — библиотека процессов и системных метрик. Она не показывает диалоги и не выбирает папки. Упоминание в ADR относится к каталогу процессов и портам. Заменить `dialog.py` она не может.

| Утверждение | Источник |
| --- | --- |
| psutil — cross-platform библиотека для информации о процессах и загрузке системы. | [PyPI: psutil 7.2.2](https://pypi.org/project/psutil/) |
| API включает `process_iter()`, `Process.cwd()`, `net_connections()`, диски, CPU, память. | [PyPI: psutil, примеры](https://pypi.org/project/psutil/) |
| `Process.cwd()` возвращает рабочий каталог уже запущенного процесса, а не выбор пользователя. | [PyPI: psutil, Process management](https://pypi.org/project/psutil/) |
| В ADR psutil назван для чтения каталога процессов и занятых портов. | [ADR 0001, строка 5](../adr/0001-stack-python-vue.md) |
| В psutil нет функций GUI или диалогов. | [README psutil](https://github.com/giampaolo/psutil) |

Версия на 2026-12-06 — 7.2.2. Это последняя версия в реестре PyPI.

## 5. Рекомендация

### Что делать

1. Заменить `dialog.py` на `tkinter.filedialog.askdirectory` в короткоживущем процессе. Сохранить протокол `FolderPicker` и существующие тесты с fake picker.
2. Удалить 172 строки ручного COM. Оставить около 30 строк обёртки. Это убирает риск слотов vtable и падения при импорте вне Windows.
3. Если нужен именно внутрипроцессный диалог, использовать comtypes с ручным описанием. Это около 55–70 строк и всё ещё Windows-only.
4. Не использовать pywin32 ради этого диалога. Он даёт старый `BrowseForFolder`, а не `IFileDialog`.
5. Не пытаться получить путь из браузера. Это невозможно по спецификации. Если нужен выбор в UI, делать серверный обозреватель отдельной задачей.
6. Настольную оболочку рассматривать только при смене формата продукта. Самый дешёвый вариант для текущего Vue+FastAPI — pywebview.

### Сравнение вариантов

| Вариант | Зависимость | Строк кода | Тестируемость | Цена платформы |
| --- | --- | --- | --- | --- |
| Текущий ctypes | нет, но Windows API | 172 + 10 + 6 + 36 тестов | Средняя: picker подменяется, ABI нет | Только Windows; импорт ломается на других ОС |
| comtypes, ручное описание | [`comtypes` 1.5.0](https://pypi.org/project/comtypes/) | около 70–85 | Средняя: типы, но COM не тестируется | Только Windows |
| tkinter + subprocess | stdlib + Tk 8.6.15 | около 30 | Высокая: picker и процесс изолированы | Windows, Linux, macOS |
| PowerShell + WinForms | PowerShell, .NET Desktop | около 25–30 | Средняя: скрипт проверяется вручную | Только Windows |
| pywin32 BrowseForFolder | [`pywin32`](https://pypi.org/project/pywin32/) | около 15–20 | Средняя: старый диалог | Только Windows |
| Серверный обозреватель | нет | около 100–160 | Высокая: HTTP и Vue | Любая |
| pywebview | [`pywebview`](https://pypi.org/project/pywebview/), WebView2, .NET | около 35 | Низкая: нужен GUI | Windows, macOS, Linux |
| Tauri | Rust 1.94+, [plugin-dialog](https://v2.tauri.app/plugin/dialog/) | около 40 + сборка | Низкая: e2e | Windows, macOS, Linux |
| Electron | Node.js, [Electron](https://www.electronjs.org/docs/latest/api/dialog) | около 60 + сборка | Низкая: e2e | Windows, macOS, Linux |

Источники строк — разделы 3.1–3.6.

### Итог

Текущий код не ошибочен. Он корректен, кроме потери `FOS_NOCHANGEDIR`. Но он слишком низкоуровневый по цене поддержки. Стандартная библиотека Python уже решает эту задачу тем же системным диалогом.

Браузерный выбор папки для бэкенда невозможен. `psutil` к диалогу отношения не имеет. Поэтому решение сводится к одному: заменить COM-слой на Tk в отдельном процессе. Это уменьшает код, снимает Windows-зависимость импорта и сохраняет современный диалог.

## Свежесть ключевых источников

| Источник | Версия или дата | Проверено |
| --- | --- | --- |
| File System Access | Черновик WICG CG от 2025-10-10 | 2026-12-06. |
| File and Directory Entries API | Черновик WICG CG от 2025-02-04 | 2026-12-06. |
| MDN: FileSystemHandle, showDirectoryPicker, webkitRelativePath, input file | Текущие страницы; статусы Baseline указаны в таблицах | 2026-12-06. |
| Microsoft Learn: Win32 shell и COM | Обновления страниц с 2021 по 2026 год | 2026-12-06. |
| Common Item Dialog | Обновлено 2026-07-17 | 2026-12-06. |
| CPython 3.13 и Tk 8.6.15 | Ветка 3.13; локальный Tcl 8.6.15 | 2026-12-06. |
| comtypes | Документация 1.5.0 | 2026-12-06. |
| PowerShell | about_Pwsh от 2026-01-18; about_PowerShell_exe от 2024-07-23 | 2026-12-06. |
| .NET FolderBrowserDialog | Документация windowsdesktop-11.0 | 2026-12-06. |
| Tauri Dialog | Плагин требует Rust 1.94 | 2026-12-06. |
| Electron dialog | Текущая документация latest | 2026-12-06. |
| pywebview | Ветка master на GitHub | 2026-12-06. |
| psutil | 7.2.2 в PyPI | 2026-12-06. |

## Приложение: перечень источников

- Спецификации: [File System Access](https://wicg.github.io/file-system-access/), [File and Directory Entries API](https://wicg.github.io/entries-api/), [WHATWG File System](https://fs.spec.whatwg.org/).
- MDN: [showDirectoryPicker](https://developer.mozilla.org/en-US/docs/Web/API/Window/showDirectoryPicker), [FileSystemHandle](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemHandle), [FileSystemDirectoryHandle](https://developer.mozilla.org/en-US/docs/Web/API/FileSystemDirectoryHandle), [webkitRelativePath](https://developer.mozilla.org/en-US/docs/Web/API/File/webkitRelativePath), [input type=file](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/input/file).
- Microsoft Learn: [IFileDialog](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ifiledialog), [IModalWindow](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-imodalwindow), [IShellItem](https://learn.microsoft.com/en-us/windows/win32/api/shobjidl_core/nn-shobjidl_core-ishellitem), [Common Item Dialog](https://learn.microsoft.com/en-us/windows/win32/shell/common-file-dialog), [Getting a Folder's ID](https://learn.microsoft.com/en-us/windows/win32/shell/folder-id), [CoInitializeEx](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-coinitializeex), [CoUninitialize](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-couninitialize), [CoCreateInstance](https://learn.microsoft.com/en-us/windows/win32/api/combaseapi/nf-combaseapi-cocreateinstance).
- CPython: [filedialog.py](https://raw.githubusercontent.com/python/cpython/3.13/Lib/tkinter/filedialog.py), [commondialog.py](https://raw.githubusercontent.com/python/cpython/3.13/Lib/tkinter/commondialog.py), [tcltk.props](https://raw.githubusercontent.com/python/cpython/3.13/PCbuild/tcltk.props), [ctypes.WinDLL](https://docs.python.org/3/library/ctypes.html#ctypes.WinDLL), [asyncio.to_thread](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread), [subprocess](https://docs.python.org/3/library/subprocess.html).
- Tk: [win/tkWinDialog.c 8.6.15](https://raw.githubusercontent.com/tcltk/tk/core-8-6-15/win/tkWinDialog.c).
- pywin32 и comtypes: [comtypes](https://comtypes.readthedocs.io/en/stable/), [COM interfaces](https://comtypes.readthedocs.io/en/stable/com_interfaces.html), [Threading](https://comtypes.readthedocs.io/en/stable/threading.html).
- PowerShell: [about_Pwsh](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_pwsh), [about_PowerShell_exe](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_powershell_exe), [FolderBrowserDialog](https://learn.microsoft.com/en-us/dotnet/api/system.windows.forms.folderbrowserdialog?view=windowsdesktop-11.0).
- Оболочки: [pywebview](https://pywebview.flowrl.com/api/), [pywebview winforms.py](https://raw.githubusercontent.com/r0x0r/pywebview/master/webview/platforms/winforms.py), [Tauri](https://v2.tauri.app/plugin/dialog/), [Tauri guest-js](https://raw.githubusercontent.com/tauri-apps/plugins-workspace/v2/plugins/dialog/guest-js/index.ts), [Electron](https://www.electronjs.org/docs/latest/api/dialog).
- psutil: [PyPI](https://pypi.org/project/psutil/), [GitHub](https://github.com/giampaolo/psutil).
