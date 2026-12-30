# Task 001 · Harden the initial MVP

**Status:** Ready for BlackForge
**Priority:** High

## Goal

Turn the 0.1.0 starter into a reliable first milestone before expanding scope.

## Work items

- [ ] Run API tests and frontend type/build checks.
- [ ] Review schema initialization and introduce a formal migration runner.
- [ ] Validate collection add/update/delete behavior and CSV export.
- [ ] Add editing of storage assignment and a page/slot model in the UI.
- [ ] Improve API error states and backend process lifecycle.
- [ ] Add backup/restore commands for the local SQLite database.
- [ ] Add a test proving demo records remain marked unverified.
- [ ] Update `docs/STATUS.md` with measured results.

## Acceptance criteria

- Existing user data is never deleted on startup or by tests.
- New database initialization is repeatable.
- API tests use isolated temporary databases.
- UI builds without TypeScript errors.
- Export produces a valid UTF-8 CSV.
- Demo fixtures remain clearly distinguished from official card data.
