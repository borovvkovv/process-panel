# process-panel

The first project of the AgentKit meta-repository.

## Rules

This file must stand alone: copy every shared rule this project needs from AgentKit.

## Checking the panel

Run these checks from the repository root on Windows.

### Setup

If `.venv` or `frontend/node_modules` is missing:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
cd frontend
npm install
cd ..
```

`README.md` lists the required versions.

`npm install` must include the dev dependencies. If `npm run typecheck` cannot find `vue-tsc`, unset `NODE_ENV` and run `npm install` again.

### Automated checks

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m mypy
.venv\Scripts\python -m ruff check src tests
.venv\Scripts\python -m ruff format --check src tests
cd frontend
npm run typecheck
npm run build
cd ..
```

All checks must pass. `npm run build` writes `frontend/dist`; the backend serves that directory.

### Manual checks

These steps need a human: the folder dialog is a native Windows window.

1. Build the frontend (see Automated checks).
2. Start the server: `.venv\Scripts\python -m process_panel`.
3. Open `http://127.0.0.1:8765`. The list is empty.
4. Press «Добавить». The Windows folder dialog opens.
5. Select a folder. The list shows the folder name and the full path.
6. Add the same folder again. The list keeps one row.
7. Cancel the dialog. The list does not change.
8. Stop the server with `Ctrl+C`.

### API checks

Start the server, then use `curl.exe` or another client.

| Request                               | Expected result                         |
| ------------------------------------- | --------------------------------------- |
| `GET /api/projects`                   | 200 with `[]` before the first project  |
| `POST /api/projects` new folder       | 201                                     |
| `POST /api/projects` same folder      | 200; no duplicate                       |
| `POST /api/projects` missing folder   | 400                                     |
| `POST /api/folder-dialog`             | 200 with a path, or `null` after cancel |

`POST /api/folder-dialog` opens the real dialog. A human must select or cancel it.

### Binding check

```powershell
netstat -ano | findstr :8765
```

The server must listen on `127.0.0.1:8765`, not `0.0.0.0:8765`.

The API tests use a fake folder picker. Do not add a test that opens the real dialog: it needs a human.

## Status

First version in progress: panel skeleton and project list.
