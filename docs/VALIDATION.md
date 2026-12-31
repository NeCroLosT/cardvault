# Validation Record · CARDVAULT 0.2.0

Date: 2026-12-30

## Passed

- Python syntax compilation: passed with `compileall`.
- API test suite: **18 passed** using FastAPI TestClient and isolated temporary SQLite databases.
- Fresh database initialization records schema versions 1, 2 and 3.
- Existing v1 and v2 databases upgrade to v3 without losing app settings; each existing database is snapshotted before migration.
- Schema v3 adds configurable binder page geometry, a unique index preventing two inventory records from occupying one pocket, and triggers enforcing that the pocket belongs to the collection entry's assigned location.
- Binder workflow: creates configurable pages, row/column pocket positions, appends pages, reports capacity and occupancy.
- Collection workflow: assigns a printing to a pocket, displays the page/position, prevents duplicate occupancy, moves it to another pocket and clears its location safely.
- Non-binder locations are supported without page layouts; requests for binder pages on a box are rejected.
- Existing v1/v2 data is preserved, and backup versions remain readable after migration.
- Backup snapshot validates SQLite integrity, schema identity and foreign keys; SHA-256 is returned on creation.
- Restore round-trip returns collection data to the chosen snapshot and retains an automatic pre-restore recovery copy.
- Corrupt or unknown backup IDs are rejected without changing the active collection.
- Demo fixture provenance test confirms starter printings have synthetic `DEMO-*` set codes, `unverified` status and the dedicated demo source.
- BlackForge marker test confirms registration is only reported when the marker and a matching registry entry point to this project path.
- CSV export, dashboard empty state, unknown printing rejection and collection CRUD tests pass.
- TypeScript/TSX syntax transpilation: passed with the installed global TypeScript transpiler (syntax validation only; not a full project type-check).
- Package and manifest JSON parse successfully.

## Not run / environment limitations

- `npm install` did not complete before the container command timeout; `npm run build` and the full Vite/TypeScript project type-check could not be completed here. Run the existing Windows build script after applying the update.
- PowerShell launcher scripts were not changed and cannot be executed in this Linux container.
- No live BlackForge registry was modified from this environment.
- No live scanner, complete external Yu-Gi-Oh! catalogue, price feed or Tauri package exists in 0.2.0.

## Release posture

This remains a local-first development build. The API tests cover the storage workflows but do not prove the frontend build or Windows installation. The existing database is kept outside the project source, and the migration runner automatically snapshots a pre-existing database before applying schema v3.
