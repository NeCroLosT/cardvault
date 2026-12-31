# CARDVAULT Roadmap

## 0.1.x · First executable shell and hardening

- [x] BlackForge-inspired dark interface.
- [x] FastAPI local API and SQLite persistence.
- [x] Searchable starter catalogue with synthetic/unverified fixtures.
- [x] Add, list, update and remove collection entries.
- [x] Create and list storage locations.
- [x] CSV export.
- [x] BlackForge project manifest and agent instructions.
- [x] Formal database migration runner (v2, additive and transactional).
- [x] SQLite backup/restore API and Windows one-click commands, with pre-restore recovery snapshot.

## 0.2 · Collection management

- [x] Binders with configurable pages and pockets.
- [x] Assign and move collection entries into exact binder pockets.
- [x] Register boxes, deck boxes, drawers and shelves as non-page locations.
- Batch add/edit and duplicate handling.
- Condition, acquisition date/cost, notes and provenance.
- Import/export templates and safe import preview.

## 0.3 · Card and printing catalogue

- [x] Card identity versus printing identity.
- [x] Multi-language names and region mappings through ygjson.
- [x] TCG/OCG set releases and language-specific set names, prefixes and dates.
- [x] Printing-level rarity, edition, set code and product identifiers.
- [x] Source provenance, idempotent upsert and pre-import backup.
- [x] Local catalogue search with language/market filters and pagination.
- [ ] Import archetypes, sealed products and the legality history/changes ledger.
- [ ] Independent source reconciliation and manual physical-printing review queue.

## 0.4 · Scanner

- Camera capture and file upload.
- Perspective correction and card-boundary detection.
- Image matching and OCR candidates.
- Printing-level resolution where evidence allows.
- Confidence score and manual review queue.
- Continuous and binder-page workflows.

## 0.5 · Market intelligence

- Permitted price-file/provider adapters.
- Product-to-printing mapping.
- Daily snapshots and price history.
- Currency and condition normalization.
- Source freshness and coverage dashboard.

## 0.6 · Player / collector extras

- Sets and completion checklists.
- Wishlist and target prices.
- Deck builder and YDK import/export.
- Sealed product inventory.
- Collection statistics and reports.

## 0.7 · Multi-TCG and desktop packaging

- Game-specific adapters.
- Multi-TCG collections.
- Tauri 2 Windows application.
- Controlled updates, backups and recovery.

## Rule

A roadmap item only moves to complete after its behavior exists, its data flow is documented and relevant checks pass.
