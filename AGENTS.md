# process-panel

Process Panel is a local Windows panel for the user's project folders.

## Rules

- **Pull requests.** Open one pull request per issue and stop there. The owner approves it by comment and merges it. Only that comment counts as approval.
- **Issues.** Track work in the GitHub repo `borovvkovv/process-panel`. Run `gh` inside this repository. Put the issue number in every commit message.
- **Domain terms.** Read `GLOSSARY.md` before you name a domain concept in code, tests, issues, and documents. Use the glossary term. Skip the words the glossary avoids.
- **Decisions.** Read the ADRs in `docs/adr/` that touch your area. If your change contradicts one, say so before you code.
- **Folder picker.** Read `docs/research/0001-folder-picker.md` before you change `src/process_panel/dialog.py`. The dialog runs Tk in a short-lived separate process; do not add a COM layer.
- **Language.** Write project documents and user-facing text in Russian. Write code, docstrings, commit messages, and AGENTS.md in English.

## Checking the panel

Run these checks from the repository root on Windows.

### Setup

If `.venv` is missing:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
```

If `frontend/node_modules` is missing:

```powershell
cd frontend
npm install
cd ..
```

`README.md` lists the required versions.

`npm install` must include the dev dependencies. If `npm run typecheck` cannot find `vue-tsc`, run `Remove-Item Env:NODE_ENV -ErrorAction SilentlyContinue`. Then run `npm install` again in `frontend`.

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

The API tests use a fake folder picker. Keep them on that fake: the real dialog needs a human, so check it manually.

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

### Binding check

Start the server from Manual checks, step 2. Then run:

```powershell
netstat -ano | findstr :8765
```

The output must show `127.0.0.1:8765`. Stop the server with `Ctrl+C`.
