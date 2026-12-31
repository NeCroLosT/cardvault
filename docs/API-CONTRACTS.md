# API Contracts Index

This document is an index, not a replacement for the implementation. The FastAPI route definitions and Pydantic models in `apps/api/main.py` are the authoritative API surface for the checked-out commit.

## Current contract areas

- Health and application status
- Catalogue status and paginated catalogue search
- Collection listing, creation, update, deletion and CSV export
- Storage location listing and creation
- Binder page and pocket occupancy workflows
- Collection-item pocket assignment and movement
- Backup listing, creation and validated restore
- BlackForge read-only project context

## Compatibility rules

1. Do not change response shapes used by the frontend without coordinating with the frontend owner.
2. Preserve printing-level identity in collection records.
3. Catalog refreshes must not overwrite user-owned condition, quantity, acquisition, notes or storage details.
4. Treat CSV spreadsheet neutralization as an export boundary, not canonical stored data.
5. The local API is loopback-only. Do not expose it to LAN, Android or the internet until authentication, pairing, authorization, CORS/origin policy and synchronization are designed and tested.

## Verification

Inspect `apps/api/main.py` and `tests/test_api.py` at the commit being reviewed. No external API contract guarantee should be inferred solely from this index.
