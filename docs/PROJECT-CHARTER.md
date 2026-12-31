# CARDVAULT Project Charter

## Mission

Build an independent, local-first TCG collection manager combining catalogue, printing-level inventory, physical storage organization and collector workflows. Yu-Gi-Oh! is the initial game; the domain model must remain extensible to other TCGs.

## Product principles

1. Preserve user-owned collection data.
2. Separate card identity, exact printing identity and owned physical inventory.
3. Preserve source provenance and distinguish upstream dataset presence from physical-card authentication.
4. Keep application source, operational state, user data and backups separate.
5. Prefer incremental, testable changes and additive database migrations.
6. Do not claim a capability is complete until its data flow, behavior, error handling and validation exist.

## Ownership and boundaries

CARDVAULT is an independent application. BlackForge is an authorized development partner and project-management environment, not a runtime dependency or owner of CARDVAULT user data.

## Current posture

The repository snapshot supplied for publication reports application version 0.3.1 and schema version 4. It is a development build, not a production or native desktop/mobile release. See `STATUS.md`, `ARCHITECTURE.md` and `ROADMAP.md`.
