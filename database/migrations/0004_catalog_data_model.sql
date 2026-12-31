-- Expand the catalogue model for multilingual cards, sets and exact printings.
ALTER TABLE card ADD COLUMN source_id TEXT REFERENCES data_source(id) ON DELETE SET NULL;
ALTER TABLE card ADD COLUMN catalog_uuid TEXT;
ALTER TABLE card ADD COLUMN oracle_id TEXT;
ALTER TABLE card ADD COLUMN kind TEXT;
ALTER TABLE card ADD COLUMN frame TEXT;
ALTER TABLE card ADD COLUMN monster_type TEXT;
ALTER TABLE card ADD COLUMN spell_trap_subtype TEXT;
ALTER TABLE card ADD COLUMN is_physical INTEGER CHECK (is_physical IS NULL OR is_physical IN (0,1));
ALTER TABLE card ADD COLUMN is_tournament_legal INTEGER CHECK (is_tournament_legal IS NULL OR is_tournament_legal IN (0,1));
ALTER TABLE card ADD COLUMN is_match_winner INTEGER CHECK (is_match_winner IS NULL OR is_match_winner IN (0,1));
ALTER TABLE card ADD COLUMN games_json TEXT;
ALTER TABLE card ADD COLUMN skill_character TEXT;
ALTER TABLE card ADD COLUMN rank INTEGER;
ALTER TABLE card ADD COLUMN link_rating INTEGER;
ALTER TABLE card ADD COLUMN link_arrows_json TEXT;
ALTER TABLE card ADD COLUMN scale INTEGER;
ALTER TABLE card ADD COLUMN atk_unknown INTEGER CHECK (atk_unknown IS NULL OR atk_unknown IN (0,1));
ALTER TABLE card ADD COLUMN def_unknown INTEGER CHECK (def_unknown IS NULL OR def_unknown IN (0,1));
ALTER TABLE card ADD COLUMN has_effect INTEGER CHECK (has_effect IS NULL OR has_effect IN (0,1));
ALTER TABLE card ADD COLUMN is_tuner INTEGER CHECK (is_tuner IS NULL OR is_tuner IN (0,1));
ALTER TABLE card ADD COLUMN typeline_json TEXT;
ALTER TABLE card ADD COLUMN subtypes_json TEXT;
ALTER TABLE card ADD COLUMN abilities_json TEXT;
ALTER TABLE card ADD COLUMN treated_as_name TEXT;
ALTER TABLE card ADD COLUMN treated_as_archetypes_json TEXT;
ALTER TABLE card ADD COLUMN archetypes_json TEXT;
ALTER TABLE card ADD COLUMN aliases_json TEXT;
ALTER TABLE card ADD COLUMN legalities_json TEXT;
ALTER TABLE card ADD COLUMN tcg_date TEXT;
ALTER TABLE card ADD COLUMN ocg_date TEXT;

ALTER TABLE set_release ADD COLUMN external_set_id TEXT;
ALTER TABLE set_release ADD COLUMN market TEXT NOT NULL DEFAULT 'tcg' CHECK (market IN ('tcg','ocg','demo'));
ALTER TABLE set_release ADD COLUMN set_type TEXT;
ALTER TABLE set_release ADD COLUMN series TEXT;
ALTER TABLE set_release ADD COLUMN era TEXT;
ALTER TABLE set_release ADD COLUMN counterpart_id TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS idx_set_release_external_id ON set_release(external_set_id) WHERE external_set_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS set_release_translation (
    set_release_id TEXT NOT NULL REFERENCES set_release(id) ON DELETE CASCADE,
    language_tag TEXT NOT NULL,
    set_name TEXT NOT NULL,
    set_code_prefix TEXT,
    release_date TEXT,
    key_art_url TEXT,
    PRIMARY KEY(set_release_id, language_tag)
);

ALTER TABLE printing ADD COLUMN market TEXT NOT NULL DEFAULT 'tcg' CHECK (market IN ('tcg','ocg','demo'));
ALTER TABLE printing ADD COLUMN print_uuid TEXT;
ALTER TABLE printing ADD COLUMN raw_edition TEXT;
ALTER TABLE printing ADD COLUMN raw_rarity TEXT;
ALTER TABLE printing ADD COLUMN rarity_tier INTEGER;
ALTER TABLE printing ADD COLUMN illustration_id TEXT;
ALTER TABLE printing ADD COLUMN artwork_id TEXT;
ALTER TABLE printing ADD COLUMN konami_illustration_id TEXT;
ALTER TABLE printing ADD COLUMN cardmarket_product_id INTEGER;
ALTER TABLE printing ADD COLUMN tcgplayer_product_id INTEGER;
ALTER TABLE printing ADD COLUMN tcgplayer_subtype TEXT;
ALTER TABLE printing ADD COLUMN scan_url TEXT;
ALTER TABLE printing ADD COLUMN source_version TEXT;

CREATE TABLE IF NOT EXISTS card_text (
    card_id TEXT NOT NULL REFERENCES card(id) ON DELETE CASCADE,
    language_tag TEXT NOT NULL,
    effect TEXT,
    pendulum_effect TEXT,
    flavor_text TEXT,
    source_id TEXT REFERENCES data_source(id) ON DELETE SET NULL,
    PRIMARY KEY(card_id, language_tag)
);

CREATE TABLE IF NOT EXISTS catalog_import_run (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_source(id) ON DELETE RESTRICT,
    dataset_version TEXT NOT NULL,
    dataset_date TEXT NOT NULL,
    imported_cards INTEGER NOT NULL DEFAULT 0,
    imported_sets INTEGER NOT NULL DEFAULT 0,
    imported_printings INTEGER NOT NULL DEFAULT 0,
    started_at TEXT NOT NULL,
    completed_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('running','completed','failed')),
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_card_oracle_id ON card(oracle_id);
CREATE INDEX IF NOT EXISTS idx_card_source ON card(source_id);
CREATE INDEX IF NOT EXISTS idx_printing_market_language ON printing(source_id, market, language_tag);
CREATE INDEX IF NOT EXISTS idx_printing_source_code ON printing(source_id, set_code COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_printing_card_market_lang ON printing(card_id, market, language_tag);
CREATE INDEX IF NOT EXISTS idx_set_release_market_date ON set_release(market, release_date);
ALTER TABLE card ADD COLUMN cardmarket_metacard_id INTEGER;
ALTER TABLE printing ADD COLUMN tcgplayer_product_ids_json TEXT;

ALTER TABLE catalog_import_run ADD COLUMN file_checksums_json TEXT;
