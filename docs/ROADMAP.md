# CARDVAULT Roadmap

## 0.1.0 · First executable shell

- [x] BlackForge-inspired dark interface.
- [x] FastAPI local API and SQLite persistence.
- [x] Searchable starter catalogue with synthetic/unverified fixtures.
- [x] Add, list, update and remove collection entries.
- [x] Create and list storage locations.
- [x] CSV export.
- [x] BlackForge project manifest and agent instructions.
- [ ] Formal database migration runner.
- [ ] Production-ready backup/restore and packaging.

## 0.2 · Collection management

- Binders with pages and slots.
- Boxes, deck boxes, drawers and shelves.
- Batch add/edit and duplicate handling.
- Condition, acquisition date/cost, notes and provenance.
- Import/export templates and safe import preview.

## 0.3 · Card and printing catalogue

- Card identity versus printing identity.
- Multi-language names and region mappings.
- Sets, sub-sets, promos, events and prize cards.
- Rarity taxonomy and language/region-specific codes.
- Source reconciliation, deduplication, confidence and manual verification.
- Incremental update jobs with import reports.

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
