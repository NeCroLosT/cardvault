# Task 001 · Harden the initial MVP

**Status:** Completed in 0.2.0; Windows acceptance pending
**Priority:** High

## Goal

Turn the 0.1.x starter into a reliable first milestone before expanding scope.

## Work items

- [x] Run API tests in the development container; Windows retest required after applying the update.
- [x] Review schema initialization and introduce a formal migration runner.
- [x] Validate collection add/update/delete behavior and CSV export.
- [x] Add editing of storage assignment and a page/slot model in the UI.
- [ ] Improve API error states and backend process lifecycle.
- [x] Add backup/restore API endpoints and one-click Windows commands for the local SQLite database.
- [x] Add a test proving demo records remain marked unverified.
- [x] Update `docs/STATUS.md` with measured results.
- [ ] Apply 0.2.0 update to the Windows installation and rerun full tests/build.

## Acceptance criteria

- Existing user data is never deleted on startup or by tests.
- New database initialization is repeatable.
- API tests use isolated temporary databases.
- UI builds without TypeScript errors.
- Export produces a valid UTF-8 CSV.
- Demo fixtures remain clearly distinguished from official card data.


## 0.2.0 acceptance note

API coverage now exercises migration v1→v3 and v2→v3, data preservation, configurable pages and pockets, slot uniqueness, assignment, reassignment, clearing, and rejection of mismatched location/slot pairs. Frontend TSX syntax is validated, but the full Windows `tsc -b && vite build` remains an installation-side acceptance check.
