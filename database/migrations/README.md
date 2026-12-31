# CARDVAULT database migrations

`schema.sql` is the immutable baseline schema for version 1. Incremental changes belong in numbered SQL files named `NNNN_short_description.sql`, starting at `0002_`.

Rules:

1. Never edit an already-released migration or rewrite `schema.sql` to change an existing user's database.
2. Add one new, sequential migration for every schema change and update `LATEST_SCHEMA_VERSION` in `apps/api/main.py`.
3. Keep each migration additive and data-preserving whenever possible. Do not drop or rewrite user data without an explicit, separately reviewed migration plan.
4. The runner wraps each migration and its `schema_version` record in one SQLite transaction. If a migration fails, it is rolled back.
5. Test both a fresh database and an existing database at the previous schema version.

The version 2 migration adds an index for collection ordering. The version 3 migration adds binder page geometry, enforces one collection record per pocket and checks that an assigned pocket belongs to the collection entry's storage location. Neither migration deletes collection records. Existing locations receive a default 3 × 3 layout configuration; pages are created explicitly.
