# CARDVAULT Status

**Current application version:** 0.3.1
**Development workflow revision:** 1
**Stage:** Yu-Gi-Oh! source catalogue integration
**Date:** 2026-12-31

## Implemented in this package

- Dark BlackForge-inspired responsive interface.
- FastAPI backend bound for local use.
- Versioned SQLite schema: v1 baseline plus sequential, transactional migrations.
- Conservative startup checks that refuse to initialize unrecognized existing databases.
- Integrity-checked SQLite online backups, backup listing and validated restore with automatic pre-restore recovery snapshot.
- Clearly synthetic demo catalogue fixtures, visibly distinguished from source-confirmed records.
- Versioned Yu-Gi-Oh! catalogue model for multilingual card identities, card stats/type-line/Link/Pendulum facts, aliases/archetypes/legalities, set releases and exact printings.
- ygjson release importer with visible per-file download progress, content-length reporting, bounded socket timeouts, three download attempts, SHA-256 verification, release metadata consistency checks, local cache and pre-import database backup.
- Catalogue status endpoint and paginated search by language/market, card name, passcode, set code and set name.
- Catalogue UI language and market filters, source/dataset banner and pagination.
- Collection list, add, update and delete API operations.
- Storage-location creation/listing for binders, boxes, deck boxes, drawers, shelves and cases.
- Binder page creation with configurable rows/columns and generated pockets.
- Storage page/pocket occupancy view.
- Assign and move collection entries to a specific binder pocket.
- Database-level unique pocket assignment and location/slot consistency triggers.
- CSV collection export with spreadsheet-formula neutralization and row-wise response generation.
- BlackForge manifest, agent instructions, task folder and registry installer.

## Not implemented yet

- Additional ygjson domains not yet imported: the full archetype dictionary/relations, sealed products, legality-change history and the changes ledger. Card-level archetype slugs and current legality snapshots are retained in the imported card facts.
- Independent physical-card authentication and manual printing review queue.
- Camera scanner, OCR or image recognition.
- Real price ingestion or market value history.
- Set checklist/progress, deck editor, wishlist and sealed-product UI.
- Graphical backup/restore screens (the API endpoints and Windows one-click commands are implemented).
- Native Tauri 2 package.
- Live BlackForge Core runtime integration.

## Validation status

- Windows validation (2026-12-30): CARDVAULT 0.2.0 validated on Python 3.11.9, Node.js v26.15.1 and npm 11.21.3 with 18/18 API tests and a successful production frontend build.
- 0.3.1 development validation: 31 API tests pass in the isolated sanitation workspace against temporary databases, including CSV formula neutralization. The production frontend build and Windows-specific scripts still require verification on the target Windows installation.
- Full online release download and large-scale import have not been executed in this development environment. The importer validates SHA-256 and release metadata before import, but first real import on the Windows machine remains a required integration check.
- npm audit: 0 vulnerabilities reported by the initial frontend dependency install.
- BlackForge registration: installer completed on the Windows machine and created a timestamped registry backup. Live BlackForge Core runtime integration is not implemented.

See `docs/VALIDATION.md` for exact scope and limitations. Do not treat the project as release-ready until the frontend build, dependency security audit and Windows installation are verified.




## 0.3.0 work scope

- Schema v4 stores source provenance, multilingual card text/names, set translations and printing-level identifiers.
- Importer retrieves `AllSets`, `AllCards` and `AllPrintings` from the latest ygjson release; validates checksums and release consistency before creating a pre-import snapshot and importing.
- No card images or price histories are downloaded. The imported source-confirmed label means present in the upstream dataset, not physical-card authentication.
- Catalogue UI supports language and TCG/OCG market filters, search and pagination.

## 0.2.0 work scope

- Schema v3 adds configurable binder page geometry and safe one-record-per-pocket constraints.
- Existing 0.1.x storage locations are preserved; their default display geometry is 3 × 3. No pages are fabricated for existing locations.
- New binders create one initial page by default (configurable during creation).
- Boxes and other non-binder locations remain simple locations without pocket grids.
- Assigning multiple copies of the same inventory printing to one pocket is represented as one collection item with `quantity` greater than one.


## 0.3.1 work scope

- Fixes the silent-download UX in 0.3.0: the importer now reports manifest access, each dataset download, announced file size, downloaded MB/percentage, checksum verification, cache reuse and retry messages.
- Network operations use bounded timeouts and retry each dataset up to three times. Interrupted `.part` files are removed and never replace a previously verified cached asset.
- The baseline 0.3.1 package contained 30 API tests; the sanitation workspace adds a CSV formula-injection regression test, for 31 passing tests in the isolated validation run.
