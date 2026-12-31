from pathlib import Path
import csv
import gzip
import hashlib
import io
import json

import pytest
from fastapi.testclient import TestClient

from apps.api import main
from apps.api import catalog_importer
from apps.api.catalog_importer import ASSETS, _JsonStreamReader, _validate_release_metadata, download_release, import_catalog_records, iter_data_records, read_release_meta


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(main, "DB_PATH", tmp_path / "test-cardvault.sqlite3")
    with TestClient(main.app) as test_client:
        yield test_client


def test_health_reports_local_database_and_demo_fixture(client: TestClient):
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["database_schema_version"] == 4
    assert payload["catalog_card_count"] >= 5
    assert payload["blackforge_runtime_connected"] is False


def test_demo_printings_are_unverified_and_synthetic(client: TestClient):
    cards = client.get("/api/cards").json()
    assert len(cards) >= 5
    assert all(row["set_code"].startswith("DEMO-") for row in cards)
    assert all(row["verification_status"] == "unverified" for row in cards)
    assert all(row["source_name"] == "CARDVAULT Demo Fixtures" for row in cards)


def test_collection_add_list_update_delete_and_location(client: TestClient):
    cards = client.get("/api/cards").json()
    first_printing = cards[0]["printing_id"]
    assert first_printing

    binder = client.post("/api/locations", json={"name": "Binder Alpha", "kind": "binder"})
    assert binder.status_code == 201
    location_id = binder.json()["id"]

    created = client.post("/api/collection", json={
        "printing_id": first_printing,
        "quantity": 2,
        "condition": "near-mint",
        "storage_location_id": location_id,
    })
    assert created.status_code == 201
    item_id = created.json()["id"]

    items = client.get("/api/collection").json()
    assert len(items) == 1
    assert items[0]["quantity"] == 2
    assert items[0]["location_name"] == "Binder Alpha"

    updated = client.put(f"/api/collection/{item_id}", json={"quantity": 4, "condition": "excellent"})
    assert updated.status_code == 200
    assert client.get("/api/collection").json()[0]["quantity"] == 4

    removed = client.delete(f"/api/collection/{item_id}")
    assert removed.status_code == 204
    assert client.get("/api/collection").json() == []


def test_collection_update_rejects_null_quantity_and_condition(client: TestClient):
    printing_id = client.get("/api/cards").json()[0]["printing_id"]

    created = client.post("/api/collection", json={
        "printing_id": printing_id,
        "quantity": 2,
        "condition": "near-mint",
    })
    assert created.status_code == 201
    item_id = created.json()["id"]

    null_quantity = client.put(
        f"/api/collection/{item_id}",
        json={"quantity": None},
    )
    assert null_quantity.status_code == 422

    null_condition = client.put(
        f"/api/collection/{item_id}",
        json={"condition": None},
    )
    assert null_condition.status_code == 422

    item = client.get("/api/collection").json()[0]
    assert item["quantity"] == 2
    assert item["condition"] == "near-mint"


def test_location_rejects_blank_names_and_trims_valid_names(client: TestClient):
    for name in ("", "   ", "    "):
        response = client.post("/api/locations", json={"name": name})
        assert response.status_code == 422

    valid = client.post("/api/locations", json={"name": "  Binder Alpha  "})
    assert valid.status_code == 201

    locations = client.get("/api/locations").json()
    assert any(location["name"] == "Binder Alpha" for location in locations)


def test_collection_rejects_unknown_printing(client: TestClient):
    response = client.post("/api/collection", json={"printing_id": "missing-printing"})
    assert response.status_code == 404


def test_csv_export_is_valid_and_has_header(client: TestClient):
    response = client.get("/api/export/collection.csv")
    assert response.status_code == 200
    assert "card_name,quantity,condition" in response.text


