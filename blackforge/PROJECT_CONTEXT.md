# BlackForge Project Context: CARDVAULT

## Identity

- Stable project ID: `cardvault`
- Name: CARDVAULT
- Default Windows workspace target: `G:\\workspaces\\Projects\\cardvault`
- Project type: independent application
- Primary domain: Yu-Gi-Oh! first, with a data model designed to grow into other TCGs.

## Mission

Build a capable, local-first alternative that combines the strongest publicly documented workflows of SetOScan and Sorted without copying their private code, circumventing subscriptions, or depending on unauthorized access. The goal is to own the source, collection data and workflows.

## Architecture

- Frontend: React + TypeScript + Vite.
- Local API: FastAPI.
- Persistence: SQLite, with user data outside the repository by default.
- Future desktop wrapper: Tauri 2, only after the web/local application is stable.
- BlackForge remains an independent development environment. CARDVAULT must not import or require BlackForge Core to run.

## Current implementation state

The 0.3.1 build contains a themed application shell, local FastAPI API, versioned SQLite migrations through schema v4, automatic pre-migration snapshots, integrity-checked backup/restore, synthetic demo fixtures, configurable binder pages and pockets, occupied/free pocket views, collection CRUD, CSV export, and a multilingual Yu-Gi-Oh! catalogue importer with visible download progress/retries and search UI backed by ygjson release data. The importer verifies source checksums and metadata, snapshots before import, and does not download card art or prices. Archetypes/sealed-products/legality domains, physical-card authentication, camera recognition, price feeds, sets-progress UI, decks, wishlist UI and native Tauri packaging remain future work.

## How BlackForge should work here

BlackForge is explicitly invited to act as a project lead/developer/reviewer within the CARDVAULT repository. It may inspect, plan, implement, run tests, update documentation and manage project-local source changes. The first-read path is `AGENTS.md`, followed by this file and `docs/ARCHITECTURE.md`.

Use a project-scoped context and task history. Do not mix CARDVAULT memory with BlackForge system memory. A suggested memory location in the BlackForge registry is `projects/cardvault` under the BlackForgeData project-memory root.

## Access boundaries

The user has authorized read, write and execute access within the CARDVAULT project directory for development. This is an intent declaration in the registry/manifest, not an operating-system sandbox. Do not infer access outside the project root. Do not modify BlackForge Core, other projects, global environment configuration, or operational data without a separate explicit task.

## Data protection

The active collection database is user data. Default Windows location: `%LOCALAPPDATA%\\CARDVAULT\\cardvault.sqlite3`. Tests must use temporary databases. Schema changes require a backup and a tested migration path. Demo records have source `demo`, synthetic `DEMO-*` set codes and `unverified` status; never present them as genuine printings.

## Immediate priorities

1. Validate and improve the current MVP.
2. Extend collection organization with bulk editing, box compartments and physical inventory workflows.
3. Design an import pipeline with source provenance and deduplication.
4. Build a verified printing catalogue with language, region, set code, rarity, edition and promo/event distinctions.
5. Implement scanner capture and recognition with a confidence/review workflow.
6. Add permitted market-price ingestion and local price snapshots.
7. Add sets, completion, decks, wishlist, sealed products, import/export.
8. Prepare Tauri 2 only after core application flows are stable.

## Collaboration expectations

At each handoff, report files changed, tests run, tests passed/failed, data risks, unresolved questions and the next recommended task. Keep `docs/STATUS.md` current. Do not claim a module is implemented merely because the navigation item exists.
