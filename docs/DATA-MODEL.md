# CARDVAULT Data Model

## Identity layers

- `card`: canonical game card identity.
- Multilingual names/text and external identifiers: language- and source-specific identity data.
- `set` and translations: product/release identity with region, language and release metadata.
- `printing`: an exact physical printing identity, including set/product identifiers and printing facts.
- `collection_item`: a user's owned copy or quantity, referencing a stable concrete printing identifier.
- Storage entities: binders, boxes, deck boxes, drawers, shelves and cases; binder pages and pockets model exact physical placement.

## Data ownership invariants

1. Different printings of one card must not collapse into one inventory identity.
2. A collection item must continue to reference a concrete stable printing identifier.
3. Catalogue refreshes must not overwrite personal collection fields such as quantity, condition, acquisition price/date, notes or physical location.
4. Moving a collection item to another pocket must release the previous pocket and preserve uniqueness of occupancy.
5. User collection rows and placement data must be preserved through schema migrations.
6. Source-confirmed means present in the named upstream dataset, not authenticated as a genuine physical card.

## Schema authority

`database/schema.sql` is the version 1 baseline. Subsequent changes are sequential SQL migrations under `database/migrations/`. The latest schema version must be confirmed from `apps/api/main.py` at the commit under review.
