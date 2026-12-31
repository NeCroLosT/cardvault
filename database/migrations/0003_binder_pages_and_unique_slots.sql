-- Add configurable binder page geometry and enforce one inventory record per pocket.
ALTER TABLE storage_location
    ADD COLUMN layout_rows INTEGER NOT NULL DEFAULT 3
    CHECK (layout_rows BETWEEN 1 AND 10);

ALTER TABLE storage_location
    ADD COLUMN layout_columns INTEGER NOT NULL DEFAULT 3
    CHECK (layout_columns BETWEEN 1 AND 10);

CREATE UNIQUE INDEX IF NOT EXISTS idx_collection_unique_storage_slot
    ON collection_item(storage_slot_id)
    WHERE storage_slot_id IS NOT NULL;

CREATE TRIGGER IF NOT EXISTS trg_collection_slot_location_insert
BEFORE INSERT ON collection_item
WHEN NEW.storage_slot_id IS NOT NULL
 AND NOT EXISTS (
    SELECT 1 FROM storage_slot ss
    WHERE ss.id = NEW.storage_slot_id
      AND ss.location_id = NEW.storage_location_id
 )
BEGIN
    SELECT RAISE(ABORT, 'storage_slot_location_mismatch');
END;

CREATE TRIGGER IF NOT EXISTS trg_collection_slot_location_update
BEFORE UPDATE OF storage_slot_id, storage_location_id ON collection_item
WHEN NEW.storage_slot_id IS NOT NULL
 AND NOT EXISTS (
    SELECT 1 FROM storage_slot ss
    WHERE ss.id = NEW.storage_slot_id
      AND ss.location_id = NEW.storage_location_id
 )
BEGIN
    SELECT RAISE(ABORT, 'storage_slot_location_mismatch');
END;
