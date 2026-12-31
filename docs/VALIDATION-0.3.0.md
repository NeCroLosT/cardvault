# CARDVAULT 0.3.0 Validation Record

Date: 2026-12-30

## Completed in the development container

- API suite: **27 passed** against temporary, isolated SQLite databases.
- Coverage includes migrations through schema v4, catalogue status/search, Spanish-language import fixture, idempotent re-import, invalid card-reference rollback, compressed JSON streaming across small chunk boundaries, release checksum provenance, contract-version mismatch rejection, TCGplayer product identifier capture, richer monster/Link/Pendulum metadata, OCG Standard-edition labeling, and preservation of pre-existing collection entries.
- Python compile check: `python -m compileall -q apps tests scripts/Import-YGJSON-Catalog.py` passed.
- TSX syntax transpilation check passed using the available TypeScript transpiler.
- Control panel includes an import option and stops before import if the API is still running.

## Not yet verified here

- A complete `npm run build` was not possible in this container because `npm install` did not complete before timeout and React/Vite dependencies were unavailable. The Windows installation must run the project test/build script after applying the update.
- The current full ygjson release was not downloaded or imported in this environment. First real download/import on Windows remains an acceptance check. The importer checks checksums and release metadata before opening an import transaction.
- PowerShell 5.1 execution of the revised control panel must be checked on the target Windows installation.

## Data-safety behaviour

- The importer refuses to run while the API is listening on port 8765.
- The release download is cached under `%LOCALAPPDATA%\CARDVAULT\catalog-cache\ygjson`, outside the source project.
- A backup is created after download validation and immediately before import.
- The importer upserts source catalogue rows; it does not delete collection entries, quantities, conditions, acquisition data, binders, pages or slot assignments.
- No card image scans or market price histories are downloaded.
