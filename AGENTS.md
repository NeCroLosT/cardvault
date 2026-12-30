# CARDVAULT Agent Guide

CARDVAULT is an independent, local-first TCG collection application. BlackForge is an authorized development partner for this project, not its owner or runtime dependency.

## Required reading before work

1. `README.md`
2. `blackforge/PROJECT_CONTEXT.md`
3. `docs/ARCHITECTURE.md`
4. `docs/STATUS.md`
5. The relevant task in `blackforge/tasks/`

## Working protocol

- Inspect the current implementation before changing it.
- State a small implementation plan for non-trivial work.
- Preserve the separation between application source, user data and runtime files.
- Make changes in small, testable stages.
- Run the relevant tests and report exact results.
- Update `docs/STATUS.md` and the relevant task when a stage is completed.
- Prefer migrations over destructive database resets.
- Keep all source files UTF-8.

## Authorized project scope

BlackForge may read, modify, create, test and execute files inside the CARDVAULT project root to advance the project. This authorization applies to project-scoped development only. It does not grant permission to modify the BlackForge Core, global machine configuration, other repositories or user data outside CARDVAULT.

## Protected data and operations

- User collection data lives outside the source tree by default, under `%LOCALAPPDATA%\\CARDVAULT` on Windows.
- Never delete, reset, overwrite or silently migrate a user's database.
- Never run destructive database operations against the active database as a test.
- Use temporary databases for tests.
- Back up the database before schema migrations that may alter user data.
- Do not claim that a card printing, rarity, language or market value is verified unless its provenance supports that claim.
- Demo fixtures are synthetic and must remain visibly marked as demo/unverified.
- Do not scrape subscription services, bypass paid APIs, or reuse private application code.

## Definition of done

A feature is not complete because its screen exists. It must have a defined data flow, implemented behavior, error handling, tests where applicable and updated documentation.
