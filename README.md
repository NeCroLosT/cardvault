# CARDVAULT

**CARDVAULT** is a local-first TCG collection manager, card catalogue, printing tracker and collector workspace. Yu-Gi-Oh! is the first supported game, with a data model intended to accommodate additional TCGs.

## Current technical stack

- Frontend: React, TypeScript and Vite
- Local API: Python and FastAPI
- Persistence: SQLite with sequential, transactional schema migrations
- Current application version: 0.3.1

## Development setup

See [`docs/DEV_SETUP.md`](docs/DEV_SETUP.md) for the development environment and validation workflow. On Windows, the project includes command wrappers and PowerShell scripts for starting the app, running tests, backing up/restoring data and importing the Yu-Gi-Oh! catalogue.

## Data and safety

CARDVAULT stores application source separately from the user's collection database, logs, catalogue cache and backups. The default Windows data directory is `%LOCALAPPDATA%\CARDVAULT`. Tests must use temporary databases. Never delete or reset a user's collection database as part of routine development.

The app is currently a local-first development build, not a production release. The camera scanner, real market prices, native Tauri package and several collector workflows remain future work. See [`docs/STATUS.md`](docs/STATUS.md) and [`docs/ROADMAP.md`](docs/ROADMAP.md).

## Catalogue attribution

The Yu-Gi-Oh! catalogue importer uses the community-maintained [ygjson dataset](https://github.com/ArthurG-data/ygjson). See [`docs/CATALOG_SOURCES.md`](docs/CATALOG_SOURCES.md) for attribution, licence scope, provenance and limitations.

CARDVAULT is an independent project and is not affiliated with or endorsed by Konami or other third-party rights holders.
