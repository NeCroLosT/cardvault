# CARDVAULT Architecture

**Version:** 0.1.0 · **Status:** Initial MVP scaffold

## 1. Product boundaries

CARDVAULT is an independent application. It must run without BlackForge. BlackForge is a registered, authorized development partner that can inspect and work on the CARDVAULT source repository. BlackForge is not a runtime dependency and must not become a second owner of CARDVAULT's database.

## 2. Application layers

```text
CARDVAULT
├── React + TypeScript + Vite (presentation)
│   └── REST requests to local API
├── FastAPI (application/API layer)
│   ├── validation
│   ├── collection/catalogue operations
│   └── export endpoints
├── SQLite (domain persistence)
│   ├── cards and names
│   ├── sets and printings
│   ├── collection and storage
│   ├── decks / wishlist / sealed products
│   └── price snapshots / scan sessions
└── External source adapters (future)
    ├── public card catalogue sources
    ├── official verification references
    └── permitted price datasets
```

## 3. Source and data separation

- Maintained source: project repository.
- Local collection database: `%LOCALAPPDATA%\\CARDVAULT\\cardvault.sqlite3` by default on Windows, overridable with `CARDVAULT_DATA_DIR` or `CARDVAULT_DB_PATH`.
- Logs and PID files: `runtime/logs` (rebuildable).
- Imported source files: future `user-imports` or a separately selected location.
- Backups: explicit user data area, never inside the source archive by default.

## 4. Domain model

`card` is the canonical game entity. `printing` represents an actual language/region/set/rarity/edition/finish instance. `collection_item` represents one owned position/quantity of a printing. This separation is mandatory: two different printings of one card must not collapse into one inventory identity.

The initial SQL schema was created in CARDVAULT Starter v0.1. It is included at `database/schema.sql`. A formal versioned migration system is a hardening task, not yet complete.

## 5. Provenance and confidence

Every source-supplied record should retain its provider, external identifier, retrieval date/version and raw hash where available. Printings have a verification status. Unverified or disputed data must remain visibly distinguishable. Demo fixtures use a synthetic data source and synthetic `DEMO-*` codes.

## 6. BlackForge integration

The project declares itself through `blackforge/manifest.json`, `AGENTS.md` and the BlackForge project registry entry created by `Install-CARDVAULT.ps1`. The integration is project-management metadata, not a live Core API or a runtime bridge. The current build exposes a read-only `/api/blackforge/context` endpoint for a future adapter.

Do not import BlackForge modules into CARDVAULT. Do not add a dependency from BlackForge Core to CARDVAULT. The relationship is one-way management: BlackForge discovers and works on the project through its registry and project instructions.

## 7. Development commands

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm install

# Terminal 1
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8765

# Terminal 2
npm run dev -- --host 127.0.0.1 --port 5173

# Tests / build
python -m pytest -q
npm run build
```

The backend binds to loopback only. Do not expose it to LAN or the public internet without a separate authentication/security design.
