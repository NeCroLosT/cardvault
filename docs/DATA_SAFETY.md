# CARDVAULT data safety: migrations, backups and restore

## Database locations

On Windows, CARDVAULT stores its active SQLite database outside the source project by default:

- Database: `%LOCALAPPDATA%\CARDVAULT\cardvault.sqlite3`
- Backups: `%LOCALAPPDATA%\CARDVAULT\backups\`

The location can be changed through `CARDVAULT_DATA_DIR` or `CARDVAULT_DB_PATH`. Do not delete the data directory when updating the source project.

## Schema migrations

`database/schema.sql` is the version 1 baseline. Incremental schema changes are stored under `database/migrations/` and tracked in the `schema_version` table. CARDVAULT applies pending migrations at API startup. Before changing an existing database, it creates and validates an automatic pre-migration snapshot. A brand-new empty database does not produce this extra initial snapshot.

The startup logic is deliberately conservative:

- A genuinely empty database receives the baseline schema.
- A known CARDVAULT database receives only pending, sequential migrations.
- A database containing tables but no CARDVAULT schema history is left untouched and startup stops with an error.
- A database created by a newer CARDVAULT version is not opened by an older build.
- Each migration and its version record are committed together.

Schema version 2 adds a collection ordering index. Schema version 3 adds binder page geometry and pocket integrity constraints. Both migrations preserve collection rows. Before any pending migration runs against an existing database, CARDVAULT creates an integrity-checked SQLite snapshot. Existing binders are given a default 3 × 3 page layout configuration but do not receive fabricated pages; pages can be added from the storage interface.

## Creating a backup

CARDVAULT must be running. Double-click `Backup-CARDVAULT.cmd` in the project root. The command creates a consistent SQLite snapshot using SQLite's online backup API, then checks database integrity and foreign-key consistency. It prints the snapshot ID and SHA-256 digest.

The API equivalents are available at `http://127.0.0.1:8765/docs`:

- `GET /api/backups`: list snapshots.
- `POST /api/backups`: create and validate a snapshot.

Backups are stored in the `backups` folder next to the active database. They are not stored in the project source folder.

## Restoring a backup

CARDVAULT must be running. Double-click `Restore-CARDVAULT.cmd`, select a snapshot, and type `RESTORE` when prompted.

Before replacing the active database, CARDVAULT automatically creates a fresh recovery snapshot of the current database. The selected backup is checked for SQLite integrity, required CARDVAULT tables, supported schema version and foreign-key consistency. After restoration, pending migrations are applied and the restored database is checked again.

The restore API is `POST /api/backups/{backup_id}/restore`. It accepts a backup ID returned by `GET /api/backups`, not an arbitrary filesystem path.

## Important safeguards

- Restore replaces the current collection state with the selected snapshot. Changes made after that snapshot will no longer be present in the active database, although the automatic recovery snapshot preserves the state immediately before restoration.
- Keep important backups on a second physical drive or another trusted backup destination as well. A backup on the same disk does not protect against disk failure.
- Backups are plain SQLite files and are not encrypted by CARDVAULT. Protect the Windows account and backup folder accordingly.
- The API listens on loopback (`127.0.0.1`) only. Do not expose it to a LAN or the internet.
- Do not manually edit, rename or delete files inside the active database directory while CARDVAULT is running.
