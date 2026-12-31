# Data Provenance Rules

1. A card entity and a card printing are separate records.
2. A printing must retain set code, language, region, edition, rarity, finish and release information only when supported by a source.
3. Every imported record should retain the source ID, provider record ID, retrieval time, source version and raw hash where available.
4. Conflicting sources must remain visible as conflicts; do not silently select one.
5. `unverified` is the default until evidence has been checked.
6. `cross-checked` requires independent source corroboration.
7. `manually-verified` requires a human to confirm the physical card or a reliable official record.
8. Demo fixtures are synthetic, use a `DEMO-*` code and the `demo` source, and must never be treated as real printings.
9. Prices must be tied to a provider product identifier and a timestamp. A price without matching product/printing identity and data timestamp is not a reliable valuation.
10. Source terms and redistribution constraints must be reviewed before bulk ingestion.

11. CARDVAULT 0.3.0 imports catalogue facts from the community-maintained ygjson dataset. Preserve the dataset version/date and source ID; cite **ArthurG-data/ygjson** in UI and documentation.
12. `source-confirmed` means a record exists in that upstream dataset. It does not authenticate a physical card, its condition or the exact copy owned by a user.
13. The importer must verify published SHA-256 checksums and matching release metadata before import, then snapshot the local database. The importer stores the SHA-256 values for the three source release assets in the import-run record and exposes them in catalogue status.
14. Do not download or redistribute card scans/artwork or price histories as part of the catalogue import. Third-party rights and the source dataset licence are distinct; read `docs/CATALOG_SOURCES.md`.
