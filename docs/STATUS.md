# CARDVAULT Status

**Current version:** 0.1.0
**Stage:** Initial MVP scaffold
**Date:** 2026-12-30

## Implemented in this package

- Dark BlackForge-inspired responsive interface.
- FastAPI backend bound for local use.
- SQLite initialization using the existing v0.1 schema.
- Clearly synthetic demo catalogue fixtures.
- Catalogue search.
- Collection list, add, update and delete API operations.
- Basic storage-location creation/listing.
- CSV collection export.
- BlackForge manifest, agent instructions, task folder and registry installer.

## Not implemented yet

- Full verified Yu-Gi-Oh! card/printing catalogue.
- Camera scanner, OCR or image recognition.
- Real price ingestion or market value history.
- Completed binder page/slot UI.
- Set checklist/progress, deck editor, wishlist and sealed-product UI.
- Formal schema migration runner and backup/restore UI.
- Native Tauri 2 package.
- Live BlackForge Core runtime integration.

## Validation status

- API tests: 7 passed against isolated temporary databases.
- TypeScript/TSX syntax transpilation: passed (syntax check only, not full type-check/build).
- JSON manifests: parsed successfully.
- npm install / Vite build: not run because this container cannot resolve `registry.npmjs.org`.
- PowerShell scripts: reviewed but not executed because PowerShell is unavailable in this container.
- BlackForge registry: not modified in this environment; the installer performs registration on the Windows machine.

See `docs/VALIDATION.md` for exact scope and limitations. Do not treat the project as release-ready until the frontend build and Windows installation are verified.
