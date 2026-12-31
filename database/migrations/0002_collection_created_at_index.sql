-- Improve the collection API ordering by acquisition/entry date.
CREATE INDEX IF NOT EXISTS idx_collection_created_at
    ON collection_item(created_at DESC);
