# CARDVAULT

**The TCG Collection System** · Version 0.1.0

CARDVAULT is an independent, local-first application for cataloguing TCG cards, distinguishing exact printings, managing owned copies and organizing physical storage. Yu-Gi-Oh! is the first target; the data model is intended to expand to additional TCGs.

## First run on Windows

1. Extract the project to a working folder.
2. Run `Install-CARDVAULT.ps1` to copy it to `G:\workspaces\Projects\cardvault` and register it with BlackForge. Use `-SkipBlackForgeRegistration` to install without touching the registry.
3. Run `scripts\Start-CARDVAULT.ps1` from the installed project.
4. Open `http://127.0.0.1:5173`.

The starter will create a Python virtual environment, install backend requirements and install npm dependencies on first launch. Internet access is needed for those first dependency installations.

## Development

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm install

# Terminal 1
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8765

# Terminal 2
npm run dev -- --host 127.0.0.1 --port 5173
```

API health: `http://127.0.0.1:8765/api/health`
API docs: `http://127.0.0.1:8765/docs`
Frontend: `http://127.0.0.1:5173`

## User data

On Windows, the database is stored outside the project source by default at `%LOCALAPPDATA%\CARDVAULT\cardvault.sqlite3`. Set `CARDVAULT_DATA_DIR` or `CARDVAULT_DB_PATH` to use another location. Tests must use a temporary database.

## Current build limitations

The included starter catalogue contains synthetic demo fixtures with synthetic `DEMO-*` codes and `unverified` status. It is not a full official Yu-Gi-Oh! database. The camera scanner, verified printings, live price feeds, sets, deck editor, wishlist and Tauri package are roadmap work, not active features in this build. Market value is deliberately not fabricated.

## BlackForge

CARDVAULT is packaged as a separate project for BlackForge to manage. Read `AGENTS.md`, `blackforge/PROJECT_CONTEXT.md` and `docs/BLACKFORGE_INTEGRATION.md`. The installer registers `cardvault` in the BlackForge project registry using the actual installed path. If the project was copied but registration was skipped or BlackForge was unavailable, rerun the installer: an existing CARDVAULT directory is preserved and the installer continues with registration checks without copying over source files. This build is not yet connected to a live BlackForge Core runtime.
