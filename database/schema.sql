PRAGMA foreign_keys = ON;

BEGIN TRANSACTION;

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    description TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS game (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    publisher TEXT,
    is_enabled INTEGER NOT NULL DEFAULT 1 CHECK (is_enabled IN (0,1))
);

CREATE TABLE IF NOT EXISTS card (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES game(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    canonical_name TEXT NOT NULL,
    card_type TEXT,
    attribute TEXT,
    race TEXT,
    level INTEGER,
    atk INTEGER,
    def INTEGER,
    description TEXT,
    external_passcode TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_card_game_name ON card(game_id, canonical_name COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_card_passcode ON card(game_id, external_passcode);

CREATE TABLE IF NOT EXISTS card_name (
    id INTEGER PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES card(id) ON DELETE CASCADE,
    language_tag TEXT NOT NULL,
    name TEXT NOT NULL,
    is_official INTEGER NOT NULL DEFAULT 1 CHECK (is_official IN (0,1)),
    source_id TEXT,
    UNIQUE(card_id, language_tag, name)
);

CREATE INDEX IF NOT EXISTS idx_card_name_lookup ON card_name(language_tag, name COLLATE NOCASE);

CREATE TABLE IF NOT EXISTS set_release (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES game(id) ON UPDATE CASCADE ON DELETE RESTRICT,
    set_name TEXT NOT NULL,
    set_code_prefix TEXT,
    region TEXT,
    release_date TEXT,
    source_id TEXT,
    UNIQUE(game_id, set_name, region)
);

CREATE INDEX IF NOT EXISTS idx_set_release_game_name ON set_release(game_id, set_name COLLATE NOCASE);

CREATE TABLE IF NOT EXISTS printing (
    id TEXT PRIMARY KEY,
    card_id TEXT NOT NULL REFERENCES card(id) ON DELETE CASCADE,
    set_release_id TEXT REFERENCES set_release(id) ON DELETE SET NULL,
    set_code TEXT,
    collector_number TEXT,
    rarity TEXT,
    rarity_code TEXT,
    language_tag TEXT NOT NULL DEFAULT 'und',
    region TEXT,
    edition TEXT CHECK (edition IS NULL OR edition IN ('1st Edition','Unlimited','Limited Edition','Unknown')),
    finish TEXT,
    release_date TEXT,
    artwork_key TEXT,
    source_id TEXT,
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified','source-confirmed','cross-checked','manually-verified','disputed')),
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_printing_card ON printing(card_id);
CREATE INDEX IF NOT EXISTS idx_printing_code ON printing(set_code COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_printing_set_rarity ON printing(set_release_id, rarity);
CREATE INDEX IF NOT EXISTS idx_printing_language_region ON printing(language_tag, region);

CREATE TABLE IF NOT EXISTS data_source (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    homepage_url TEXT,
    source_type TEXT NOT NULL,
    terms_url TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS external_record (
    id INTEGER PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES data_source(id) ON DELETE RESTRICT,
    entity_type TEXT NOT NULL CHECK (entity_type IN ('card','set','printing','sealed_product')),
    entity_id TEXT NOT NULL,
    external_id TEXT NOT NULL,
    retrieved_at TEXT NOT NULL,
    source_version TEXT,
    raw_hash TEXT,
    UNIQUE(source_id, entity_type, external_id)
);

CREATE INDEX IF NOT EXISTS idx_external_record_entity ON external_record(entity_type, entity_id);

CREATE TABLE IF NOT EXISTS storage_location (
    id TEXT PRIMARY KEY,
    parent_id TEXT REFERENCES storage_location(id) ON DELETE SET NULL,
    kind TEXT NOT NULL CHECK (kind IN ('binder','box','deckbox','drawer','shelf','case','other')),
    name TEXT NOT NULL,
    description TEXT,
    capacity INTEGER CHECK (capacity IS NULL OR capacity >= 0),
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_storage_parent ON storage_location(parent_id, sort_order);

CREATE TABLE IF NOT EXISTS storage_slot (
    id TEXT PRIMARY KEY,
    location_id TEXT NOT NULL REFERENCES storage_location(id) ON DELETE CASCADE,
    page_number INTEGER,
    slot_number INTEGER,
    label TEXT,
    UNIQUE(location_id, page_number, slot_number)
);

CREATE TABLE IF NOT EXISTS collection_item (
    id TEXT PRIMARY KEY,
    printing_id TEXT NOT NULL REFERENCES printing(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    condition TEXT NOT NULL DEFAULT 'unknown'
        CHECK (condition IN ('mint','near-mint','excellent','good','light-played','played','poor','damaged','unknown')),
    language_tag TEXT,
    is_first_edition INTEGER CHECK (is_first_edition IS NULL OR is_first_edition IN (0,1)),
    finish_override TEXT,
    storage_location_id TEXT REFERENCES storage_location(id) ON DELETE SET NULL,
    storage_slot_id TEXT REFERENCES storage_slot(id) ON DELETE SET NULL,
    acquisition_date TEXT,
    acquisition_price REAL CHECK (acquisition_price IS NULL OR acquisition_price >= 0),
    acquisition_currency TEXT DEFAULT 'EUR',
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX IF NOT EXISTS idx_collection_printing ON collection_item(printing_id);
CREATE INDEX IF NOT EXISTS idx_collection_location ON collection_item(storage_location_id, storage_slot_id);
CREATE INDEX IF NOT EXISTS idx_collection_condition ON collection_item(condition);

CREATE TABLE IF NOT EXISTS folder (
    id TEXT PRIMARY KEY,
    parent_id TEXT REFERENCES folder(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    description TEXT,
    color_tag TEXT,
    sort_order INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS collection_item_folder (
    collection_item_id TEXT NOT NULL REFERENCES collection_item(id) ON DELETE CASCADE,
    folder_id TEXT NOT NULL REFERENCES folder(id) ON DELETE CASCADE,
    PRIMARY KEY(collection_item_id, folder_id)
);

CREATE TABLE IF NOT EXISTS deck (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES game(id) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    format_name TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE IF NOT EXISTS deck_entry (
    id INTEGER PRIMARY KEY,
    deck_id TEXT NOT NULL REFERENCES deck(id) ON DELETE CASCADE,
    card_id TEXT NOT NULL REFERENCES card(id) ON DELETE RESTRICT,
    preferred_printing_id TEXT REFERENCES printing(id) ON DELETE SET NULL,
    section TEXT NOT NULL CHECK (section IN ('main','extra','side','other')),
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    sort_order INTEGER NOT NULL DEFAULT 0,
    UNIQUE(deck_id, card_id, section)
);

CREATE INDEX IF NOT EXISTS idx_deck_entry_deck ON deck_entry(deck_id, section, sort_order);

CREATE TABLE IF NOT EXISTS wishlist_item (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES game(id) ON DELETE RESTRICT,
    card_id TEXT REFERENCES card(id) ON DELETE CASCADE,
    printing_id TEXT REFERENCES printing(id) ON DELETE CASCADE,
    desired_quantity INTEGER NOT NULL DEFAULT 1 CHECK (desired_quantity > 0),
    priority INTEGER NOT NULL DEFAULT 3 CHECK (priority BETWEEN 1 AND 5),
    target_price REAL CHECK (target_price IS NULL OR target_price >= 0),
    currency TEXT NOT NULL DEFAULT 'EUR',
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK (card_id IS NOT NULL OR printing_id IS NOT NULL)
);

CREATE TABLE IF NOT EXISTS sealed_product (
    id TEXT PRIMARY KEY,
    game_id TEXT NOT NULL REFERENCES game(id) ON DELETE RESTRICT,
    name TEXT NOT NULL,
    product_type TEXT NOT NULL,
    set_release_id TEXT REFERENCES set_release(id) ON DELETE SET NULL,
    language_tag TEXT,
    region TEXT,
    source_id TEXT,
    external_product_id TEXT,
    release_date TEXT,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS sealed_collection_item (
    id TEXT PRIMARY KEY,
    sealed_product_id TEXT NOT NULL REFERENCES sealed_product(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    condition TEXT NOT NULL DEFAULT 'sealed',
    storage_location_id TEXT REFERENCES storage_location(id) ON DELETE SET NULL,
    storage_slot_id TEXT REFERENCES storage_slot(id) ON DELETE SET NULL,
    acquisition_price REAL CHECK (acquisition_price IS NULL OR acquisition_price >= 0),
    acquisition_currency TEXT DEFAULT 'EUR',
    notes TEXT
);

CREATE TABLE IF NOT EXISTS price_snapshot (
    id INTEGER PRIMARY KEY,
    provider TEXT NOT NULL,
    external_product_id TEXT NOT NULL,
    currency TEXT NOT NULL DEFAULT 'EUR',
    low_price REAL,
    trend_price REAL,
    average_price REAL,
    average_1d REAL,
    average_7d REAL,
    average_30d REAL,
    retrieved_at TEXT NOT NULL,
    provider_created_at TEXT,
    product_kind TEXT NOT NULL DEFAULT 'single' CHECK (product_kind IN ('single','sealed','other')),
    UNIQUE(provider, external_product_id, retrieved_at)
);

CREATE INDEX IF NOT EXISTS idx_price_product_date ON price_snapshot(provider, external_product_id, retrieved_at DESC);

CREATE TABLE IF NOT EXISTS scan_session (
    id TEXT PRIMARY KEY,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    mode TEXT NOT NULL CHECK (mode IN ('single','continuous','binder-page','batch-import')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','review','completed','cancelled','failed')),
    target_location_id TEXT REFERENCES storage_location(id) ON DELETE SET NULL,
    target_folder_id TEXT REFERENCES folder(id) ON DELETE SET NULL,
    notes TEXT
);

CREATE TABLE IF NOT EXISTS scan_detection (
    id TEXT PRIMARY KEY,
    session_id TEXT NOT NULL REFERENCES scan_session(id) ON DELETE CASCADE,
    detected_at TEXT NOT NULL,
    card_id TEXT REFERENCES card(id) ON DELETE SET NULL,
    printing_id TEXT REFERENCES printing(id) ON DELETE SET NULL,
    confidence REAL CHECK (confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
    status TEXT NOT NULL DEFAULT 'needs-review'
        CHECK (status IN ('candidate','accepted','needs-review','rejected','not-found')),
    observed_set_code TEXT,
    observed_language TEXT,
    observed_edition TEXT,
    observed_rarity TEXT,
    image_reference TEXT,
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_scan_detection_session ON scan_detection(session_id, detected_at);

CREATE TABLE IF NOT EXISTS app_setting (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

INSERT OR IGNORE INTO game(id, name, publisher) VALUES ('yugioh', 'Yu-Gi-Oh!', 'Konami');
INSERT OR IGNORE INTO schema_version(version, description) VALUES (1, 'Initial CARDVAULT local-first schema');

COMMIT;
