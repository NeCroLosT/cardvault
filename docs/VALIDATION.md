# Validation Record · CARDVAULT 0.1.0

Date: 2026-12-30

## Passed

- Python syntax compilation: passed with `compileall`.
- API test suite: **7 passed** using FastAPI TestClient and isolated temporary SQLite databases.
- Demo fixture provenance test: confirms every starter printing has a synthetic `DEMO-*` set code, `unverified` status and the dedicated demo source.
- Collection workflow test: creates a binder, adds a printing to that location, lists it, updates quantity/condition and deletes it.
- BlackForge marker test: confirms registration is only reported when the marker and a matching registry entry point to this project path.
- Unknown printing rejection: passed.
- CSV export endpoint: passed.
- Dashboard empty-state test: passed.
- TypeScript/TSX syntax transpilation: **passed** with the installed global TypeScript transpiler (syntax only; not a full project type-check).
- JSON parsing: package manifests and BlackForge manifest parse successfully.

## Not run / environment limitations

- `npm install` and `npm run build` could not run in this container because DNS/network access to `registry.npmjs.org` is unavailable. The project includes `package.json`; dependency installation and full Vite build must run on the Windows development machine with npm registry access.
- PowerShell installer and launcher scripts were reviewed but could not be executed here because PowerShell is not installed in the container.
- No live BlackForge registry was modified from this environment. Registration occurs on the user's Windows machine when `Install-CARDVAULT.ps1` is run.
- No live scanner, Cardmarket feed, complete external catalogue, or Tauri package exists in 0.1.0.

## Release posture

This package is a development starter, not a production release. The API tests passing proves the tested local data workflows only; it does not prove a frontend build, Windows installation or BlackForge runtime integration.
