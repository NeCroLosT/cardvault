from pathlib import Path
import json

import pytest
from fastapi.testclient import TestClient

from apps.api import main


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


def test_collection_rejects_unknown_printing(client: TestClient):
    response = client.post("/api/collection", json={"printing_id": "missing-printing"})
    assert response.status_code == 404


def test_csv_export_is_valid_and_has_header(client: TestClient):
    response = client.get("/api/export/collection.csv")
    assert response.status_code == 200
    assert "card_name,quantity,condition" in response.text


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
