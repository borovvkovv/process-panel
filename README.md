# Process Panel

Локальная панель проектов. Первая версия показывает список добавленных папок.

Панель слушает только `127.0.0.1`, вход не нужен. Список проектов хранится в памяти и пуст при запуске.

## Требования

- Windows.
- Python 3.13.
- Node.js 20.19 или новее.

## Установка

1. Создайте виртуальное окружение и установите зависимости Python.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

2. Соберите фронтенд.

```powershell
cd frontend
npm install
npm run build
cd ..
```

## Запуск

```powershell
.venv\Scripts\python -m process_panel
```

Откройте `http://127.0.0.1:8765`. Кнопка «Добавить» открывает диалог выбора папки. Выбранная папка появляется в списке.

Повторное добавление той же папки не создаёт дубликат. Несуществующий путь возвращает ошибку 400.

## API

| Метод | Путь                 | Назначение                              |
| ----- | -------------------- | --------------------------------------- |
| GET   | `/api/projects`      | Список проектов.                        |
| POST  | `/api/projects`      | Добавить проект по пути.                |
| POST  | `/api/folder-dialog` | Открыть диалог выбора папки.            |

## Разработка

Запустите бэкенд и фронтенд в двух терминалах.

```powershell
.venv\Scripts\python -m process_panel
```

```powershell
cd frontend
npm run dev
```

Vite проксирует `/api` на `http://127.0.0.1:8765`.

## Проверки

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m mypy
.venv\Scripts\python -m ruff check src tests
cd frontend
npm run typecheck
```

## Структура

| Путь                    | Что лежит                     |
| ----------------------- | ----------------------------- |
| `src/process_panel/`    | Бэкенд FastAPI.               |
| `tests/`                | Тесты API.                    |
| `frontend/`             | Фронтенд Vue 3 и TypeScript.  |
| `docs/adr/`             | Записи об архитектуре.        |