def test_csv_export_neutralizes_formula_cells_and_streams_rows(client: TestClient):
    printing_id = client.get("/api/cards").json()[0]["printing_id"]
    location_response = client.post("/api/locations", json={"name": "@SUM(1,1)"})
    assert location_response.status_code == 201
    location_id = location_response.json()["id"]
    created = client.post("/api/collection", json={
        "printing_id": printing_id,
        "storage_location_id": location_id,
    })
    assert created.status_code == 201
    item_id = created.json()["id"]

    with main.connect() as conn:
        row = conn.execute("SELECT card_id FROM printing WHERE id = ?", (printing_id,)).fetchone()
        conn.execute("UPDATE card SET canonical_name = ? WHERE id = ?", ("=1+1", row["card_id"]))
        conn.execute("UPDATE printing SET set_code = ?, rarity = ? WHERE id = ?", ("+CMD", "-2+3", printing_id))
        conn.execute("UPDATE storage_location SET name = ? WHERE id = ?", ("@SUM(1,1)", location_id))

    response = client.get("/api/export/collection.csv")
    assert response.status_code == 200
    rows = list(csv.reader(io.StringIO(response.text)))
    assert rows[1][0] == "'=1+1"
    assert rows[1][3] == "'+CMD"
    assert rows[1][4] == "'-2+3"
    assert rows[1][7] == "'@SUM(1,1)"


def test_dashboard_starts_with_empty_collection(client: TestClient):
    payload = client.get("/api/dashboard").json()
    assert payload["card_quantity"] == 0
    assert payload["unique_printings"] == 0
    assert payload["market_value"] is None


def test_blackforge_registration_requires_matching_registry_entry(client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    registry_path = tmp_path / "projects.json"
    project_path = main.PROJECT_ROOT
    registry_path.write_text(json.dumps({"projects": [{"id": "cardvault", "path": str(project_path)}]}), encoding="utf-8")
    marker_path = tmp_path / "registration.json"
    marker_path.write_text(json.dumps({
        "project_id": "cardvault", "project_path": str(project_path),
        "registry_path": str(registry_path), "registered": True,
    }), encoding="utf-8")
    monkeypatch.setattr(main, "BLACKFORGE_REGISTRATION", marker_path)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["blackforge_registered"] is True



def test_database_migrations_are_recorded_and_idempotent(client: TestClient):
    with main.connect() as conn:
        versions = [row[0] for row in conn.execute(
            "SELECT version FROM schema_version ORDER BY version"
        ).fetchall()]
        index = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_collection_created_at'"
        ).fetchone()
    assert versions == [1, 2, 3, 4]
    assert index is not None

    main.initialize_database()
    with main.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 4


def test_backup_endpoint_creates_a_valid_sqlite_snapshot(client: TestClient):
    response = client.post("/api/backups")
    assert response.status_code == 201
    backup = response.json()
    assert backup["id"].startswith("cardvault-")
    assert backup["size_bytes"] > 0
    assert len(backup["sha256"]) == 64
    backup_file = main._backup_directory() / f"{backup['id']}.sqlite3"
    assert backup_file.is_file()
    assert main._validate_backup_file(backup_file) == 4

    listed = client.get("/api/backups")
    assert listed.status_code == 200
    assert any(item["id"] == backup["id"] for item in listed.json())


def test_restore_returns_collection_to_snapshot_and_keeps_recovery_copy(client: TestClient):
    printing_id = client.get("/api/cards").json()[0]["printing_id"]
    first = client.post("/api/collection", json={"printing_id": printing_id, "quantity": 2})
    assert first.status_code == 201

    backup = client.post("/api/backups")
    assert backup.status_code == 201
    backup_id = backup.json()["id"]

    second = client.post("/api/collection", json={"printing_id": printing_id, "quantity": 5})
    assert second.status_code == 201
    assert len(client.get("/api/collection").json()) == 2

    restored = client.post(f"/api/backups/{backup_id}/restore")
    assert restored.status_code == 200, restored.text
    payload = restored.json()
    assert payload["status"] == "restored"
    assert payload["restored_backup_id"] == backup_id
    assert payload["recovery_backup_id"] != backup_id

    items = client.get("/api/collection").json()
    assert len(items) == 1
    assert items[0]["quantity"] == 2
    backups = client.get("/api/backups").json()
    assert len(backups) >= 2


def test_restore_rejects_unknown_backup_id(client: TestClient):
    response = client.post("/api/backups/cardvault-20261230-000000-deadbeef/restore")
    assert response.status_code == 404


