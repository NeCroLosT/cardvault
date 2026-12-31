# CARDVAULT Catalogue Sources and Attribution

## Primary dataset

CARDVAULT 0.3.0 includes an importer for the community-maintained **ygjson** Yu-Gi-Oh! dataset:

- Project: https://github.com/ArthurG-data/ygjson
- Data licence: https://github.com/ArthurG-data/ygjson/blob/main/LICENSE-DATA (CC BY 4.0)
- Notice: https://github.com/ArthurG-data/ygjson/blob/main/NOTICE
- Upstream sources documented by ygjson include Konami's official card database, YGOPRODeck, Yugipedia, TCGCSV and Cardmarket.

Attribution: **Data: ArthurG-data/ygjson**. CARDVAULT is an independent application and is not affiliated with or endorsed by Konami, Shueisha, Kazuki Takahashi, YGOPRODeck, Yugipedia, TCGCSV or Cardmarket.

The dataset's CC BY 4.0 terms apply to the dataset as licensed by its publisher. They do not grant rights to third-party trademarks, card artwork, scans, or underlying copyrighted text beyond the rights held by their owners. Yu-Gi-Oh! and related marks and artwork remain the property of their respective rights holders. Consult the upstream `LICENSE-DATA` and `NOTICE` files for the exact terms and provenance.

## Import behaviour

- Downloads only `AllSets.json.gz`, `AllCards.json.gz`, `AllPrintings.json.gz` and `SHA256SUMS` from the latest GitHub release.
- Verifies each compressed dataset against the release checksum manifest.
- Confirms that all three dataset files report the same release version and date and use the supported `contractVersion` 2. A future incompatible contract is rejected before import.
- Streams records from the compressed JSON files rather than loading the full printings dataset into memory.
- Keeps the compressed source files in `%LOCALAPPDATA%\CARDVAULT\catalog-cache\ygjson`.
- Creates a database backup after download verification and immediately before import.
- Imports catalogue facts (including card stats, type-line, Link/Pendulum attributes, aliases, archetype tags and evaluated legality snapshots), translations and external identifiers. It does not download card images, scans or market price histories.
- Uses source-specific identifiers and upserts so rerunning an import does not duplicate cards, sets or printings.
- Does not delete collection entries, collection quantities, conditions, acquisition information, binders, pages or slot assignments.

`source-confirmed` means the printing record is present in the selected upstream dataset. It is not a claim that CARDVAULT independently authenticated a physical card or verified its condition/authenticity.

## Freshness

The importer records the exact `version` and `date` values present in the release metadata and exposes them in `/api/catalog/status`. It always downloads the latest tagged release when the remote checksum manifest changes; it does not hardcode a release number into the application.