def test_restore_rejects_corrupt_backup_without_touching_live_database(client: TestClient):
    printing_id = client.get("/api/cards").json()[0]["printing_id"]
    created = client.post("/api/collection", json={"printing_id": printing_id, "quantity": 3})
    assert created.status_code == 201

    backup_dir = main._backup_directory()
    backup_dir.mkdir(parents=True, exist_ok=True)
    corrupt_id = "cardvault-20261230-000000-bad0cafe"
    (backup_dir / f"{corrupt_id}.sqlite3").write_bytes(b"not a sqlite database")

    response = client.post(f"/api/backups/{corrupt_id}/restore")
    assert response.status_code == 400
    items = client.get("/api/collection").json()
    assert len(items) == 1
    assert items[0]["quantity"] == 3


def test_binder_pages_create_slots_and_report_capacity(client: TestClient):
    created = client.post("/api/locations", json={
        "name": "Binder Obsidian", "kind": "binder",
        "layout_rows": 3, "layout_columns": 3, "initial_pages": 2,
    })
    assert created.status_code == 201, created.text
    binder_id = created.json()["id"]
    assert created.json()["page_count"] == 2

    pages = client.get(f"/api/locations/{binder_id}/pages")
    assert pages.status_code == 200
    payload = pages.json()
    assert len(payload) == 2
    assert len(payload[0]["slots"]) == 9
    assert payload[0]["slots"][0]["label"] == "F1 · C1"
    assert payload[0]["slots"][8]["row"] == 3
    assert payload[0]["slots"][8]["column"] == 3

    location = next(item for item in client.get("/api/locations").json() if item["id"] == binder_id)
    assert location["page_count"] == 2
    assert location["slot_count"] == 18
    assert location["occupied_slot_count"] == 0

    added_page = client.post(f"/api/locations/{binder_id}/pages")
    assert added_page.status_code == 201
    assert added_page.json()["page_number"] == 3


def test_collection_item_can_be_assigned_and_moved_between_unique_binder_slots(client: TestClient):
    printing_id = client.get("/api/cards").json()[0]["printing_id"]
    binder = client.post("/api/locations", json={"name": "Binder Slot Test"})
    assert binder.status_code == 201
    binder_id = binder.json()["id"]
    page = client.get(f"/api/locations/{binder_id}/pages").json()[0]
    first_slot = page["slots"][0]["id"]
    second_slot = page["slots"][1]["id"]

    created = client.post("/api/collection", json={
        "printing_id": printing_id, "quantity": 2,
        "storage_slot_id": first_slot,
    })
    assert created.status_code == 201, created.text
    item_id = created.json()["id"]

    collection = client.get("/api/collection").json()
    assert collection[0]["storage_location_id"] == binder_id
    assert collection[0]["storage_slot_id"] == first_slot
    assert collection[0]["storage_page"] == 1
    assert collection[0]["storage_position"] == 1

    pages_after = client.get(f"/api/locations/{binder_id}/pages").json()
    occupied_slot = pages_after[0]["slots"][0]
    assert occupied_slot["collection_item_id"] == item_id
    assert occupied_slot["quantity"] == 2

    conflict = client.post("/api/collection", json={
        "printing_id": printing_id, "storage_slot_id": first_slot,
    })
    assert conflict.status_code == 409

    moved = client.put(f"/api/collection/{item_id}", json={"storage_slot_id": second_slot})
    assert moved.status_code == 200, moved.text
    moved_row = client.get("/api/collection").json()[0]
    assert moved_row["storage_slot_id"] == second_slot
    assert moved_row["storage_position"] == 2

    unassigned = client.put(f"/api/collection/{item_id}", json={"storage_location_id": None})
    assert unassigned.status_code == 200
    unassigned_row = client.get("/api/collection").json()[0]
    assert unassigned_row["storage_location_id"] is None
    assert unassigned_row["storage_slot_id"] is None


def test_slot_assignment_rejects_mismatched_location_and_non_binder_pages(client: TestClient):
    first = client.post("/api/locations", json={"name": "Binder One"}).json()
    second = client.post("/api/locations", json={"name": "Binder Two"}).json()
    slot_id = client.get(f"/api/locations/{first['id']}/pages").json()[0]["slots"][0]["id"]
    printing_id = client.get("/api/cards").json()[0]["printing_id"]

    mismatch = client.post("/api/collection", json={
        "printing_id": printing_id,
        "storage_location_id": second["id"],
        "storage_slot_id": slot_id,
    })
    assert mismatch.status_code == 400

    box = client.post("/api/locations", json={
        "name": "Storage Box", "kind": "box", "initial_pages": 0,
    }).json()
    response = client.get(f"/api/locations/{box['id']}/pages")
    assert response.status_code == 400


def test_existing_v2_database_is_snapshotted_before_v4_catalog_migration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import sqlite3

    legacy_db = tmp_path / "existing-v2.sqlite3"
    with sqlite3.connect(legacy_db) as conn:
        conn.executescript(main.SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.execute("CREATE INDEX IF NOT EXISTS idx_collection_created_at ON collection_item(created_at DESC)")
        conn.execute("INSERT INTO schema_version(version, description) VALUES (2, 'Collection created at index')")
        conn.execute("INSERT INTO app_setting(key, value) VALUES ('keep-v2', 'preserved')")
        conn.execute("INSERT INTO storage_location(id, kind, name) VALUES ('legacy-binder', 'binder', 'Legacy Binder')")
    monkeypatch.setattr(main, "DB_PATH", legacy_db)

    main.initialize_database()

    with sqlite3.connect(legacy_db) as conn:
        versions = [row[0] for row in conn.execute("SELECT version FROM schema_version ORDER BY version")]
        preserved = conn.execute("SELECT value FROM app_setting WHERE key='keep-v2'").fetchone()[0]
        columns = {row[1] for row in conn.execute("PRAGMA table_info(storage_location)")}
        legacy_binder = conn.execute("SELECT layout_rows, layout_columns FROM storage_location WHERE id='legacy-binder'").fetchone()
        fabricated_slots = conn.execute("SELECT COUNT(*) FROM storage_slot WHERE location_id='legacy-binder'").fetchone()[0]
    assert versions == [1, 2, 3, 4]
    assert preserved == "preserved"
    assert {"layout_rows", "layout_columns"}.issubset(columns)
    assert legacy_binder == (3, 3)
    assert fabricated_slots == 0

    snapshots = list((tmp_path / "backups").glob("cardvault-*.sqlite3"))
    assert len(snapshots) == 1
    assert main._validate_backup_file(snapshots[0]) == 2


def test_initialize_refuses_unversioned_database_with_existing_tables(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import sqlite3

    legacy_db = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(legacy_db) as conn:
        conn.execute("CREATE TABLE user_data (value TEXT)")
        conn.execute("INSERT INTO user_data(value) VALUES ('keep-me')")
        journal_before = conn.execute("PRAGMA journal_mode").fetchone()[0]
    monkeypatch.setattr(main, "DB_PATH", legacy_db)

    with pytest.raises(RuntimeError, match="no CARDVAULT schema history"):
        main.initialize_database()

    with sqlite3.connect(legacy_db) as conn:
        assert conn.execute("SELECT value FROM user_data").fetchone()[0] == "keep-me"
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == journal_before


def test_existing_v1_database_is_upgraded_without_losing_user_data(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    import sqlite3

    legacy_db = tmp_path / "existing-v1.sqlite3"
    with sqlite3.connect(legacy_db) as conn:
        conn.executescript(main.SCHEMA_PATH.read_text(encoding="utf-8"))
        conn.execute("INSERT INTO app_setting(key, value) VALUES ('preserve-me', 'yes')")
    monkeypatch.setattr(main, "DB_PATH", legacy_db)

    main.initialize_database()

    with sqlite3.connect(legacy_db) as conn:
        versions = [row[0] for row in conn.execute(
            "SELECT version FROM schema_version ORDER BY version"
        ).fetchall()]
        preserved = conn.execute(
            "SELECT value FROM app_setting WHERE key='preserve-me'"
        ).fetchone()
        index = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_collection_created_at'"
        ).fetchone()
    assert versions == [1, 2, 3, 4]
    assert preserved[0] == "yes"
    assert index is not None

    # The pre-migration state is automatically snapshotted before the v2 change.
    snapshots = list((tmp_path / "backups").glob("cardvault-*.sqlite3"))
    assert len(snapshots) == 1
    assert main._validate_backup_file(snapshots[0]) == 1



def _tiny_ygjson_fixture():
    sets = [(
        "legend-of-blue-eyes-white-dragon",
        {
            "name": "Legend of Blue Eyes White Dragon", "code": "LOB", "market": "tcg",
            "type": "booster",
            "releases": [
                {"language": "en", "name": "Legend of Blue Eyes White Dragon", "releaseDate": "2002-03-08"},
                {"language": "es", "name": "Leyenda del Dragón Blanco de Ojos Azules", "prefix": "LOB-SP", "releaseDate": "2002-03-08"},
            ],
        },
    )]
    cards = [(
        "89631139",
        {
            "uuid": "card-uuid-blue-eyes", "oracleId": "oracle-blue-eyes",
            "name": "Blue-Eyes White Dragon",
            "names": {"en": "Blue-Eyes White Dragon", "es": "Dragón Blanco de Ojos Azules"},
            "passcode": 89631139, "kind": "monster", "frame": "normal", "monsterType": "Dragon",
            "attribute": "light", "level": 8, "atk": 3000, "def": 2500,
            "isPhysical": True, "isTournamentLegal": True, "hasEffect": False,
            "rank": None, "linkRating": None, "scale": 3, "atkUnknown": False, "defUnknown": False,
            "typeline": ["Dragon", "Normal"], "subtypes": ["Normal"], "abilities": [],
            "archetypes": ["blue-eyes"], "aliases": ["Blue Eyes White Dragon"],
            "legalities": {"advanced": "unlimited"}, "tcgDate": "2002-03-08",
            "identifiers": {"cardmarketMetacardId": 1234},
            "text": {"es": {"effect": "Un dragón legendario."}},
            "prints": ["print-uuid-blue-eyes"],
        },
    )]
    printings = [(
        "print-uuid-blue-eyes:es:first",
        {
            "card": "89631139", "set": "legend-of-blue-eyes-white-dragon",
            "market": "tcg", "language": "es", "number": "LOB-SP001", "region": "SP",
            "rarity": "ultra_rare", "tier": 4, "edition": "first", "finish": "foil",
            "print": "print-uuid-blue-eyes",
            "identifiers": {"cardmarketProductId": 9876},
            "tcgplayerPrice": {"productId": 111, "subTypeName": "1st Edition"},
        },
    )]
    return sets, cards, printings


def test_ygjson_catalog_import_supports_spanish_names_and_printings(client: TestClient):
    sets, cards, printings = _tiny_ygjson_fixture()
    with main.connect() as conn:
        result = import_catalog_records(conn, sets, cards, printings, {
            "version": "0.6.0", "date": "2026-12-23",
        })
    assert result["imported_cards"] == 1
    assert result["imported_sets"] == 1
    assert result["imported_printings"] == 1

    status = client.get("/api/catalog/status").json()
    assert status["status"] == "imported"
    assert status["dataset_version"] == "0.6.0"
    assert status["cards"] == 1
    assert status["printings"] == 1
    assert "es" in status["languages"]
    assert "es" in status["languages_by_market"]["tcg"]

    search = client.get("/api/catalog/search", params={"q": "Dragón Blanco", "language": "es", "market": "tcg"})
    assert search.status_code == 200
    payload = search.json()
    assert payload["total"] == 1
    item = payload["items"][0]
    assert item["canonical_name"] == "Dragón Blanco de Ojos Azules"
    alias_search = client.get("/api/catalog/search", params={"q": "Blue Eyes White Dragon", "language": "es", "market": "tcg"})
    assert alias_search.json()["total"] == 1
    assert item["set_code"] == "LOB-SP001"
    assert item["rarity"] == "Ultra Rare"
    assert item["edition"] == "1st Edition"
    assert item["verification_status"] == "source-confirmed"
    assert item["scale"] == 3
    assert item["typeline_json"] == '["Dragon", "Normal"]'
    with main.connect() as conn:
        product = conn.execute(
            "SELECT tcgplayer_product_id, tcgplayer_subtype FROM printing WHERE id=?",
            (item["printing_id"],),
        ).fetchone()
    assert tuple(product) == (111, "1st Edition")
    with main.connect() as conn:
        facts = conn.execute(
            "SELECT scale, typeline_json, archetypes_json, aliases_json, legalities_json, tcg_date FROM card WHERE id=?",
            (item["card_id"],),
        ).fetchone()
    assert tuple(facts) == (3, '["Dragon", "Normal"]', '["blue-eyes"]', '["Blue Eyes White Dragon"]', '{"advanced": "unlimited"}', "2002-03-08")


def test_ygjson_catalog_import_is_idempotent_and_does_not_duplicate_printings(client: TestClient):
    sets, cards, printings = _tiny_ygjson_fixture()
    with main.connect() as conn:
        first = import_catalog_records(conn, sets, cards, printings, {"version": "0.6.0", "date": "2026-12-23"})
    with main.connect() as conn:
        second = import_catalog_records(conn, sets, cards, printings, {"version": "0.6.0", "date": "2026-12-23"})
        card_count = conn.execute("SELECT COUNT(*) FROM card WHERE source_id='ygjson'").fetchone()[0]
        printing_count = conn.execute("SELECT COUNT(*) FROM printing WHERE source_id='ygjson'").fetchone()[0]
        run_count = conn.execute("SELECT COUNT(*) FROM catalog_import_run WHERE status='completed'").fetchone()[0]
    assert first["run_id"] != second["run_id"]
    assert card_count == 1
    assert printing_count == 1
    assert run_count == 2


def test_ygjson_catalog_import_rolls_back_on_unmatched_printing(client: TestClient):
    sets, cards, printings = _tiny_ygjson_fixture()
    bad_printing = [("bad-print", {**printings[0][1], "card": "does-not-exist"})]
    with pytest.raises(ValueError, match="no se puede asociar"):
        with main.connect() as conn:
            import_catalog_records(conn, sets, cards, bad_printing, {"version": "0.6.0", "date": "2026-12-23"})
    with main.connect() as conn:
        assert conn.execute("SELECT COUNT(*) FROM card WHERE source_id='ygjson'").fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM catalog_import_run WHERE source_id='ygjson'").fetchone()[0] == 0


def test_ygjson_stream_reader_handles_gzip_wrapper_and_unicode(tmp_path: Path):
    release_path = tmp_path / "tiny.json.gz"
    payload = {
        "meta": {"version": "0.6.0", "date": "2026-12-23"},
        "data": {
            "carta-1": {"name": "Dragón Blanco de Ojos Azules", "numbers": [1, 2, 3]},
            "carta-2": {"name": "Mago Oscuro"},
        },
    }
    with gzip.open(release_path, "wt", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False)
    assert read_release_meta(release_path)["version"] == "0.6.0"
    records = list(iter_data_records(release_path))
    assert records[0][0] == "carta-1"
    assert records[0][1]["name"] == "Dragón Blanco de Ojos Azules"
    assert len(records) == 2


def test_catalog_import_preserves_existing_collection_and_storage(client: TestClient):
    demo_card = client.get("/api/cards").json()[0]
    created = client.post("/api/collection", json={
        "printing_id": demo_card["printing_id"], "quantity": 2, "condition": "near-mint",
    })
    assert created.status_code == 201
    before = client.get("/api/collection").json()
    assert len(before) == 1
    assert before[0]["quantity"] == 2

    sets, cards, printings = _tiny_ygjson_fixture()
    with main.connect() as conn:
        import_catalog_records(conn, sets, cards, printings, {"version": "0.6.0", "date": "2026-12-23"})

    after = client.get("/api/collection").json()
    assert len(after) == 1
    assert after[0]["collection_item_id"] == before[0]["collection_item_id"]
    assert after[0]["printing_id"] == before[0]["printing_id"]
    assert after[0]["quantity"] == 2


def test_ygjson_stream_reader_handles_small_chunk_boundaries_and_escaped_strings():
    from io import StringIO

    raw = json.dumps({
        "meta": {"version": "0.6.0", "date": "2026-12-23"},
        "data": {
            "card-1": {"name": "Dragón Blanco de Ojos Azules", "quote": "A \"quoted\" name"},
            "card-2": {"name": "Mago Oscuro"},
        },
    }, ensure_ascii=False)
    reader = _JsonStreamReader(StringIO(raw), chunk_size=7)
    records = list(reader.object_items("data"))
    assert records[0][1]["name"] == "Dragón Blanco de Ojos Azules"
    assert records[0][1]["quote"] == 'A "quoted" name'
    assert records[1][1]["name"] == "Mago Oscuro"


def test_catalog_import_records_release_checksums(client: TestClient):
    sets, cards, printings = _tiny_ygjson_fixture()
    expected = {"AllSets.json.gz": "a" * 64, "AllCards.json.gz": "b" * 64, "AllPrintings.json.gz": "c" * 64}
    with main.connect() as conn:
        import_catalog_records(conn, sets, cards, printings, {
            "version": "0.6.0", "date": "2026-12-23", "sha256": expected,
        })
    status = client.get("/api/catalog/status").json()
    assert status["file_checksums"] == expected


def test_ygjson_release_metadata_requires_matching_supported_contract():
    valid = {name: {"version": "0.6.0", "date": "2026-12-23", "contractVersion": 2} for name in (
        "AllSets.json.gz", "AllCards.json.gz", "AllPrintings.json.gz",
    )}
    assert _validate_release_metadata(valid)["version"] == "0.6.0"

    incompatible = {name: dict(meta, contractVersion=3) for name, meta in valid.items()}
    with pytest.raises(RuntimeError, match="contrato de datos ygjson no es compatible"):
        _validate_release_metadata(incompatible)

    mixed = {name: dict(meta) for name, meta in valid.items()}
    mixed["AllPrintings.json.gz"]["version"] = "0.6.1"
    with pytest.raises(RuntimeError, match="pertenecen a releases distintas"):
        _validate_release_metadata(mixed)



def test_download_release_reports_progress_and_reuses_checksum_verified_assets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    release_bytes = gzip.compress(json.dumps({
        "meta": {"version": "0.6.0", "date": "2026-12-23", "contractVersion": 2},
        "data": {},
    }).encode("utf-8"))
    asset_bytes = {name: release_bytes for name in ASSETS}
    manifest = "\n".join(f"{hashlib.sha256(asset_bytes[name]).hexdigest()}  *{name}" for name in ASSETS)

    class FakeResponse(io.BytesIO):
        def __init__(self, content: bytes):
            super().__init__(content)
            self.headers = {"Content-Length": str(len(content))}

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            self.close()
            return False

    def fake_request(url: str, timeout: int = 60):
        assert timeout in (30, 45)
        if url.endswith("SHA256SUMS"):
            return FakeResponse(manifest.encode("utf-8"))
        for name, content in asset_bytes.items():
            if url.endswith(name):
                return FakeResponse(content)
        raise AssertionError(f"Unexpected download URL: {url}")

    monkeypatch.setattr(catalog_importer, "_request", fake_request)
    messages: list[str] = []
    cache = tmp_path / "ygjson-cache"

    files, meta = download_release(cache, progress=messages.append)

    assert meta["version"] == "0.6.0"
    assert all(files[name].read_bytes() == asset_bytes[name] for name in ASSETS)
    assert any("Manifiesto recibido" in message for message in messages)
    assert any("Tamaño anunciado" in message for message in messages)
    assert any("SHA-256 correcto" in message for message in messages)

    messages.clear()
    second_files, second_meta = download_release(cache, progress=messages.append)
    assert second_meta["version"] == "0.6.0"
    assert sum("caché existente verificada" in message for message in messages) == len(ASSETS)
    assert all(second_files[name] == files[name] for name in ASSETS)

def test_ygjson_ocg_standard_edition_is_not_mislabeled_unknown(client: TestClient):
    _sets, cards, _printings = _tiny_ygjson_fixture()
    ocg_sets = [(
        "blue-eyes-white-dragon-ocg-test",
        {"name": "Blue-Eyes White Dragon OCG Test", "market": "ocg", "type": "booster",
         "releases": [{"language": "ja", "name": "青眼の白龍テスト", "releaseDate": "2002-02-01"}]},
    )]
    ocg_printings = [(
        "ocg-blue-eyes-print:ja:standard",
        {"card": "89631139", "set": "blue-eyes-white-dragon-ocg-test", "market": "ocg",
         "language": "ja", "number": "LOB-JP001", "region": "JP", "rarity": "ultra_rare",
         "edition": "standard", "print": "ocg-blue-eyes-print"},
    )]
    with main.connect() as conn:
        import_catalog_records(conn, ocg_sets, cards, ocg_printings, {"version": "0.6.0", "date": "2026-12-23"})
    result = client.get("/api/catalog/search", params={"q": "89631139", "language": "ja", "market": "ocg"})
    assert result.status_code == 200
    assert result.json()["total"] == 1
    assert result.json()["items"][0]["edition"] == "Standard"
